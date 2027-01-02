# ba.py — let COLMAP refine the lens as well as the poses (P1.2 held my calibration fixed), from the saved P1.2 model.
import os, pycolmap, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PROJECT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
CACHE = os.path.join(PROJECT, "captures/cache/claude_scene")
rec = pycolmap.Reconstruction(os.path.join(PROJECT, "captures/cache/p12/colmap/0"))
print(rec.summary())
for c in rec.cameras.values():
    print("before", c.model, c.params)
    f, _, cx, cy = c.params
    c.model = pycolmap.CameraModelId.OPENCV; c.params = [f, f, cx, cy, 0, 0, 0, 0]
o = pycolmap.BundleAdjustmentOptions()
o.refine_focal_length = True; o.refine_principal_point = False; o.refine_extra_params = True
for _ in range(3):
    pycolmap.bundle_adjustment(rec, o); rec.update_point_3d_errors()
    obs = pycolmap.ObservationManager(rec); print("filtered", obs.filter_all_points3D(2.0, 1.5))
for c in rec.cameras.values(): print("after", c.params)
print("px", rec.compute_mean_reprojection_error())
fr, po = [], []
for im in rec.images.values():
    if im.has_pose:
        m = np.eye(4); m[:3] = im.cam_from_world().matrix(); fr.append(int(im.name[6:11])); po.append(np.linalg.inv(m))
i = np.argsort(fr); c = list(rec.cameras.values())[0]
pts = [p for p in rec.points3D.values() if p.track.length() >= 3]
np.savez(CACHE + "/refined.npz", frames=np.array(fr)[i], poses=np.array(po)[i], params=c.params,
         points=np.array([p.xyz for p in pts]), colors=np.array([p.color for p in pts]), track=np.array([p.track.length() for p in pts]))
