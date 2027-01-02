# export.py — write the scene as one .glb (Blender, three.js, any viewer) and as light files for the web page.
import json, shutil, sys
import trimesh
from PIL import Image
from scene import *
from bake import OUT
WEB = os.path.join(OUT, "web") if (os := __import__("os")) else None
LOOK = sorted(CAMS)[::8]
def face_seen(scene, V, F):                                        # for parts without a painted texture: did any sampled frame have a clear line to this face?
    c = V[F].mean(1); n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-15; hits = np.zeros(len(F), int)
    for f in LOOK:
        o = CAMS[f][:3, 3]; d = c - o; r = np.linalg.norm(d, axis=1); q, z = project(f, c); ok = (-(d * n).sum(1) / r > .1) & (z > 0) & (q[:, 0] > 0) & (q[:, 0] < 1920) & (q[:, 1] > 0) & (q[:, 1] < 1080)
        t = scene.cast(np.c_[np.broadcast_to(o, c.shape), d + n * .0005])["t_hit"]; hits += ok & (t * r > r - .004)
    return hits >= 1
def corner_normals(V, F, limit=.7):
    N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); A = N.copy(); N = N / (np.linalg.norm(N, axis=1)[:, None] + 1e-15); at = [[] for _ in V]
    for i, f in enumerate(F):
        for v in f: at[v].append(i)
    out = np.zeros((len(F), 3, 3))
    for i, f in enumerate(F):
        for k, v in enumerate(f): a = np.array(at[v]); a = a[N[a] @ N[i] > limit]; out[i, k] = A[a].sum(0)
    return out / (np.linalg.norm(out, axis=2, keepdims=True) + 1e-15)
if __name__ == "__main__":
    os.makedirs(WEB, exist_ok=True); objects = build.build(); glb = trimesh.Scene(); marked = trimesh.Scene(); scene = Scene(objects, skip=('bottle', 'ruler', 'set square'));  blob = bytearray(); info = []; seen_area = total = 0
    Y = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    for name, parts in objects.items():
        d = np.load(f"{OUT}/{name}.npz"); W, H = d["size"]; U = [np.zeros((len(p["F"]), 3, 2)) for p in parts]; i = 0
        while f"k{i}" in d: U[int(d[f"k{i}"])][d[f"g{i}"]] = d[f"t{i}"]; i += 1
        file = name.replace(" ", "-"); mask = cv2.imread(f"{OUT}/{name}_seen.png", 0)
        Image.open(f"{OUT}/{name}.png").convert("RGB").save(f"{WEB}/{file}.jpg", quality=86); Image.fromarray(mask).convert("1").save(f"{WEB}/{file}-seen.png", optimize=True)
        entry = dict(name=name, file=file, tris=int(sum(len(p["F"]) for p in parts)), parts=len(parts), groups=[]); os_, oa = 0, 0
        for clear in (False, True):
            pick = [k for k, p in enumerate(parts) if (p["alpha"] < 1) == clear]
            if not pick: continue
            P, N, T, L, E, S = [], [], [], [], [], []
            for k in pick:
                p = parts[k]; V, F = p["V"], p["F"]; n = corner_normals(V, F); P.append(V[F].reshape(-1, 3)); N.append(n.reshape(-1, 3)); T.append(U[k].reshape(-1, 2) / [W, H])
                L.append(np.ones(len(F) * 3) if p["bake"] else (.55 + .45 * np.clip(n.reshape(-1, 3) @ np.array([.25, .2, .95]), -.6, 1))); E.append(np.full(len(F) * 3, p["alpha"]))
                a = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1) / 2; c = np.clip(U[k].mean(1), 0, [W - 1, H - 1]).astype(int)
                # seen share, sampled over every face
                r = np.random.default_rng(0).dirichlet([1, 1, 1], 24); q = np.einsum("sk,fkd->fsd", r, U[k]); q = np.clip(q, 0, [W - 1, H - 1]).astype(int); s = (mask[q[..., 1], q[..., 0]] > 0).mean(1); fs = np.ones(len(F)) if p["bake"] else (0. if p["guess"] else 1.) * face_seen(scene, V, F); s = s if p["bake"] else fs; S.append(np.repeat(fs, 3)); os_ += (a * s).sum(); oa += a.sum()
            P, N, T, L, E, S = map(np.concatenate, (P, N, T, L, E, S)); key = np.round(np.c_[P * 1e5, N * 100, T * 1e5, L * 100, E * 100, S]).astype(np.int64); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
            P, N, T, L, E, S = P[first], N[first], T[first], L[first], E[first], S[first]
            g = dict(clear=clear, n=len(P), i=len(inv), at=len(blob))
            blob += np.c_[P, T, L, E, N, S].astype("<f4").tobytes() + inv.astype("<u4").tobytes(); entry["groups"].append(g)
            im = Image.open(f"{WEB}/{file}.jpg"); alpha = float(E.mean()) if clear else 1
            tint = np.asarray(Image.open(f"{WEB}/{file}.jpg")).astype(float); tint[mask == 0] = tint[mask == 0] * .35 + np.array([255, 84, 54]) * .65; Image.fromarray(tint.astype(np.uint8)).save(f"{OUT}/tint.jpg", quality=86); im2 = Image.open(f"{OUT}/tint.jpg"); im2.load()
            for sc, pic in ((glb, im), (marked, im2)):
                mat = trimesh.visual.material.PBRMaterial(name=name + (" clear" if clear else ""), baseColorTexture=pic, baseColorFactor=[1., 1, 1, alpha], metallicFactor=0., roughnessFactor=.3 if clear else .8, alphaMode="BLEND" if clear else "OPAQUE", doubleSided=False)
                m = trimesh.Trimesh(P @ Y.T, inv.reshape(-1, 3), vertex_normals=N @ Y.T, process=False, visual=trimesh.visual.TextureVisuals(uv=T * [1, -1] + [0, 1], material=mat)); sc.add_geometry(m, node_name=name + (" (clear)" if clear else ""), geom_name=name + (" (clear)" if clear else ""))
        V = np.vstack([p["V"] for p in parts]); entry.update(seen=float(os_ / oa), lo=V.min(0).round(4).tolist(), hi=V.max(0).round(4).tolist()); info.append(entry)
        if name != "room": seen_area += os_; total += oa
        print(f"{name:20} seen {100 * os_ / oa:.0f}% of its surface")
    print("all objects without the room: seen", 100 * seen_area / total)
    for n in (100, 200, 300, 400, 500): cv2.imwrite(f"{WEB}/frame-{n}.jpg", cv2.resize(cv2.imread(frame_path(n))[12:1068, 14:1906], None, fx=.8, fy=.8, interpolation=cv2.INTER_AREA), [1, 84])
    poses = [dict(n=int(n), m=np.round(CAMS[n], 5).tolist()) for n in sorted(CAMS)]
    json.dump(dict(objects=info, K=[K[0, 0], K[1, 1], K[0, 2], K[1, 2]], poses=poses, seen=seen_area / total), open(WEB + "/scene.json", "w")); open(WEB + "/scene.bin", "wb").write(blob)
    glb.export(OUT + "/desk-scene.glb"); marked.export(OUT + "/desk-scene-guesses-marked.glb")
