# geo.py — small helpers: pixel -> point on a horizontal plane, and 3D point from clicks in several frames.
from align import *
K, CAMS = load()
def ray(n, p):
    d = CAMS[n][:3, :3] @ np.linalg.inv(K) @ [*p, 1]; return CAMS[n][:3, 3], d / np.linalg.norm(d)
def ground(n, p, z=0.0):
    o, d = ray(n, p); return o + d * (z - o[2]) / d[2]
def project(n, X):
    X = np.atleast_2d(X); q = (np.c_[X, np.ones(len(X))] @ np.linalg.inv(CAMS[n])[:3].T) @ K.T; return q[:, :2] / q[:, 2:], q[:, 2]
def tri(obs):
    A = b = 0
    for n, p in obs.items():
        o, d = ray(n, p); M = np.eye(3) - np.outer(d, d); A = A + M; b = b + M @ o
    X = np.linalg.solve(A, b); return X, np.array([np.linalg.norm(project(n, X)[0][0] - p) for n, p in obs.items()])
