# Claude's own mesh of the P1.2 desk video (baseline)

Every object is a separate mesh of closed solids, in metres, built from measured corners and coloured from the video.

Run in this order with the P1.2 `.venv` (needs the saved P1.2 COLMAP model in `captures/cache/p12/`):
`ba.py` (refine lens and poses) → `align.py` → `level.py` → `bake.py` → `export.py` → `check.py`.
`bake.py` takes object names, so one object can be redone alone. `build.py` holds all the shapes.

Output in `captures/cache/claude_scene/model/`: `desk-scene.glb`, `desk-scene-guesses-marked.glb` (guessed areas in orange), `check.json`, `web/`.

- Run `level.py` once only, straight after `align.py`: it overwrites `cameras.npz`.
- Frames 100, 200, 300, 400 and 500 were never used for colour, but their poses and some measurements come from the full video.
- Lens: letting COLMAP refine it gave fx 2391 px against the saved calibration's 2236, and board error fell from 4.1 to 0.46 px.
