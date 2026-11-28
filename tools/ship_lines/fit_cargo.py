"""화물 격자 블록이 함선 실루엣 밖으로 나가지 않게 위치를 맞춘다 (ship_art.js 의 cargo[].x / yb 갱신).

공식 측면 렌더(ships/*.webp)에서 trace_lines.py 와 같은 방식으로 실루엣과 외곽 상자를 구하고,
각 블록을 실제 크기(1 SCU = 1.25 m, 선체 길이 L 기준)로 놓아 본다. 실루엣 밖으로 나가면
원래 자리에서 가장 가까운, 선체 안에 다 들어가고 다른 블록과 겹치지 않는 자리로 옮긴다.
사용: python3 fit_cargo.py <프로젝트 폴더>
"""
import json, re, sys
from pathlib import Path
import cv2
import numpy as np

INSIDE_OK = 0.97   # 이 비율 이상 실루엣 안이면 통과
MARGIN_PX = 1       # 외곽선에서 살짝 띄우기

def silhouette(path):
    img = cv2.imread(str(path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, m = cv2.threshold(gray, 6, 255, cv2.THRESH_BINARY)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c for c in cs if cv2.contourArea(c) > 60]
    filled = np.zeros_like(m)
    cv2.drawContours(filled, cs, -1, 255, -1)
    x, y, w, h = cv2.boundingRect(np.vstack(cs))
    crop = filled[y:y + h, x:x + w]
    crop = cv2.erode(crop, np.ones((2 * MARGIN_PX + 1, 2 * MARGIN_PX + 1), np.uint8))
    return (crop > 0).astype(np.uint8)

def fit_ship(mask, L, blocks):
    H, W = mask.shape
    ii = cv2.integral(mask)
    ppm = W / L
    rects = []
    for b in blocks:
        bw, bh = max(1, round(b['l'] * ppm)), max(1, round(b['h'] * ppm))
        rects.append([round(b['x'] * W), round(b['yb'] * H) - bh, bw, bh])
    def inside(x0, y0, bw, bh):
        if x0 < 0 or y0 < 0 or x0 + bw > W or y0 + bh > H: return -1
        return (ii[y0 + bh, x0 + bw] - ii[y0, x0 + bw] - ii[y0 + bh, x0] + ii[y0, x0]) / (bw * bh)
    def overlap(k, x0, y0, bw, bh):
        for j, (x, y, w, h) in enumerate(rects):
            if j == k or blocks[j].get('behind'): continue
            ox = min(x0 + bw, x + w) - max(x0, x); oy = min(y0 + bh, y + h) - max(y0, y)
            if ox > 1 and oy > 1: return True
        return False
    report = []
    for k, b in enumerate(blocks):
        x0, y0, bw, bh = rects[k]
        if b.get('behind'):   # 옆에서 보면 다른 칸 뒤에 겹치는 칸: 그대로 둠
            continue
        before = inside(x0, y0, bw, bh)
        if before >= INSIDE_OK:
            report.append((b['g'], round(before, 3), round(before, 3))); continue
        # 원래 자리 근처(가로 ±6%, 세로 ±35%)에서만 찾음: 세로 이동을 더 선호
        rx, ry = int(W * 0.06), int(H * 0.35)
        step = max(1, min(bw, bh) // 8)
        best, best_key = None, None
        for dy in range(-ry, ry + 1, step):
            for dx in range(-rx, rx + 1, step):
                ins = inside(x0 + dx, y0 + dy, bw, bh)
                if ins < 0 or overlap(k, x0 + dx, y0 + dy, bw, bh): continue
                ok = ins >= INSIDE_OK
                key = (0 if ok else 1, -ins if not ok else 0, (dx * 2.5) ** 2 + dy ** 2)
                if best_key is None or key < best_key: best, best_key = (x0 + dx, y0 + dy), key
        if best and inside(*best, bw, bh) > before:
            rects[k][0], rects[k][1] = best
        x0, y0 = rects[k][0], rects[k][1]
        b['x'] = round(x0 / W, 4)
        b['yb'] = round((y0 + bh) / H, 4)
        report.append((b['g'], round(before, 3), round(inside(x0, y0, bw, bh), 3)))
    return report

def main(root):
    root = Path(root)
    renders = dict(re.findall(r'"([^"]+)":\s*\{\s*src:\s*"([^"]+)"', (root / 'ship_renders.js').read_text(encoding='utf-8')))
    p = root / 'ship_art.js'
    head, data = p.read_text(encoding='utf-8').split('window.SHIP_ART = ', 1)
    art = json.loads(data.rstrip().rstrip(';'))
    for name, e in art.items():
        if not e.get('cargo') or name not in renders: continue
        mask = silhouette(root / renders[name])
        rep = fit_ship(mask, e['L'], e['cargo'])
        moved = [f"{g} {a}->{b}" for g, a, b in rep if a < INSIDE_OK]
        print(f"{name}: {'ok' if not moved else '; '.join(moved)}")
    p.write_text(head + 'window.SHIP_ART = ' + json.dumps(art, separators=(',', ':'), ensure_ascii=False) + ';\n', encoding='utf-8')

if __name__ == '__main__':
    main(sys.argv[1])
