# align.py — put the refined cameras into a metric desk frame, and save frames that match a plain pinhole camera.
# World: origin at the board's first inner corner, x and y along its sides, z up off the desk, metres. OpenCV cameras.
import json, os
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", ".."))
CACHE = os.path.join(PROJECT, "captures", "cache", "claude_scene")
OLD = os.path.join(PROJECT, "captures", "cache", "p12", "frames")
frame_path = lambda n: os.path.join(CACHE, "frames", f"{n:05d}.png")
BOARD = np.array([[x, y, 0] for y in range(6) for x in range(9)], float) * 0.0155


def umeyama(a, b):
    ma, mb = a.mean(0), b.mean(0)
    U, S, Vt = np.linalg.svd((b - mb).T @ (a - ma) / len(a))
    D = np.diag([1, 1, np.sign(np.linalg.det(U @ Vt))])
    R = U @ D @ Vt
    s = np.trace(np.diag(S) @ D) / ((a - ma) ** 2).sum(1).mean()
    return s, R, mb - s * R @ ma


def load():
    d = np.load(CACHE + "/cameras.npz")
    return d["K"], dict(zip(d["frames"].tolist(), d["poses"]))


def main():
    r = np.load(CACHE + "/refined.npz")
    fx, fy, cx, cy, *dist = r["params"]
    K = np.array([[fx, 0, cx - .5], [0, fy, cy - .5], [0, 0, 1]])
    os.makedirs(CACHE + "/frames", exist_ok=True)
    def one(n):
        if not os.path.exists(frame_path(n)):
            cv2.imwrite(frame_path(n), cv2.undistort(cv2.imread(f"{OLD}/frame_{n:05d}.png"), K, np.array(dist)))
        g = cv2.imread(frame_path(n), 0)
        ok, c = cv2.findChessboardCorners(g, (9, 6), flags=3)
        return cv2.cornerSubPix(g, c, (5, 5), (-1, -1), (3, 50, 1e-3))[:, 0].astype(float) if ok else None
    with ThreadPoolExecutor(4) as pool:
        found = dict(zip(r["frames"].tolist(), pool.map(one, r["frames"].tolist())))
    P = {n: K @ np.linalg.inv(p)[:3] for n, p in zip(r["frames"].tolist(), r["poses"]) if found[n] is not None}
    def tri(obs):
        X = []
        for i in range(54):
            A = np.vstack([np.outer(c[i], P[n][2]) - P[n][:2] for n, c in obs])
            X.append(np.linalg.svd(A)[2][-1])
        X = np.array(X); return X[:, :3] / X[:, 3:]
    def err(n, X, c):
        q = np.c_[X, np.ones(54)] @ P[n].T
        return np.linalg.norm(q[:, :2] / q[:, 2:] - c, axis=1).mean()
    obs = []
    for n in sorted(P):                          # a 9x6 board reads the same from both ends: keep the consistent order
        if obs:
            X = tri(obs[-3:] + [(n, found[n])]), tri(obs[-3:] + [(n, found[n][::-1])])
            e = [np.mean([err(m, x, c) for m, c in obs[-3:]]) for x in X]
            found[n] = found[n] if e[0] <= e[1] else found[n][::-1]
        obs.append((n, found[n]))
    X = tri(obs)
    e = np.array([err(n, X, c) for n, c in obs])
    board = BOARD.copy()
    s, R, t = umeyama(X, board)
    if (r["poses"][:, :3, 3] @ R.T * s + t)[:, 2].mean() < 0:
        board[:, 1] *= -1; s, R, t = umeyama(X, board)
    fit = 1e3 * (s * X @ R.T + t - board)
    poses = []
    for p in r["poses"]:
        q = np.eye(4); q[:3, :3] = R @ p[:3, :3]; q[:3, 3] = s * R @ p[:3, 3] + t; poses.append(q)
    poses = np.array(poses)
    print(f"board in {len(obs)} frames, reprojection {e.mean():.2f} px (max {e.max():.2f})")
    print("board fit error mm (x, y, z rms)", np.sqrt((fit ** 2).mean(0)).round(2), "max", np.abs(fit).max().round(2))
    print("camera heights", poses[:, 2, 3].min().round(3), poses[:, 2, 3].max().round(3))
    np.savez(CACHE + "/cameras.npz", K=K, frames=r["frames"], poses=poses, points=s * r["points"] @ R.T + t, colors=r["colors"], board=board)


if __name__ == "__main__":
    main()
