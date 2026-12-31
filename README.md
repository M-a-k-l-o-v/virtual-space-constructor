# Virtual Space Constructor (VSC)

Turn video of a real space into something you can poke: a 3D reconstruction, then a physics
simulation of it, then actors inside it. Checkpoints in order: **1 reconstruct → 2 simulate → 3 actors**.
Currently on checkpoint 1. What each stage must do: [REQUIREMENTS.md](REQUIREMENTS.md).

## Latest result: solving frames together fixes most of the pose error

![A frame no method was shown, next to the same view re-created by MiDaS + ICP, DUSt3R and VGGT. MiDaS + ICP doubles and blurs the notebook and checkerboard at 6 frames; DUSt3R looks zoomed in; VGGT is sharp and close to the photo](report_notes/experiments/figures/2026-12-29_p12_frame-recreation.png)

*Top left of each group: a real photo that no method was given. The other three: the same view re-created from
each method's point cloud. Pink is where no points landed.*

I gave MiDaS + ICP, DUSt3R and VGGT the same 2, 4 and 6 frames of my desk video and measured how far off
their camera poses were, with COLMAP on the whole clip as the reference. At 6 frames (median over six windows):

| Method | Rotation error | Movement direction error | End position error (% of path) | Duplicate points (% of depth) |
| --- | --- | --- | --- | --- |
| MiDaS + ICP | 2.16° | 11.0° | 14.9 | 2.66 |
| DUSt3R | 0.84° | 13.9° | 19.6 | 0.89 |
| **VGGT** | **0.16°** | **0.9°** | **1.3** | **0.25** |

- **VGGT has the lowest median pose error at every frame count.** COLMAP and the checkerboard only agree to 0.18° in
  rotation and 0.84° in direction, so VGGT is already at the limit of what I can measure.
- **DUSt3R gets the turn but not the movement.** The likely cause is its focal length guess, about 15% too short:
  given my calibration, its direction error drops from 13.9° to 5.5°. That rests on one extra run.
- **Limits:** one scene, one video, and 6 frames is short for drift. More scenes and longer runs come next.

[Full numbers, checks and caveats](report_notes/experiments/2026-12-29_video-recon_p12_pose-error.md) ·
[Experiment write-up (Word)](report_notes/P1.2%20pose%20error%20experiment%20%28with%20results%29.docx) ·
[Code](Virtual_space_constructor/multi_view_geometry/p12_pose_error/)

## Before that: per-frame depth can't be stacked into one surface

![Depth disagreement between frames grows with distance from the checkerboard, even with perfect camera poses](report_notes/experiments/figures/2026-11-15_video-recon_midas_p1-baseline_rowC-layering.png)

My first prototype estimated depth in each phone-video frame with MiDaS and stacked the frames with ICP.
The result was several layered copies of the desk. Using a checkerboard as ground truth, I tested whether
that was a tuning problem or the approach itself:

- **Even with perfect camera poses, frames disagree on depth:** 2.4 mm at the board, 11.5 mm at 10–30 cm
  and 30.5 mm at 30–60 cm from it. Pose noise can explain at most 1.6 mm of that, so the error is in the depth.
- **Better ICP helps early but still drifts:** 15 mm vs 92 mm board error after 3 s, but every one of
  15 settings still loses the board by 27–30 cm.
- **So stacking per-frame depth is the wrong approach, not badly tuned.** Next: methods that estimate depth
  and pose across many frames together (VGGT vs COLMAP), scored against the same board.

Full write-up with method, limitations and what was only inferred:
[Why my first reconstruction stacked layers](report_notes/Stage%20Reports/Midas_pose_drift_as_baseline.md).

**How it's built:** I design each experiment, run it and write up the results. The implementation is AI-assisted (Claude Code).

## Layout

| Folder | What's in it |
| --- | --- |
| `capture/` | iPhone capture scripts (Continuity Camera + ffmpeg), checkerboard, camera calibration |
| `captures/` | Photos and videos the scripts save (not committed) |
| `Virtual_space_constructor/` | Code, one folder per approach: `per_frame_stack_relative_inverse_depth/` (the old MiDaS + ICP prototype, P1) and `multi_view_geometry/` (P1.2 pose error test, P2 two-view SfM, VGGT). Shared env `live3d_env/`; P1.2 has its own (see its `requirements.txt`) |
| `Artifacts/` | Sketch board and past results (large files via Git LFS) |
| `report_notes/` | Stage write-ups and per-experiment notes (setup, refutation criterion, numbers, caveats) |

## Setup (macOS, Python 3.11)

```bash
git lfs install                      # once per machine; Artifacts/ uses LFS
brew install ffmpeg
python3.11 -m venv Virtual_space_constructor/live3d_env
Virtual_space_constructor/live3d_env/bin/pip install -r requirements.txt
```

The first run downloads the MiDaS weights (~1.5 GB) into `~/.cache/torch/hub`.

## Capture and calibration

```bash
bash capture/camera.sh        # live iPhone view: SPACE = photo, R = start/stop recording, Q = quit
```

Calibrate once per camera stream: print `capture/checkerboard.png`, measure one square in mm, and
tape it to something flat. Put the phone on a tripod in landscape and leave it still. Record ~60 s
(R in the camera view) while you move and tilt the board in front of it, into every part of the frame.
Set `CALIBRATION_VIDEO` and `SQUARE_SIZE_MM` at the top of `capture/calibrate.py`, then:

```bash
Virtual_space_constructor/live3d_env/bin/python capture/calibrate.py
```

This writes `capture/camera_calibration.json` (intrinsics K, distortion, board size), which the
prototype reads.

## Prototype

```bash
cd Virtual_space_constructor/per_frame_stack_relative_inverse_depth && ../live3d_env/bin/python Main.py
```

Keep the checkerboard in view; SPACE captures (each raw frame is saved to `captures/photos/`), ESC saves the point cloud to `captures/ply/`.
