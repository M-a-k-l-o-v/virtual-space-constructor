# common.py — shared by the P1.2 scripts: the windows, the frames, and where results are saved.
#
# P1.2 asks how much pose error MiDaS + ICP, DUSt3R and VGGT leave on the same 2, 4 or 6 frames.
# Conventions: OpenCV cameras (x right, y down, z forward); every pose is camera -> world, 4x4.
# (No torch in here: COLMAP's package and torch can't be loaded in the same process on this Mac.)

import json
import os

import cv2
import numpy as np

PROJECT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
VIDEO = os.path.join(PROJECT, "captures", "videos", "desk video.mp4")
P1_CACHE = os.path.join(PROJECT, "captures", "cache", "desk video every 10th frame.npz")
CALIBRATION = os.path.join(PROJECT, "capture _calibrations", "camera_calibration.json")
WORK = os.path.join(PROJECT, "captures", "cache", "p12")              # everything slow is saved here
FRAME_DIR = os.path.join(WORK, "frames")
OUT = os.path.join(PROJECT, "experimentation", "pipeline experiments", "Checkpoint 1", " feed forward sparse cloud", "data")

WINDOW_STARTS = [60, 220, 280, 340, 400, 460]     # each window is 6 frames, 10 apart
FRAME_COUNTS = [2, 4, 6]
METHODS = ["midas_icp", "dust3r", "vggt"]
EXTRA = "dust3r_known_focal"      # not in the design; scored in its own table, never mixed into the main one


def window_frames(start, n):
    # the 2-frame run is the middle of the 4-frame run, which is the middle of the 6-frame run
    skip = (6 - n) // 2
    return [start + 10 * k for k in range(skip, 6 - skip)]


def held_out_frame(start):
    return start + 25


def calibration():
    camera = json.load(open(CALIBRATION))["cameras"]["iphone14_continuity_1080p"]
    return np.array(camera["K"]), np.array(camera["dist_coeffs"])


def frame_path(n):
    return os.path.join(FRAME_DIR, f"frame_{n:05d}.png")


def save_frames():
    # every 5th video frame, undistorted once, so everything after is a plain pinhole camera
    os.makedirs(FRAME_DIR, exist_ok=True)
    K, dist = calibration()
    video, n = cv2.VideoCapture(VIDEO), 0
    while True:
        ok, frame = video.read()
        if not ok:
            break
        if n % 5 == 0 and not os.path.exists(frame_path(n)):
            cv2.imwrite(frame_path(n), cv2.undistort(frame, K, dist))
        n += 1


def result_path(method, start, n):
    return os.path.join(WORK, "runs", f"{method}_window{start:03d}_{n}-frames.npz")


def save_safely(path, **arrays):
    # write to a temporary name first, so an interrupted run never leaves half a file behind
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temporary = path + ".part.npz"
    np.savez_compressed(temporary, **arrays)
    os.replace(temporary, path)
