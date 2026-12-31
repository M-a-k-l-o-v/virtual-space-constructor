# run_methods.py — P1.2: poses and 3D points from each method, on each window, at 2, 4 and 6 frames.
#
# Every run is saved as soon as it finishes and skipped next time, so this can be stopped and restarted.
# Each saved file holds, in the method's own world and scale:
#   poses (N x 4 x 4), points (N x H x W x 3: one 3D point per pixel), depth (N x H x W), seconds.
# Run:   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/run_methods.py [method] [--trial]
# --trial does window 1 at 2 frames only.

import os
import sys
import time

os.environ["PYTORCH_ENABLE_MPS_FALLBACK"] = "1"      # a few alignment steps don't exist on the Mac's GPU

import cv2
import numpy as np
import torch

from common import (EXTRA, FRAME_COUNTS, METHODS, P1_CACHE, PROJECT, WINDOW_STARTS, calibration, frame_path, result_path,
                    save_frames, save_safely, window_frames)

sys.path.append(os.path.join(PROJECT, "Virtual_space_constructor", "per_frame_stack_relative_inverse_depth"))
sys.path.append(os.path.join(PROJECT, "Virtual_space_constructor", "multi_view_geometry"))
sys.path.append(os.path.join(PROJECT, ".venv", "src", "dust3r"))
DEVICE = "mps"


def to_world(points, pose):
    return points @ pose[:3, :3].T + pose[:3, 3]


# ── MiDaS + ICP: P1's row B, restarted at the first frame of each window ─────

def load_midas_icp():
    return np.load(P1_CACHE)      # MiDaS depths from P1, scale already fitted on the board


def run_midas_icp(cache, frames):
    from p1_baseline_experiment import depth_to_points, make_cloud, row_b_best_icp
    pick = [list(cache["frames"]).index(n) for n in frames]
    K, depths, keeps = cache["K"], cache["depths"][pick], cache["keeps"][pick]
    clouds = [make_cloud(depth_to_points(d, k, K)) for d, k in zip(depths, keeps)]
    median_depth = [np.median(d[k]) for d, k in zip(depths, keeps)]
    seconds = np.r_[0, np.diff(frames)] / cache["fps"]
    poses, _ = row_b_best_icp(clouds, median_depth, cache["fit_rms"][pick], seconds, np.eye(4))
    everywhere = np.ones(depths[0].shape, bool)
    points = [to_world(depth_to_points(d, everywhere, K), P).reshape(*d.shape, 3) for d, P in zip(depths, poses)]
    points = np.where(depths[..., None] > 0.1, points, np.nan)        # MiDaS can give no usable depth far away
    return poses, points, np.where(depths > 0.1, depths, np.nan)


# ── DUSt3R: every pair, then global alignment (skipped at 2 frames) ─────────

def load_dust3r():
    from dust3r.model import AsymmetricCroCo3DStereo
    return AsymmetricCroCo3DStereo.from_pretrained("naver/DUSt3R_ViTLarge_BaseDecoder_512_dpt").to(DEVICE).eval()


load_dust3r_known_focal = load_dust3r


def run_dust3r_known_focal(model, frames):
    # extra run, not in the design: DUSt3R given my calibrated focal length, like MiDaS + ICP already is
    return run_dust3r(model, frames, focal=calibration()[0][0, 0] * 512 / 1920)


def run_dust3r(model, frames, focal=None):
    from dust3r.cloud_opt import GlobalAlignerMode, global_aligner
    from dust3r.image_pairs import make_pairs
    from dust3r.inference import inference
    from dust3r.utils.image import load_images
    images = load_images([frame_path(n) for n in frames], size=512, verbose=False)
    pairs = make_pairs(images, scene_graph="complete", symmetrize=True)
    output = inference(pairs, model, DEVICE, batch_size=1, verbose=False)
    if len(frames) == 2 and focal is None:
        scene = global_aligner(output, device="cpu", mode=GlobalAlignerMode.PairViewer, verbose=False)
    else:
        scene = global_aligner(output, device=DEVICE, mode=GlobalAlignerMode.PointCloudOptimizer, verbose=False)
        if focal is not None:
            scene.preset_focal([focal] * len(frames))
        loss = scene.compute_global_alignment(init="mst", niter=300, schedule="cosine", lr=0.01)   # DUSt3R's defaults
        print(f"    alignment loss {loss:.4f}")
    return (scene.get_im_poses().detach().cpu().numpy(),
            np.array([p.detach().cpu().numpy() for p in scene.get_pts3d()]),
            np.array([d.detach().cpu().numpy() for d in scene.get_depthmaps()]))


# ── VGGT: one pass over all frames, set up as in vggt_mac_check.py ──────────

def load_vggt():
    from vggt_mac_check import VGGT                   # importing it also switches on the chunked attention
    model = VGGT.from_pretrained("facebook/VGGT-1B")
    model.point_head = model.track_head = None
    model.aggregator.half()
    return model.to(DEVICE).eval()


def run_vggt(model, frames):
    from vggt.utils.geometry import unproject_depth_map_to_point_map
    from vggt.utils.load_fn import load_and_preprocess_images
    from vggt.utils.pose_enc import pose_encoding_to_extri_intri
    images = load_and_preprocess_images([frame_path(n) for n in frames]).to(DEVICE)
    with torch.no_grad():
        tokens, patch_start = model.aggregator(images[None].half())
        tokens = [None if t is None else t.float() for t in tokens]      # VGGT only keeps the layers it needs
        pose_code = model.camera_head(tokens)[-1]
        depth, _ = model.depth_head(tokens, images=images[None], patch_start_idx=patch_start)
    extrinsic, intrinsic = pose_encoding_to_extri_intri(pose_code, images.shape[-2:])
    points = unproject_depth_map_to_point_map(depth[0], extrinsic[0], intrinsic[0])
    camera_from_world = np.tile(np.eye(4), (len(frames), 1, 1))
    camera_from_world[:, :3] = extrinsic[0].cpu().numpy()
    return np.linalg.inv(camera_from_world), points, depth[0, ..., 0].cpu().numpy()


# ── run ─────────────────────────────────────────────────────────────────────

def main():
    chosen = [m for m in METHODS + [EXTRA] if m in sys.argv] or METHODS
    trial = "--trial" in sys.argv
    save_frames()
    for method in chosen:
        jobs = [(s, n) for n in FRAME_COUNTS for s in WINDOW_STARTS if not os.path.exists(result_path(method, s, n))]
        if trial:
            jobs = [job for job in jobs if job == (WINDOW_STARTS[0], 2)]
        if not jobs:
            print(f"{method}: nothing left to run")
            continue
        model = globals()[f"load_{method}"]()
        for start, n in jobs:
            torch.manual_seed(0); np.random.seed(0); cv2.setRNGSeed(0)
            began = time.time()
            try:
                poses, points, depth = globals()[f"run_{method}"](model, window_frames(start, n))
                assert np.isfinite(poses).all(), "poses have NaN"
            except (RuntimeError, AssertionError) as error:           # recorded as a failure, not dropped
                print(f"FAILED {method} window {start} {n} frames: {error}", flush=True)
                continue
            seconds = time.time() - began
            save_safely(result_path(method, start, n), poses=np.array(poses), points=points.astype(np.float32),
                        depth=depth.astype(np.float32), seconds=seconds)
            print(f"done {method} window {start} {n} frames: {seconds:.1f} s", flush=True)
            torch.mps.empty_cache()
        del model
        torch.mps.empty_cache()


if __name__ == "__main__":
    main()
