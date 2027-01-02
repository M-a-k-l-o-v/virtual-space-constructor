# one_frame_picture.py — P1.2's 1-frame run: what each method's raw 3D output looks like from the side.
#
# One camera has no pose error to score, so this is a picture only. Each cloud is shown from the camera's own
# view and then turned 35 degrees around the middle of the scene. DUSt3R needs two images, so it gets the same one twice.
# Run:   .venv/bin/python Virtual_space_constructor/multi_view_geometry/p12_pose_error/one_frame_picture.py

import os

import cv2
import numpy as np
from scipy.spatial.transform import Rotation

import run_methods
from common import METHODS, PROJECT, calibration
from score import NAMES, RENDER_H, RENDER_W, render, run_colours

FRAME = 420
TURN = 35
FIGURE = os.path.join(PROJECT, "experimentation", "pipeline experiments", "Checkpoint 1", " feed forward sparse cloud", "figures", "one frame.png")


def turned_view(points, depth):
    # orbit the camera around the point in front of it at the scene's median depth
    centre = np.array([0, 0, np.nanmedian(depth)])
    pose = np.eye(4)
    pose[:3, :3] = Rotation.from_euler("y", TURN, degrees=True).as_matrix()
    pose[:3, 3] = centre - pose[:3, :3] @ centre
    return pose


def main():
    K, _ = calibration()
    rows = []
    for method in METHODS:
        model = getattr(run_methods, f"load_{method}")()
        frames = [FRAME, FRAME] if method == "dust3r" else [FRAME]
        poses, points, depth = getattr(run_methods, f"run_{method}")(model, frames)
        del model
        points, depth = points[0], depth[0]
        points = (points - poses[0][:3, 3]) @ poses[0][:3, :3]              # into the camera's own frame
        colours = run_colours([FRAME], points.shape[:2])
        views = []
        for pose in (np.eye(4), turned_view(points, depth)):
            picture, filled = render(points.reshape(-1, 3), colours, pose, K)
            picture[~filled] = 255
            views.append(cv2.resize(picture.astype(np.uint8), (3 * RENDER_W, 3 * RENDER_H), interpolation=cv2.INTER_NEAREST))
        row = cv2.copyMakeBorder(np.hstack(views), 40, 0, 0, 0, cv2.BORDER_CONSTANT, value=(255, 255, 255))
        cv2.putText(row, f"{NAMES[method].replace(' + ICP', '')}: camera view, then turned {TURN} degrees", (10, 28),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 0), 2, cv2.LINE_AA)
        rows.append(row)
    os.makedirs(os.path.dirname(FIGURE), exist_ok=True)
    cv2.imwrite(FIGURE, np.vstack(rows))


if __name__ == "__main__":
    main()
