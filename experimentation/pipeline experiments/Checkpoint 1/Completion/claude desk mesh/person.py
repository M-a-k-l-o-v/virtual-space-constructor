# person.py — find the person in a frame by colour (skin, and the large dark shirt), so they are never painted onto the scene.
import cv2, numpy as np
def person_mask(im):
    s = cv2.resize(im, (960, 540), interpolation=cv2.INTER_AREA); y, cr, cb = [c.astype(int) for c in cv2.split(cv2.cvtColor(s, cv2.COLOR_BGR2YCrCb))]
    skin = ((y > 70) & (cr > 143) & (cb < 122) & (cr - cb > 28)).astype(np.uint8)
    shirt = ((y < 75) & (cr > 129) & (cr - cb > 1) & (cr < 150)).astype(np.uint8); out = np.zeros_like(skin)
    for m, least in ((skin, 900), (cv2.morphologyEx(shirt, cv2.MORPH_OPEN, np.ones((7, 7))), 2500)):
        n, lab, st, _ = cv2.connectedComponentsWithStats(m)
        for i in range(1, n):
            if st[i, 4] > least and (m is skin or st[i, 0] < 25): out[lab == i] = 1
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, np.ones((15, 15)))
    return cv2.resize(cv2.dilate(out, np.ones((13, 13))), (1920, 1080), interpolation=cv2.INTER_NEAREST).astype(bool)
if __name__ == "__main__":
    from align import CACHE, frame_path
    t = []
    for n in (0, 150, 215, 300, 420, 565): im = cv2.imread(frame_path(n)); im[person_mask(im)] = (255, 0, 255); t.append(cv2.resize(im, (640, 360)))
    cv2.imwrite(CACHE + "/person mask.png", np.vstack([np.hstack(t[:3]), np.hstack(t[3:])]))
