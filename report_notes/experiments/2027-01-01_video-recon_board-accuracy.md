# Video-recon: how accurate are the checkerboard's poses? 1 Jan 2027

**Aim:** the board is the answer key for camera angles, and my notes gave two figures for its error, 0.08° (P1) and about 1° (P2 two-view test). Which one decides a tie?
**Data:** desk video 1, every 5th frame (111 with the board found), COLMAP poses from the P1.2 release.
**Code:** `Virtual_space_constructor/multi_view_geometry/p12_pose_error/board_accuracy.py`.

## Answer
Neither. The error grows with how far the camera moved between the two frames.

| Camera moved | 0–3 cm | 3–10 | 10–20 | 20–40 | 40–80 | 80+ |
| --- | --- | --- | --- | --- | --- | --- |
| Rotation gap, board vs COLMAP (median, °) | 0.04 | 0.11 | 0.20 | 0.42 | 0.77 | **1.30** |
| Direction gap (median, °) | 2.33 | 1.25 | 0.82 | 0.69 | 0.72 | 1.06 |

Worst rotation gap over all pairs: 2.20°. On P1.2's short windows it is 0.19° (worst 0.76°), so P1.2's tie line of about 0.2° stands.

- **0.08° is jitter:** how much one frame's pose shakes. It can't see an error that changes slowly as the camera walks round.
- **About 1° was a rule of thumb** from a two-view solver, so it mixed the solver's error with the board's.
- The gap holds COLMAP's error as well as the board's, so it is a tie line for scoring, not the board's error alone.

## Why it grows
1. **The board isn't flat.** 86% of its pixel error repeats at the same corners. Letting the corners move cuts the error from 1.52 to 0.49 px and shows a dip up to about 2.7 mm deep down the fifth column of corners. Triangulating the corners from COLMAP's poses alone gives the same shape (correlation 1.00), and the paper's folds are visible in the video.
2. **The focal length is off for this video.** Calibration C says 2,236 px. COLMAP prefers 2,316 and the flat board 2,313, about 3.5% longer. Autofocus is a possible cause, not tested.

With the bend and the focal length both fitted, the gap past 80 cm drops from 1.30° to 0.41° (worst 1.15°).

## Caveats
- One video. The bent-board fit picks 2,428 px, longer than COLMAP's 2,316, so bend and focal length are partly mixed up in it. The 0.41° shows where the error comes from; it isn't a corrected answer key.
- Small movements (under 3 cm) still can't fix the direction of travel.

## What it changes
- On the full desk video, call rotation differences under about 1.3° a tie when frames are far apart.
- For new captures: fix the board to something rigid and flat, lock focus, and calibrate at that focus.
