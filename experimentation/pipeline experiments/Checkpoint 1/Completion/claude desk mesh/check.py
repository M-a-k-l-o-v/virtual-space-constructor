# check.py — how good is it? Held-back frames, distance to COLMAP's points, and the one object whose true size is published.
import json
from align import CACHE as CACHE_
from render import *
from person import person_mask
from geo import tri
if __name__ == "__main__":
    t = Textured(); out = {"frames": {}, "points": {}}
    for n in (100, 200, 300, 400, 500):
        im, seen, z = t.image(n, .5); real = cv2.imread(frame_path(n)); ok = ~cv2.resize(person_mask(real).astype(np.uint8), (960, 540), interpolation=0).astype(bool); ok[:10] = ok[-10:] = False; ok[:, :10] = ok[:, -10:] = False
        real = cv2.resize(real, (960, 540), interpolation=cv2.INTER_AREA).astype(float); e = ((real - im) ** 2).mean(2); other = cv2.resize(cv2.imread(frame_path(n + 10 if n < 500 else n - 10)), (960, 540), interpolation=cv2.INTER_AREA).astype(float)
        ps = lambda m: 10 * np.log10(255 ** 2 / m.mean()); d = np.abs(real - im).mean(2)
        out["frames"][n] = dict(psnr=ps(e[ok]), psnr_neighbour_photo=ps(((real - other) ** 2).mean(2)[ok]), within_10_percent=float((d[ok] < 25.5).mean()), pixels_seen=float(seen[ok].mean()))
        print(n, {k: round(float(v), 3) for k, v in out["frames"][n].items()})
    d = np.load(CACHE_ + "/cameras.npz"); p = d["points"][d["track"] >= 4] if "track" in d else d["points"]; p = p[(p[:, 2] > -.04) & (p[:, 2] < .33)]
    c = t.rc.compute_closest_points(o3d.core.Tensor(p.astype(np.float32))); g = c["geometry_ids"].numpy(); r = np.linalg.norm(c["points"].numpy() - p, axis=1) * 1000; names = np.array([t.part[i][0] for i in g])
    print("all points", len(r), "median mm", np.median(r).round(1), "80%", np.percentile(r, 80).round(1))
    for name in NAMES:
        m = names == name
        if m.sum() > 40: out["points"][name] = dict(n=int(m.sum()), median_mm=float(np.median(r[m])), p80_mm=float(np.percentile(r[m], 80))); print(f"{name:20}", m.sum(), np.median(r[m]).round(1), np.percentile(r[m], 80).round(1))
    L, _ = tri({0: (1028, 97), 150: (1365, 183), 215: (1255, 203), 565: (175, 148), 510: (163, 120)}); R, _ = tri({0: (1383, 172), 150: (1630, 345), 565: (783, 72), 510: (832, 38)}); print("laptop lid width measured mm", 1000 * np.linalg.norm(L - R))
    out["all_points"] = dict(n=len(r), median_mm=float(np.median(r)), p80_mm=float(np.percentile(r, 80))); out["lid_mm"] = float(1000 * np.linalg.norm(L - R)); json.dump(out, open(OUT + "/check.json", "w"), indent=1)
