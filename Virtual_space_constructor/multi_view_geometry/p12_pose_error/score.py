# score.py — P1.2: grade every saved run against COLMAP and fill in the results tables.
#
# What it computes, per window (the tables then show the median over the six windows, worst in brackets):
#   rotation / translation error   angle between the method's and COLMAP's relative pose, median over frame pairs
#                                  (translation skips pairs where the camera moved under 3 cm, by the board)
#   rotation drift                 rotation error first->last frame minus first->second frame
#   end position error             both paths lined up at the first camera, one scale fitted; gap at the last
#                                  camera as % of the path length
#   duplicate points               the same COLMAP-matched spot placed from two frames: gap as % of the method's
#                                  median depth; median over matches, then over frame pairs
#   frame re-creation              the cloud projected into the held-out frame (256 x 144): PSNR where all three
#                                  methods landed points, coverage, and a copy-the-nearest-frame control
# Run after run_colmap.py and run_methods.py:
#   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/score.py

import csv
import os

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

from common import (EXTRA, FRAME_COUNTS, METHODS, OUT, P1_CACHE, WINDOW_STARTS, WORK, calibration, frame_path,
                    held_out_frame, result_path, save_frames, window_frames)

MIN_MOVE = 0.03                 # metres
MIN_MATCHES = 20                # frame pairs with fewer COLMAP matches don't get a duplicate-points score
RENDER_W, RENDER_H = 256, 144
SAME_SURFACE = 0.02             # points within 2% of the nearest depth in a pixel are averaged, the rest are hidden
NAMES = {"midas_icp": "MiDaS + ICP", "dust3r": "DUSt3R", "vggt": "VGGT",
         EXTRA: "DUSt3R + my focal length"}


# ── poses ───────────────────────────────────────────────────────────────────

def relative(poses, i, j):
    # camera j's pose seen from camera i
    return np.linalg.inv(poses[i]) @ poses[j]


def rotation_error(A, B):
    return np.degrees(np.arccos(np.clip((np.trace(A[:3, :3].T @ B[:3, :3]) - 1) / 2, -1, 1)))


def direction_error(A, B):
    a, b = A[:3, 3], B[:3, 3]
    return np.degrees(np.arccos(np.clip(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)), -1, 1)))


def pose_scores(poses, reference, board):
    n = len(poses)
    pairs = [(i, j) for i in range(n) for j in range(i + 1, n)]
    rotation = {p: rotation_error(relative(poses, *p), relative(reference, *p)) for p in pairs}
    moved = [p for p in pairs if np.linalg.norm(relative(board, *p)[:3, 3]) >= MIN_MOVE]
    direction = [direction_error(relative(poses, *p), relative(reference, *p)) for p in moved]
    scores = dict(rotation_deg=np.median(list(rotation.values())),
                  translation_deg=np.median(direction) if direction else np.nan, pairs_moved=len(moved))
    if n > 2:
        scores["rotation_drift_deg"] = rotation[0, n - 1] - rotation[0, 1]
        path = np.array([relative(poses, 0, k)[:3, 3] for k in range(n)])
        true_path = np.array([relative(reference, 0, k)[:3, 3] for k in range(n)])
        scale = (path * true_path).sum() / (path * path).sum()
        length = np.linalg.norm(np.diff(true_path, axis=0), axis=1).sum()
        scores["end_position_pct"] = 100 * np.linalg.norm(scale * path[-1] - true_path[-1]) / length
    return scores


# ── duplicate points ────────────────────────────────────────────────────────

def look_up(points, pixels, image_size=(1920, 1080)):
    # the 3D point a method gives for a pixel of the full photo, blended from the four nearest grid points
    h, w = points.shape[:2]
    if (w, h) == (480, 270):                                  # MiDaS grid: every 4th pixel, starting at 2
        grid = (pixels - 2) / 4
    else:                                                     # DUSt3R, VGGT: the photo resized
        grid = (pixels + 0.5) * [w / image_size[0], h / image_size[1]] - 0.5
    grid = np.clip(grid, 0, [w - 1.001, h - 1.001])
    u, v = np.floor(grid).astype(int).T
    fu, fv = (grid - np.floor(grid)).T[..., None]
    return ((1 - fu) * (1 - fv) * points[v, u] + fu * (1 - fv) * points[v, u + 1]
            + (1 - fu) * fv * points[v + 1, u] + fu * fv * points[v + 1, u + 1])


def duplicate_points(run, frames, reference_file):
    gaps, used = [], 0
    for i in range(len(frames)):
        for j in range(i + 1, len(frames)):
            match = reference_file[f"match_{frames[i]}_{frames[j]}"]
            if len(match) < MIN_MATCHES:
                continue
            gap = np.linalg.norm(look_up(run["points"][i], match[:, :2]) - look_up(run["points"][j], match[:, 2:]), axis=1)
            gap = gap[np.isfinite(gap)]
            gaps.append(np.median(gap))
            used += len(gap)
    return 100 * np.median(gaps) / np.nanmedian(run["depth"]), used


# ── frame re-creation ───────────────────────────────────────────────────────

def align_to_reference(poses, reference):
    # one rotation, one scale, one shift taking the method's world to COLMAP's. The rotation comes from the
    # cameras' orientations, because two camera positions alone can't fix it.
    R = Rotation.from_matrix([B[:3, :3] @ A[:3, :3].T for A, B in zip(poses, reference)]).mean().as_matrix()
    a, b = np.array(poses)[:, :3, 3] @ R.T, np.array(reference)[:, :3, 3]
    a0, b0 = a - a.mean(axis=0), b - b.mean(axis=0)
    scale = (a0 * b0).sum() / (a0 * a0).sum()
    return scale, R, b.mean(axis=0) - scale * a.mean(axis=0)


def small_photo(n):
    return cv2.resize(cv2.imread(frame_path(n)), (RENDER_W, RENDER_H), interpolation=cv2.INTER_AREA).astype(float)


def render(points, colours, pose, K):
    # nearest surface wins in each pixel; returns the picture and which pixels got any points
    camera = (points - pose[:3, 3]) @ pose[:3, :3]
    ok = np.isfinite(camera).all(axis=1) & (camera[:, 2] > 1e-6)
    camera, colours = camera[ok], colours[ok]
    s = RENDER_W / 1920
    u = np.round((K[0, 0] * camera[:, 0] / camera[:, 2] + K[0, 2] + 0.5) * s - 0.5)
    v = np.round((K[1, 1] * camera[:, 1] / camera[:, 2] + K[1, 2] + 0.5) * s - 0.5)
    inside = (u >= 0) & (u < RENDER_W) & (v >= 0) & (v < RENDER_H)
    pixel = (v[inside] * RENDER_W + u[inside]).astype(int)
    z, colours = camera[inside, 2], colours[inside]
    nearest = np.full(RENDER_W * RENDER_H, np.inf)
    np.minimum.at(nearest, pixel, z)
    front = z <= nearest[pixel] * (1 + SAME_SURFACE)
    count = np.bincount(pixel[front], minlength=RENDER_W * RENDER_H)
    picture = np.stack([np.bincount(pixel[front], colours[front, c], RENDER_W * RENDER_H) for c in range(3)], axis=1)
    picture = picture / np.maximum(count, 1)[:, None]
    return picture.reshape(RENDER_H, RENDER_W, 3), (count > 0).reshape(RENDER_H, RENDER_W)


def run_colours(frames, shape):
    h, w = shape
    return np.array([cv2.resize(cv2.imread(frame_path(n)), (w, h), interpolation=cv2.INTER_AREA) for n in frames],
                    float).reshape(-1, 3)


def psnr(a, b, mask):
    return 10 * np.log10(255 ** 2 / np.mean((a[mask] - b[mask]) ** 2))


def recreation_scores(runs, frames, start, reference_of, K, save=True):
    target, target_pose = small_photo(held_out_frame(start)), reference_of[held_out_frame(start)]
    reference = [reference_of[n] for n in frames]
    pictures, masks = {}, {}
    for method, run in runs.items():
        scale, R, shift = align_to_reference(run["poses"], reference)
        points = scale * run["points"].reshape(-1, 3) @ R.T + shift
        pictures[method], masks[method] = render(points, run_colours(frames, run["points"].shape[1:3]), target_pose, K)
    common = np.logical_and.reduce(list(masks.values()))
    nearest = min(frames, key=lambda n: np.linalg.norm(reference_of[n][:3, 3] - target_pose[:3, 3]))
    control = psnr(small_photo(nearest), target, common)
    if save:
        save_pictures(start, len(frames), target, pictures, masks)
    return {m: dict(psnr_db=psnr(pictures[m], target, common), copy_control_db=control,
                    coverage_pct=100 * masks[m].mean(), common_area_pct=100 * common.mean()) for m in runs}


def save_pictures(start, n, target, pictures, masks):
    # real photo, then each method's re-creation, holes in magenta
    row = [target] + [np.where(masks[m][..., None], pictures[m], [255, 0, 255]) for m in pictures]
    folder = os.path.join(WORK, "renders")
    os.makedirs(folder, exist_ok=True)
    cv2.imwrite(os.path.join(folder, f"window{start:03d}_{n}-frames.png"), np.hstack(row))


# ── tables ──────────────────────────────────────────────────────────────────

def check_reference(reference_of, board_of):
    # COLMAP against the board, on the same frame pairs the methods are scored on
    rotation, direction = [], []
    for start in WINDOW_STARTS:
        frames = window_frames(start, 6)
        colmap, board = [reference_of[n] for n in frames], [board_of[n] for n in frames]
        for i in range(6):
            for j in range(i + 1, 6):
                A, B = relative(colmap, i, j), relative(board, i, j)
                rotation.append(rotation_error(A, B))
                if np.linalg.norm(B[:3, 3]) >= MIN_MOVE:
                    direction.append(direction_error(A, B))
    return rotation, direction


def cell(values, digits):
    values = np.array(values, float)
    if np.isnan(values).all():
        return "n/a"
    text = f"{np.nanmedian(values):.{digits}f} ({np.nanmax(values):.{digits}f})"
    return text + (f", {np.isnan(values).sum()} failed" if np.isnan(values).any() else "")


def main():
    save_frames()      # cuts the frames from the video if they are not there yet
    reference_file = np.load(os.path.join(WORK, "colmap", "reference.npz"))
    reference_of = dict(zip(reference_file["frames"], reference_file["poses"]))
    p1 = np.load(P1_CACHE)
    board_of = dict(zip(p1["all_frames"], p1["all_poses"]))
    K, _ = calibration()

    rows = []
    for n in FRAME_COUNTS:
        for start in WINDOW_STARTS:
            frames = window_frames(start, n)
            runs = {m: dict(np.load(result_path(m, start, n))) for m in METHODS if os.path.exists(result_path(m, start, n))}
            recreation = recreation_scores(runs, frames, start, reference_of, K)
            for m in METHODS:
                row = dict(frames=n, window=start, method=m, status="ok" if m in runs else "failed")
                if m in runs:
                    row |= pose_scores(runs[m]["poses"], [reference_of[f] for f in frames], [board_of[f] for f in frames])
                    row["duplicate_pct"], row["matches_used"] = duplicate_points(runs[m], frames, reference_file)
                    row |= recreation[m]
                    row["seconds"] = float(runs[m]["seconds"])
                rows.append(row)

            if os.path.exists(result_path(EXTRA, start, n)):       # the extra run takes DUSt3R's place for its own scores
                run = dict(np.load(result_path(EXTRA, start, n)))
                extra = recreation_scores({**runs, "dust3r": run}, frames, start, reference_of, K, save=False)["dust3r"]
                row = dict(frames=n, window=start, method=EXTRA, status="ok")
                row |= pose_scores(run["poses"], [reference_of[f] for f in frames], [board_of[f] for f in frames])
                row["duplicate_pct"], row["matches_used"] = duplicate_points(run, frames, reference_file)
                rows.append(row | extra | dict(seconds=float(run["seconds"])))

    os.makedirs(OUT, exist_ok=True)
    columns = list(max(rows, key=len))
    with open(os.path.join(OUT, "p12_pose-error_per-window.csv"), "w", newline="") as f:
        out = csv.DictWriter(f, columns)
        out.writeheader()
        out.writerows([{k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in rows])

    rotation, direction = check_reference(reference_of, board_of)
    lines = ["**Reference check: COLMAP against the board** (median over frame pairs, worst in brackets)", "",
             "| Rotation gap (°) | Direction gap (°) | Frames COLMAP placed (of 119) |", "| --- | --- | --- |",
             f"| {cell(rotation, 2)} | {cell(direction, 2)} | {len(reference_of)} |", "",
             f"{len(rotation)} frame pairs, {len(direction)} of them moved 3 cm or more. "
             f"COLMAP reprojection error {float(reference_file['reprojection_px']):.2f} px.", "",
             "**Pose and duplicate points**", "",
             "| Frames | Method | Rotation error (°) | Translation error (°) | Rotation drift (°) | End position error (%) "
             "| Duplicate points (%) |", "| --- | --- | --- | --- | --- | --- | --- |"]

    def column(n, m, key):
        return [r.get(key, np.nan) for r in rows if r["frames"] == n and r["method"] == m]

    def pose_line(n, m):
        drift = [cell(column(n, m, k), d) for k, d in [("rotation_drift_deg", 2), ("end_position_pct", 1)]]
        return (f"| {n} | {NAMES[m]} | {cell(column(n, m, 'rotation_deg'), 2)} | "
                f"{cell(column(n, m, 'translation_deg'), 1)} | {drift[0]} | {drift[1]} | "
                f"{cell(column(n, m, 'duplicate_pct'), 2)} |")

    def picture_line(n, m):
        cells = [f"{np.nanmedian(column(n, m, k)):.1f} ({np.nanmin(column(n, m, k)):.1f})"
                 for k in ("psnr_db", "copy_control_db", "coverage_pct")]
        return f"| {n} | {NAMES[m]} | " + " | ".join(cells) + " |"

    pose_header = lines[-2:]
    picture_header = ["| Frames | Method | PSNR (dB) | Copy control (dB) | Coverage (%) |", "| --- | --- | --- | --- | --- |"]
    lines += [pose_line(n, m) for n in FRAME_COUNTS for m in METHODS]
    lines += ["", "**Frame re-creation on the held-out frame** (worst = lowest)", ""] + picture_header
    lines += [picture_line(n, m) for n in FRAME_COUNTS for m in METHODS]
    if any(r["method"] == EXTRA for r in rows):
        lines += ["", "**Extra, not in the design: DUSt3R given my calibrated focal length**", ""] + pose_header
        lines += [pose_line(n, EXTRA) for n in FRAME_COUNTS] + [""] + picture_header
        lines += [picture_line(n, EXTRA) for n in FRAME_COUNTS]
    with open(os.path.join(WORK, "tables.md"), "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
