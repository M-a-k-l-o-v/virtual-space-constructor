# sweep.py — find how high a flat surface sits: try many heights, keep the one where the frames agree best.
import warnings
from align import *
warnings.simplefilter("ignore")
K, CAMS = load()
def stack(z, c, yaw, w, h, mm, frames):
    """frames flattened onto a w x h metre patch centred at c, turned by yaw degrees, at height z"""
    a = np.radians(yaw); ex, ey = np.array([np.cos(a), np.sin(a)]), np.array([-np.sin(a), np.cos(a)])
    W, H = int(w*1000/mm), int(h*1000/mm); o = np.array(c) - ex*w/2 + ey*h/2; out = []
    for n in frames:
        G = np.array([[*(ex*mm/1000), 0, 0], [*(-ey*mm/1000), 0, 0], [*o, z, 1]]).T
        M = K @ np.linalg.inv(CAMS[n])[:3] @ G
        im = cv2.warpPerspective(IM[n], np.linalg.inv(M), (W, H), flags=cv2.INTER_LINEAR).astype(np.float32)
        im[(im.sum(2) == 0)] = np.nan; out.append(im)
    return np.array(out)
IM = {n: cv2.imread(frame_path(n)) for n in sorted(CAMS)[::6]}
FR = list(IM)
def height(c, yaw, w, h, zs, mm=1.5):
    s = []
    for z in zs:
        t = stack(z, c, yaw, w, h, mm, FR); g = np.nanmean(t, 3) ; g -= np.nanmedian(g, (1, 2), keepdims=True)
        s.append(np.nanmean(np.nanmedian(np.abs(g - np.nanmedian(g, 0)), 0)))
    return np.array(s)
if __name__ == "__main__":
    S = CACHE + "/"
    zs = np.arange(-.006, .046, .002)
    for name, c, yaw, w, h in [("board",(.06,-.03),0,.14,.09),("notebook",(.045,-.27),28,.16,.12),("yellow notebook",(-.48,-.68),-30,.24,.16),
                               ("phone",(-.66,-.85),-22,.11,.05),("second notebook",(-.43,-.98),12,.2,.15),("keyboard",(-1.02,-.98),-67,.3,.08),
                               ("laptop deck",(-.16,-.05),61,.16,.14),("hub",(-.55,-.42),60,.2,.06)]:
        s = height(c, yaw, w, h, zs); print(f"{name:16} best z = {1000*zs[s.argmin()]:.0f} mm", s.round(1)[::3])
    def save(name, z, c, yaw, w, h, mm):
        cv2.imwrite(S+name+".png", np.nan_to_num(np.nanmedian(stack(z,c,yaw,w,h,mm,FR),0)).astype(np.uint8))
    save("floor", -.72, (-.2,.1), 0, 3.4, 3.0, 3)
    K_=None
