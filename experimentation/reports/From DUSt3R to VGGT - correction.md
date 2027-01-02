# Correction: the focal length in "From DUSt3R to VGGT"

Found after the report was sent. It applies to the report and its summary. The PDFs are unchanged.

**What was wrong:** the tests used the saved calibration, a focal length of 2,236 px. The desk video actually fits **2,402 px**, 7.4% longer. The checks are in [checkerboard accuracy and lens](../micro%20probs/checkerboard%20accuracy%20and%20lens.md).

**What it affects**

| In the report | How to read it now |
| --- | --- |
| VGGT's rotation error of 0.16° at 6 frames (section 5.3) | Not reliable as an exact figure. The COLMAP reference used 2,236 px, and fixing it moves the reference by 0.17° in rotation and 0.64° in direction, about as much as VGGT's own error |
| VGGT ahead of DUSt3R and MiDaS + ICP | Should still hold. The leads at 6 frames (0.84° and 2.16° in rotation, 13.9° and 11.0° in direction) are much larger than that shift |
| DUSt3R's focal length "roughly 15% too short" | Closer to 21%, as its guess was about 1,900 px |
| DUSt3R "given my calibrated focal length" (Table B1) | It was given 2,236 px, so this is not its result with the right one |
| The laptop test's rotation error of about 0.6° (section 6) | Scored against checkerboard poses that used 2,236 px, so part of it may come from the reference |
| The idea that autofocus shifts the focal length during the video | No sign of it in this clip: letting each frame have its own focal length gives 2,398 to 2,407 px |

The tests have not been rescored with 2,402 px.
