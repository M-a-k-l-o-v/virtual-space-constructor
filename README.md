# Virtual Space Constructor (VSC)

Turn video of a real space into something you can poke: a 3D reconstruction, then a physics
simulation of it, then actors inside it. Checkpoints in order: **1 reconstruct → 2 simulate → 3 actors**.
Currently on checkpoint 1. What each stage must do: [project requirements](project%20requirements.md).

## Latest result: solving frames together fixes most of the pose error

![A frame no method was shown, next to the same view re-created by MiDaS + ICP, DUSt3R and VGGT. MiDaS + ICP doubles and blurs the notebook and checkerboard at 6 frames; DUSt3R looks zoomed in; VGGT is sharp and close to the photo](experimentation/pipeline%20experiments/Checkpoint%201/feed%20forward%20sparse%20cloud/figures/recreated%20frame.png)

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

[Full numbers, checks and caveats](experimentation/pipeline%20experiments/Checkpoint%201/feed%20forward%20sparse%20cloud/pose%20error%20of%20MIDAS,%20DUSt3R%20and%20VGGT.md) ·
[Experiment write-up (Word)](experimentation/pipeline%20experiments/Checkpoint%201/feed%20forward%20sparse%20cloud/pose%20error%20experiment%20with%20results.docx) ·
[Code](VSC%20product%20body/multi_view_geometry/pose_error/)

## Before that: per-frame depth can't be stacked into one surface

![Depth disagreement between frames grows with distance from the checkerboard, even with perfect camera poses](experimentation/pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/figures/layers%20with%20perfect%20poses.png)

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
[Why my first reconstruction stacked layers](experimentation/pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/why%20stacking%20made%20layers.md).

**How it's built:** I design each experiment, run it and write up the results. The implementation is AI-assisted (Claude Code).

## Layout

A fuller map is in [MAP.md](MAP.md).

| Folder | What's in it |
| --- | --- |
| `capture calibrations/` | iPhone capture scripts (Continuity Camera + ffmpeg), checkerboard, camera calibration |
| `captures/` | Photos and videos the scripts save. Only the desk video used in P1 and P1.2 is committed |
| `VSC product body/` | The product's code. So far `multi_view_geometry/`: camera pose (the P1.2 pose error test, two-view SfM, VGGT) |
| `Cloud Artifacts/` | Sketch board (PDF, in Git LFS) |
| `tools/` | Ply Viewer, a small Mac app that opens `.ply` files |
| `handovers/` | Half a page per finished piece of work: decided, changed, next |
| `experimentation/` | Experiment notes, figures and data: `micro probs/` (small single-question tests), `ml experimentation/` (model training) and `pipeline experiments/` (one folder per checkpoint, with the old MiDaS + ICP prototype's code in its own experiment folder) |

## Setup (macOS, Python 3.11)

```bash
git lfs install                      # once per machine; the PDF and .ply files use LFS
brew install ffmpeg
python3.11 -m venv .live3d_env
.live3d_env/bin/pip install -r requirements.txt
```

`.live3d_env` runs capture, calibration and the prototype. P1.2 uses a separate `.venv` (below).
The first run downloads the MiDaS weights (~1.5 GB) into `~/.cache/torch/hub`.

## Rerun P1.2

The desk video is in `captures/videos/`. My saved outputs (COLMAP reference, every run, P1's MiDaS depths) are a
710 MB download on the [p1.2-data release](https://github.com/M-a-k-l-o-v/virtual-space-constructor/releases/tag/p1.2-data).
It needs Python 3.11 and an Apple Silicon Mac; I ran it on an M1 with 16 GB. From the repo root:

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r "VSC product body/multi_view_geometry/pose_error/requirements.txt"
.venv/bin/pip install --no-deps "vggt @ git+https://github.com/facebookresearch/vggt.git@a288dd0"
git clone --recursive https://github.com/naver/dust3r .venv/src/dust3r
git -C .venv/src/dust3r checkout 4c24a6e && git -C .venv/src/dust3r submodule update --init --recursive
curl -LO https://github.com/M-a-k-l-o-v/virtual-space-constructor/releases/download/p1.2-data/p12_run_outputs.zip
unzip p12_run_outputs.zip
mv captures/cache/p1_video_2026-10-28_162722_step10.npz "captures/cache/desk video every 10th frame.npz"
```

**Check my scores** from the saved outputs (under a minute). This rewrites `pose error per window.csv`:

```bash
.venv/bin/python "VSC product body/multi_view_geometry/pose_error/score.py"
```

**Rerun everything from the video** (under an hour on my Mac, plus the model downloads). Finished runs are skipped, so
move mine away first. Keep `captures/cache/desk video every 10th frame.npz`, which has the MiDaS depths:

```bash
mv captures/cache/p12 captures/cache/p12_saved
cd "VSC product body/multi_view_geometry/pose_error"
../../../.venv/bin/python run_colmap.py
../../../.venv/bin/python run_methods.py
../../../.venv/bin/python run_methods.py dust3r_known_focal
../../../.venv/bin/python one_frame_picture.py
../../../.venv/bin/python score.py
```

On a fresh copy of the repo, the scores came out the same as mine, and so did one 2-frame run of each method. I haven't
repeated COLMAP or the longer runs there, and a different machine may give slightly different numbers.

## Capture and calibration

```bash
bash "capture calibrations/camera.sh"        # live iPhone view: SPACE = photo, R = start/stop recording, Q = quit
```

Calibrate once per camera stream: print `capture calibrations/checkerboard.png`, measure one square in mm, and
tape it to something flat. Put the phone on a tripod in landscape and leave it still. Record ~60 s
(R in the camera view) while you move and tilt the board in front of it, into every part of the frame.
Set `CALIBRATION_VIDEO` and `SQUARE_SIZE_MM` at the top of `capture calibrations/calibrate.py`, then:

```bash
.live3d_env/bin/python "capture calibrations/calibrate.py"
```

This writes `capture calibrations/camera_calibration.json` (intrinsics K, distortion, board size), which the
prototype reads.

## Prototype

```bash
.live3d_env/bin/python "experimentation/pipeline experiments/Checkpoint 1/MIDAS+ICP baseline/code/Main.py"
```

Keep the checkerboard in view; SPACE captures (each raw frame is saved to `captures/photos/`), ESC saves the point cloud to `captures/3d results/`.
