# -*- coding: utf-8 -*-
import os, sys
from PIL import Image

OUT_SIZE  = 1080
PAD_RATIO = 0.08

def process(src):
    im = Image.open(src).convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if not bbox:
        print(f"  跳过（全透明）: {os.path.basename(src)}")
        return False

    core = im.crop(bbox)
    cw, ch = core.size
    inner = int(OUT_SIZE * (1 - PAD_RATIO * 2))
    scale = inner / max(cw, ch)
    scale = min(scale, 1.0)
    nw, nh = max(1, round(cw * scale)), max(1, round(ch * scale))
    core = core.resize((nw, nh), Image.LANCZOS)

    canvas = Image.new("RGBA", (OUT_SIZE, OUT_SIZE), (0, 0, 0, 0))
    canvas.alpha_composite(core, ((OUT_SIZE - nw) // 2, (OUT_SIZE - nh) // 2))
    canvas.save(src)
    return True

def main():
    folder = r"C:/Users/Lenovo/Documents/编程/SeerVideo/logos/installed"
    if len(sys.argv) >= 2:
        folder = sys.argv[1]

    files = [f for f in os.listdir(folder) if f.lower().endswith(".png")]
    if not files:
        print("文件夹内没有 PNG")
        return

    ok = 0
    for f in files:
        src = os.path.join(folder, f)
        if process(src):
            ok += 1
            print(f"  OK: {f}")
    print(f"\n完成 {ok}/{len(files)}")

if __name__ == "__main__":
    main()