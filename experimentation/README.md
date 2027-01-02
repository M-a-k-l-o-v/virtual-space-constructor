# Experimentation

One note per experiment: the goal, the setup, the numbers and what was learned. Each folder keeps its own `figures/` and `data/`.

**Names:** say simply what the thing was, in plain words. No dates or times: the file's history has those.

- `open_questions.md`: design questions that are not settled, each with the test that would settle it.
- `glossary_cv_3d_reconstruction.md`: terms.

## reports
Every report Marv makes, as sent: [reports](reports/README.md).

## micro probs
Small tests that answer one question.

| Note | What it found |
| --- | --- |
| [calibration and inverse depth fix](micro%20probs/calibration%20and%20inverse%20depth%20fix.md) | Fix recovers a 3.00 m wall as 2.98 m; old code put the near board *behind* the wall |
| [iphone stream dropout and video recovery](micro%20probs/iphone%20stream%20dropout%20and%20video%20recovery.md) | Stream froze at 1:10; 2081 / 2117 frames recovered; 0 usable for calibration |
| [handheld camera calibration](micro%20probs/handheld%20camera%20calibration.md) | RMS 1.66 px — board seen from one pose only; Continuity auto-rotates. Redo on tripod |
| [tripod camera calibration](micro%20probs/tripod%20camera%20calibration.md) | **0.436 px**, fx = fy = 2235.6 (B: 1.66 px, fx 2011.6) — simple lens model, all frames |
| [two view sfm from scratch](micro%20probs/two%20view%20sfm%20from%20scratch.md) | Hand-built 8-point + polish matches OpenCV at 10–30 cm moves (0.3–1.1°, 2–4°); fails past ~40° turn: one pair can't cover the walk |
| [vggt on the mac](micro%20probs/vggt%20on%20the%20mac.md) | Runs; **max 32 frames per pass** (~3–4 min, 13.2 GB) after chunked attention + float16; poses ~0.6° rotation error vs board |
| [checkerboard accuracy and lens](micro%20probs/checkerboard%20accuracy%20and%20lens.md) | The desk video fits a focal length of **2,402 px**, not the calibrated 2,236. With it, the board and COLMAP agree to about 0.1° at any distance; with the old one the gap reached 1.3° |

## ml experimentation
Model training. Empty so far.

## pipeline experiments
One folder per checkpoint: 1 renderer, 2 simulator, 3 planner. Only Checkpoint 1 has work in it.

### Checkpoint 1: MIDAS+ICP baseline
Start with [why stacking made layers](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/why%20stacking%20made%20layers.md), the write-up of the whole stage.

| Note | What it found |
| --- | --- |
| [flat table test](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/flat%20table%20test.md) | Table flat to 1 mm (median) at board distance; old 0.5 m filter kept 0% |
| [live desk at 1 m](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/live%20desk%20at%201%20m.md) | 754k points; right from the camera's view, 2.5D shell from others |
| [video pipeline test](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/video%20pipeline%20test.md) | Works end to end (4 frames fused) |
| [desk video reconstruction](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/desk%20video%20reconstruction.md) | 56 frames; desk thickens 6 mm → 38 mm away from the board; stacks layers instead of fusing |
| [icp drift against the board](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/icp%20drift%20against%20the%20board.md) | ICP drifts 11 cm in 3 s, up to 90 cm / 64°; with perfect poses the desk still stacks 3 → 46 mm. Both failures real |
| [three pose sources compared](pipeline%20experiments/Checkpoint%201/MIDAS+ICP%20baseline/three%20pose%20sources%20compared.md) | Perfect poses: frames agree 2.4 mm at the board, 30 mm at 30–60 cm (pose noise ≤ 1.6). Best-effort ICP: 15 vs 92 mm at frame 10, still lost by 27 cm |

### Checkpoint 1: feed forward sparse cloud

| Note | What it found |
| --- | --- |
| [pose error of MIDAS, DUSt3R and VGGT](pipeline%20experiments/Checkpoint%201/feed%20forward%20sparse%20cloud/pose%20error%20of%20MIDAS,%20DUSt3R%20and%20VGGT.md) | VGGT has the least pose error at 2, 4 and 6 frames (0.16° rotation, 0.9° direction at 6); MiDaS + ICP 2.16° and 11.0°; DUSt3R 0.84° and 13.9°, likely its focal length guess |

### Checkpoint 1: Completion

| Note | What it found |
| --- | --- |
| [claude desk mesh](pipeline%20experiments/Checkpoint%201/Completion/claude%20desk%20mesh/README.md) | Claude's own object-by-object mesh of the desk video, a baseline to beat: 1.9 mm median distance to COLMAP's points, 19.4 dB on five kept-back frames. Only 21% of the object surface was seen; the rest is guessed |

`semantic segmentation` is empty so far.

## Why the old prototype failed (MiDaS round, closed 29 Oct)
1. **MiDaS output used as depth.** It's inverse depth with unknown scale and shift, so near and far were swapped (synthetic: board 618 vs wall 121 "units").
2. **Focal length guessed** (500 px; calibration says ~1800–2000).
3. **Thresholds in meaningless units.** The 0.5–10 "m" filter and 2 cm ICP / voxel sizes were applied to unscaled values.
4. **ICP from identity** between views with no pose estimate, so captures from different spots couldn't line up. Measured 15 Nov: chained ICP drifts 11 cm within 3 s, up to 90 cm / 64°.
5. **Even with 1–4 fixed, MiDaS is per-frame.** Frames disagree away from the reference (desk 6 → 38 mm thick), and stacking makes layers, not a scene. Next: multi-view-consistent depth/pose (VGGT-class) + real fusion.
