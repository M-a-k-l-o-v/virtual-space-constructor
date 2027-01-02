# bake.py — paint the meshes with real video pixels and record, texel by texel, whether the camera ever saw that spot.
# seen   = at least 2 chosen frames had a clear line of sight to it (person, other objects and grazing angles excluded)
# guessed = everything else: filled from the colours around it, or from the colour I picked for that part
import sys, json, time
from concurrent.futures import ThreadPoolExecutor
from scene import *
from person import person_mask
from align import CACHE
import os
OUT = os.path.join(CACHE, "model")


def charts(p):
    V, F = p["V"], p["F"]; N = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-15
    edge = {}
    for i, f in enumerate(F):
        for a, b in ((0, 1), (1, 2), (2, 0)): edge.setdefault((min(f[a], f[b]), max(f[a], f[b])), []).append(i)
    nb = [[] for _ in F]
    for e in edge.values():
        for i in e:
            for j in e:
                if i != j: nb[i].append(j)
    A = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); left = np.ones(len(F), bool)
    for seed in np.argsort(-A):
        if not left[seed]: continue
        group, todo = [], [seed]; left[seed] = False
        while todo:
            i = todo.pop(); group.append(i)
            for j in nb[i]:
                if left[j] and N[j] @ N[seed] > .6: left[j] = False; todo.append(j)
        n = N[seed]; u = np.cross([0, 0, 1.], n) if abs(n[2]) < .9 else np.array([1., 0, 0]); 
        # line the chart up with its longest edge, so rectangles pack tightly
        e = V[F[seed]] - np.roll(V[F[seed]], 1, 0); e = e[np.argsort(np.linalg.norm(e, axis=1))[1]] if len(group) > 1 else e[0]
        u = e - n * (e @ n); u /= np.linalg.norm(u); w = np.cross(n, u); q = V[F[group]]
        yield np.array(group), np.stack([q @ u, q @ w], -1), n


def unwrap(parts):
    todo = []
    for k, p in enumerate(parts):
        if not p["bake"]: todo.append((k, None, None, 4, 4)); continue
        for g, uv, n in charts(p):
            uv = (uv - uv.reshape(-1, 2).min(0)) * 1000 / p["mm"]; w, h = np.ceil(uv.reshape(-1, 2).max(0)).astype(int) + 5
            if h > w: uv = np.stack([uv[..., 1], uv[..., 0]], -1); w, h = h, w
            todo.append((k, g, uv + 2, w, h))
    order = sorted(range(len(todo)), key=lambda i: -todo[i][4]); area = sum(t[3] * t[4] for t in todo)
    W = max(int(np.sqrt(area) * 1.1), max(t[3] for t in todo)) + 2; x = y = row = 0; at = {}
    for i in order:
        w, h = todo[i][3:]
        if x + w > W: x, y, row = 0, y + row, 0
        at[i] = (x, y); x += w; row = max(row, h)
    return todo, at, W, y + row


ARM = np.array([(-.47, -.33), (-.2, -.27), (-.06, -.40), (.03, -.56), (.03, -.66), (-.01, -.74), (-.06, -.80), (-.31, -.95), (-.31, -.74), (-.36, -.62), (-.45, -.47)], np.float32)
PAD = None; WIDE = {}
def cv2_inside(poly, q):
    x, y = q.T; c = np.zeros(len(q), bool)
    for (x0, y0), (x1, y1) in zip(poly, np.roll(poly, -1, 0)): c ^= ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / (y1 - y0 + 1e-12) + x0)
    return c


def bilinear(im, q):
    i = np.floor(q).astype(int); f = (q - i).astype(np.float32); g = lambda dy, dx: im[i[:, 1] + dy, i[:, 0] + dx].astype(np.float32)
    a, b = f[:, :1], f[:, 1:]; return g(0, 0) * (1 - a) * (1 - b) + g(0, 1) * a * (1 - b) + g(1, 0) * (1 - a) * b + g(1, 1) * a * b


def bake_object(name, parts, frames, scene):
    todo, at, W, H = unwrap(parts); pos = np.zeros((H, W, 3), np.float32); nor = np.zeros((H, W, 3), np.float32); own = np.full((H, W), -1, np.int32); chart = np.full((H, W), -1, np.int32)
    out = []
    for i, (k, g, uv, w, h) in enumerate(todo):
        p = parts[k]; x0, y0 = at[i]; V, F = p["V"], p["F"]
        if g is None:
            own[y0:y0 + 4, x0:x0 + 4] = k; chart[y0:y0 + 4, x0:x0 + 4] = i; out.append((k, np.arange(len(F)), np.full((len(F), 3, 2), [x0 + 2., y0 + 2.]))); continue
        uv = uv + [x0, y0]; out.append((k, g, uv)); own[y0:y0 + h, x0:x0 + w] = k; chart[y0:y0 + h, x0:x0 + w] = i
        # position of every texel: from its triangle, extended a little past the border so edges don't bleed
        best = np.full((h, w), -1e9, np.float32); gx, gy = np.meshgrid(np.arange(w) + .5 + x0, np.arange(h) + .5 + y0)
        for f, t in zip(g, uv):
            lo = np.maximum(np.floor(t.min(0)).astype(int) - 2 - [x0, y0], 0); hi = np.ceil(t.max(0)).astype(int) + 3 - [x0, y0]; s = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
            d = (t[1, 0] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (t[1, 1] - t[0, 1])
            if abs(d) < 1e-9: continue
            b = ((gx[s] - t[0, 0]) * (t[2, 1] - t[0, 1]) - (t[2, 0] - t[0, 0]) * (gy[s] - t[0, 1])) / d; c = ((t[1, 0] - t[0, 0]) * (gy[s] - t[0, 1]) - (gx[s] - t[0, 0]) * (t[1, 1] - t[0, 1])) / d
            inside = np.minimum(np.minimum(b, c), 1 - b - c); m = inside > best[s]; best[s][m] = inside[m]; a = 1 - b - c
            tri = V[F[f]]; n = np.cross(tri[1] - tri[0], tri[2] - tri[0]); P = a[..., None] * tri[0] + b[..., None] * tri[1] + c[..., None] * tri[2]
            pos[y0:y0 + h, x0:x0 + w][s][m] = P[m]; nor[y0:y0 + h, x0:x0 + w][s][m] = n / np.linalg.norm(n)
    use = np.array([p["bake"] for p in parts])[own] & (own >= 0) & (np.abs(nor).sum(-1) > 0); P, N = pos[use], nor[use]; T = len(P)
    keep = 9; C = np.zeros((T, keep, 3), np.uint8); S = np.full((T, keep), -1., np.float32); count = np.zeros(T, np.uint8)
    for n in frames:
        im, bad, edge = IMG[n]; o = CAMS[n][:3, 3]; px, z = project(n, P); d = P - o; r = np.linalg.norm(d, axis=1); cosv = -(d * N).sum(1) / r
        ok = (z > .1) & (px[:, 0] > 14) & (px[:, 0] < 1905) & (px[:, 1] > 10) & (px[:, 1] < 1068) & (cosv > .12); j = np.flatnonzero(ok)
        if not len(j): continue
        ix = np.rint(px[j]).astype(int); j = j[~bad[ix[:, 1], ix[:, 0]]]
        hit = scene.cast(np.c_[np.broadcast_to(o, (len(j), 3)), d[j] + N[j] * .0006])["t_hit"]; j = j[hit * r[j] > r[j] - .0025]
        if not len(j): continue
        q = px[j].astype(np.float32); col = bilinear(im, q)
        ix = np.rint(q).astype(int); w = cosv[j] / r[j] * SHARP[n]; w = np.where(edge[ix[:, 1], ix[:, 0]], w * .02, w).astype(np.float32)
        near = edge[ix[:, 1], ix[:, 0]] if name != 'desk' else WIDE[n][ix[:, 1], ix[:, 0]]; count[j[~near] if name == 'desk' else j] += 1; slot = S[j].argmin(1); better = w > S[j, slot]; C[j[better], slot[better]] = col[better]; S[j[better], slot[better]] = w[better]
    # middle value of the best views; a view next to an object border only counts when nothing better exists
    top = S.max(1, keepdims=True); good = S > top * .55; val = np.where(good[..., None], C, np.nan).astype(np.float32)
    import warnings; warnings.simplefilter("ignore"); col = np.nan_to_num(np.nanmedian(val, 1)); seen = count >= 2
    if name == "desk":                                                # the arm's soft shadow is not part of the desk: drop it and fill from around
        seen &= ~((N[:, 2] > .9) & (cv2_inside(ARM, P[:, :2])))
        seen &= ~((N[:, 2] > .9) & (own[use] == 0) & ((col.mean(1) < 125) | (col[:, 2] - col[:, 0] > 55)))          # shirt or skin that slipped past the person mask
    if name == "room": seen &= ~((col[:, 2] - col[:, 1] > 5) | ((P[:, 0] > -2.6) & (P[:, 1] < -.9)))
    if name == "laptop":
        R, o = build.axes((-.2475, -.1285, 0), (.494, .870, 0), (-.871, .491, 0)); L = (P - o) @ R; seen &= ~((own[use] == 1) | (own[use] == PAD)) | (L[:, 0] > .062) | (N[:, 2] < .9) | (L[:, 1] > -.019)
    tex = np.zeros((H, W, 3), np.float32); know = np.zeros((H, W), bool); tex[use] = col; know[use] = seen
    palm = None
    if name == "laptop":
        m = seen & (own[use] == 1) & (N[:, 2] > .9) & (L[:, 0] > .075) & (L[:, 0] < .13) & (L[:, 1] < -.03) & (L[:, 1] > -.09); palm = np.median(col[m], 0)
    shade = np.ones((H, W), np.float32); shade[use] = .80 + .20 * np.clip(N[:, 2], -1, 1)
    part_seen = {}
    for k, p in enumerate(parts):
        m = own == k; u = m & use; part_seen[k] = float(know[u].mean()) if u.any() else None
        base = np.array(p["color"][::-1], np.float32)
        if u.any():
            f = know & m
            if f.sum() > .04 * u.sum(): base = np.median(tex[f], 0)
        tex[m & ~know] = (base * shade[..., None])[m & ~know]
    ys, xs = np.nonzero(own >= 0)
    for i, (k, g, uv, w, h) in enumerate(todo):                       # fill small gaps from the same chart, smoothly
        if g is None: continue
        x0, y0 = at[i]; s = np.s_[y0:y0 + h, x0:x0 + w]; kn = know[s].astype(np.float32)
        if not .04 < kn.mean() < .999: continue
        acc = np.zeros((h, w, 3), np.float32); wt = np.zeros((h, w, 1), np.float32); a = tex[s] * kn[..., None]; level = 1.
        for sg in (2, 6, 18, 54):
            b = cv2.GaussianBlur(a, (0, 0), sg, borderType=cv2.BORDER_CONSTANT); v = cv2.GaussianBlur(kn, (0, 0), sg, borderType=cv2.BORDER_CONSTANT)[..., None]; level *= .05; acc += b * level; wt += v * level
        fill = np.where(wt > 1e-9, acc / np.maximum(wt, 1e-9), tex[s]); tex[s] = np.where(know[s][..., None], tex[s], fill)
    if palm is not None:                                              # the palm rest and trackpad under the hand: one plain colour, marked as guessed
        m = ((own[use] == 1) | (own[use] == PAD)) & (N[:, 2] > .9) & (L[:, 0] < .062) & (L[:, 1] < -.019); q = tex[use]; q[m] = np.where((own[use][m] == PAD)[:, None], palm * .95, palm); tex[use] = q
    return np.clip(tex, 0, 255).astype(np.uint8), know, use, own, out, part_seen, (W, H)


def load_frame(n):
    im = cv2.imread(frame_path(n)); g = np.pad(ID[n], 1, mode="edge")
    e = ((g[1:-1, 1:-1] != g[:-2, 1:-1]) | (g[1:-1, 1:-1] != g[2:, 1:-1]) | (g[1:-1, 1:-1] != g[1:-1, :-2]) | (g[1:-1, 1:-1] != g[1:-1, 2:])).astype(np.uint8)
    e = cv2.resize(cv2.dilate(e, np.ones((7, 7))), (1920, 1080), interpolation=cv2.INTER_NEAREST).astype(bool)
    WIDE[n] = cv2.dilate(e.astype(np.uint8), np.ones((25, 25))).astype(bool)          # the desk shows through between objects: keep well clear of their borders
    return im, person_mask(im), e


if __name__ == "__main__":
    from PIL import Image
    t0 = time.time(); os.makedirs(OUT, exist_ok=True); objects = build.build(); PAD = max(k for k, p in enumerate(objects['laptop']) if tuple(p['color']) == (112, 110, 115)); scene = Scene(objects); frames = sorted(CAMS)
    sharp = {n: cv2.Laplacian(cv2.resize(cv2.imread(frame_path(n), 0), None, fx=.5, fy=.5), cv2.CV_32F).var() for n in frames}
    HOLD = {100, 200, 300, 400, 500}                                 # never used for colour: kept back to test the result
    frames = [n for n in frames if n not in HOLD]; pick = [max(frames[i:i + 4], key=sharp.get) for i in range(0, len(frames), 4)]; SHARP = {n: sharp[n] ** .5 for n in pick}
    lut = np.array([NAMES.index(p[0]) for p in scene.part] + [-1]); ID = {n: lut[np.minimum(scene.cast(scene.rays(n, .5))["geometry_ids"].astype(np.int64), len(scene.part))] for n in pick}
    with ThreadPoolExecutor(6) as pool: IMG = dict(zip(pick, pool.map(load_frame, pick)))
    print("frames", pick, round(time.time() - t0, 1), "s", flush=True)
    only = sys.argv[1:] or NAMES; stats = {}
    def run(name):
        tex, know, use, own, uv, ps, size = bake_object(name, objects[name], pick, scene)
        cv2.imwrite(f"{OUT}/{name}.png", tex); cv2.imwrite(f"{OUT}/{name}_seen.png", (know | ~use & ~np.isin(own, [k for k, p in enumerate(objects[name]) if p['guess']])).astype(np.uint8) * 255)
        np.savez(f"{OUT}/{name}.npz", size=size, **{f"k{i}": k for i, (k, g, t) in enumerate(uv)}, **{f"g{i}": g for i, (k, g, t) in enumerate(uv)}, **{f"t{i}": t for i, (k, g, t) in enumerate(uv)})
        print(f"{name:20} {size} seen {100 * know[use].mean() if use.any() else 0:.0f}%  {time.time() - t0:.0f} s", flush=True)
    with ThreadPoolExecutor(3) as pool: list(pool.map(run, only))
