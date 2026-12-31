# run_colmap.py — P1.2 reference: COLMAP on the whole clip (every 5th frame, my calibration, fixed).
#
# Saves camera poses and, for every pair of frames inside a window, the pixels COLMAP matched
# (after its own geometry check). The matches are what the duplicate-points score uses.
# Run:   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/run_colmap.py

import glob
import os
import time

import numpy as np
import pycolmap

from common import FRAME_DIR, WINDOW_STARTS, WORK, calibration, save_frames, save_safely, window_frames

FOLDER = os.path.join(WORK, "colmap")
DATABASE = os.path.join(FOLDER, "database.db")
REFERENCE = os.path.join(FOLDER, "reference.npz")


def main():
    if os.path.exists(REFERENCE):
        return print("COLMAP reference already saved")
    save_frames()
    os.makedirs(FOLDER, exist_ok=True)
    start = time.time()

    K, _ = calibration()
    reader = pycolmap.ImageReaderOptions()
    reader.camera_model = "PINHOLE"
    # COLMAP puts the centre of the first pixel at 0.5, OpenCV at 0
    reader.camera_params = f"{K[0, 0]},{K[1, 1]},{K[0, 2] + 0.5},{K[1, 2] + 0.5}"
    pycolmap.extract_features(DATABASE, FRAME_DIR, camera_mode=pycolmap.CameraMode.SINGLE, reader_options=reader)
    print(f"features done at {time.time() - start:.0f} s", flush=True)
    pycolmap.match_exhaustive(DATABASE)
    print(f"matching done at {time.time() - start:.0f} s", flush=True)

    options = pycolmap.IncrementalPipelineOptions()
    options.ba_refine_focal_length = options.ba_refine_principal_point = options.ba_refine_extra_params = False
    options.mapper.abs_pose_refine_focal_length = options.mapper.abs_pose_refine_extra_params = False
    options.random_seed = 0
    models = pycolmap.incremental_mapping(DATABASE, FRAME_DIR, FOLDER, options)
    model = max(models.values(), key=lambda m: m.num_reg_images())
    print(model.summary(), f"\n{len(models)} model(s), {time.time() - start:.0f} s", flush=True)

    frames, poses = [], []
    for image in model.images.values():
        if image.has_pose:
            camera_from_world = np.eye(4)
            camera_from_world[:3] = image.cam_from_world().matrix()
            frames.append(int(image.name[6:11]))
            poses.append(np.linalg.inv(camera_from_world))
    order = np.argsort(frames)

    save_safely(REFERENCE, frames=np.array(frames)[order], poses=np.array(poses)[order],
                total=len(glob.glob(os.path.join(FRAME_DIR, "*.png"))), models=len(models),
                reprojection_px=model.compute_mean_reprojection_error(), seconds=time.time() - start,
                **window_matches())


def window_matches():
    # "match_60_70" -> one row per match: x, y in frame 60, x, y in frame 70 (OpenCV pixels)
    matches = {}
    database = pycolmap.Database.open(DATABASE)
    for start in WINDOW_STARTS:
        frames = window_frames(start, 6)
        images = [database.read_image_with_name(f"frame_{n:05d}.png") for n in frames]
        points = [database.read_keypoints(image.image_id)[:, :2] - 0.5 for image in images]
        for i in range(6):
            for j in range(i + 1, 6):
                index = database.read_two_view_geometry(images[i].image_id, images[j].image_id).inlier_matches
                matches[f"match_{frames[i]}_{frames[j]}"] = np.hstack([points[i][index[:, 0]], points[j][index[:, 1]]])
    return matches


if __name__ == "__main__":
    main()
