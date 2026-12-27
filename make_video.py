import os, sys
import numpy as np
import imageio.v2 as imageio
import imageio_ffmpeg
import subprocess
from PIL import Image, ImageDraw, ImageFont
from render import render_page, CFG, ROOT, W, H, TL, collect_sfx

FPS = 60
DUR_PER = 20.5
OUT_W, OUT_H = 2560, 1440

INTRO_SEC = 5.0
TITLE     = "XXXXXXXX"
SUBTITLE  = "by XXXX"
FOOTER    = "XXXXXXXX"

BGM_FILE  = "bgm/Horror - Scary Horror.mp3"
BGM_SEC   = 421.0 
BGM_VOL   = 2.0
SFX_VOL   = 2.5

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

def fit(img):
    return img.resize((OUT_W, OUT_H), Image.LANCZOS)

def get_arg(name, default=None):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default

def _font(size, bold=False):
    p = r"C:\Windows\Fonts\msyhbd.ttc" if bold else r"C:\Windows\Fonts\msyh.ttc"
    return ImageFont.truetype(p, size)

def _center(d, text, font, y, color):
    bb = d.textbbox((0, 0), text, font=font)
    d.text(((OUT_W - (bb[2] - bb[0])) // 2, y), text, font=font, fill=color)

def intro_frame(p):
    t = p * INTRO_SEC
    img = Image.new("RGB", (OUT_W, OUT_H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    a1 = np.clip((t - 0.5) / 1.0, 0, 1) * np.clip((INTRO_SEC - t) / 0.5, 0, 1)
    a2 = np.clip((t - 1.5) / 1.0, 0, 1) * np.clip((INTRO_SEC - t) / 0.5, 0, 1)
    def c(a, rgb):
        return tuple(int(v * a) for v in rgb)
    _center(d, TITLE,    _font(140, True), 470, c(a1, (255, 255, 255)))
    _center(d, SUBTITLE, _font(72),       690, c(a2, (205, 212, 232)))
    _center(d, FOOTER,   _font(56),       810, c(a2, (140, 148, 168)))
    return np.asarray(img)

def render_intro(writer):
    frames = int(FPS * INTRO_SEC)
    for fi in range(frames):
        writer.append_data(intro_frame(fi / max(1, frames - 1)))
    print(f"  done: 片头 ({frames} 帧)", flush=True)

def render_one(attr, total, writer, tag="", played=0):
    frames = int(FPS * DUR_PER)
    static_start = int(frames * TL["static_from"])
    cached = None
    for fi in range(frames):
        if fi >= static_start and cached is not None:
            writer.append_data(cached)
            continue
        p = fi / max(1, frames - 1)
        arr = np.asarray(fit(render_page(attr, total, progress=p, played=played).convert("RGB")))
        if fi == static_start:
            cached = arr
        writer.append_data(arr)
        if fi % 600 == 0:
            print(f"  frame {fi}/{frames}", flush=True)
    print(f"  done: {tag}{attr['name']}", flush=True)

def mix_audio(video_path, all_sfx, video_sec):
    ins, fl, lb = [], [], []
    for j, (t, p) in enumerate(all_sfx):
        ins += ["-i", p]
        ms = int(t * 1000)
        fl.append(f"[{j+1}:a]volume={SFX_VOL},adelay={ms}|{ms}[s{j}]")
        lb.append(f"[s{j}]")

    bgm_path = os.path.join(ROOT, BGM_FILE) if BGM_FILE else ""
    has_bgm = bool(bgm_path) and os.path.exists(bgm_path)

    if has_bgm:
        ins += ["-i", bgm_path]
        bi = len(all_sfx) + 1
        fade_out = max(0.0, BGM_SEC - 2.0)
        fl.append(f"[{bi}:a]volume={BGM_VOL},afade=t=in:st=0:d=1.5,"
                  f"afade=t=out:st={fade_out:.2f}:d=2[bg]")
        lb.append("[bg]")

    if not lb:
        print("无音轨，跳过混音")
        return video_path

    fc = ";".join(fl) + ";" + "".join(lb) + \
         f"amix=inputs={len(lb)}:duration=longest:normalize=0[a]"
    out = video_path[:-4] + "_final.mp4"
    cmd = [FFMPEG, "-y", "-i", video_path] + ins + \
          ["-filter_complex", fc, "-map", "0:v", "-map", "[a]",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", out]
    subprocess.run(cmd, check=True)
    print("Mixed:", out)
    return out

def main():
    attrs = sorted(CFG["attributes"], key=lambda a: a["index"], reverse=True)
    total = len(attrs)

    only_idx = get_arg("--index")
    out_name = get_arg("--out", "output.mp4")
    out_path = os.path.join(ROOT, out_name)

    video_sec = INTRO_SEC + total * DUR_PER
    bgm_path = os.path.join(ROOT, BGM_FILE) if BGM_FILE else ""
    has_bgm = bool(bgm_path) and os.path.exists(bgm_path)
    tail_sec = max(0.0, BGM_SEC - video_sec) if has_bgm else 0.0
    total_sec = video_sec + tail_sec

    print(f"正片 {video_sec:.1f}s | BGM {BGM_SEC:.1f}s | 尾部黑屏 {tail_sec:.1f}s | 总长 {total_sec:.1f}s")

    writer = imageio.get_writer(out_path, fps=FPS, codec="libx264",
                                bitrate="12M", pixelformat="yuv420p",
                                macro_block_size=1)

    all_sfx = []

    if only_idx:
        n = int(only_idx)
        a = next(x for x in attrs if x["index"] == n)
        print(f"[single] No.{n:02d} {a['name']}")
        render_one(a, total, writer, tag=f"No.{n:02d} ", played=0)
        for t, p in collect_sfx(DUR_PER):
            all_sfx.append((t, p))
    else:
        render_intro(writer)
        for i, a in enumerate(attrs, 1):
            print(f"[{i}/{total}] {a['name']}")
            render_one(a, total, writer, played=i - 1)
            off = INTRO_SEC + (i - 1) * DUR_PER
            for t, p in collect_sfx(DUR_PER):
                all_sfx.append((off + t, p))

        tail_frames = int(FPS * tail_sec)
        if tail_frames:
            black = np.zeros((OUT_H, OUT_W, 3), dtype=np.uint8)
            for _ in range(tail_frames):
                writer.append_data(black)
            print(f"  尾部黑屏 {tail_sec:.1f}s ({tail_frames} 帧)")

    writer.close()
    print("Done:", out_path)

    mix_audio(out_path, all_sfx, video_sec)

if __name__ == "__main__":
    main()