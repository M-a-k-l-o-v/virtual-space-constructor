# Video-recon: how accurate are the checkerboard's poses, and which lens fits the desk video? 1–2 Jan 2027

**Aim:** the board is the answer key for camera angles, and my notes gave two figures for its error, 0.08° (P1) and about 1° (P2 two-view test). Which one decides a tie?
**Data:** desk video 1, every 5th frame (111 with the board found), COLMAP matches from the P1.2 release.
**Code:** `Virtual_space_constructor/multi_view_geometry/p12_pose_error/board_accuracy.py`.

## Answer
**The board is good to about 0.1°, but only with the right lens settings.** The saved calibration (2,236 px) doesn't fit this video. The video fits **2,402 px** with almost no lens distortion, 7.4% longer.

Rotation gap between the board and COLMAP, median, by how far the camera moved:

| Lens | 0–3 cm | 3–10 | 10–20 | 20–40 | 40–80 | 80+ | Worst pair |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Saved calibration, 2,236 px | 0.04° | 0.11° | 0.20° | 0.42° | 0.77° | 1.30° | 2.20° |
| Fitted to this video, 2,402 px | 0.04° | 0.06° | 0.07° | 0.08° | 0.09° | **0.11°** | 0.79° |

- **0.08° is jitter:** how much one frame's pose shakes. It missed the slower error that the wrong lens caused.
- **About 1° was a rule of thumb** from a two-view solver that used the wrong lens.

## Why I trust 2,402 px
| Check | Focal length |
| --- | --- |
| COLMAP, whole video | 2,402 |
| COLMAP, first half / second half of the video | 2,404 / 2,407 |
| COLMAP, image centre free as well | 2,397 |
| Board alone, its shape and the lens free | 2,408 |

- **The board agrees best there.** Moving its focal length 1.5% either way makes its gap to COLMAP worse.
- **Lens distortion has to be free too.** With the saved distortion held fixed, COLMAP stops at about 2,316–2,342. That is why my first estimate was only 3.5% longer.
- The board on half the video is a weak check by itself: it gave 2,310 and 2,347.
- **No sign of focus drifting during the clip.** Letting each frame have its own focal length gives 2,398–2,407 px. So the lens setting differed from the calibration video, but stayed steady here. I haven't tested why it differed.

It is saved in `capture _calibrations/camera_calibration.json` as `iphone14_desk_video`. The old entry stays, so earlier results still reproduce.

## What it means for P1.2
The COLMAP reference used the saved 2,236 px, held fixed, so the error touches every method's score and not only MiDaS + ICP. With the right lens the reference moves by 0.17° in rotation (worst 0.59°) and 0.64° in direction (worst 1.64°) on P1.2's frame pairs. That is as big as VGGT's own rotation error (0.16°) but small next to its lead over DUSt3R (0.84°, 13.9°) and MiDaS + ICP (2.16°, 11.0°) at 6 frames. P1.2 is not rescored.

The extra DUSt3R run was also given 2,236 px as its "known" focal length.

## The board isn't flat
Its corners, triangulated from COLMAP's poses, dip by up to about 2.6 mm down the fifth column, and the folds are visible in the video. With the right lens this hardly affects the poses.

## Caveats
- One video. The 2,402 px belongs to this clip, not to the phone in general.
- Small movements (under 3 cm) still can't fix the direction of travel (2.2°).
