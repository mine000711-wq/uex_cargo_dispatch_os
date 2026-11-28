"""Download holoviewer CTMs listed in urls.txt and render port-side views.

urls.txt lines: "<ship_matrix_id>|<ctm url or NONE>"
"""
import json
import os
import re
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = HERE  # models/, renders/, ship_matrix.json, report.tsv live next to this script (gitignored)
if os.environ.get("BLENDER"):
    BLENDER = os.environ["BLENDER"]
elif sys.platform == "darwin":
    BLENDER = "/Applications/Blender.app/Contents/MacOS/Blender"
elif sys.platform == "win32":
    BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
else:
    BLENDER = "blender"
RENDER = os.path.join(HERE, "render_side.py")
MATRIX_URL = "https://robertsspaceindustries.com/ship-matrix/index"
MFR = {"RSI": "rsi", "DRAK": "drake", "MISC": "misc", "CRUS": "crusader", "AEGS": "aegis",
       "ANVL": "anvil", "ORIG": "origin", "ARGO": "argo", "CNOU": "cnou", "BANU": "banu",
       "ESPR": "esperia", "KRIG": "kruger", "GAMA": "gatac", "GREY": "greycat",
       "TMBL": "tumbril", "MRAI": "mirai", "AOPOA": "aopoa", "XIAN": "aopoa", "VNCL": "vanduul"}

_mpath = os.path.join(ROOT, "ship_matrix.json")
if not os.path.exists(_mpath):
    with urllib.request.urlopen(urllib.request.Request(MATRIX_URL, headers={"User-Agent": "Mozilla/5.0"}), timeout=120) as r:
        open(_mpath, "wb").write(r.read())
matrix = {int(s["id"]): s for s in json.load(open(_mpath, encoding="utf-8"))["data"]}


def fname(s):
    code = s["manufacturer"]["code"]
    m = MFR.get(code, code.lower())
    n = s["name"].strip().lower()
    n = n.replace("w/", "with ")
    n = re.sub(r"[^a-z0-9]+", "_", n.encode("ascii", "ignore").decode() or n).strip("_")
    if n.startswith(m + "_"):
        n = n[len(m) + 1:]
    return f"{m}_{n}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    rows = [l.strip().split("|", 1) for l in open(os.path.join(ROOT, "urls.txt"), encoding="utf-8") if l.strip()]
    if "--only" in sys.argv:  # e.g. --only 274,41  (ship_matrix ids)
        keep = set(sys.argv[sys.argv.index("--only") + 1].split(","))
        rows = [r for r in rows if r[0] in keep]
    os.makedirs(os.path.join(ROOT, "models"), exist_ok=True)
    os.makedirs(os.path.join(ROOT, "renders"), exist_ok=True)
    report = []
    for sid, url in rows:
        s = matrix[int(sid)]
        name = fname(s)
        full = f'{s["manufacturer"]["name"]} {s["name"].strip()}'
        if url == "NONE" or not url:
            report.append((name, full, "no-model", ""))
            continue
        url = url.split(",")[0]
        if url.startswith("/"):
            url = "https://robertsspaceindustries.com" + url
        ctm = os.path.join(ROOT, "models", name + ".ctm")
        png = os.path.join(ROOT, "renders", name + "_side.png")
        try:
            if not os.path.exists(ctm):
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=120) as r, open(ctm + ".part", "wb") as o:
                    o.write(r.read())
                os.replace(ctm + ".part", ctm)
            if os.path.exists(png) and "--force" not in sys.argv:
                report.append((name, full, "ok", "cached"))
                continue
            p = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", RENDER, "--", ctm, png, "-1"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
            line = next((l for l in p.stdout.splitlines() if l.startswith("RENDERED")), None)
            if line and os.path.exists(png):
                report.append((name, full, "ok", line.split(" ", 2)[2]))
            else:
                tail = (p.stdout + p.stderr).strip().splitlines()[-3:]
                report.append((name, full, "render-failed", " / ".join(tail)))
        except Exception as e:  # noqa: BLE001
            report.append((name, full, "error", str(e)))
        print(*report[-1], sep=" | ", flush=True)
    with open(os.path.join(ROOT, "report.tsv"), "w", encoding="utf-8") as f:
        f.write("file\tship\tstatus\tinfo\n")
        for r in report:
            f.write("\t".join(r) + "\n")
    print("DONE", sum(r[2] == "ok" for r in report), "ok of", len(report))


if __name__ == "__main__":
    main()
