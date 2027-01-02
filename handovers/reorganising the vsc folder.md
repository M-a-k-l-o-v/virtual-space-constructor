# Reorganising the vsc folder

## Decided
- The project folder is `vsc`. Experiments sit in three groups: micro probs, ml experimentation, pipeline experiments.
- Names say what the thing was, with no dates or times.
- Each piece of work ends with a half-page handover in this folder.

## Changed
- Every experiment note moved next to its own figures and data. `report_notes/` is gone; `experimentation/README.md` is the index.
- The abandoned MiDaS + ICP prototype moved out of the product code into its experiment, `MIDAS+ICP baseline/code/`, with its first scan.
- Claude's desk mesh moved to `Completion/`, and the Ply Viewer source to `tools/`.
- `VSC product body/` now holds only product code: `multi_view_geometry/`. The pose test is `pose_error/` (was `p12_pose_error/`).
- `captures/ply/` is `captures/3d results/`. New captures are numbered, not dated.
- The capture Python environment is `.live3d_env/` at the top of `vsc`, next to `.venv/`.
- Spelling and stray spaces fixed: `capture calibrations`, `feed forward sparse cloud`, `semantic segmentation`.

## Good to know
- The p1.2-data release keeps its old file names. The README has the one rename to run after unzipping it.
- Live iPhone capture has not been tried since the move; it needs the phone.

## Next
- Update the "stacked layers" link on the GitHub profile once this layout is merged.
- Replace `agent.md` with the coding agent's rules. Its folder paths are from before this move.
- Decide whether to publish the desk mesh and Ply Viewer code, which are only on the Mac.
