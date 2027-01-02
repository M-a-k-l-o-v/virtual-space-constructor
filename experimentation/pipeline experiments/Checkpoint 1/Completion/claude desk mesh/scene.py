# scene.py — cast rays at the built scene from a video frame's camera (Embree, through Open3D).
import open3d as o3d, cv2, numpy as np
from geo import K, CAMS, frame_path, project
import build
NAMES = list(build.build())
class Scene:
    def __init__(self, objects=None, skip=()):
        self.objects = objects or build.build(); self.rc = o3d.t.geometry.RaycastingScene(); self.part = []
        for name, parts in self.objects.items():
            if name in skip: continue
            for k, p in enumerate(parts):
                self.rc.add_triangles(o3d.core.Tensor(p["V"].astype(np.float32)), o3d.core.Tensor(p["F"].astype(np.uint32))); self.part.append((name, k))
    def rays(self, n, s=.5):
        W, H = int(1920 * s), int(1080 * s); u, v = np.meshgrid((np.arange(W) + .5) / s - .5, (np.arange(H) + .5) / s - .5)
        d = np.stack([u, v, np.ones_like(u)], -1) @ np.linalg.inv(K).T @ CAMS[n][:3, :3].T
        return np.concatenate([np.broadcast_to(CAMS[n][:3, 3], d.shape), d], -1).astype(np.float32)
    def cast(self, r): return {k: v.numpy() for k, v in self.rc.cast_rays(o3d.core.Tensor(r.astype(np.float32))).items()}
def outline(n, scene, s=.5):
    a = scene.cast(scene.rays(n, s)); g, z, N = a["geometry_ids"].astype(np.int64), a["t_hit"], a["primitive_normals"]
    z = np.where(np.isfinite(z), z, 9)
    e = np.zeros(g.shape, bool)
    for ax in (0, 1):
        e |= (np.roll(g, 1, ax) != g) | ((np.roll(N, 1, ax) * N).sum(-1) < .8)
    im = cv2.resize(cv2.imread(frame_path(n)), None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    names = np.array([NAMES.index(p[0]) for p in scene.part] + [0])[np.minimum(g, len(scene.part))]
    col = np.array([cv2.cvtColor(np.uint8([[[(i * 47) % 180, 255, 255]]]), cv2.COLOR_HSV2BGR)[0, 0] for i in range(len(NAMES))])
    im[e] = col[names[e]]; return im
if __name__ == "__main__":
    import sys; from align import CACHE; S = CACHE + "/"; sc = Scene()
    for n in map(int, sys.argv[1:]): cv2.imwrite(f"{S}o{n}.png", outline(n, sc, .75))
