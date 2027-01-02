# board_accuracy.py — how far off can the checkerboard's own camera poses be, and which lens does the desk video fit?
#
# The board is the answer key, so methods closer together than its error are a tie. On the desk video:
#   1 board against COLMAP with the saved calibration, over every pair of frames, by how far the camera moved
#   2 COLMAP again, free to find the focal length and lens distortion itself, and the same comparison with that lens
#   3 is the board flat? Its corners triangulated from COLMAP's poses
# Needs the p1.2-data release unzipped in the repo root. About 2 min the first time, then seconds.
# Run:   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/board_accuracy.py

import json
import os
import shutil

import cv2
import numpy as np
import pycolmap
from scipy.spatial.transform import Rotation

from common import CALIBRATION, FRAME_DIR, VIDEO, WINDOW_STARTS, WORK, calibration, window_frames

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
    poses = {}
    for n, c in corners.items():
        _, r, t = cv2.solvePnP(FLAT, c, K, dist)
        poses[n] = to_pose(r.ravel(), t.ravel())
    return poses


def colmap_own_lens():
    # COLMAP again on the same matches, now free to find the focal length and distortion itself (about 2 min, then saved)
    folder = os.path.join(WORK, "colmap_own_lens")
    if not os.path.exists(os.path.join(folder, "images.bin")):
        os.makedirs(folder, exist_ok=True)
        os.makedirs(FRAME_DIR, exist_ok=True)               # COLMAP only checks it exists; the matches are in the database
        database_path = os.path.join(folder, "database.db")
        shutil.copy(os.path.join(WORK, "colmap", "database.db"), database_path)
        database = pycolmap.Database.open(database_path)
        camera = database.read_all_cameras()[0]
        K, _ = calibration()
        camera.model = pycolmap.CameraModelId.RADIAL
        camera.params = [K[0, 0], K[0, 2] + 0.5, K[1, 2] + 0.5, 0, 0]
        database.update_camera(camera)
        database.close()
        options = pycolmap.IncrementalPipelineOptions()
        options.ba_refine_focal_length = options.ba_refine_extra_params = True
        options.ba_refine_principal_point = options.mapper.abs_pose_refine_focal_length = False
        options.random_seed = 0
        models = pycolmap.incremental_mapping(database_path, FRAME_DIR, folder, options)
        max(models.values(), key=lambda m: m.num_reg_images()).write(folder)
    model = pycolmap.Reconstruction(folder)
    poses = {}
    for image in model.images.values():
        T = np.eye(4)
        T[:3] = image.cam_from_world().matrix()
        poses[int(image.name[6:11])] = np.linalg.inv(T)
    return poses, list(model.cameras.values())[0].params


def lens_of_raw_video(params):
    # COLMAP saw frames already undistorted with the saved lens, so chain the two into one lens for the raw video
    K, dist = calibration()
    r = np.linspace(0, 0.48, 200)                                 # out to the image corner
    u = r * (1 + params[3] * r ** 2 + params[4] * r ** 4) * params[0] / K[0, 0]
    raw = u * (1 + dist[0] * u ** 2 + dist[1] * u ** 4) * K[0, 0]
    f, a, b = np.linalg.lstsq(np.c_[r, r ** 3, r ** 5], raw, rcond=None)[0]
    K[0, 0] = K[1, 1] = f
    return K, np.array([a / f, b / f, 0, 0, 0])


def height(shape):
    # mm above the best flat plane through the corners
    plane = np.c_[FLAT[:, :2], np.ones(54)]
    return 1000 * (shape[:, 2] - plane @ np.linalg.lstsq(plane, shape[:, 2], rcond=None)[0])


def shape_from_colmap(corners, poses, K, dist):
    # the corners triangulated from COLMAP's poses, so the board can't mark its own homework
    points = []
    for c in range(54):
        rows = []
        for n in corners:
            if n in poses:
                u, v = cv2.undistortPoints(corners[n][c].reshape(1, 1, 2), K, dist, P=K)[0, 0]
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
    saved_lens = dict(zip(reference["frames"], reference["poses"]))
    report("Saved lens: board vs COLMAP", flat_board(corners, K, dist), saved_lens)

    own_lens, params = colmap_own_lens()
    K, dist = lens_of_raw_video(params)
    print(f"\nLens this video fits: focal length {K[0, 0]:.0f} px, k1 {dist[0]:.3f}, k2 {dist[1]:.3f}")
    report("Lens from the video: board vs COLMAP", flat_board(corners, K, dist), own_lens)
    report("How far P1.2's COLMAP reference moves", saved_lens, own_lens)
    print("\nHeight of each board corner, mm, from COLMAP's poses alone:\n"
          f"{height(shape_from_colmap(corners, own_lens, K, dist)).reshape(6, 9).round(1)}")


if __name__ == "__main__":
    main()
