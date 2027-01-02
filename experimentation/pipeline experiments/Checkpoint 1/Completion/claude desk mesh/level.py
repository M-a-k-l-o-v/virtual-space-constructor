# level.py — the printed board curls a little, so level the world on the desk itself (cream-coloured points) instead.
from align import *
d = dict(np.load(CACHE + "/cameras.npz")); p, c = d["points"], d["colors"].astype(float)
cream = (c.min(1) > 130) & (c[:, 0] - c[:, 2] > 10) & (c[:, 0] - c[:, 2] < 50) & (c[:, 0] - c[:, 1] < 14)
q = p[cream & (abs(p[:, 2]) < .035)]
s = np.array([0., 0, 0])
for k in range(30):                                    # robust plane; points above the desk are objects, so trim those harder
    r = q[:, 2] - q[:, :2] @ s[:2] - s[2]; w = (r < .004 if k > 5 else r < .012) & (r > -.006 if k > 5 else r > -.03)
    s = np.linalg.lstsq(np.c_[q[w, :2], np.ones(w.sum())], q[w, 2], rcond=None)[0]
f = p[p[:, 2] < -.6]; fs = np.linalg.lstsq(np.c_[f[:, :2], np.ones(len(f))], f[:, 2], rcond=None)[0]
print("desk plane", s.round(4), w.sum(), "rms mm", 1e3 * r[w].std(), " floor plane", fs.round(4))
n = np.array([-s[0], -s[1], 1]); n /= np.linalg.norm(n); x = np.array([1., 0, 0]); x -= n * (x @ n); x /= np.linalg.norm(x)
R = np.array([x, np.cross(n, x), n]); T = np.eye(4); T[:3, :3] = R; T[:3, 3] = -R @ [0, 0, s[2]]
print("tilt deg", np.degrees(np.arccos(n[2])))
d["points"] = p @ R.T + T[:3, 3]; d["board"] = d["board"] @ R.T + T[:3, 3]; d["poses"] = T @ d["poses"]
f = d["points"][p[:, 2] < -.6]; print("floor z", np.median(f[:, 2]))
np.savez(CACHE + "/cameras.npz", **d)
