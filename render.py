import json, os, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(ROOT, "data.json"), encoding="utf-8"))
M, T = CFG["meta"], CFG["theme"]
W, H = M["width"], M["height"]

SFX_ENABLED = True

SFX_MAP = {"tag": "Modern cinematic whoosh 2.mp3",}

SFX_DIR = os.path.join(ROOT, "sfx")

def collect_sfx(dur_per):
    out = []
    if not SFX_ENABLED:
        return out
    for key, fname in SFX_MAP.items():
        path = os.path.join(SFX_DIR, fname)
        if key in TL and os.path.exists(path):
            out.append((TL[key][0] * dur_per, path))
    return out

BASE_W, BASE_H = 2560, 1440
S = min(W / BASE_W, H / BASE_H)

def sc(v):
    return int(round(v * S))

def hex2rgb(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2],16), int(h[2:4],16), int(h[4:6],16), a)

_font_cache = {}
def font(path_key, size):
    key = (path_key, round(size, 2))
    if key not in _font_cache:
        p = os.path.join(ROOT, T.get(path_key, ""))
        f = None
        for c in [p, r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"]:
            try:
                f = ImageFont.truetype(c, max(1, int(round(sc(size))))); break
            except Exception:
                continue
        _font_cache[key] = f or ImageFont.load_default()
    return _font_cache[key]

_img_cache = {}
def load_img(path, target_h=None, raw=False):
    key = (path, target_h, raw)
    if key in _img_cache:
        return _img_cache[key]
    full = os.path.join(ROOT, path)
    if not os.path.exists(full):
        img = None
    else:
        img = Image.open(full).convert("RGBA")
        if target_h:
            th = target_h if raw else sc(target_h)
            r = th / img.height
            img = img.resize((max(1, int(img.width * r)), th), Image.LANCZOS)
    _img_cache[key] = img
    return img

def clamp01(x):
    return 0.0 if x < 0 else (1.0 if x > 1 else x)

def seg(p, a, b):
    if b <= a:
        return 1.0 if p >= b else 0.0
    return clamp01((p - a) / (b - a))

def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3

def jelly(t):
    t = clamp01(t)
    if t < 0.62:
        return ease_out(t / 0.62) * 1.14
    return 1.14 - 0.14 * ease_out((t - 0.62) / 0.38)

def drop(t):
    return lerp(1.6, 1.0, ease_out(t))

def bump(t):
    t = clamp01(t)
    if t < 0.42:
        return lerp(0.92, 1.09, ease_out(t / 0.42))
    return lerp(1.09, 1.0, ease_out((t - 0.42) / 0.58))

def lerp(a, b, t):
    return a + (b - a) * t

def with_alpha(color, a):
    return (color[0], color[1], color[2], int(clamp01(a) * 255))

def new_layer():
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def paste_center(canvas, img, cx, cy):
    if img is None: return
    canvas.alpha_composite(img, (int(cx-img.width/2), int(cy-img.height/2)))

TL = {
    "black_in":   (0.000, 0.032),
    "no_in":      (0.036, 0.072),
    "name_in":    (0.088, 0.126),
    "black_out":  (0.166, 0.190),
    "name":       (0.174, 0.203),
    "logo":       (0.195, 0.226),
    "atk_group":  (0.234, 0.302),
    "atk_panel":  (0.230, 0.278),
    "atk_bars":   (0.270, 0.299),
    "atk_cards":  (0.291, 0.385),
    "atk_max":    (0.393, 0.417),
    "def_group":  (0.456, 0.520),
    "def_panel":  (0.453, 0.499),
    "def_bars":   (0.490, 0.518),
    "def_cards":  (0.510, 0.602),
    "def_max":    (0.608, 0.632),
    "tag":        (0.699, 0.727),
    "static_from": 0.737,
}

SPLIT_X = int(W * 0.3)
LCX = SPLIT_X // 2
RX0 = SPLIT_X + sc(30)
RX1 = W - sc(60)

Z_LOGO_TOP = 170
Z_LOGO_H   = 470
Z_LOGO_GAP = 50
Z_TAG_Y    = 885
Z_NAME_Y   = 775
LOGO_CY    = (Z_LOGO_TOP + Z_NAME_Y - Z_LOGO_GAP) // 2

ZS_TOP       = 990
ZS_X         = 88
ZS_W         = 590
ZS_BAR_H     = 33
ZS_LABEL_GAP = 46
ZS_P1_GAP    = 14
ZS_P2_GAP    = 78
FS_MAIN      = 44
FS_SUB       = 46

CELL = sc(106)
GAP = sc(18)
PAD = sc(10)
BADGE_BAR_W = sc(20)
BADGE_BAR_GAP = sc(28)
ROW_GAP = sc(18)
CARD_BORDER = hex2rgb(T.get("card_border", "#1F4785"))

RX_GAP   = 56
RX_TOP0  = 190
RX_HALF  = 528
RX_BOT1  = 1340

TOP_Y0 = RX_TOP0
TOP_Y1 = TOP_Y0 + RX_HALF
BOT_Y0 = TOP_Y1 + RX_GAP
BOT_Y1 = RX_BOT1

TOTAL_N = M.get("installed_attr_count", 0) + M.get("installed_dual_count", 0)

TAG_COLORS = {
    "攻防兼备": {"bg": "#3A2410", "border": "#F0A020"},
    "固若金汤": {"bg": "#102A4A", "border": "#2E6FD8"},
    "玻璃大炮": {"bg": "#3A1010", "border": "#E23B2E"},
}

BADGE_COLOR = {
    "4×":   hex2rgb(T.get("mult_x4",  "#D9252A")),
    "2.5×": hex2rgb(T.get("mult_x25", "#F15A24")),
    "2×":   hex2rgb(T.get("mult_x2",  "#F7931E")),
}

def mult_color(v):
    if v >= 4:   return hex2rgb(T.get("mult_x4",  "#D9252A"))
    if v >= 2.5: return hex2rgb(T.get("mult_x25", "#F15A24"))
    if v >= 2:   return hex2rgb(T.get("mult_x2",  "#F7931E"))
    return hex2rgb(T["text_secondary"])

def draw_progress_bar(d, attr, total, p, played=0):
    """全局进度：整片一条线，黑幕期间也跑"""
    bar_y, bar_h = sc(32), sc(8)
    x0, x1 = sc(64), W - sc(76)
    d.rectangle([x0, bar_y, x1, bar_y + bar_h], fill=hex2rgb(T["divider_color"]))
    overall = (played + clamp01(p)) / max(1, total)
    if overall > 0:
        d.rectangle([x0, bar_y, x0 + (x1 - x0) * overall, bar_y + bar_h],
                    fill=hex2rgb(T["progress_color"]))

def draw_no_label(d, attr, total, p):
    f_no = font("font_body", 34)
    bar_y, bar_h = sc(32), sc(8)
    txt = f"No.{attr['index']:02d} / {total:02d}"
    k = ease_out(seg(p, 0.004, 0.040))
    if k <= 0:
        return
    tx = sc(66)
    ty = bar_y + bar_h + sc(16)
    bb = d.textbbox((0, 0), txt, font=f_no)
    d.text((tx - bb[0], ty - bb[1]), txt, font=f_no,
           fill=with_alpha(hex2rgb(T["text_secondary"]), k))

def draw_black_curtain(canvas, d, attr, p):
    k_in  = ease_out(seg(p, TL["black_in"][0], TL["black_in"][1]))
    k_out = ease_out(seg(p, TL["black_out"][0], TL["black_out"][1]))
    alpha = k_in * (1 - k_out)
    if alpha <= 0.003:
        return

    layer = new_layer()
    dl = ImageDraw.Draw(layer)
    dl.rectangle([0, 0, W, H], fill=(0, 0, 0, 251))

    CX = W // 2
    total = len(CFG["attributes"])
    no_txt = f"No.{attr['index']:02d} / {total:02d}"

    kn = ease_out(seg(p, TL["no_in"][0], TL["no_in"][1]))
    if kn > 0:
        f_no = font("font_body", 52)
        bb = dl.textbbox((0, 0), no_txt, font=f_no)
        nw, nh = bb[2]-bb[0], bb[3]-bb[1]
        cy_no = H * 0.442
        dl.text((CX - nw/2 - bb[0], cy_no - nh/2 - bb[1]),
                no_txt, font=f_no,
                fill=with_alpha(hex2rgb(T["text_secondary"]), kn))

    km = ease_out(seg(p, TL["name_in"][0], TL["name_in"][1]))
    if km > 0:
        f_nm = font("font_title", 118)
        bb2 = dl.textbbox((0, 0), attr["name"], font=f_nm)
        mw, mh = bb2[2]-bb2[0], bb2[3]-bb2[1]
        cy_nm = H * 0.552
        dl.text((CX - mw/2 - bb2[0], cy_nm - mh/2 - bb2[1]),
                attr["name"], font=f_nm,
                fill=with_alpha(hex2rgb(T["text_primary"]), km))

    if alpha < 1.0:
        a = layer.split()[3].point(lambda v: int(v * alpha))
        layer.putalpha(a)
    canvas.alpha_composite(layer)

def draw_logo(canvas, attr, p):
    k = seg(p, TL["logo"][0], TL["logo"][1])
    if k <= 0:
        return
    logo = load_img(attr["logo"], target_h=Z_LOGO_H, raw=True)
    if not logo:
        return
    s = jelly(k)
    alpha = clamp01(k * 2.2)
    nw = max(1, int(logo.width * s))
    nh = max(1, int(logo.height * s))
    tmp = logo.resize((nw, nh), Image.LANCZOS)
    if alpha < 1.0:
        a = tmp.split()[3].point(lambda v: int(v * alpha))
        tmp.putalpha(a)
    paste_center(canvas, tmp, LCX, LOGO_CY)

def draw_name(canvas, d, attr, p):
    k = seg(p, TL["name"][0], TL["name"][1])
    if k <= 0:
        return
    s = jelly(k)
    alpha = clamp01(k * 2.2)
    f_name = font("font_title", 75)
    bb = d.textbbox((0, 0), attr["name"], font=f_name)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]

    layer = new_layer()
    dl = ImageDraw.Draw(layer)
    dl.text((LCX - tw*s/2 - bb[0]*s, Z_NAME_Y - th*s/2 - bb[1]*s),
            attr["name"], font=font("font_title", 75*s),
            fill=with_alpha(hex2rgb(T["text_primary"]), alpha))

    lg = ease_out(seg(p, TL["name"][0] + 0.016, TL["name"][1] + 0.013))
    if lg > 0:
        _gap, _len = sc(24), sc(72) * lg
        lw = max(1, int(sc(4) * s))
        dl.line([LCX - tw*s/2 - _gap - _len, Z_NAME_Y, LCX - tw*s/2 - _gap, Z_NAME_Y],
                fill=with_alpha(hex2rgb(T["text_primary"]), alpha), width=lw)
        dl.line([LCX + tw*s/2 + _gap, Z_NAME_Y, LCX + tw*s/2 + _gap + _len, Z_NAME_Y],
                fill=with_alpha(hex2rgb(T["text_primary"]), alpha), width=lw)
    canvas.alpha_composite(layer)

def draw_tag(canvas, d, attr, p):
    tag = attr.get("tag", "")
    if not tag:
        return
    k = seg(p, TL["tag"][0], TL["tag"][1])
    if k <= 0:
        return
    s = drop(k)
    alpha = clamp01(k * 3.0)
    tc = TAG_COLORS.get(tag, {"bg": T.get("tag_bg", "#1F4785"),
                              "border": T.get("tag_border", T["accent_atk"])})
    f_tag = font("font_body", 42)
    bb = d.textbbox((0, 0), tag, font=f_tag)
    tw, th = bb[2]-bb[0], bb[3]-bb[1]
    pad_x, pad_y = sc(24), sc(10)
    bw = (tw + pad_x*2) * s
    bh = (th + pad_y*2) * s

    layer = new_layer()
    dl = ImageDraw.Draw(layer)
    dl.rounded_rectangle([LCX - bw/2, Z_TAG_Y - bh/2, LCX + bw/2, Z_TAG_Y + bh/2],
                         radius=int(sc(10)*s),
                         fill=with_alpha(hex2rgb(tc["bg"]), alpha),
                         outline=with_alpha(hex2rgb(tc["border"]), alpha),
                         width=max(1, int(sc(3)*s)))
    dl.text((LCX - tw*s/2 - bb[0]*s, Z_TAG_Y - th*s/2 - bb[1]*s),
            tag, font=font("font_body", 42*s),
            fill=with_alpha(hex2rgb(tc["border"]), alpha))
    canvas.alpha_composite(layer)

def draw_stats(canvas, d, attr, p):
    f_main = font("font_body", FS_MAIN)
    f_sub  = font("font_body", FS_SUB)
    layer = new_layer()
    dl = ImageDraw.Draw(layer)

    def group(y, label, num, accent, max_text, p_local, max_key):
        if p_local <= 0:
            return y + ZS_P2_GAP
        alpha = clamp01(p_local * 1.8)
        cnt_k = ease_out(clamp01(p_local * 1.3))
        shown = int(round(num * cnt_k))
        x = ZS_X
        for txt, col, dy in [
            (f"{label}  ", hex2rgb(T["text_primary"]), 0),
            (str(shown),   hex2rgb(accent),            sc(4)),
            (f"/{TOTAL_N}", hex2rgb(T["text_secondary"]), 0),
        ]:
            bb = dl.textbbox((0, 0), txt, font=f_main)
            dl.text((x - bb[0], y - bb[1] + dy), txt, font=f_main,
                    fill=with_alpha(col, alpha))
            x += bb[2] - bb[0]

        bar_y = y + ZS_LABEL_GAP
        ratio = min(1.0, num / TOTAL_N) if TOTAL_N > 0 else 0
        grow = ease_out(seg(p_local, 0.18, 0.90))
        dl.rectangle([ZS_X, bar_y, ZS_X + ZS_W, bar_y + ZS_BAR_H],
                     fill=with_alpha(hex2rgb(T.get("bar_bg", "#2A3247")), alpha))
        if ratio > 0 and grow > 0:
            dl.rectangle([ZS_X, bar_y, ZS_X + ZS_W * ratio * grow, bar_y + ZS_BAR_H],
                         fill=with_alpha(hex2rgb(accent), alpha))

        my = bar_y + ZS_BAR_H + ZS_P1_GAP
        prefix, mv = max_text
        mcol = mult_color(mv)
        mk = seg(p, TL[max_key][0], TL[max_key][1])
        ma = clamp01(mk * 3.0)
        ms = bump(mk) if mk > 0 else 1.0

        x = ZS_X
        bb = dl.textbbox((0, 0), prefix, font=f_sub)
        dl.text((x - bb[0], my - bb[1]), prefix, font=f_sub,
                fill=with_alpha(hex2rgb(T["text_secondary"]), ma))
        x += bb[2] - bb[0]

        num_txt = f"{mv:g}倍"
        bb2 = dl.textbbox((0, 0), num_txt, font=f_sub)
        dl.text((x - bb2[0]*ms, my - bb2[1]*ms), num_txt,
                font=font("font_body", FS_SUB * ms),
                fill=with_alpha(mcol, ma))
        return my + ZS_P2_GAP

    p1 = seg(p, TL["atk_group"][0], TL["atk_group"][1])
    p2 = seg(p, TL["def_group"][0], TL["def_group"][1])
    yy = group(ZS_TOP, "有效克制", attr["atk"].get("ge1_count", 0),
               T["accent_atk"],
               ("最高克制  ", float(attr.get("max_atk_mult", 0))),
               p1, "atk_max")
    group(yy, "有效防御", attr["def"].get("le1_count", 0),
          T["accent_def"],
          ("最高被克  ", float(attr.get("max_def_mult", 0))),
          p2, "def_max")
    canvas.alpha_composite(layer)

def draw_right_panels(canvas, d, attr, p):
    def panel(y0, y1, accent, alpha):
        lay = new_layer()
        dl = ImageDraw.Draw(lay)
        rect = [RX0 - sc(15), y0, RX1, y1]
        dl.rounded_rectangle(rect, radius=sc(14),
                             fill=with_alpha(hex2rgb(T["panel_color"]), alpha),
                             outline=with_alpha(hex2rgb(accent), alpha),
                             width=sc(8))
        canvas.alpha_composite(lay)

    def badges(badges_list, accent, y0, y1, kp, kb, cards_key):
        inner_x = RX0 + sc(20)
        card_x0 = inner_x + BADGE_BAR_W + BADGE_BAR_GAP
        max_x = RX1 - sc(20)
        yy = y0 + sc(34)
        all_cards = []
        for badge_label, names in badges_list:
            if M.get("hide_empty") and not names:
                continue
            per_row = max(1, (max_x - card_x0 + GAP) // (CELL + GAP))
            rows = max(1, (len(names) + per_row - 1) // per_row) if names else 1
            bar_h = rows * CELL + (rows - 1) * ROW_GAP
            bar_layer = new_layer()
            dbl = ImageDraw.Draw(bar_layer)
            grown = bar_h * kb
            if grown > 0:
                dbl.rectangle([inner_x, yy, inner_x + BADGE_BAR_W, yy + grown],
                              fill=with_alpha(BADGE_COLOR.get(badge_label, hex2rgb(accent)), kp))
            canvas.alpha_composite(bar_layer)
            xx = card_x0
            wrap_y = yy
            for nm in names:
                if xx + CELL > max_x:
                    xx = card_x0
                    wrap_y += CELL + ROW_GAP
                all_cards.append((nm, xx, wrap_y))
                xx += CELL + GAP
            yy += bar_h + sc(16)
        return all_cards

    kp_a = ease_out(seg(p, TL["atk_panel"][0], TL["atk_panel"][1]))
    kb_a = ease_out(seg(p, TL["atk_bars"][0], TL["atk_bars"][1]))
    if kp_a > 0:
        panel(TOP_Y0, TOP_Y1, T["accent_atk"], kp_a)
        atk_cards = badges([
            ("4×",   attr["atk"].get("x4", [])),
            ("2.5×", attr["atk"].get("x25", [])),
            ("2×",   attr["atk"].get("x2", [])),
        ], T["accent_atk"], TOP_Y0, TOP_Y1, kp_a, kb_a, "atk_cards")
        _draw_cards(canvas, atk_cards, p, TL["atk_cards"])

    kp_d = ease_out(seg(p, TL["def_panel"][0], TL["def_panel"][1]))
    kb_d = ease_out(seg(p, TL["def_bars"][0], TL["def_bars"][1]))
    if kp_d > 0:
        panel(BOT_Y0, BOT_Y1, T["accent_def"], kp_d)
        def_cards = badges([
            ("4×",   attr["def"].get("x4", [])),
            ("2.5×", attr["def"].get("x25", [])),
            ("2×",   attr["def"].get("x2", [])),
        ], T["accent_def"], BOT_Y0, BOT_Y1, kp_d, kb_d, "def_cards")
        _draw_cards(canvas, def_cards, p, TL["def_cards"])

def _draw_cards(canvas, cards, p, tl_range):
    if not cards:
        return
    n = len(cards)
    span = tl_range[1] - tl_range[0]
    step = span / max(1, n)
    for i, (nm, bx, by) in enumerate(cards):
        cs = tl_range[0] + step * i
        ce = min(tl_range[1], cs + step * 2.2)
        k = seg(p, cs, ce)
        if k <= 0:
            continue
        s = jelly(k)
        alpha = clamp01(k * 1.8)
        cell_s = int(CELL * s)
        off = (CELL - cell_s) // 2
        card_layer = new_layer()
        dcl = ImageDraw.Draw(card_layer)
        dcl.rectangle([bx + off, by + off, bx + off + cell_s, by + off + cell_s],
                      fill=with_alpha(hex2rgb(T["card_color"]), alpha),
                      outline=with_alpha(CARD_BORDER, alpha),
                      width=max(1, int(sc(2) * s)))
        lp = CFG["attribute_logo_map"].get(nm)
        li = load_img(lp, target_h=sc(94)) if lp else None
        if li:
            avail = cell_s - int(PAD * 2 * s)
            r = min(avail / li.width, avail / li.height, 1.0)
            nw, nh = max(1, int(li.width * r)), max(1, int(li.height * r))
            scaled = li.resize((nw, nh), Image.LANCZOS)
            if alpha < 1.0:
                a = scaled.split()[3].point(lambda v: int(v * alpha))
                scaled.putalpha(a)
            card_layer.alpha_composite(scaled, (bx + off + (cell_s - nw)//2,
                                                by + off + (cell_s - nh)//2))
        canvas.alpha_composite(card_layer)

def render_page(attr, total, progress=1.0, collect_layout=False, played=0):
    canvas = Image.new("RGBA", (W, H), hex2rgb(T["bg_color"]))
    d = ImageDraw.Draw(canvas)
    p = clamp01(progress)

    draw_progress_bar(d, attr, total, p, played)
    draw_logo(canvas, attr, p)
    draw_name(canvas, d, attr, p)
    draw_tag(canvas, d, attr, p)
    draw_stats(canvas, d, attr, p)
    draw_right_panels(canvas, d, attr, p)
    draw_no_label(d, attr, total, p)
    draw_black_curtain(canvas, d, attr, p)

    layout = {"left": {}, "right": {"atk": None, "def": None}}
    return (canvas, layout) if collect_layout else canvas

if __name__ == "__main__":
    attrs = CFG["attributes"]
    if "--preview" in sys.argv:
        idx = 0
        for i, a in enumerate(sys.argv):
            if a == "--index" and i+1 < len(sys.argv):
                idx = int(sys.argv[i+1]) - 1
        img = render_page(attrs[idx], len(attrs), progress=1.0)
        out = os.path.join(ROOT, "preview.png")
        img.convert("RGB").save(out)
        print("Saved:", out)
    elif "--all" in sys.argv:
        os.makedirs(os.path.join(ROOT, "previews"), exist_ok=True)
        for i, a in enumerate(attrs, 1):
            img = render_page(a, len(attrs), progress=1.0)
            out = os.path.join(ROOT, "previews", f"{i:02d}_{a['name']}.png")
            img.convert("RGB").save(out)
            print("Saved:", out)
    else:
        print("Usage: python render.py --preview [--index N] | --all")