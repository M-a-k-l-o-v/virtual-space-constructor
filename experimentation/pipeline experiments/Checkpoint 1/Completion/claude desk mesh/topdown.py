# topdown.py — flatten all frames onto a horizontal plane at a chosen height and take the median: a to-scale map of it.
import sys, cv2, numpy as np
from align import *
def topdown(z, x0, x1, y0, y1, mm, step=5, res=None):
    K, cams = load(); W, H = int((x1-x0)*1000/mm), int((y1-y0)*1000/mm)
    stack = []
    for n in sorted(cams)[::step]:
        P = K @ np.linalg.inv(cams[n])[:3]
        G = np.array([[mm/1000, 0, x0], [0, -mm/1000, y1], [0, 0, z], [0, 0, 1]])   # map pixel -> world
        M = P @ G
        im = cv2.warpPerspective(cv2.imread(frame_path(n)), np.linalg.inv(M), (W, H), flags=cv2.INTER_AREA, borderValue=(0,0,0)).astype(np.float32)
        u, v = np.meshgrid(np.arange(W), np.arange(H)); w = M[2,0]*u + M[2,1]*v + M[2,2]
        im[(w <= 0) | (im.sum(2) == 0)] = np.nan; stack.append(im)
    with np.errstate(all="ignore"): import warnings; warnings.simplefilter("ignore"); m = np.nanmedian(np.array(stack), 0)
    return np.nan_to_num(m).astype(np.uint8)
def grid(im, x0, y1, mm, every=.1):
    im = im.copy(); H, W = im.shape[:2]
    for k in range(-40, 41):
        c = (0,0,255) if k == 0 else (255,120,0)
        u, v = int((k*every-x0)*1000/mm), int((y1-k*every)*1000/mm)
        if 0<=u<W: cv2.line(im,(u,0),(u,H),c,1); cv2.putText(im,f"{k*every:.2f}",(u+2,12),0,.4,(0,0,255),1)
        if 0<=v<H: cv2.line(im,(0,v),(W,v),c,1); cv2.putText(im,f"{k*every:.2f}",(2,v-2),0,.4,(0,0,255),1)
    return im
if __name__ == "__main__":
    a = [float(v) for v in sys.argv[2:8]]
    im = topdown(*a); cv2.imwrite(sys.argv[1], grid(im, a[1], a[4], a[5], float(sys.argv[8]) if len(sys.argv) > 8 else .1))
