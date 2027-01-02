# build.py — every object in the desk video as closed solids, in metres. Sizes come from the maps, clicks and sparse points;
# anything I could not see is marked guess=True. World: z up from the desk top.
import numpy as np
from math import radians, cos, sin

CREAM, DARK, GREY = (226, 220, 205), (28, 29, 32), (120, 121, 124)
OBJECTS = {}                                 # name -> list of parts


def add(obj, V, F, color, T=None, mm=1.0, bake=True, guess=False, alpha=1.0, emit=False):
    V = np.asarray(V, float)
    if T is not None: V = V @ T[0].T + T[1]
    OBJECTS.setdefault(obj, []).append(dict(V=V, F=np.asarray(F, int), color=color, mm=mm, bake=bake, guess=guess, alpha=alpha, emit=emit))


def frame(x, y, z=0., yaw=0.):
    a = radians(yaw); return np.array([[cos(a), -sin(a), 0], [sin(a), cos(a), 0], [0, 0, 1.]]), np.array([x, y, z], float)
def axes(o, ex, ey):                         # a frame from an origin and two (roughly square) directions
    ex = np.array(ex, float); ex /= np.linalg.norm(ex); ey = np.array(ey, float); ey -= ex * (ex @ ey); ey /= np.linalg.norm(ey)
    return np.c_[ex, ey, np.cross(ex, ey)], np.array(o, float)
def within(T, o, R=np.eye(3)): return T[0] @ R, T[0] @ np.array(o, float) + T[1]
def rx(d): a = radians(d); return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def prism(outline, z0, z1):                  # closed solid from a convex outline
    o = np.asarray(outline, float)
    if np.sum(o[:, 0] * np.roll(o[:, 1], -1) - np.roll(o[:, 0], -1) * o[:, 1]) < 0: o = o[::-1]
    n = len(o); V = np.r_[np.c_[o, np.full(n, z0)], np.c_[o, np.full(n, z1)]]
    F = [(0, i + 1, i) for i in range(1, n - 1)] + [(n, n + i, n + i + 1) for i in range(1, n - 1)]
    for i in range(n): j = (i + 1) % n; F += [(i, j, n + j), (i, n + j, n + i)]
    return V, F
def rrect(x0, x1, y0, y1, r=0., k=5):
    if r <= 0: return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    return [(cx + r * cos(t), cy + r * sin(t)) for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180))
            for t in np.radians(np.linspace(a, a + 90, k))]
def box(x0, x1, y0, y1, z0, z1, r=0.): return prism(rrect(x0, x1, y0, y1, r), z0, z1)
def side(profile, y0, y1):                   # convex profile in x-z, pushed along y
    V, F = prism(profile, y0, y1); return V[:, [0, 2, 1]], np.array(F)[:, ::-1]
def lathe(profile, n=40):                    # profile of (radius, z); first and last radius 0 closes it
    P = np.array(profile, float); m = len(P); V, F = [], []; idx = []
    for r, z in P:
        if r == 0: idx.append([len(V)] * n); V.append((0, 0, z))
        else: idx.append(list(range(len(V), len(V) + n))); V += [(r * cos(t), r * sin(t), z) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    for a in range(m - 1):
        for i in range(n):
            j = (i + 1) % n; q = idx[a][i], idx[a][j], idx[a + 1][j], idx[a + 1][i]
            if q[0] != q[1]: F.append((q[0], q[1], q[2]))
            if q[2] != q[3]: F.append((q[0], q[2], q[3]))
    return np.array(V), F
def tube(points, r, n=10, steps=8, closed=False):   # round wire through the points
    P = np.array(points, float)
    if not closed:
        Q = np.r_[[2 * P[0] - P[1]], P, [2 * P[-1] - P[-2]]]; t = np.linspace(0, 1, steps, endpoint=False)[:, None]; C = []
        for a, b, c, d in zip(Q, Q[1:], Q[2:], Q[3:]): C.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
        P = np.r_[np.vstack(C), [P[-1]]] if steps > 1 else P
    m = len(P); D = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); D /= np.linalg.norm(D, axis=1)[:, None]
    up = np.array([0, 0, 1.]) if abs(D[0, 2]) < .9 else np.array([1., 0, 0]); u = np.cross(D[0], up); u /= np.linalg.norm(u); V = []
    for p, d in zip(P, D):
        u = u - d * (u @ d); u /= np.linalg.norm(u); w = np.cross(d, u)
        V += [p + r * (cos(t) * u + sin(t) * w) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)]
    F = []
    for a in range(m if closed else m - 1):
        for i in range(n):
            j = (i + 1) % n; b = (a + 1) % m; F += [(a * n + i, a * n + j, b * n + j), (a * n + i, b * n + j, b * n + i)]
    if not closed:
        V += [P[0], P[-1]]; c = m * n
        for i in range(n): j = (i + 1) % n; F += [(c, j, i), (c + 1, (m - 1) * n + i, (m - 1) * n + j)]
    return np.array(V), F


def spiral(obj, T, length, count, r=.0055, z=0., wire=.0009, color=DARK):
    a = np.linspace(0, 2 * np.pi, 14, endpoint=False)
    for x in np.linspace(-length / 2 + .008, length / 2 - .008, count):
        for dx in (-.0012, .0012): add(obj, *tube(np.c_[np.full(14, x + dx), r * np.cos(a), z + r * np.sin(a)], wire, 5, closed=True), color, T, bake=False)


def build():
    OBJECTS.clear()
    # ── desk: two corners seen, the far end never seen ──
    D0, D1 = np.array([.42, -.1225]), np.array([-.5655, .586]); v = D1 - D0; W = np.hypot(*v); v /= W; u = np.array([v[1], -v[0]]) * -1
    DT = axes((*D0, 0), (*u, 0), (*v, 0)); L = 2.4
    flip = DT[0][2, 2]                       # keep local z up
    S = lambda a, b: (a, b) if flip > 0 else (-b, -a)
    add("desk", *box(0, L, 0, W, *S(-.045, 0), .004), CREAM, DT, 1.2)
    for a, b in ((.03, .03), (.03, W - .09), (L - .09, .03), (L - .09, W - .09)):
        add("desk", *box(a, a + .06, b, b + .06, *S(-.709, -.045)), (205, 203, 196), DT, 4, guess=(b < 1 or a > 1))
    for b in (.05, W - .08): add("desk", *box(.09, L - .09, b, b + .03, *S(-.095, -.045)), (190, 188, 182), DT, 4, guess=True)
    # cable grommets
    for x, y in ((-.632, -.555), (-1.17, -1.345)): add("desk", *lathe([(0, 0), (.041, 0), (.04, .0015), (0, .0015)]), (128, 129, 128), frame(x, y, .0002), 1)
    # ── floor and the glass wall behind ──
    g0, g1 = np.array([-4.889, -.457]), np.array([-3.849, .954]); gd = (g1 - g0) / np.linalg.norm(g1 - g0); gn = np.array([gd[1], -gd[0]])
    GT = axes((*g0, -.71), (*gd, 0), (0, 0, 1))
    far = lambda a, b: g0 + gd * a + gn * b                                                 # a along the glass, b towards the desk
    sg = 1 if gn[0] > 0 else -1
    add("room", *prism([far(-3, 0), far(5, 0), far(5, sg * 7.5), far(-3, sg * 7.5)], -.73, -.71), (62, 64, 64), None, 8)
    add("room", *prism([far(-3, -sg * .02), far(5, -sg * .02), far(5, -sg * 4), far(-3, -sg * 4)], -.73, -.711), (122, 124, 62), None, 12)
    add("room", *prism([far(-3, -sg * .02), far(5, -sg * .02), far(5, sg * .03), far(-3, sg * .03)], -.711, -.64), DARK, None, 8, guess=True)
    add("room", *prism([far(x, y) for x, y in ((1.02, -.03), (1.08, -.03), (1.08, .03), (1.02, .03))], -.64, 1.4), DARK, None, 8, guess=True)
    # ── checkerboard sheet (true scale comes from it) ──
    add("checkerboard sheet", *box(-.105, .105, -.074, .074, .0003, .0009), (236, 234, 238), frame(.061, -.033), .25)
    # ── near notebook: pad, black cover, pages ──
    N = frame(.049, -.2675, 0, 25)
    add("notebook A5", *box(-.106, .113, -.077, .079, .0005, .0085, .004), (214, 207, 216), N, .5)
    add("notebook A5", *box(-.107, .114, -.078, .080, .0085, .0112, .004), DARK, N, .5)
    add("notebook A5", *box(-.108, .1075, -.0785, .0785, .0112, .0212, .004), (224, 216, 225), N, .3)
    spiral("notebook A5", within(N, (0, -.0805, .0118)), .208, 17, .011)
    # ── pen on it ──
    a, b = np.array([-.056, -.329, .0262]), np.array([.066, -.224, .0262]); ln = np.linalg.norm(b - a)
    PT = axes(a, (0, 0, 1), np.cross((b - a), (0, 0, 1))); R = np.c_[PT[0][:, 0], np.cross((b - a) / ln, PT[0][:, 0]), (b - a) / ln]; PT = (R, a)
    add("pen", *lathe([(0, 0), (.0008, .0), (.0012, .006), (.0042, .022), (0, .022)], 20), (170, 170, 172), PT, bake=False)
    add("pen", *lathe([(0, .022), (.0045, .022), (.0047, .10), (.0047, .135), (0, .135)], 20), DARK, PT, bake=False)
    add("pen", *lathe([(0, .135), (.0052, .135), (.0054, ln - .012), (0, ln - .012)], 20), (196, 194, 198), PT, bake=False)
    add("pen", *lathe([(0, ln - .012), (.0055, ln - .012), (.0055, ln), (0, ln)], 20), DARK, PT, bake=False)
    # ── MacBook Pro 13": published size, placed on its measured corners. local x = right-to-left, y = front-to-hinge ──
    FR, BR, BL = np.array([-.078, -.1]), np.array([-.259, .002]), np.array([-.406, -.257])
    ex = BL - BR; ex /= np.linalg.norm(ex); c = (FR + BR + BL + (FR + BL - BR)) / 4
    M = axes((*c, 0), (*-ex, 0), (*(BR - FR), 0)); w, d = .3041 / 2, .2124 / 2           # x now runs left to right for the typist
    add("laptop", *box(-w - .001, w + .001, -d - .001, d + .001, .001, .0055, .012), DARK, M, .8)
    add("laptop", *box(-w, w, -d, d, .0055, .0128, .011), (122, 122, 126), M, .3)
    well = (-.1365, .1365, d - .1235, d - .018); add("laptop", *box(*well, .0126, .0130, .002), (20, 20, 22), M, .3)
    p, q_, gap, kx, ky = .0188, .0180, .0026, -.1363, well[2] + .001
    rows = [(0, [1, 1, 1, 1.25, 5, 1.25, 1, 1, 1, 1]), (1, [1.25] + [1] * 11 + [2.25]), (2, [1.75] + [1] * 12 + [.75]), (3, [1.5] + [1] * 13), (4, [1] * 13 + [1.5]), (5, [1, 12.3, 1.2])]
    for r, ks in rows:
        x = kx; h = .010 if r == 5 else q_
        for k in ks:
            add("laptop", *box(x + gap / 2, x + k * p - gap / 2, ky + r * q_ + gap / 2, ky + r * q_ + h - gap / 2, .0130, .0136, .0015), (30, 30, 33), M, .3); x += k * p
    add("laptop", *box(-.067, .067, -d + .003, -d + .081, .0127, .0129, .003), (112, 110, 115), M, .3)
    H = within(M, (0, d - .002, .0120), rx(-27.5) @ rx(90))                                # lid: x across, y up the lid, z towards the typist
    add("laptop", *box(-w, w, .002, .206, -.0045, 0, .009), (118, 118, 122), H, .5)
    add("laptop", *box(-w + .003, w - .003, .004, .203, 0, .0005, .007), (14, 16, 26), H, .3, emit=True)
    add("laptop", *box(-.12, .12, -.004, .006, -.005, .001), DARK, H, 1)
    # ── bottle: lathe about its measured axis ──
    B = frame(-.410, .157); ribs = [(.0355 + .0016 * (k % 2), .030 + .0075 * k) for k in range(11)]
    add("bottle", *lathe([(0, .001), (.036, .001), (.038, .006), (.038, .024)] + ribs + [(.0365, .118), (.0365, .165), (.0345, .177), (.030, .183), (0, .183)]), (206, 210, 206), B, bake=False, alpha=.16)
    add("bottle", *lathe([(0, .008), (.0335, .008), (.0335, .104), (0, .104)]), (205, 212, 208), B, bake=False, alpha=.10)
    add("bottle", *lathe([(0, .179), (.0335, .179), (.0345, .183), (.0335, .188), (.0305, .189), (.0305, .212), (0, .212)]), (232, 231, 230), B, bake=False)
    lid = np.array([(.0325 * cos(t), .0325 * sin(t) + (.016 * max(0, sin(t)) ** 2)) for t in np.linspace(0, 2 * np.pi, 36, endpoint=False)])
    add("bottle", *prism(lid, .210, .222), (236, 235, 234), B, bake=False)
    add("bottle", *tube([(0, -.004, .222), (0, .006, .229), (0, .018, .230)], .0045, 10), (240, 240, 240), B, bake=False)
    add("bottle", *tube([(0, 0, .18), (.004, 0, .10), (.010, 0, .012)], .0045, 10), (225, 226, 222), B, bake=False)
    for az in (72, -107):                                                                 # printed logo bars, on the surface
        for z0, z1, a0, a1 in ((.120, .1265, -30, 30), (.129, .1355, -30, 12), (.129, .1355, 16, 30), (.138, .146, -28, -8), (.138, .146, 14, 26)):
            t = np.radians(np.linspace(a0, a1, 9) + az); o = np.r_[np.c_[.0372 * np.cos(t), .0372 * np.sin(t)], np.c_[.0366 * np.cos(t), .0366 * np.sin(t)][::-1]]
            n = 9; V = np.r_[np.c_[o, np.full(18, z0)], np.c_[o, np.full(18, z1)]]; F = []
            for i in range(8):
                q = (i, i + 1, 16 - i, 17 - i); F += [(q[0], q[2], q[1]), (q[0], q[3], q[2]), (q[0] + 18, q[1] + 18, q[2] + 18), (q[0] + 18, q[2] + 18, q[3] + 18)]
            for i in range(18): j = (i + 1) % 18; F += [(i, j, 18 + j), (i, 18 + j, 18 + i)]
            add("bottle", V, F, (30, 52, 128), B, bake=False)
    # ── A5 sign holder: clear foot and a leaning panel ──
    G = axes((-.585, .079, 0), (0, 1, 0), (-1, 0, 0)); G = (np.c_[[0, 1, 0], [-1, 0, 0], [0, 0, 1]].astype(float), np.array([-.585, .079, 0]))
    add("sign holder", *box(-.0745, .0745, -.069, 0, .0005, .003), (222, 220, 218), G, 1, bake=False, alpha=.35)
    add("sign holder", *box(-.0745, .0745, 0, .211, -.0015, .0015), (214, 205, 208), within(G, (0, 0, .002), rx(19) @ rx(90)), 1)
    # ── Dell monitor: lower edge measured, top half never in view ──
    a, b = np.array([-.519, -.056]), np.array([-.672, -.572]); q = (a + b) / 2; ex = (a - b) / np.linalg.norm(a - b)
    O = axes((*q, .174), (*ex, 0), (ex[1] * 1, -ex[0] * 1, 0)); nrm = np.array([-ex[1], ex[0]]); nrm = nrm if nrm[0] > 0 else -nrm     # faces +x
    O = (np.c_[[*-ex, 0], [0, 0, 1], np.cross([*-ex, 0], [0, 0, 1])], np.array([*q, .174]))
    if O[0][0, 2] < 0: O = (np.c_[[*ex, 0], [0, 0, 1], np.cross([*ex, 0], [0, 0, 1])], O[1])
    O = within(O, (0, 0, 0), rx(-3))
    add("monitor", *box(-.269, .269, 0, .322, -.016, -.003, .002), (30, 31, 34), O, 1.2)
    add("monitor", *box(-.269, .269, 0, .322, -.003, 0, .002), (24, 25, 28), O, .6, emit=True)
    C = frame(-.684, -.287, 0, np.degrees(np.arctan2(ex[1], ex[0])))
    sgn = 1 if (C[0] @ [0, 1, 0])[0] > 0 else -1                                          # local +y*sgn points to the screen side
    add("monitor", *box(-.0215, .0215, *sorted((0, -sgn * .035)), .010, .40, .006), (176, 177, 176), C, 1)
    add("monitor", *box(-.05, .05, *sorted((sgn * .0, sgn * .03)), .30, .38), (60, 61, 64), C, 3, guess=True)
    add("monitor", *box(-.17, .17, .05, .27, -.045, -.016, .02), (30, 31, 34), O, 2, guess=True)
    add("monitor", *prism([(-.645, -.163), (-.512, -.277), (-.622, -.441), (-.755, -.327)], .001, .009), (128, 129, 128), None, 1)
    # ── power hub set into the desk ──
    A, Bq, Cq = np.array([-.513, -.534]), np.array([-.36, -.311]), np.array([-.457, -.238]); HU = axes((*A, 0), (*(Bq - A), 0), (*(Cq - Bq), 0))
    add("power hub", *box(0, .270, 0, .121, .0003, .0025, .006), (136, 137, 139), HU, .6)
    add("power hub", *box(.012, .258, .010, .040, .0025, .003), (26, 26, 28), HU, .6)
    add("power hub", *box(.014, .256, .038, .112, .0025, .0185, .004), (140, 141, 143), HU, .4)
    add("power hub", *box(-.036, .036, -.026, .026, .0005, .006, .002), (30, 190, 50), frame(-.512, -.377, .0185, 2), .4)
    add("power hub", *tube([(-.545, -.372, .024), (-.566, -.365, .030), (-.578, -.372, .028), (-.566, -.382, .025), (-.547, -.380, .023)], .0025, 6), (40, 200, 60), bake=False)
    # ── yellow A4 notebook, phone, second A4 notebook with a loose sheet and a pen ──
    Y = frame(-.509, -.712, 0, -31)
    add("yellow notebook", *box(-.147, .147, -.103, .106, .0005, .0085, .004), (206, 200, 214), Y, .8)
    add("yellow notebook", *box(-.1485, .1485, -.105, .105, .0085, .0098, .005), (232, 226, 200), Y, .4)
    spiral("yellow notebook", within(Y, (0, -.103, .005)), .29, 20, .0055)
    add("phone", *box(-.0735, .0735, -.0358, .0358, .0005, .0092, .011), (24, 26, 30), frame(-.658, -.866, 0, -19), .5)
    Z = frame(-.423, -.987, 0, 15)
    add("white notebook", *box(-.1485, .1485, -.105, .105, .0005, .0128, .004), (222, 217, 226), Z, .5)
    spiral("white notebook", within(Z, (0, .104, .007)), .29, 20, .0075)
    add("white notebook", *box(-.105, .105, -.1485, .1485, .0128, .0134), (230, 226, 232), frame(-.478, -1.035, 0, 11), .5, guess=True)
    a, b = np.array([-.552, -.984, .0178]), np.array([-.424, -1.064, .0178]); e = (b - a) / np.linalg.norm(b - a); k = np.cross(e, [0, 0, 1]); PE = (np.c_[k, np.cross(e, k), e], a); ln = np.linalg.norm(b - a)
    add("white notebook", *lathe([(0, 0), (.0012, 0), (.0036, .018), (.0039, ln - .042), (0, ln - .042)], 12), (222, 216, 214), PE, bake=False)
    add("white notebook", *lathe([(0, ln - .042), (.0048, ln - .042), (.0044, ln), (0, ln)], 12), DARK, PE, bake=False)
    # ── external keyboard, full size (442 x 127 mm class), with its cable wrapped round it ──
    a, b = np.array([-.834, -1.183]), np.array([-.975, -.758]); ex = (b - a) / np.linalg.norm(b - a); E = axes((*((a + b) / 2), 0), (*ex, 0), (*np.array([-ex[1], ex[0]]), 0))
    V, F = side([(0, .001), (.127, .001), (.127, .024), (.040, .0195), (.006, .0125), (0, .010)], -.222, .222)
    V = np.c_[V[:, 1], V[:, 0], V[:, 2]]; F = np.array(F)[:, ::-1]; add("keyboard", V, F, (44, 47, 50), E, .7)
    K0 = lambda y: .0195 + (y - .040) * (.0045 / .087)
    rows = [(0, [1.25, 1.25, 1.25, 6.25, 1.25, 1.25, 1.25, 1.25]), (1, [1.25] + [1] * 11 + [2.75]), (2, [1.75] + [1] * 12 + [1.25]), (3, [1.5] + [1] * 12 + [1.5]), (4, [1] * 13 + [2]), (5, [1, -.6] + [1] * 4 + [-.3] + [1] * 4 + [-.3] + [1] * 4)]
    arrows = {0: [1, 1, 1], 1: [-1, 1], 3: [1, 1, 1], 4: [1, 1, 1], 5: [1, 1, 1]}
    for r in range(6):
        y = .0415 + r * .0137
        for x, ks in ((-.214, rows[r][1]), (.078, arrows.get(r, [])), (.139, [1, 1, 1, 1] if r < 5 else [])):
            for k in ks:
                if k > 0: add("keyboard", *box(x + .0012, x + k * .0188 - .0012, y + .0009, y + .0128, K0(y) - .001, K0(y) + .005, .0015), (30, 32, 35), E, .6)
                x += abs(k) * .0188
    for x in (-.03, .005, .05): add("keyboard", *tube([(x, -.002, .002), (x - .004, .001, .013), (x + .006, .05, .027), (x + .014, .10, .031), (x + .01, .133, .026), (x + .006, .131, .002)], .0018, 8), DARK, E, bake=False)
    # ── second laptop: 15" MacBook Pro size fits its measured corners ──
    a, b, c_ = np.array([-.411, -1.168]), np.array([-.620, -1.074]), np.array([-.778, -1.385]); ex = (b - c_) / np.linalg.norm(b - c_); ey = (b - a) / np.linalg.norm(b - a)
    Q = axes((*(b - ex * .1747 - ey * .1203), 0), (*ex, 0), (*ey, 0))
    add("second laptop", *box(-.1747, .1747, -.1203, .1203, .001, .0125, .010), (176, 176, 178), Q, .7)
    for r in range(6):
        for k in range(14): add("second laptop", *box(-.1345 + k * .0192, -.1345 + k * .0192 + .0166, -.004 + r * .0188, -.004 + r * .0188 + (.0166 if r < 5 else .009), .0124, .0132), (26, 26, 28), Q, .7)
    Hq = within(Q, (0, .118, .0125), rx(-24) @ rx(90))
    add("second laptop", *box(-.1747, .1747, .002, .238, -.006, 0, .009), (170, 170, 172), Hq, 1)
    add("second laptop", *box(-.171, .171, .006, .234, 0, .0006, .005), (38, 32, 30), Hq, .8, emit=True)
    # ── small things ──
    add("earbud case", *box(-.011, .011, -.022, .022, .001, .050, .010), (104, 142, 164), frame(-.632, -1.040, 0, -25), .6)
    add("cup", *lathe([(0, .001), (.032, .001), (.033, .005), (.033, .155), (0, .155)]), (222, 212, 178), frame(-.952, -1.374), bake=False, guess=True)
    add("set square", *prism([(-.712, -1.002), (-.658, -.905), (-.613, -.945)], .0005, .002), (216, 212, 200), bake=False, alpha=.45)
    e = np.array([.084, -.094]) / np.hypot(.084, .094); add("ruler", *box(0, .2, -.015, .015, .0005, .0022), (222, 222, 218), axes((-.311, -.333, 0), (*e, 0), (-e[1], e[0], 0)), bake=False, alpha=.25)
    # ── cables ──
    for pts in ([(-.53, -.09, .185), (-.565, -.13, .12), (-.600, -.180, .05), (-.588, -.170, .006), (-.556, -.128, .003), (-.526, -.070, .003), (-.537, -.036, .003), (-.580, -.029, .003), (-.64, -.02, .003), (-.72, -.02, .003)],
                [(-.512, -.262, .012), (-.560, -.198, .003), (-.600, -.175, .003), (-.66, -.172, .003), (-.717, -.166, .003), (-.78, -.14, .003)],
                [(-.632, -.548, .0), (-.645, -.525, .015), (-.672, -.490, .038), (-.700, -.462, .042), (-.765, -.425, .034), (-.817, -.388, .022), (-.835, -.31, .02), (-.90, -.22, .02)],
                [(-.390, -.268, .0095), (-.420, -.290, .012), (-.462, -.338, .034), (-.492, -.330, .075), (-.517, -.312, .100), (-.535, -.345, .080), (-.553, -.405, .045), (-.548, -.445, .019)],
                [(-.545, -.447, .020), (-.575, -.435, .035), (-.610, -.395, .022), (-.600, -.335, .012), (-.560, -.285, .010), (-.512, -.262, .012)]):
        add("cables", *tube(pts, .0021, 8), DARK, bake=False)
    # ── blue chair: seat and back seen, legs mostly not ──
    BLUE = (38, 62, 118)
    add("blue chair", *box(-.270, .165, .320, .700, -.285, -.245, .035), BLUE, None, 2)
    add("blue chair", *box(-.225, .225, 0, .38, -.02, .02, .03), BLUE, within((np.eye(3), np.zeros(3)), (-.100, .800, -.205), rx(-14) @ rx(90) @ np.diag([1., 1, 1])), 2)
    for s_, x in ((-1, -.285), (1, .175)):
        add("blue chair", *tube([(x, .33, -.71), (x, .30, -.30), (x, .32, -.268), (x, .66, -.262), (x, .74, -.235), (x, .815, -.15), (x, .85, -.02)], .009, 10), (112, 113, 116), bake=False, guess=True)
        add("blue chair", *tube([(x, .74, -.71), (x, .66, -.262)], .009, 10, 1), (112, 113, 116), bake=False, guess=True)
    # ── green chair, pushed up against the desk and mostly behind the person ──
    TEAL = (24, 84, 78); CH = axes((*(D0 + u * .69 - v * .085), 0), (*u, 0), (*-v, 0))
    add("green chair", *box(-.215, .215, -.38, .0, -.285, -.245, .03), TEAL, CH, 2, guess=True)
    add("green chair", *box(-.23, .23, 0, .33, -.02, .02, .05), TEAL, within(CH, (0, .0, -.185), rx(-14) @ rx(90)), 2)
    for x in (-.230, .230):
        add("green chair", *tube([(x, -.33, -.71), (x, -.37, -.30), (x, -.34, -.268), (x, -.03, -.262), (x, .02, -.20), (x, .03, -.06)], .009, 10), (112, 113, 116), CH, bake=False, guess=True)
        add("green chair", *tube([(x, .05, -.71), (x, -.03, -.262)], .009, 10, 1), (112, 113, 116), CH, bake=False, guess=True)
    return OBJECTS


if __name__ == "__main__":
    import trimesh
    for name, parts in build().items():
        ok = [trimesh.Trimesh(p["V"], p["F"], process=True) for p in parts]
        for m in ok:
            if m.volume < 0: pass
        print(f"{name:20} parts {len(parts):4} tris {sum(len(p['F']) for p in parts):6} closed {sum(m.is_watertight for m in ok)}/{len(ok)} inverted {sum(m.volume < 0 for m in ok)}")
