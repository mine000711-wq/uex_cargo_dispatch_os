"""앱에 쓰는 함선 렌더(ships/*.webp)와 ship_renders.js 를 다시 만든다.

먼저 batch.py 로 models/*.ctm 을 받아 둔 뒤 실행:  python3 make_web_renders.py
함선 목록은 아래 APP_SHIPS (HTML 의 SHIP_GROUPS 이름 -> batch.py 파일명) 를 고치면 된다.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
from batch import BLENDER, RENDER  # noqa: E402

APP_SHIPS = [
    ("Drake Ironclad", "drake_ironclad"), ("Drake Ironclad Assault", "drake_ironclad_assault"),
    ("Drake Caterpillar", "drake_caterpillar"), ("Drake Cutlass Black", "drake_cutlass_black"),
    ("Drake Cutter", "drake_cutter"), ("MISC Hull C", "misc_hull_c"), ("MISC Hull B", "misc_hull_b"),
    ("MISC Starlancer MAX", "misc_starlancer_max"), ("MISC Freelancer MAX", "misc_freelancer_max"),
    ("MISC Hull A", "misc_hull_a"), ("Crusader C2 Hercules", "crusader_c2_hercules"),
    ("Crusader M2 Hercules", "crusader_m2_hercules"), ("Crusader A2 Hercules", "crusader_a2_hercules"),
    ("Crusader C1 Spirit", "crusader_c1_spirit"), ("RSI Galaxy", "rsi_galaxy"), ("RSI Hermes", "rsi_hermes"),
    ("RSI Constellation Taurus", "rsi_constellation_mk_iv_taurus"), ("RSI Zeus Mk II CL", "rsi_zeus_mk_ii_cl"),
    ("Gatac Railen", "gatac_railen"), ("Anvil Liberator", "anvil_liberator"), ("Argo RAFT", "argo_raft"),
    ("Anvil Carrack", "anvil_carrack"),
]


def main():
    out_dir = os.path.join(REPO, "ships")
    os.makedirs(out_dir, exist_ok=True)
    lines = []
    for name, f in APP_SHIPS:
        ctm = os.path.join(HERE, "models", f + ".ctm")
        if not os.path.exists(ctm):
            print("missing model (run batch.py first):", f)
            continue
        dst = os.path.join(out_dir, f + "_side.webp")
        p = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", RENDER, "--", ctm, dst, "-1", "0.01", "1600"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        line = next((l for l in p.stdout.splitlines() if l.startswith("RENDERED")), None)
        if not line:
            print("render failed:", f)
            continue
        w, h = map(int, line.split()[2].split("x"))
        lines.append(f'  "{name}": {{ src: "ships/{f}_side.webp", a: {w / h:.4f} }},')
        print("ok", name)
    js = ["// 공식 RSI 홀로뷰어 3D 모델(.ctm)을 Blender로 좌현 정투영 렌더 (src = 이미지, a = 가로/세로 비율). 함선 디자인 © Cloud Imperium Games.",
          "// tools/ship_renders/make_web_renders.py 로 생성", "window.SHIP_RENDERS = {", *lines, "};", ""]
    open(os.path.join(REPO, "ship_renders.js"), "w", encoding="utf-8").write("\n".join(js))


if __name__ == "__main__":
    main()
