"""실제 화물 격자 좌표(Motherlode, 게임 파일 기준)로 ship_art.js 의 cargo 와 L 을 다시 만든다.

1. Motherlode 선체 모델(.glb)을 측면으로 그려 실루엣을 만들고, 앱이 쓰는 공식 측면 렌더(ships/*_side.webp)의
   실루엣에 크기와 위치를 맞춘다 (겹침 비율이 가장 큰 배율과 이동).
2. 그 변환으로 격자 상자(m 단위)를 공식 렌더 좌표(외곽 상자 비율, 기수 왼쪽)로 옮긴다.
3. 옆에서 같은 자리에 겹치는 격자는 하나로 묶어 n(좌우 겹침 수)으로, 일부만 겹치면 behind 로 표시.
4. 묶음 이름은 게임 데이터의 격자 이름(LABELS)으로 붙인다.

입력: reference/orthographic/cargo_grids/motherlode_grids.json, .../models/<className>.glb (git 에 안 올림)
사용: python3 motherlode_grids.py <프로젝트 폴더> [확인용 그림 폴더]
"""
import json, re, sys, struct
from pathlib import Path
import cv2
import numpy as np

NAMES = {  # Motherlode 함선 이름 → 앱 함선 이름
    'Ironclad': 'Drake Ironclad', 'Ironclad Assault': 'Drake Ironclad Assault', 'Caterpillar': 'Drake Caterpillar',
    'Cutlass Black': 'Drake Cutlass Black', 'Cutter': 'Drake Cutter', 'Hull C': 'MISC Hull C', 'Hull B': 'MISC Hull B',
    'Starlancer MAX': 'MISC Starlancer MAX', 'Freelancer MAX': 'MISC Freelancer MAX', 'Hull A': 'MISC Hull A',
    'C2 Hercules': 'Crusader C2 Hercules', 'M2 Hercules': 'Crusader M2 Hercules', 'A2 Hercules': 'Crusader A2 Hercules',
    'C1 Spirit': 'Crusader C1 Spirit', 'Galaxy': 'RSI Galaxy', 'Hermes': 'RSI Hermes',
    'Constellation Mk IV Taurus': 'RSI Constellation Taurus', 'Zeus Mk II CL': 'RSI Zeus Mk II CL', 'Railen': 'Gatac Railen',
    'Liberator': 'Anvil Liberator', 'RAFT': 'Argo RAFT', 'Carrack': 'Anvil Carrack',
}
CELL = 1.25
# (함선, 격자 이름 꼬리) → 화면 라벨. 꼬리 = 격자 이름에서 CargoGrid_/CargoInventory_ 뒤
LABELS = {
    ('A2 Hercules', 'Small_A2'): 'Cargo Bay', ('C1 Spirit', ''): 'Cargo Bay',
    ('C2 Hercules', 'Large_C2'): 'Main Hold', ('C2 Hercules', 'Small_C2'): 'Forward Hold',
    ('M2 Hercules', 'Large_M2'): 'Main Hold', ('M2 Hercules', 'Small_M2'): 'Forward Hold',
    ('Carrack', 'Large'): 'Cargo Hold', ('Carrack', 'Medium'): 'Cargo Hold',
    ('Caterpillar', 'Nose'): 'Nose', ('Caterpillar', 'Nose_Access'): 'Nose',
    ('Constellation Mk IV Taurus', 'Main'): 'Main Hold', ('Constellation Mk IV Taurus', 'Tail'): 'Tail Locker',
    ('Cutlass Black', 'Main'): 'Main Bay', ('Cutlass Black', 'Rear'): 'Rear Bay', ('Cutter', '4SCU'): 'Cargo',
    ('Freelancer MAX', 'MAX_Rear'): 'Rear Hold', ('Freelancer MAX', 'Mid'): 'Mid Lockers',
    ('Galaxy', ''): 'Lockers', ('Galaxy', 'CargoLift'): 'Cargo Lift', ('Galaxy', 'Cargo_Module'): 'Cargo Module',
    ('Hermes', 'Main'): 'Cargo Deck', ('Hull A', ''): 'Cargo Pod', ('Hull B', ''): 'Cargo Racks',
    ('Hull C', ''): 'Spine Arms', ('Hull C', 'Outer'): 'Outer Arms',
    ('Ironclad', 'Hold'): 'Rear Hold', ('Ironclad', 'Hold_Center'): 'Front Hold',
    ('Ironclad', 'SecureHold'): 'Secure Lockers', ('Ironclad', 'SecureHold_Center'): 'Secure Lockers',
    ('Ironclad Assault', 'Hold_Center'): 'Main Hold',
    ('Liberator', 'Garage_A'): 'Garage A', ('Liberator', 'Garage_B'): 'Garage B', ('Liberator', 'Hangar'): 'Hangar',
    ('RAFT', 'IC_192'): 'Container Rack', ('Starlancer MAX', 'Max_Template'): 'Main Hold', ('Starlancer MAX', 'Template'): 'Side Bays',
    ('Zeus Mk II CL', 'Cargo_Main'): 'Center Hold', ('Zeus Mk II CL', 'Cargo_Left'): 'Side Lockers', ('Zeus Mk II CL', 'Cargo_Right'): 'Side Lockers',
}


def label(ship, grid, modules):
    tail = re.split(r'Cargo(?:Grid|Inventory)_?', grid['name'], flags=re.I)[-1]
    if ship == 'Caterpillar' and tail.startswith('Module'):
        # 모듈 4칸: 앞뒤 위치가 가장 가까운 본 격자의 모듈 번호 (기수 쪽이 1)
        y = grid['transform'][7]
        return f"Module {1 + min(range(len(modules)), key=lambda i: abs(modules[i] - y))}"
    return LABELS.get((ship, tail), 'Cargo')
# 공식 렌더와 모델 자세가 달라 맞출 수 없는 함선: 예전 cargo 를 그대로 둠 (Railen 은 공식 렌더가 날개를 접은 자세)
SKIP = {'Railen'}


def load_glb(path):
    b = path.read_bytes(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); off = 20 + L + 8
    P, I, base = [], [], 0
    for m in j['meshes']:
        for p in m['primitives']:
            a = j['accessors'][p['attributes']['POSITION']]; bv = j['bufferViews'][a['bufferView']]
            v = np.frombuffer(b, np.float32, a['count'] * 3, off + bv.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3)
            ai = j['accessors'][p['indices']]; bi = j['bufferViews'][ai['bufferView']]
            dt = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32}[ai['componentType']]
            ix = np.frombuffer(b, dt, ai['count'], off + bi.get('byteOffset', 0) + ai.get('byteOffset', 0)).astype(np.int64)
            P.append(v); I.append(ix + base); base += len(v)
    V = np.vstack(P).astype(np.float64)
    return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1), np.concatenate(I).reshape(-1, 3)   # 게임 좌표: x 좌우, y 앞뒤(+기수), z 위


def official_mask(path):
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if img.shape[2] == 4:
        m = (img[:, :, 3] > 20).astype(np.uint8) * 255
    else:
        _, m = cv2.threshold(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), 6, 255, cv2.THRESH_BINARY)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cs = [c for c in cs if cv2.contourArea(c) > 60]
    filled = np.zeros_like(m); cv2.drawContours(filled, cs, -1, 255, -1)
    x, y, w, h = cv2.boundingRect(np.vstack(cs))
    k = 1000 / w   # trace_lines.py 와 같은 기준: 외곽 상자 폭 1000
    crop = filled[y:y + h, x:x + w]
    return cv2.resize(crop, (1000, max(1, round(h * k))), interpolation=cv2.INTER_NEAREST)


def side_mask(G, F, p):
    """기수 왼쪽 측면 실루엣. 픽셀 = ((ymax - y) * p, (zmax - z) * p)."""
    ymax, zmax = G[:, 1].max(), G[:, 2].max()
    W = int((ymax - G[:, 1].min()) * p) + 2; H = int((zmax - G[:, 2].min()) * p) + 2
    m = np.zeros((H, W), np.uint8)
    pts = np.stack([(ymax - G[:, 1]) * p, (zmax - G[:, 2]) * p], 1).astype(np.int32)
    for f in F: cv2.fillConvexPoly(m, pts[f], 255)
    return m, ymax, zmax


def fit(off, G, F):
    """공식 실루엣에 Motherlode 실루엣을 맞추는 배율 s(공식 단위 / m)와 이동(tx, ty)."""
    Lm = G[:, 1].max() - G[:, 1].min()
    best = (-1, None)
    pad = 60
    big = cv2.copyMakeBorder(off, pad, pad, pad, pad, cv2.BORDER_CONSTANT, 0).astype(np.float32) / 255
    p0 = 1000 / Lm * 2.2
    hi, ymax, zmax = side_mask(G, F, p0)   # 한 번만 크게 그리고 배율마다 줄여 씀
    for f in np.linspace(0.90, 1.10, 41):
        s = 1000 / Lm * f
        m = cv2.resize(hi, (max(1, round(hi.shape[1] * s / p0)), max(1, round(hi.shape[0] * s / p0))), interpolation=cv2.INTER_AREA)
        m = ((m > 127) * 255).astype(np.uint8)
        if m.shape[0] >= big.shape[0] or m.shape[1] >= big.shape[1]: continue
        t = m.astype(np.float32) / 255
        r = cv2.matchTemplate(big, t, cv2.TM_CCORR)
        _, _, _, loc = cv2.minMaxLoc(r)
        tx, ty = loc[0] - pad, loc[1] - pad
        # 겹침 비율 (IoU)
        a = np.zeros_like(big); a[loc[1]:loc[1] + t.shape[0], loc[0]:loc[0] + t.shape[1]] = t
        inter = (a * big).sum(); iou = inter / (a.sum() + big.sum() - inter)
        if iou > best[0]: best = (iou, (s, tx, ty, ymax, zmax))
    return best


def main(root, check_dir=None):
    root = Path(root); ref = root / 'reference/orthographic/cargo_grids'
    ml = json.loads((ref / 'motherlode_grids.json').read_text())
    renders = dict(re.findall(r'"([^"]+)":\s*\{\s*src:\s*"([^"]+)"', (root / 'ship_renders.js').read_text()))
    src = (root / 'ship_art.js').read_text(encoding='utf-8')
    head, body = src[:src.index('window.SHIP_ART')], src[src.index('{', src.index('window.SHIP_ART')):src.rindex('}') + 1]
    art = json.loads(body)
    lines = json.loads(re.search(r'window\.SHIP_LINES\s*=\s*(\{.*\});', (root / 'ship_lines.js').read_text(), re.S).group(1))
    for s in ml:
        name = NAMES.get(s['name'])
        if not name or name not in renders or name not in lines or s['name'] in SKIP: print('skip', s['name']); continue
        a = art.setdefault(name, {})
        H = lines[name]['h']
        off = official_mask(root / renders[name])
        G, F = load_glb(ref / 'models' / f"{s['className']}.glb")
        iou, (sc, tx, ty, ymax, zmax) = fit(off, G, F)
        L = round(1000 / sc, 2)
        rects = []
        modules = sorted((g['transform'][7] for g in s['grids'] if re.search(r'_Module$', g['name'])), reverse=True)
        for g in s['grids']:
            T = np.array(g['transform']).reshape(3, 4); R, t = T[:, :3], T[:, 3]; sz = np.array(g['size']) * CELL
            c = np.array([[p, q, r] for p in (-sz[0] / 2, sz[0] / 2) for q in (-sz[1] / 2, sz[1] / 2) for r in (0, sz[2])]) @ R.T + t
            lo, hi = c.min(0), c.max(0)
            x0 = (ymax - hi[1]) * sc + tx; x1 = (ymax - lo[1]) * sc + tx      # 공식 좌표 (기수 왼쪽)
            yt = (zmax - hi[2]) * sc + ty; yb = (zmax - lo[2]) * sc + ty
            rects.append({'x0': x0, 'x1': x1, 'yt': yt, 'yb': yb, 'scu': g['scu'], 'l': hi[1] - lo[1], 'h': hi[2] - lo[2], 'lat': (lo[0] + hi[0]) / 2, 'g': label(s['name'], g, modules)})
        # 같은 자리끼리 묶기 (옆에서 보면 완전히 겹침)
        merged = {}
        for r in rects:
            k = (r['g'],) + tuple(round(v, 0) for v in (r['x0'], r['x1'], r['yt'], r['yb']))
            m = merged.get(k)
            if m: m['n'] += 1; m['scu'] += r['scu']
            else: merged[k] = dict(r, n=1)
        ms = sorted(merged.values(), key=lambda r: -(r['x1'] - r['x0']) * (r['yb'] - r['yt']))
        drawn, cargo = [], []
        for r in ms:
            area = (r['x1'] - r['x0']) * (r['yb'] - r['yt'])
            cover = max([max(0, min(r['x1'], d['x1']) - max(r['x0'], d['x0'])) * max(0, min(r['yb'], d['yb']) - max(r['yt'], d['yt'])) for d in drawn] or [0])
            behind = cover > 0.3 * area
            b = {'g': r['g'], 'scu': r['scu'], 'l': round(r['l'], 2), 'h': round(r['h'], 2),
                 'x': round(r['x0'] / 1000, 4), 'yb': round(r['yb'] / H, 4), 'n': r['n']}
            if behind: b['behind'] = True
            else: drawn.append(r)
            cargo.append(b)
        a['cargo'] = cargo; a['L'] = L
        print(f"{name:26s} IoU {iou:.2f}  L {L:6.1f} m  grids {len(s['grids']):2d} -> {len(cargo):2d}  scu {sum(b['scu'] for b in cargo)}")
        if check_dir:
            img = cv2.cvtColor(off, cv2.COLOR_GRAY2BGR) // 3
            m, _, _ = side_mask(G, F, sc)
            ov = np.zeros_like(off); h0, w0 = m.shape
            ys, xs = max(0, ty), max(0, tx)
            sub = m[ys - ty:ys - ty + off.shape[0] - ys, xs - tx:xs - tx + off.shape[1] - xs]
            ov[ys:ys + sub.shape[0], xs:xs + sub.shape[1]] = sub
            img[ov > 0] = (img[ov > 0] * 0.5 + np.array([120, 60, 20])).astype(np.uint8)
            for r in rects:
                cv2.rectangle(img, (int(r['x0']), int(r['yt'])), (int(r['x1']), int(r['yb'])), (60, 190, 255), 1)
            cv2.putText(img, f"{name} IoU {iou:.2f}", (6, 18), 0, 0.55, (255, 255, 255), 1)
            cv2.imwrite(str(Path(check_dir) / f"{name.replace(' ', '_')}.png"), img)
    head = head.replace('cargo = 실제 화물 격자(Star Citizen Wiki API) 측면 배치', 'cargo = 실제 화물 격자(게임 파일 좌표, Motherlode) 측면 배치')
    (root / 'ship_art.js').write_text(head + 'window.SHIP_ART = ' + json.dumps(art, separators=(',', ':'), ensure_ascii=False) + ';\n', encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
