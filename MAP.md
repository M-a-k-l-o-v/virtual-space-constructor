# Map of the vsc folder

Find your task in the first table and open only that. Names say what a thing is; dates are in the file's history. Most names have spaces, so quote them in commands.

| If the task is about | Open |
| --- | --- |
| How Marv wants work done | `agent.md` (only on Marv's Mac, not on GitHub) |
| Picking up where the last piece of work stopped | the matching file in `handovers/` (half a page each) |
| What the project is, latest result, setup and rerun steps | `README.md` |
| What each stage must do | `project requirements.md` |
| What an experiment found | `experimentation/README.md` (one line each), then the one note you need |
| Marv's written reports | `experimentation/reports/` |
| Camera pose: COLMAP, DUSt3R, VGGT, two-view SfM | `VSC product body/multi_view_geometry/` |
| Pose scores and how they are made | `VSC product body/multi_view_geometry/pose_error/` |
| How the methods work, step by step | `VSC product body/PIPELINE_METHODS.md` (long, read one section) |
| The old MiDaS + ICP prototype (abandoned, don't build on it) | `experimentation/pipeline experiments/Checkpoint 1/MIDAS+ICP baseline/code/` |
| Claude's own mesh of the desk | `experimentation/pipeline experiments/Checkpoint 1/Completion/claude desk mesh/` (only on Marv's Mac so far) |
| iPhone capture and camera calibration | `capture calibrations/` |
| Marv's sketch board | `Cloud Artifacts/` |
| The app that opens `.ply` files | `tools/ply viewer/` (only on Marv's Mac so far) |
| Unsettled design questions, terms | `experimentation/open_questions.md`, `experimentation/glossary_cv_3d_reconstruction.md` |

## experimentation

| Folder | What goes in it |
| --- | --- |
| `reports/` | Every report Marv makes, as sent, with any correction beside it |
| `micro probs/` | Small tests that answer one question |
| `ml experimentation/` | Model training (empty so far) |
| `pipeline experiments/Checkpoint 1/` | Renderer: `MIDAS+ICP baseline`, `feed forward sparse cloud`, `Completion`, `semantic segmentation` (empty so far) |
| `pipeline experiments/Checkpoint 2/`, `Checkpoint 3/` | Simulator, planner (empty so far) |

Notes sit next to their own `figures/` and `data/`. Long logs and outputs go there too, not into the chat.

## Large folders, open only by exact path

| Folder | What's in it |
| --- | --- |
| `captures/videos/`, `photos/`, `frames/` | Recordings. `desk video.mp4` is the one most experiments use |
| `captures/3d results/` | Point clouds and meshes to look at |
| `captures/cache/` | Saved slow results: `p12/` (pose runs), `claude_scene/` (desk mesh), MiDaS depths |
| `.venv/` | Python for the pose tests and the desk mesh |
| `.live3d_env/` | Python for capture, calibration, the prototype and the two-view and VGGT scripts |

## Agents

Coding and research agents: still being designed. Their files will be listed here.
