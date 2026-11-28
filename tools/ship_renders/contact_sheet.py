"""blender -b --factory-startup -P contact_sheet.py -- renders_dir out.png [start] [count]
Grid of thumbnails (4 cols, 480x135 cells) in filename order; prints the order."""
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst = os.path.abspath(argv[0]), os.path.abspath(argv[1])
start = int(argv[2]) if len(argv) > 2 else 0
count = int(argv[3]) if len(argv) > 3 else 40
files = sorted(f for f in os.listdir(src) if f.endswith("_side.png"))[start:start + count]
COLS, CW, CH, PAD = 4, 480, 135, 6
rows = (len(files) + COLS - 1) // COLS
W, H = COLS * CW, rows * CH
sheet = np.zeros((H, W, 4), dtype=np.float32)
sheet[..., 3] = 1
sheet[..., :3] = 0.12  # dark grey cell gaps so black renders show borders
for n, f in enumerate(files):
    img = bpy.data.images.load(os.path.join(src, f))
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)  # bottom-up
    s = min((CW - PAD) / w, (CH - PAD) / h)
    tw, th = max(1, int(w * s)), max(1, int(h * s))
    ys = (np.arange(th) / s).astype(int).clip(0, h - 1)
    xs = (np.arange(tw) / s).astype(int).clip(0, w - 1)
    thumb = px[ys][:, xs]
    r, c = divmod(n, COLS)
    y0 = H - (r + 1) * CH + (CH - th) // 2
    x0 = c * CW + (CW - tw) // 2
    cy = H - (r + 1) * CH
    sheet[cy:cy + CH - PAD, c * CW:(c + 1) * CW - PAD, :3] = 0
    sheet[y0:y0 + th, x0:x0 + tw] = thumb
    bpy.data.images.remove(img)
    print(f"SHEET {start + n:3d} r{r} c{c} {f}")
out = bpy.data.images.new("sheet", W, H)
out.pixels = sheet.ravel()
out.filepath_raw = os.path.abspath(dst)
out.file_format = "PNG"
out.save()
