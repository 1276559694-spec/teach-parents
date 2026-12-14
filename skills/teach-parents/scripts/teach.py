#!/usr/bin/env python3
"""
teach-parents / 教爸妈
把手机操作截图变成「大字 + 红圈 + 箭头」的分步教程长图，方便直接发给爸妈。

用法:
  python teach.py grid  <截图...> [--out 目录]        # 给截图加坐标网格，帮助定位按钮
  python teach.py render <spec.json> [--out 目录]     # 按 spec 生成分步图 + 长图
  python teach.py sample [--out spec.json]            # 输出一份 spec 模板

依赖: Pillow (pip install pillow)
"""
import argparse
import json
import os
import re
import sys

try:
    from PIL import Image, ImageDraw, ImageFont, ImageOps
except ImportError:  # pragma: no cover
    sys.exit("缺少依赖 Pillow，请先运行: pip install pillow")

# ----------------------------------------------------------------------------
# 外观配置
# ----------------------------------------------------------------------------
W = 1080                      # 输出宽度（手机竖屏最常见宽度）
BG = (255, 246, 236)          # 暖色背景
HEADER = (255, 106, 61)       # 标题栏
CARD = (255, 255, 255)
TEXT = (30, 30, 30)
SUB = (110, 110, 110)
RED = (230, 36, 36)           # 标注 / 强调色
TIP_BG = (255, 241, 168)
TIP_BORDER = (240, 180, 30)
WHITE = (255, 255, 255)

SAY_SIZE = 56                 # 每一步说明文字（越大越好，给老人看）
TIP_SIZE = 44
TITLE_SIZE = 78

ACTION_LABEL = {
    "tap": "点这里",
    "long_press": "按住不放",
    "type": "在这里打字",
    "swipe_up": "往上滑",
    "swipe_down": "往下滑",
    "swipe_left": "往左滑",
    "swipe_right": "往右滑",
    "look": "看这里",
}

FONT_CANDIDATES = {
    "bold": [
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/wenquanyi/wqy-microhei/wqy-microhei.ttc",
    ],
    "regular": [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Light.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/wenquanyi/wqy-microhei/wqy-microhei.ttc",
    ],
}

_font_cache = {}
_font_override = {"path": None}


def font(size, bold=False):
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    paths = []
    if _font_override["path"]:
        paths.append(_font_override["path"])
    env = os.environ.get("TEACH_FONT")
    if env:
        paths.append(env)
    paths += FONT_CANDIDATES["bold" if bold else "regular"]
    for p in paths:
        if p and os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size)
                _font_cache[key] = f
                return f
            except OSError:
                continue
    sys.exit("找不到中文字体。请用 --font 指定一个 .ttf/.ttc 字体文件，"
             "或设置环境变量 TEACH_FONT。")


# ----------------------------------------------------------------------------
# 文字排版：支持【】高亮、中文逐字换行、标点避头
# ----------------------------------------------------------------------------
_EMOJI = re.compile("[\U0001F000-\U0001FFFF\u2600-\u27BF\uFE0F\u200D]")
_NO_LINE_START = set("，。！？、；：）》」』】,.!?;:)%")


def clean(text):
    return _EMOJI.sub("", str(text or "")).strip()


def tokenize(text, color, hl_color):
    """返回 [(token, color)]，【...】内的文字用高亮色；短【词】整体不拆行。"""
    tokens = []
    in_hl = False
    for m in re.finditer(r"【[^】\n]{1,8}】|[A-Za-z0-9_.+\-/:@]+|\n|.", text):
        t = m.group(0)
        if len(t) > 1 and t.startswith("【") and t.endswith("】"):
            tokens.append((t, hl_color))
            continue
        if t == "【":
            in_hl = True
            tokens.append((t, hl_color))
            continue
        if t == "】":
            tokens.append((t, hl_color))
            in_hl = False
            continue
        tokens.append((t, hl_color if in_hl else color))
    return tokens


def layout(text, fnt, max_w, color=TEXT, hl_color=RED):
    lines, cur, cur_w = [], [], 0.0
    for tok, col in tokenize(clean(text), color, hl_color):
        if tok == "\n":
            lines.append(cur)
            cur, cur_w = [], 0.0
            continue
        tw = fnt.getlength(tok)
        if cur and cur_w + tw > max_w and tok not in _NO_LINE_START:
            lines.append(cur)
            cur, cur_w = [], 0.0
            if tok.isspace():
                continue
        cur.append((tok, col))
        cur_w += tw
    if cur:
        lines.append(cur)
    return lines or [[]]


def line_width(line, fnt):
    return sum(fnt.getlength(t) for t, _ in line)


def layout_balanced(text, fnt, max_w, **kw):
    """标题类文字：行数不变的前提下尽量让每行一样长，避免最后一行只剩一两个字。"""
    best = layout(text, fnt, max_w, **kw)
    n = len(best)
    if n < 2:
        return best
    w = max_w
    while w > max_w * 0.5:
        w -= max_w * 0.03
        trial = layout(text, fnt, w, **kw)
        if len(trial) != n:
            break
        best = trial
    return best


def draw_lines(draw, x, y, lines, fnt, line_h, align="left", box_w=0):
    for line in lines:
        lx = x
        if align == "center":
            lx = x + (box_w - line_width(line, fnt)) / 2
        for tok, col in line:
            draw.text((lx, y), tok, font=fnt, fill=col)
            lx += fnt.getlength(tok)
        y += line_h
    return y


# ----------------------------------------------------------------------------
# 截图标注
# ----------------------------------------------------------------------------
def to_frac_box(box, w, h):
    """target 支持 0~1 的比例坐标，也支持像素坐标。统一转成比例。"""
    if not box:
        return None
    if len(box) != 4:
        raise ValueError(f"target 需要 4 个数 [x1, y1, x2, y2]，收到: {box}")
    x1, y1, x2, y2 = [float(v) for v in box]
    if max(x1, y1, x2, y2) > 1.5:  # 像素坐标
        x1, x2 = x1 / w, x2 / w
        y1, y2 = y1 / h, y2 / h
    x1, x2 = sorted((x1, x2))
    y1, y2 = sorted((y1, y2))
    clamp = lambda v: max(0.0, min(1.0, v))
    return [clamp(x1), clamp(y1), clamp(x2), clamp(y2)]


def apply_masks(img, masks):
    """把手机号、姓名、余额等隐私区域打马赛克。masks: [[x1,y1,x2,y2], ...]"""
    if not masks:
        return img
    if isinstance(masks[0], (int, float)):
        masks = [masks]
    w, h = img.size
    for m in masks:
        b = to_frac_box(m, w, h)
        x1, y1, x2, y2 = int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h)
        if x2 - x1 < 2 or y2 - y1 < 2:
            continue
        region = img.crop((x1, y1, x2, y2))
        cell = max(8, min(w, h) // 45)
        small = region.resize((max(1, region.width // cell), max(1, region.height // cell)), Image.BILINEAR)
        img.paste(small.resize(region.size, Image.NEAREST), (x1, y1))
    return img


def apply_crop(img, box, crop):
    """crop: None/'none' | 'auto' | [top, bottom]（0~1 比例）。返回 (图, 新box)。"""
    w, h = img.size
    if not crop or crop == "none":
        return img, box
    if crop == "auto":
        win = min(1.0, (w * 1.25) / h)
        if win >= 0.999:
            return img, box
        cy = (box[1] + box[3]) / 2 if box else 0.5
        top = max(0.0, min(1.0 - win, cy - win / 2))
        bottom = top + win
    else:
        top, bottom = sorted(float(v) for v in crop)
        top, bottom = max(0.0, top), min(1.0, bottom)
        if bottom - top < 0.05:
            return img, box
    cropped = img.crop((0, int(top * h), w, int(bottom * h)))
    if box:
        span = bottom - top
        box = [box[0], (box[1] - top) / span, box[2], (box[3] - top) / span]
        box = [max(0.0, min(1.0, v)) for v in box]
    return cropped, box


def draw_arrow(draw, p0, p1, color, width=12, head=38):
    import math
    (x0, y0), (x1, y1) = p0, p1
    ang = math.atan2(y1 - y0, x1 - x0)
    bx, by = x1 - head * 0.8 * math.cos(ang), y1 - head * 0.8 * math.sin(ang)
    left = (x1 - head * math.cos(ang - 0.5), y1 - head * math.sin(ang - 0.5))
    right = (x1 - head * math.cos(ang + 0.5), y1 - head * math.sin(ang + 0.5))
    # 白色描边，保证在任何背景上都看得清
    draw.line([p0, (bx, by)], fill=WHITE, width=width + 10)
    draw.polygon([(x1 + 6 * math.cos(ang), y1 + 6 * math.sin(ang)),
                  (left[0] - 5 * math.cos(ang - 0.5), left[1] - 5 * math.sin(ang - 0.5)),
                  (right[0] - 5 * math.cos(ang + 0.5), right[1] - 5 * math.sin(ang + 0.5))],
                 fill=WHITE)
    draw.line([p0, (bx, by)], fill=color, width=width)
    draw.polygon([(x1, y1), left, right], fill=color)


def place_bubble(t, bw, bh, sw, sh, gap=86, m=10):
    """在目标框周围找一块空地放提示气泡。返回 (bx, by, 箭头起点, 箭头终点)。"""
    x1, y1, x2, y2 = t
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    clampx = lambda v: max(m, min(sw - bw - m, v))
    clampy = lambda v: max(m, min(sh - bh - m, v))
    order = ["above", "below", "left", "right"] if cy > sh / 2 else ["below", "above", "left", "right"]
    for side in order:
        if side == "above" and y1 - gap - bh >= m:
            bx, by = clampx(cx - bw / 2), y1 - gap - bh
            ax = max(x1 + 14, min(x2 - 14, bx + bw / 2))
            return bx, by, (bx + bw / 2, by + bh), (ax, y1 - 6)
        if side == "below" and y2 + gap + bh <= sh - m:
            bx, by = clampx(cx - bw / 2), y2 + gap
            ax = max(x1 + 14, min(x2 - 14, bx + bw / 2))
            return bx, by, (bx + bw / 2, by), (ax, y2 + 6)
        if side == "left" and x1 - gap - bw >= m:
            bx, by = x1 - gap - bw, clampy(cy - bh / 2)
            ay = max(y1 + 10, min(y2 - 10, by + bh / 2))
            return bx, by, (bx + bw, by + bh / 2), (x1 - 6, ay)
        if side == "right" and x2 + gap + bw <= sw - m:
            bx, by = x2 + gap, clampy(cy - bh / 2)
            ay = max(y1 + 10, min(y2 - 10, by + bh / 2))
            return bx, by, (bx, by + bh / 2), (x2 + 6, ay)
    # 实在没地方：贴在目标框上沿/下沿，不画箭头
    by = y1 - bh - 8 if y1 - bh - 8 >= m else min(sh - bh - m, y2 + 8)
    return clampx(cx - bw / 2), by, None, None


def annotate(shot, box, action, label=None, spotlight=True):
    """在已缩放好的截图上画：压暗背景 + 红框 + 箭头 + 气泡。"""
    if not box:
        return shot
    sw, sh = shot.size
    pad = 10
    t = [box[0] * sw - pad, box[1] * sh - pad, box[2] * sw + pad, box[3] * sh + pad]
    t = [max(3, t[0]), max(3, t[1]), min(sw - 3, t[2]), min(sh - 3, t[3])]
    radius = int(min(22, (t[2] - t[0]) / 3, (t[3] - t[1]) / 3))

    img = shot.convert("RGBA")
    if spotlight:
        dim = Image.new("RGBA", img.size, (0, 0, 0, 120))
        hole = Image.new("L", img.size, 255)
        ImageDraw.Draw(hole).rounded_rectangle(t, radius=radius, fill=0)
        dim.putalpha(Image.composite(dim.getchannel("A"), Image.new("L", img.size, 0), hole))
        img = Image.alpha_composite(img, dim)

    d = ImageDraw.Draw(img)
    d.rounded_rectangle([t[0] - 4, t[1] - 4, t[2] + 4, t[3] + 4], radius=radius + 4, outline=WHITE, width=18)
    d.rounded_rectangle(t, radius=radius, outline=RED, width=11)

    # 滑动类动作：在框内画一个大箭头
    if action and action.startswith("swipe_"):
        cx, cy = (t[0] + t[2]) / 2, (t[1] + t[3]) / 2
        lx, ly = (t[2] - t[0]) * 0.32, (t[3] - t[1]) * 0.32
        vec = {"swipe_up": (0, ly), "swipe_down": (0, -ly),
               "swipe_left": (lx, 0), "swipe_right": (-lx, 0)}[action]
        draw_arrow(d, (cx + vec[0], cy + vec[1]), (cx - vec[0], cy - vec[1]), RED, width=16, head=48)

    text = clean(label) or ACTION_LABEL.get(action or "tap", "点这里")
    f = font(46, bold=True)
    tw = f.getlength(text)
    bw, bh = int(tw + 52), 84
    bx, by, a0, a1 = place_bubble(t, bw, bh, sw, sh)
    if a0:
        draw_arrow(d, a0, a1, RED)
    d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=bh // 2, fill=RED, outline=WHITE, width=5)
    d.text((bx + bw / 2, by + bh / 2), text, font=f, fill=WHITE, anchor="mm")
    return img.convert("RGB")


def rounded(img, radius=24, border=(225, 225, 225)):
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, img.width - 1, img.height - 1], radius=radius, fill=255)
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.paste(img, (0, 0), mask)
    ImageDraw.Draw(out).rounded_rectangle([0, 0, img.width - 1, img.height - 1],
                                          radius=radius, outline=border, width=3)
    return out


# ----------------------------------------------------------------------------
# 卡片渲染
# ----------------------------------------------------------------------------
def render_step(step, idx, total, base_dir, card_w, max_shot_h, spotlight):
    pad = 40
    badge = 108
    f_say = font(SAY_SIZE, bold=True)
    f_tip_b = font(TIP_SIZE, bold=True)
    f_tip = font(TIP_SIZE)
    lh_say = int(SAY_SIZE * 1.42)
    lh_tip = int(TIP_SIZE * 1.5)

    say = step.get("say") or step.get("text") or ""
    say_x = pad + badge + 28
    say_lines = layout_balanced(say, f_say, card_w - say_x - pad)
    head_h = max(badge, len(say_lines) * lh_say)

    # --- 截图 ---
    shot = None
    if step.get("image"):
        path = step["image"]
        if not os.path.isabs(path):
            path = os.path.join(base_dir, path)
        if not os.path.exists(path):
            raise FileNotFoundError(f"第 {idx} 步找不到截图: {path}")
        src = ImageOps.exif_transpose(Image.open(path)).convert("RGB")
        src = apply_masks(src, step.get("mask"))
        box = to_frac_box(step.get("target"), *src.size)
        src, box = apply_crop(src, box, step.get("crop"))
        avail_w = card_w - 2 * pad
        scale = min(avail_w / src.width, max_shot_h / src.height)
        size = (max(1, int(src.width * scale)), max(1, int(src.height * scale)))
        shot = src.resize(size, Image.LANCZOS)
        shot = annotate(shot, box, step.get("action", "tap"), step.get("label"), spotlight)
        shot = rounded(shot)

    # --- 小提示 ---
    tip = clean(step.get("tip"))
    tip_lines, tip_h = [], 0
    if tip:
        tip_lines = layout(tip, f_tip, card_w - 2 * pad - 56 - f_tip_b.getlength("小提示："))
        tip_h = len(tip_lines) * lh_tip + 44

    h = pad + head_h
    if shot:
        h += 34 + shot.height
    if tip_lines:
        h += 30 + tip_h
    h += pad

    card = Image.new("RGBA", (card_w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.rounded_rectangle([0, 0, card_w - 1, h - 1], radius=36, fill=CARD)

    # 序号圆章
    d.ellipse([pad, pad, pad + badge, pad + badge], fill=RED)
    d.text((pad + badge / 2, pad + badge / 2), str(idx), font=font(62, bold=True), fill=WHITE, anchor="mm")

    text_y = pad + (head_h - len(say_lines) * lh_say) / 2 - 4
    draw_lines(d, say_x, text_y, say_lines, f_say, lh_say)

    y = pad + head_h
    if shot:
        y += 34
        card.alpha_composite(shot, (int((card_w - shot.width) / 2), int(y)))
        y += shot.height
    if tip_lines:
        y += 30
        d.rounded_rectangle([pad, y, card_w - pad, y + tip_h], radius=22, fill=TIP_BG, outline=TIP_BORDER, width=3)
        label_w = f_tip_b.getlength("小提示：")
        d.text((pad + 28, y + 22), "小提示：", font=f_tip_b, fill=(160, 90, 0))
        draw_lines(d, pad + 28 + label_w, y + 22, tip_lines, f_tip, lh_tip)
    return card


def render_header(spec, total, w):
    title = clean(spec.get("title")) or "手机操作教程"
    who = clean(spec.get("for")) or "爸妈"
    intro = clean(spec.get("intro")) or f"{who}别着急，跟着图一步一步来，一共 {total} 步。"
    f_t = font(TITLE_SIZE, bold=True)
    f_i = font(40)
    tl = layout_balanced(title, f_t, w - 120, color=WHITE, hl_color=(255, 240, 120))
    il = layout(intro, f_i, w - 120, color=(255, 238, 228), hl_color=WHITE)
    lh_t, lh_i = int(TITLE_SIZE * 1.3), int(40 * 1.5)
    h = 70 + 56 + 24 + len(tl) * lh_t + 18 + len(il) * lh_i + 70
    img = Image.new("RGBA", (w, h), HEADER + (255,))
    d = ImageDraw.Draw(img)
    chip = f"教{who}用手机"
    fc = font(34, bold=True)
    cw = fc.getlength(chip) + 48
    d.rounded_rectangle([60, 70, 60 + cw, 126], radius=28, fill=(255, 255, 255, 255))
    d.text((60 + cw / 2, 98), chip, font=fc, fill=HEADER, anchor="mm")
    y = draw_lines(d, 60, 70 + 56 + 24, tl, f_t, lh_t)
    draw_lines(d, 60, y + 18, il, f_i, lh_i)
    return img


def render_footer(spec, w):
    ending = clean(spec.get("ending")) or "学不会也没关系，随时给我打电话！"
    f = font(50, bold=True)
    lines = layout_balanced(ending, f, w - 160)
    lh = int(50 * 1.45)
    credit = spec.get("credit", True)
    h = 60 + len(lines) * lh + (70 if credit else 0) + 50
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    y = draw_lines(d, 80, 60, lines, f, lh, align="center", box_w=w - 160)
    if credit:
        d.text((w / 2, y + 36), "用 teach-parents（教爸妈）生成", font=font(26), fill=(185, 160, 140), anchor="mm")
    return img


def render(spec_path, out_dir=None, fmt="jpg"):
    with open(spec_path, "r", encoding="utf-8") as fh:
        spec = json.load(fh)
    base = os.path.dirname(os.path.abspath(spec_path))
    out_dir = out_dir or os.path.join(base, "output")
    os.makedirs(out_dir, exist_ok=True)

    steps = spec.get("steps") or []
    if not steps:
        sys.exit("spec 里没有 steps")
    total = len(steps)
    margin = 36
    card_w = W - 2 * margin
    max_shot_h = int(spec.get("max_shot_height", 1450))
    spotlight = spec.get("spotlight", True)

    cards = [render_step(s, i + 1, total, base, card_w, max_shot_h, spotlight) for i, s in enumerate(steps)]
    header = render_header(spec, total, W)
    footer = render_footer(spec, W)

    ext = "png" if fmt == "png" else "jpg"

    def save(img, name):
        p = os.path.join(out_dir, f"{name}.{ext}")
        rgb = Image.new("RGB", img.size, BG)
        rgb.paste(img, (0, 0), img if img.mode == "RGBA" else None)
        if ext == "jpg":
            rgb.save(p, quality=92, optimize=True, subsampling=0)
        else:
            rgb.save(p, optimize=True)
        return p

    written = []
    # 单步图（适合在微信里一张张发）
    title = clean(spec.get("title")) or "手机操作教程"
    f_small = font(34, bold=True)
    for i, c in enumerate(cards, 1):
        top = 96
        img = Image.new("RGBA", (W, top + c.height + margin), BG + (255,))
        d = ImageDraw.Draw(img)
        d.text((margin + 8, top / 2 + 4), f"{title}", font=f_small, fill=HEADER, anchor="lm")
        d.text((W - margin - 8, top / 2 + 4), f"第 {i} / {total} 步", font=f_small, fill=SUB, anchor="rm")
        img.alpha_composite(c, (margin, top))
        written.append(save(img, f"step_{i:02d}"))

    # 长图
    gap = 36
    total_h = header.height + gap + sum(c.height + gap for c in cards) + footer.height
    long_img = Image.new("RGBA", (W, total_h), BG + (255,))
    long_img.alpha_composite(header, (0, 0))
    y = header.height + gap
    for c in cards:
        long_img.alpha_composite(c, (margin, y))
        y += c.height + gap
    long_img.alpha_composite(footer, (0, y))
    written.append(save(long_img, "tutorial_long"))

    print("已生成：")
    for p in written:
        print("  " + p)
    if total_h > 12000:
        print(f"提示：长图高度 {total_h}px 偏长，微信可能压缩变糊。"
              "可在步骤里加 \"crop\": \"auto\"，或调小 max_shot_height，或改发单步图。")
    return written


# ----------------------------------------------------------------------------
# 坐标网格：帮 AI / 人 快速读出按钮位置
# ----------------------------------------------------------------------------
def grid(paths, out_dir=None):
    out = []
    for p in paths:
        img = ImageOps.exif_transpose(Image.open(p)).convert("RGBA")
        w, h = img.size
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        fs = max(14, w // 38)
        f = font(fs, bold=True)
        for i in range(1, 20):
            v = i / 20
            major = i % 2 == 0
            col = (255, 0, 80, 170) if major else (0, 140, 255, 110)
            wd = max(2, w // 400) if major else 1
            d.line([(v * w, 0), (v * w, h)], fill=col, width=wd)
            d.line([(0, v * h), (w, v * h)], fill=col, width=wd)
            if major:
                lab = f"{v:.1f}"
                for (x, y, anc) in [(v * w, 4, "mt"), (v * w, h - 4, "mb")]:
                    d.text((x, y), lab, font=f, fill=(255, 255, 255, 255), anchor=anc,
                           stroke_width=3, stroke_fill=(200, 0, 60, 255))
                for (x, y, anc) in [(6, v * h, "lm"), (w - 6, v * h, "rm")]:
                    d.text((x, y), lab, font=f, fill=(255, 255, 255, 255), anchor=anc,
                           stroke_width=3, stroke_fill=(200, 0, 60, 255))
        res = Image.alpha_composite(img, layer).convert("RGB")
        od = out_dir or os.path.join(os.path.dirname(os.path.abspath(p)), "_grid")
        os.makedirs(od, exist_ok=True)
        name = os.path.splitext(os.path.basename(p))[0]
        op = os.path.join(od, f"{name}_grid.jpg")
        res.save(op, quality=88)
        out.append(op)
        print(f"{p}  尺寸 {w}x{h}  ->  {op}")
    print("红线 = 0.1 间隔（有数字标注），蓝线 = 0.05 间隔。target 用 [x1, y1, x2, y2] 比例坐标。")
    return out


SAMPLE = {
    "title": "用微信交电费",
    "for": "爸妈",
    "intro": "",
    "steps": [
        {"image": "1.jpg", "say": "打开微信，点右下角的【我】", "target": [0.78, 0.93, 0.98, 0.995], "action": "tap"},
        {"image": "2.jpg", "say": "点【服务】", "target": [0.05, 0.30, 0.95, 0.36], "action": "tap",
         "tip": "有的手机上叫【支付】，是一样的"},
        {"image": "3.jpg", "say": "往上滑，找到【生活缴费】", "target": [0.1, 0.4, 0.9, 0.8], "action": "swipe_up"},
    ],
    "ending": "学不会也没关系，随时给我打电话！",
}


def main(argv=None):
    ap = argparse.ArgumentParser(description="教爸妈：把手机截图变成大字分步教程长图")
    ap.add_argument("--font", help="指定中文字体文件 (.ttf/.ttc)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("grid", help="给截图叠加坐标网格，方便定位按钮")
    g.add_argument("images", nargs="+")
    g.add_argument("--out", help="输出目录（默认：截图同目录下 _grid/）")

    r = sub.add_parser("render", help="根据 spec.json 生成教程图")
    r.add_argument("spec")
    r.add_argument("--out", help="输出目录（默认：spec 同目录下 output/）")
    r.add_argument("--format", choices=["jpg", "png"], default="jpg")

    s = sub.add_parser("sample", help="输出一份 spec.json 模板")
    s.add_argument("--out", help="写入文件（默认打印到屏幕）")

    a = ap.parse_args(argv)
    if a.font:
        _font_override["path"] = a.font
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass

    if a.cmd == "grid":
        grid(a.images, a.out)
    elif a.cmd == "render":
        try:
            render(a.spec, a.out, a.format)
        except (FileNotFoundError, ValueError) as e:
            sys.exit(f"出错了：{e}")
    elif a.cmd == "sample":
        txt = json.dumps(SAMPLE, ensure_ascii=False, indent=2)
        if a.out:
            with open(a.out, "w", encoding="utf-8") as fh:
                fh.write(txt)
            print(f"模板已写入 {a.out}")
        else:
            print(txt)


if __name__ == "__main__":
    main()
