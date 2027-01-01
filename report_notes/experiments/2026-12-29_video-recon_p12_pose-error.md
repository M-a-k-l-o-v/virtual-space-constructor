# Video-recon (MiDaS + ICP, DUSt3R, VGGT): P1.2 pose error, 29 Dec 2026

**Aim:** on the same 2, 4 and 6 frames, how much pose error does each method leave, and does it grow?
**Data:** desk video 1, six windows, calibration C. **Reference:** COLMAP on all 119 frames (every 5th), 300 s.
**Code:** `Virtual_space_constructor/multi_view_geometry/p12_pose_error/` (`run_colmap.py`, `run_methods.py`, `score.py`, `one_frame_picture.py`).
**Data file:** `data/p12_pose-error_per-window.csv`. Slow outputs are cached in `captures/cache/p12/` and shared in the [p1.2-data release](https://github.com/M-a-k-l-o-v/virtual-space-constructor/releases/tag/p1.2-data); how to rerun it is in the main README.
**Versions:** DUSt3R commit `4c24a6e` (`DUSt3R_ViTLarge_BaseDecoder_512_dpt`), VGGT `a288dd0`, pycolmap 4.2.1, in a separate `.venv` (setup: `requirements.txt` in the code folder).
**Status of the design's dagger choices:** run at their defaults, not yet confirmed by me.

**Reference check: COLMAP against the board** (median over frame pairs, worst in brackets)

| Rotation gap (°) | Direction gap (°) | Frames COLMAP placed (of 119) |
| --- | --- | --- |
| 0.18 (0.72) | 0.84 (2.70) | 119 |

90 frame pairs, 88 of them moved 3 cm or more. COLMAP reprojection error 0.73 px.

**Pose and duplicate points**

| Frames | Method | Rotation error (°) | Translation error (°) | Rotation drift (°) | End position error (%) | Duplicate points (%) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | MiDaS + ICP | 1.74 (2.68) | 24.7 (44.4) | n/a | n/a | 2.51 (3.35) |
| 2 | DUSt3R | 0.27 (0.97) | 10.5 (46.8) | n/a | n/a | 0.36 (0.70) |
| 2 | VGGT | 0.10 (0.15) | 1.7 (2.9) | n/a | n/a | 0.20 (0.30) |
| 4 | MiDaS + ICP | 1.88 (2.70) | 14.7 (26.0) | 0.37 (1.00) | 16.4 (33.6) | 2.70 (3.06) |
| 4 | DUSt3R | 0.91 (1.22) | 12.3 (48.3) | 0.36 (1.52) | 19.9 (71.8) | 0.66 (1.77) |
| 4 | VGGT | 0.14 (0.23) | 1.4 (2.6) | 0.14 (0.31) | 2.4 (3.9) | 0.22 (0.25) |
| 6 | MiDaS + ICP | 2.16 (2.91) | 11.0 (29.0) | 1.55 (2.97) | 14.9 (32.3) | 2.66 (3.81) |
| 6 | DUSt3R | 0.84 (1.73) | 13.9 (24.6) | 0.13 (0.71) | 19.6 (39.1) | 0.89 (1.54) |
| 6 | VGGT | 0.16 (0.28) | 0.9 (2.3) | 0.29 (0.48) | 1.3 (4.1) | 0.25 (0.34) |

**Frame re-creation on the held-out frame** (worst = lowest)

| Frames | Method | PSNR (dB) | Copy control (dB) | Coverage (%) |
| --- | --- | --- | --- | --- |
| 2 | MiDaS + ICP | 20.3 (18.4) | 14.7 (13.6) | 99.6 (97.1) |
| 2 | DUSt3R | 13.0 (11.6) | 14.7 (13.6) | 100.0 (100.0) |
| 2 | VGGT | 17.6 (15.6) | 14.7 (13.6) | 97.5 (93.5) |
| 4 | MiDaS + ICP | 19.5 (18.3) | 14.7 (13.6) | 99.6 (97.7) |
| 4 | DUSt3R | 13.0 (11.0) | 14.7 (13.6) | 100.0 (100.0) |
| 4 | VGGT | 17.8 (15.3) | 14.7 (13.6) | 98.9 (93.9) |
| 6 | MiDaS + ICP | 17.6 (16.7) | 14.6 (13.6) | 99.6 (99.2) |
| 6 | DUSt3R | 12.6 (11.6) | 14.6 (13.6) | 100.0 (100.0) |
| 6 | VGGT | 17.6 (15.7) | 14.6 (13.6) | 99.4 (98.3) |

**Extra, not in the design: DUSt3R given my calibrated focal length**

| Frames | Method | Rotation error (°) | Translation error (°) | Rotation drift (°) | End position error (%) | Duplicate points (%) |
| --- | --- | --- | --- | --- | --- | --- |
| 2 | DUSt3R + my focal length | 0.19 (0.29) | 2.7 (5.1) | n/a | n/a | 0.30 (0.49) |
| 4 | DUSt3R + my focal length | 0.99 (1.29) | 8.5 (18.8) | 0.77 (1.65) | 13.8 (31.1) | 0.63 (1.34) |
| 6 | DUSt3R + my focal length | 0.91 (1.59) | 5.5 (16.4) | 0.34 (1.07) | 5.8 (16.0) | 0.67 (1.18) |

| Frames | Method | PSNR (dB) | Copy control (dB) | Coverage (%) |
| --- | --- | --- | --- | --- |
| 2 | DUSt3R + my focal length | 19.1 (18.2) | 14.7 (13.6) | 99.7 (95.7) |
| 4 | DUSt3R + my focal length | 19.0 (18.4) | 14.7 (13.6) | 100.0 (96.1) |
| 6 | DUSt3R + my focal length | 18.7 (18.0) | 14.6 (13.6) | 100.0 (99.2) |

## What came out
- **The board and COLMAP agree** to 0.18° in rotation and 0.84° in direction. If two methods differ by less than that, I call it a tie.
- **VGGT leaves the least pose error at every frame count.** Its rotation error stays at 0.10–0.16°, which is below the noise floor, so I can say it is good but not exactly how good. At 2 frames its rotation lead over DUSt3R (0.17°) is a tie; its lead in direction isn’t.
- **MiDaS + ICP has the largest rotation error and it grows,** from 1.74° to 2.16°. Its duplicate points are 2.5–2.7% of the scene depth, against 0.2–0.9% for the other two. That is the size P1’s 30 mm layers predicted (2.5%).
- **DUSt3R gets the turn to within about 1°, but not the movement.** Its direction error beats ICP’s clearly at 2 frames (10.5° against 24.7°), only slightly at 4 (12.3° against 14.7°), and is worse at 6 (13.9° against 11.0°). Its end position error is the largest of the three at 4 and 6 frames. This went against what I expected.
- **The likely cause is focal length.** DUSt3R has to guess it, and its guess is roughly 15% too short (about 1,900 px against my calibrated 2,236). When I give it my calibration, its 6-frame direction error drops from 13.9° to 5.5° and its end position error from 19.6% to 5.8%. It is still behind VGGT, which guesses its own focal length to within about 6%.
- **The PSNR ranking can’t be trusted here.** MiDaS + ICP scores highest or ties, even though its picture shows doubled, blurred objects. It is given my calibration, so its blur lands in the right place, while a sharp picture that is slightly shifted scores worse. DUSt3R scores below the copy control for this reason, and beats it by about 4 dB once it has my focal length.

![Frame re-creation](figures/2026-12-29_p12_frame-recreation.png)
![One frame](figures/2026-12-29_p12_one-frame.png)

## Checks
- Scoring code on a made-up perfect scene: every error 0, and a known 3 degree error is read back as 3.0 degrees.
- DUSt3R's odd direction error is not a Mac GPU fault: two windows rerun on the CPU gave the same depths and the same 47 and 20 degree errors.

## Time per window (seconds, median)
| Frames | MiDaS + ICP (ICP only, depths from P1) | DUSt3R | VGGT |
| --- | --- | --- | --- |
| 2 | 0 | 3 | 4 |
| 4 | 2 | 51 | 9 |
| 6 | 3 | 117 | 14 |

## Caveats
- One scene, one video. MiDaS + ICP is given my calibration and a board-fitted scale; the other two are not.
- The focal length explanation rests on one extra run. At 2 frames that run also uses DUSt3R's alignment step, which the main 2-frame run skips.
- No confidence filtering for any method. PSNR is only on pixels all three methods filled.
