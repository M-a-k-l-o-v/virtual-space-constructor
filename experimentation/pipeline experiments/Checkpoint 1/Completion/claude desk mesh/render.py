# render.py — draw the finished scene from a real camera position, to compare with the real frame.
import sys
from scene import *
from bake import OUT
class Textured(Scene):
    def __init__(self, mask=False):
        super().__init__(); self.tex, self.uv = {}, []
        for name, parts in self.objects.items():
            self.tex[name] = cv2.imread(f"{OUT}/{name}.png"); self.tex[name + "!"] = cv2.imread(f"{OUT}/{name}_seen.png", 0); d = np.load(f"{OUT}/{name}.npz"); U = [np.zeros((len(p["F"]), 3, 2), np.float32) for p in parts]
            i = 0
            while f"k{i}" in d: U[int(d[f"k{i}"])][d[f"g{i}"]] = d[f"t{i}"]; i += 1
            self.uv += U
    def shade(self, rays, depth=0):
        a = self.cast(rays.reshape(-1, 6)); g = a["geometry_ids"].astype(np.int64); f = a["primitive_ids"].astype(np.int64); b = a["primitive_uvs"]; col = np.full((len(g), 3), 60, np.float32); seen = np.zeros(len(g), bool); again = []
        for k in np.unique(g):
            if k >= len(self.part): continue
            j = np.flatnonzero(g == k); name, q = self.part[k]; t = self.uv[k][f[j]]; w = b[j]; p = t[:, 0] * (1 - w.sum(1))[:, None] + t[:, 1] * w[:, :1] + t[:, 2] * w[:, 1:]
            T = self.tex[name]; x = np.clip(p[:, 0], .5, T.shape[1] - 1.5) - .5; y = np.clip(p[:, 1], .5, T.shape[0] - 1.5) - .5; i, l = x.astype(int), y.astype(int); u, v = (x - i)[:, None], (y - l)[:, None]
            col[j] = T[l, i] * (1 - u) * (1 - v) + T[l, i + 1] * u * (1 - v) + T[l + 1, i] * (1 - u) * v + T[l + 1, i + 1] * u * v; seen[j] = self.tex[name + "!"][np.rint(y).astype(int), np.rint(x).astype(int)] > 0
            al = self.objects[name][q]["alpha"]
            if al < 1 and depth < 8: again.append((j, al))
        for j, al in again:
            r = rays.reshape(-1, 6)[j].copy(); r[:, :3] += r[:, 3:] * (a["t_hit"][j, None] + 2e-4); c, _, _ = self.shade(r, depth + 1); col[j] = al * col[j] + (1 - al) * c
        return col, seen, a["t_hit"]
    def image(self, n, s=.5): r = self.rays(n, s); c, k, z = self.shade(r); return c.reshape(*r.shape[:2], 3).clip(0, 255).astype(np.uint8), k.reshape(r.shape[:2]), z.reshape(r.shape[:2])
if __name__ == "__main__":
    from align import CACHE; S = CACHE + "/"; t = Textured()
    for n in map(int, sys.argv[1:]):
        im, seen, z = t.image(n, .5); real = cv2.resize(cv2.imread(frame_path(n)), (960, 540), interpolation=cv2.INTER_AREA); cv2.imwrite(f"{S}r{n}.png", np.hstack([real, im]))
