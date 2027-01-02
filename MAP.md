# Map of the vsc folder

Find your task in the first table and open only that. Names say what a thing is; dates are in the file's history.

| If the task is about | Open |
| --- | --- |
| How Marv wants work done | `agent.md` (only on Marv's Mac, not on GitHub) |
| What the project is, latest result, setup and rerun steps | `README.md` |
| What each stage must do | `REQUIREMENTS.md` |
| What an experiment found | `experimentation/README.md` (one line each), then the one note you need |
| Camera pose: COLMAP, DUSt3R, VGGT | `Virtual_space_constructor/multi_view_geometry/` |
| Pose scores and how they are made | `Virtual_space_constructor/multi_view_geometry/p12_pose_error/` |
| The old MiDaS + ICP prototype (abandoned, don't build on it) | `Virtual_space_constructor/per_frame_stack_relative_inverse_depth/` |
| Claude's own mesh of the desk | `Virtual_space_constructor/claude_scene_baseline/` |
| The app that opens `.ply` files | `Virtual_space_constructor/ply_viewer/` |
| How the methods work, step by step | `Virtual_space_constructor/PIPELINE_METHODS.md` (long, read one section) |
| iPhone capture and camera calibration | `capture _calibrations/` (the space in the name is real, so quote it) |
| Marv's sketch board | `Artifacts/` |
| Unsettled design questions, terms | `experimentation/open_questions.md`, `experimentation/glossary_cv_3d_reconstruction.md` |

## experimentation

| Folder | What goes in it |
| --- | --- |
| `micro probs/` | Small tests that answer one question |
| `ml experimentation/` | Model training (empty so far) |
| `pipeline experiments/Checkpoint 1/` | Renderer: `MIDAS+ICP baseline`, ` feed forward sparse cloud` (its name starts with a space), `Completion`, `sematic segmention` |
| `pipeline experiments/Checkpoint 2/`, `Checkpoint 3/` | Simulator, planner (empty so far) |

Notes sit next to their own `figures/` and `data/`.

## Large folders, open only by exact path

| Folder | What's in it |
| --- | --- |
| `captures/videos/`, `photos/`, `frames/`, `ply/` | Recordings and point clouds. `desk video.mp4` is the one most experiments use |
| `captures/cache/` | Saved slow results: `p12/` (pose runs), `claude_scene/` (desk mesh), MiDaS depths |
| `.venv/` | Python for pose work and the desk mesh |
| `Virtual_space_constructor/live3d_env/` | Python for capture, calibration, the prototype and the two-view and VGGT scripts |

## Agents

Coding and research agents: still being designed. Their files will be listed here.
