# board_accuracy.py — how far off can the checkerboard's own camera poses be?
#
# The board is the answer key, so methods closer together than its error are a tie. Four checks on the desk video:
#   1 board against COLMAP, over every pair of frames, grouped by how far the camera moved
#   2 is the board flat? Let its 54 corners move while solving all the board poses together
#   3 the same shape from COLMAP's poses alone (corners triangulated), so the board can't mark its own homework
#   4 which focal length do the board and COLMAP each prefer?
# Needs the p1.2-data release unzipped in the repo root. About 30 s.
# Run:   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/board_accuracy.py

import json
import os

import cv2
import numpy as np
import pycolmap
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from scipy.spatial.transform import Rotation

from common import CALIBRATION, VIDEO, WINDOW_STARTS, WORK, calibration, window_frames

BANDS = [(0, .03), (.03, .1), (.1, .2), (.2, .4), (.4, .8), (.8, 9)]      # metres the camera moved
SIZE = json.load(open(CALIBRATION))["board"]["square_size_m"]
FLAT = np.zeros((54, 3))
FLAT[:, :2] = np.mgrid[0:9, 0:6].T.reshape(-1, 2) * SIZE


def find_corners():
    video, n, corners = cv2.VideoCapture(VIDEO), 0, {}
    while True:
        ok, frame = video.read()
        if not ok:
            return corners
        if n % 5 == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            found, c = cv2.findChessboardCorners(gray, (9, 6))
            if found:
                corners[n] = cv2.cornerSubPix(gray, c, (5, 5), (-1, -1), (3, 50, 1e-4)).reshape(-1, 2)
        n += 1


def to_pose(rotation_vector, t):
    camera_from_board = np.eye(4)
    camera_from_board[:3, :3] = Rotation.from_rotvec(rotation_vector).as_matrix()
    camera_from_board[:3, 3] = t
    return np.linalg.inv(camera_from_board)


def flat_board(corners, K, dist):
    vectors = {}
    for n, c in corners.items():
        _, r, t = cv2.solvePnP(FLAT, c, K, dist)
        vectors[n] = np.r_[r.ravel(), t.ravel()]
    return vectors


def project(x, shape, focal, K, dist):
    X = Rotation.from_rotvec(x[:, :3]).as_matrix() @ shape.T + x[:, 3:, None]
    p = X[:, :2] / X[:, 2:]
    r2 = (p ** 2).sum(1, keepdims=True)
    return np.moveaxis(p * (1 + dist[0] * r2 + dist[1] * r2 ** 2) * focal, 1, 2) + K[:2, 2]


def bent_board(corners, K, dist, free_focal):
    # every board pose, one shared board shape and (if asked) one focal length, solved together
    frames, seen = list(corners), np.array(list(corners.values()))
    start, n = np.array(list(flat_board(corners, K, dist).values())), len(corners)

    def unpack(x):
        return x[:6 * n].reshape(n, 6), FLAT + x[6 * n + 1:].reshape(54, 3) / 1000, x[6 * n] * 1000 if free_focal else K[0, 0]

    def errors(x):
        poses, shape, focal = unpack(x)
        # last part: a weak pull to the printed grid, 1 mm costs 0.3 px
        return np.r_[(project(poses, shape, focal, K, dist) - seen).ravel(), x[6 * n + 1:] * .3]

    used = lil_matrix((n * 108 + 162, 6 * n + 163), dtype=int)          # which unknowns touch which error
    for i in range(n):
        used[i * 108:(i + 1) * 108, 6 * i:6 * i + 6] = 1
        for c in range(54):
            used[i * 108 + 2 * c:i * 108 + 2 * c + 2, 6 * n + 1 + 3 * c:6 * n + 4 + 3 * c] = 1
    used[:n * 108, 6 * n] = 1
    for c in range(162):
        used[n * 108 + c, 6 * n + 1 + c] = 1
    fit = least_squares(errors, np.r_[start.ravel(), K[0, 0] / 1000, np.zeros(162)], jac_sparsity=used, x_scale="jac", max_nfev=25)
    poses, shape, focal = unpack(fit.x)
    pixel_error = np.sqrt(((project(poses, shape, focal, K, dist) - seen) ** 2).sum(2).mean())
    return {f: to_pose(p[:3], p[3:]) for f, p in zip(frames, poses)}, shape, focal, pixel_error


def colmap_free_focal():
    model = pycolmap.Reconstruction(os.path.join(WORK, "colmap", "0"))
    options = pycolmap.BundleAdjustmentOptions()
    options.refine_focal_length, options.refine_principal_point, options.refine_extra_params = True, False, False
    pycolmap.bundle_adjustment(model, options)
    poses = {}
    for image in model.images.values():
        T = np.eye(4)
        T[:3] = image.cam_from_world().matrix()
        poses[int(image.name[6:11])] = np.linalg.inv(T)
    return poses, list(model.cameras.values())[0].params[:2]


def height(shape):
    # mm above the best flat plane through the corners
    plane = np.c_[FLAT[:, :2], np.ones(54)]
    return 1000 * (shape[:, 2] - plane @ np.linalg.lstsq(plane, shape[:, 2], rcond=None)[0])


def shape_from_colmap(corners, poses, focal, K, dist):
    K = K.copy()
    K[0, 0], K[1, 1] = focal
    points = []
    for c in range(54):
        rows = []
        for n in corners:
            if n in poses:
                u, v = cv2.undistortPoints(corners[n][c].reshape(1, 1, 2), calibration()[0], dist, P=K)[0, 0]
                M = K @ np.linalg.inv(poses[n])[:3]
                rows += [u * M[2] - M[0], v * M[2] - M[1]]
        rows = np.array(rows) / np.linalg.norm(rows, axis=1)[:, None]
        X = np.linalg.svd(rows)[2][-1]
        points.append(X[:3] / X[3])
    a, b = np.array(points) - np.mean(points, 0), FLAT - FLAT.mean(0)     # line up with the printed grid (and its size)
    U, s, Vt = np.linalg.svd(a.T @ b)
    flip = [1, 1, np.sign(np.linalg.det(U @ Vt))]
    return a @ (U @ np.diag(flip) @ Vt) * (s * flip).sum() / (a ** 2).sum()


def gaps(A, B, pairs):
    rows = []
    for i, j in pairs:
        a, b = np.linalg.inv(A[j]) @ A[i], np.linalg.inv(B[j]) @ B[i]
        turn = np.degrees(Rotation.from_matrix(a[:3, :3].T @ b[:3, :3]).magnitude())
        moved = np.linalg.norm(a[:3, 3])
        cos = a[:3, 3] @ b[:3, 3] / moved / np.linalg.norm(b[:3, 3])
        rows.append((moved, turn, np.degrees(np.arccos(np.clip(cos, -1, 1)))))
    return np.array(rows)


def report(name, A, B):
    shared = sorted(set(A) & set(B))
    every = gaps(A, B, [(i, j) for k, i in enumerate(shared) for j in shared[k + 1:]])
    w = [window_frames(s, 6) for s in WINDOW_STARTS]
    short = gaps(A, B, [(f[i], f[j]) for f in w for i in range(6) for j in range(i + 1, 6)])
    print(f"\n{name}   (median gap; camera moved 0-3 | 3-10 | 10-20 | 20-40 | 40-80 | 80+ cm)")
    for k, what in ((1, "rotation "), (2, "direction")):
        print(f"  {what}", " | ".join(f"{np.median(every[(every[:, 0] >= a) & (every[:, 0] < b), k]):.2f}" for a, b in BANDS))
    moved = short[short[:, 0] >= .03]
    print(f"  worst rotation {every[:, 1].max():.2f}.  P1.2's 90 pairs: rotation {np.median(short[:, 1]):.2f} "
          f"(worst {short[:, 1].max():.2f}), direction {np.median(moved[:, 2]):.2f} (worst {moved[:, 2].max():.2f})")


def main():
    K, dist = calibration()
    corners = find_corners()
    reference = np.load(os.path.join(WORK, "colmap", "reference.npz"))
    colmap = dict(zip(reference["frames"], reference["poses"]))
    flat = flat_board(corners, K, dist)
    seen = np.array(list(corners.values()))
    error = project(np.array(list(flat.values())), FLAT, K[0, 0], K, dist) - seen
    print(f"{len(corners)} frames. Flat board: {np.sqrt((error ** 2).sum(2).mean()):.2f} px error, "
          f"{100 * (error.mean(0) ** 2).sum() / (error ** 2).sum(2).mean(0).sum():.0f}% of it repeats at the same corners")
    flat = {n: to_pose(x[:3], x[3:]) for n, x in flat.items()}
    report("Board (flat, as used so far) vs COLMAP", flat, colmap)

    _, flat_focal, _, _, _ = cv2.calibrateCamera(
        [FLAT.astype(np.float32)] * len(seen), list(seen.astype(np.float32)), (1920, 1080), K.copy(), dist.copy(),
        flags=cv2.CALIB_USE_INTRINSIC_GUESS | cv2.CALIB_FIX_ASPECT_RATIO | cv2.CALIB_FIX_PRINCIPAL_POINT
        | cv2.CALIB_ZERO_TANGENT_DIST | cv2.CALIB_FIX_K1 | cv2.CALIB_FIX_K2 | cv2.CALIB_FIX_K3)
    free, focal = colmap_free_focal()
    bent, shape, bent_focal, pixel_error = bent_board(corners, K, dist, free_focal=True)
    print(f"\nFocal length: calibration {K[0, 0]:.0f}, COLMAP prefers {focal.mean():.0f}, "
          f"flat board {flat_focal[0, 0]:.0f}, bent board {bent_focal:.0f}")
    mine, theirs = height(shape), height(shape_from_colmap(corners, free, focal, K, dist))
    print(f"Bent board: {pixel_error:.2f} px error. Height of each corner, mm, from the board's own fit:\n{mine.reshape(6, 9).round(1)}")
    print(f"and from COLMAP's poses alone (correlation {np.corrcoef(mine, theirs)[0, 1]:.2f}):\n{theirs.reshape(6, 9).round(1)}")
    report("Bent board, own focal length vs COLMAP, own focal length", bent, free)


if __name__ == "__main__":
    main()
