"""공식 측면 렌더(ships/*.webp) → LCARS 함선 도식용 선 그림 (ship_lines.js).

렌더는 검은 배경의 정측면이라 실루엣과 패널 경계를 바로 뽑을 수 있다.
좌표는 함선 외곽 상자 기준 폭 1000으로 맞추고, 원본처럼 기수는 왼쪽(앱에서 좌우 반전).
사용: python3 trace_lines.py <프로젝트 폴더>
"""
import json, re, sys
from pathlib import Path
import cv2
import numpy as np

def trace(path, max_details=150):
    img = cv2.imread(str(path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    _, m = cv2.threshold(gray, 6, 255, cv2.THRESH_BINARY)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c for c in cs if cv2.contourArea(c) > 60]
    filled = np.zeros_like(m); cv2.drawContours(filled, cs, -1, 255, -1)
    x, y, w, h = cv2.boundingRect(np.vstack(cs))
    k = 1000 / w
    def path_of(c, closed):
        pts = [(int(round((px - x) * k)), int(round((py - y) * k))) for px, py in c.reshape(-1, 2)]
        out = [pts[0]]
        for p in pts[1:]:
            if p != out[-1]: out.append(p)
        return 'M' + ' L'.join(f'{a},{b}' for a, b in out) + (' Z' if closed else '')
    outline = [path_of(cv2.approxPolyDP(c, 1.2, True), True) for c in cs if cv2.contourArea(c) > 400]
    # 패널선: 셰이딩 경계 중 함선 안쪽의 뚜렷한 선만
    edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 40, 110)
    edges = cv2.bitwise_and(edges, cv2.erode(filled, np.ones((5, 5), np.uint8)))
    es, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    es = sorted((c for c in es if cv2.arcLength(c, False) > 50), key=lambda c: -cv2.arcLength(c, False))[:max_details]
    details = [path_of(cv2.approxPolyDP(c, 2.0, False), False) for c in es]
    return {'w': 1000, 'h': int(round(h * k)), 'outline': outline, 'details': details}

def main(root):
    root = Path(root)
    src = (root / 'ship_renders.js').read_text(encoding='utf-8')
    ships = re.findall(r'"([^"]+)":\s*\{\s*src:\s*"([^"]+)"', src)
    out = {}
    for name, rel in ships:
        out[name] = trace(root / rel)
        print(f"{name}: outline {len(out[name]['outline'])}, details {len(out[name]['details'])}, h {out[name]['h']}")
    js = ('// 자동 생성 (tools/ship_lines/trace_lines.py): 공식 RSI 홀로뷰어 모델 측면 렌더에서 뽑은 선 그림.\n'
          '// 좌표는 외곽 상자 폭 1000 기준, 기수가 왼쪽. 함선 디자인 © Cloud Imperium Games.\n'
          'window.SHIP_LINES = ' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n')
    (root / 'ship_lines.js').write_text(js, encoding='utf-8')
    print('bytes', len(js))

if __name__ == '__main__':
    main(sys.argv[1])
