#!/usr/bin/env python3
"""Render one day of world news as a single newspaper front page.

Reads stories.json (46 stories: 13 pictured, 33 briefs) and paints a
2048x2048 cream broadsheet: kicker and masthead, a seven-slot UTC
timeline, "the day in numbers", three lead stories and ten smaller
cards (each with its own small flat illustration drawn in code), a
dotted world map with numbered pins, a date-check box, the 33 briefs
in two columns and a verification footer. A 1024x1024 copy is saved
as entry.png next to the master.
"""

import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SIZE = 2048
MARGIN = 56
PAGE_W = SIZE - 2 * MARGIN

PAPER = (246, 241, 227)
CARD_BG = (251, 248, 238)
MAP_BG = (242, 235, 216)
INK = (26, 23, 18)
SOFT_INK = (82, 76, 64)
HAIRLINE = (150, 141, 122)
NAVY = (31, 58, 95)
BRICK = (160, 52, 40)
TEAL = (29, 111, 106)
GOLD = (185, 122, 28)
LAND = (124, 114, 96)
WOOD = (122, 72, 40)

REGION_ORDER = ["ASIA", "EUROPE", "MIDDLE EAST", "AMERICAS", "AFRICA",
                "OCEANIA", "GLOBAL"]
REGION_COLORS = {
    "AFRICA": GOLD,
    "AMERICAS": (51, 96, 140),
    "ASIA": BRICK,
    "EUROPE": NAVY,
    "MIDDLE EAST": (109, 76, 147),
    "OCEANIA": TEAL,
    "GLOBAL": (92, 85, 75),
}
STATUS_COLORS = {
    "CONFIRMED": TEAL,
    "CLAIM": BRICK,
    "REPORTED": NAVY,
    "OFFICIALS": NAVY,
    "FORECAST": (109, 76, 147),
}

FONT_DIR = "/usr/share/fonts/truetype/noto"
SERIF = os.path.join(FONT_DIR, "NotoSerif-Regular.ttf")
SERIF_B = os.path.join(FONT_DIR, "NotoSerif-Bold.ttf")
SERIF_I = os.path.join(FONT_DIR, "NotoSerif-Italic.ttf")
SERIF_BI = os.path.join(FONT_DIR, "NotoSerif-BoldItalic.ttf")

_font_cache = {}


def font(path, size):
    key = (path, int(size))
    if key not in _font_cache:
        _font_cache[key] = ImageFont.truetype(path, int(size))
    return _font_cache[key]


def blend(c1, c2, t):
    return tuple(int(round(a + (b - a) * t)) for a, b in zip(c1, c2))


def text_w(draw, s, fnt):
    return draw.textlength(s, font=fnt)


def wrap_lines(draw, s, fnt, max_w):
    words = s.split()
    lines, cur = [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if not cur or text_w(draw, trial, fnt) <= max_w:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def fit_block(draw, s, max_w, max_lines, start, minimum, path=SERIF,
              leading_ratio=1.22):
    """Shrink the font from `start` until the text fits max_lines lines."""
    size = start
    while size > minimum:
        fnt = font(path, size)
        lines = wrap_lines(draw, s, fnt, max_w)
        if len(lines) <= max_lines:
            return fnt, lines, int(size * leading_ratio)
        size -= 1
    fnt = font(path, minimum)
    return fnt, wrap_lines(draw, s, fnt, max_w), int(minimum * leading_ratio)


def fit_block_h(draw, s, max_w, max_h, start, minimum, path=SERIF,
                leading_ratio=1.22):
    """Largest font whose wrapped block is at most max_h pixels tall."""
    size = start
    while size > minimum:
        fnt = font(path, size)
        lines = wrap_lines(draw, s, fnt, max_w)
        lead = int(size * leading_ratio)
        if len(lines) * lead <= max_h:
            return fnt, lines, lead
        size -= 1
    fnt = font(path, minimum)
    return fnt, wrap_lines(draw, s, fnt, max_w), int(minimum * leading_ratio)


def spaced_width(draw, s, fnt, tracking):
    if not s:
        return 0
    return sum(text_w(draw, ch, fnt) for ch in s) + tracking * (len(s) - 1)


def draw_spaced(draw, x, y, s, fnt, tracking, fill):
    cx = x
    for ch in s:
        draw.text((cx, y), ch, font=fnt, fill=fill)
        cx += text_w(draw, ch, fnt) + tracking
    return cx


def draw_centered(draw, cx, y, s, fnt, fill):
    draw.text((cx - text_w(draw, s, fnt) / 2, y), s, font=fnt, fill=fill)


def draw_right(draw, rx, y, s, fnt, fill):
    draw.text((rx - text_w(draw, s, fnt), y), s, font=fnt, fill=fill)


# ---------------------------------------------------------------- icons
# Every painter receives an RGB image, a draw handle and a box
# (x0, y0, x1, y1); coordinates inside are fractions of that box.

def _u(b, fx, fy):
    return (b[0] + fx * (b[2] - b[0]), b[1] + fy * (b[3] - b[1]))


def _rect(d, b, fx0, fy0, fx1, fy1, **kw):
    d.rectangle([_u(b, fx0, fy0), _u(b, fx1, fy1)], **kw)


def _lw(b, frac=0.035):
    return max(2, int(frac * min(b[2] - b[0], b[3] - b[1])))


def _rotated(img, b, angle, painter, accent):
    """Paint on a scratch layer, rotate it, paste it over box b."""
    w, h = int(b[2] - b[0]), int(b[3] - b[1])
    layer = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    painter(d, (w // 2, h // 2, w * 3 // 2, h * 3 // 2), accent)
    layer = layer.rotate(angle, resample=Image.BICUBIC, center=(w, h))
    crop = layer.crop((w // 2, h // 2, w * 3 // 2, h * 3 // 2))
    img.paste(crop, (int(b[0]), int(b[1])), crop)


def icon_ballot(img, d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.31, 0.04, 0.71, 0.52, fill=(255, 255, 255),
          outline=INK, width=lw)
    pts = [_u(b, 0.40, 0.30), _u(b, 0.485, 0.40), _u(b, 0.64, 0.14)]
    d.line(pts, fill=ac, width=lw + 2, joint="curve")
    _rect(d, b, 0.13, 0.52, 0.87, 0.95, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.35, 0.585, 0.65, 0.65, fill=PAPER)
    _rect(d, b, 0.24, 0.76, 0.76, 0.795, fill=PAPER)
    _rect(d, b, 0.24, 0.85, 0.76, 0.885, fill=PAPER)


def icon_shield(img, d, b, ac):
    lw = _lw(b)
    pts = [_u(b, 0.50, 0.04), _u(b, 0.83, 0.15), _u(b, 0.83, 0.47),
           _u(b, 0.50, 0.96), _u(b, 0.17, 0.47), _u(b, 0.17, 0.15)]
    d.polygon(pts, fill=ac, outline=INK, width=lw)
    cx, cy = _u(b, 0.50, 0.44)
    r_out = 0.16 * (b[2] - b[0])
    r_in = r_out * 0.45
    star = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        r = r_out if i % 2 == 0 else r_in
        star.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    d.polygon(star, fill=(255, 255, 255))


def icon_barrel(img, d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.28, 0.07, 0.72, 0.93, fill=ac, outline=INK, width=lw)
    for fy in (0.30, 0.50, 0.70):
        p0, p1 = _u(b, 0.28, fy), _u(b, 0.72, fy)
        d.line([p0, p1], fill=INK, width=lw)
    drop = [_u(b, 0.50, 0.33), _u(b, 0.615, 0.60), _u(b, 0.565, 0.735),
            _u(b, 0.435, 0.735), _u(b, 0.385, 0.60)]
    d.polygon(drop, fill=PAPER)


def _orbit(d, b, ac):
    _rect(d, b, 0.04, 0.315, 0.96, 0.685, outline=INK, width=_lw(b))


def icon_atom(img, d, b, ac):
    for ang in (0, 60, 120):
        _rotated(img, b, ang, _orbit, ac)
    d = ImageDraw.Draw(img)
    cx, cy = _u(b, 0.50, 0.50)
    r = 0.075 * (b[2] - b[0])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ac, outline=INK,
              width=_lw(b))


def icon_flame(img, d, b, ac):
    outer = [(0.50, 0.03), (0.65, 0.28), (0.79, 0.50), (0.74, 0.76),
             (0.60, 0.95), (0.40, 0.95), (0.26, 0.78), (0.22, 0.55),
             (0.32, 0.33), (0.41, 0.20)]
    d.polygon([_u(b, x, y) for x, y in outer], fill=BRICK)
    inner = [(0.50, 0.38), (0.615, 0.60), (0.65, 0.76), (0.575, 0.92),
             (0.425, 0.92), (0.35, 0.76), (0.385, 0.58)]
    d.polygon([_u(b, x, y) for x, y in inner], fill=(240, 164, 60))


def icon_calendar(img, d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.14, 0.16, 0.86, 0.94, fill=(255, 255, 255),
          outline=INK, width=lw)
    _rect(d, b, 0.14, 0.16, 0.86, 0.37, fill=ac)
    for fx in (0.30, 0.66):
        _rect(d, b, fx, 0.05, fx + 0.07, 0.25, fill=INK)
    r = 0.022 * (b[2] - b[0])
    for row in range(3):
        for col in range(4):
            cx, cy = _u(b, 0.26 + col * 0.16, 0.52 + row * 0.15)
            fill = ac if (row * 4 + col) % 3 == 0 else INK
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=fill)


def icon_podium(img, d, b, ac):
    lw = _lw(b)
    pole0, pole1 = _u(b, 0.50, 0.06), _u(b, 0.50, 0.36)
    d.line([pole0, pole1], fill=INK, width=lw)
    flag = [_u(b, 0.50, 0.06), _u(b, 0.68, 0.115), _u(b, 0.50, 0.17)]
    d.polygon(flag, fill=BRICK)
    light = blend(ac, PAPER, 0.35)
    _rect(d, b, 0.12, 0.56, 0.38, 0.93, fill=light, outline=INK, width=lw)
    _rect(d, b, 0.38, 0.36, 0.62, 0.93, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.62, 0.68, 0.88, 0.93, fill=light, outline=INK, width=lw)
    f1 = font(SERIF_B, int(0.30 * (b[3] - b[1])))
    f2 = font(SERIF_B, int(0.20 * (b[3] - b[1])))
    d.text(_u(b, 0.50, 0.60), "1", font=f1, fill=(255, 255, 255),
           anchor="mm")
    d.text(_u(b, 0.25, 0.72), "2", font=f2, fill=(255, 255, 255),
           anchor="mm")
    d.text(_u(b, 0.75, 0.79), "3", font=f2, fill=(255, 255, 255),
           anchor="mm")


def icon_helmet(img, d, b, ac):
    lw = _lw(b)
    box = [_u(b, 0.15, 0.13), _u(b, 0.85, 0.87)]
    d.pieslice(box, start=180, end=360, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.435, 0.15, 0.565, 0.50, fill=blend(ac, PAPER, 0.45))
    _rect(d, b, 0.07, 0.485, 0.93, 0.60, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.07, 0.60, 0.93, 0.66, fill=INK)


def icon_chart(img, d, b, ac):
    lw = _lw(b)
    d.line([_u(b, 0.16, 0.08), _u(b, 0.16, 0.86)], fill=INK, width=lw)
    d.line([_u(b, 0.16, 0.86), _u(b, 0.93, 0.86)], fill=INK, width=lw)
    for fx, top in ((0.27, 0.60), (0.475, 0.44), (0.68, 0.27)):
        _rect(d, b, fx, top, fx + 0.145, 0.86, fill=ac)
    pts = [_u(b, 0.245, 0.55), _u(b, 0.45, 0.39), _u(b, 0.655, 0.235),
           _u(b, 0.885, 0.12)]
    d.line(pts, fill=BRICK, width=lw + 1, joint="curve")
    r = 0.028 * (b[2] - b[0])
    for p in pts:
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=BRICK)


def _football(d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.05, 0.23, 0.95, 0.77, fill=WOOD, outline=INK, width=lw)
    d.ellipse([_u(b, 0.05, 0.23), _u(b, 0.95, 0.77)], fill=WOOD,
              outline=INK, width=lw)
    for fx in (0.20, 0.735):
        _rect(d, b, fx, 0.315, fx + 0.055, 0.685, fill=(255, 255, 255))
    d.line([_u(b, 0.40, 0.50), _u(b, 0.60, 0.50)], fill=(255, 255, 255),
           width=lw)
    for fx in (0.435, 0.475, 0.515, 0.555):
        d.line([_u(b, fx, 0.435), _u(b, fx, 0.565)],
               fill=(255, 255, 255), width=max(2, lw - 1))


def icon_football(img, d, b, ac):
    _rotated(img, b, -28, _football, ac)


def _gavel(d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.16, 0.13, 0.64, 0.30, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.115, 0.095, 0.205, 0.335, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.595, 0.095, 0.685, 0.335, fill=ac, outline=INK, width=lw)
    _rect(d, b, 0.365, 0.30, 0.435, 0.80, fill=WOOD, outline=INK, width=lw)


def icon_gavel(img, d, b, ac):
    _rotated(img, b, 32, _gavel, ac)
    d = ImageDraw.Draw(img)
    lw = _lw(b)
    _rect(d, b, 0.28, 0.815, 0.72, 0.885, fill=CARD_BG, outline=INK,
          width=lw)
    d.line([_u(b, 0.14, 0.90), _u(b, 0.86, 0.90)], fill=INK, width=lw)


def icon_scales(img, d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.468, 0.17, 0.532, 0.845, fill=INK)
    _rect(d, b, 0.115, 0.195, 0.885, 0.25, fill=INK)
    cx, cy = _u(b, 0.50, 0.115)
    r = 0.048 * (b[2] - b[0])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ac, outline=INK,
              width=lw)
    for fx in (0.20, 0.80):
        top = _u(b, fx, 0.25)
        lft = _u(b, fx - 0.105, 0.545)
        rgt = _u(b, fx + 0.105, 0.545)
        d.line([top, lft], fill=INK, width=max(2, lw - 1))
        d.line([top, rgt], fill=INK, width=max(2, lw - 1))
        pan = [_u(b, fx - 0.125, 0.545), _u(b, fx + 0.125, 0.545),
               _u(b, fx + 0.075, 0.645), _u(b, fx - 0.075, 0.645)]
        d.polygon(pan, fill=ac, outline=INK, width=max(2, lw - 1))
    _rect(d, b, 0.335, 0.845, 0.665, 0.905, fill=INK)


def _bat(d, b, ac):
    lw = _lw(b)
    _rect(d, b, 0.335, 0.02, 0.40, 0.18, fill=INK)
    _rect(d, b, 0.27, 0.16, 0.465, 0.86, fill=(198, 166, 112),
          outline=INK, width=lw)


def icon_cricket(img, d, b, ac):
    lw = _lw(b)
    for fx in (0.615, 0.685, 0.755):
        _rect(d, b, fx, 0.30, fx + 0.045, 0.80, fill=GOLD, outline=INK,
              width=max(2, lw - 1))
    _rect(d, b, 0.615, 0.255, 0.685, 0.30, fill=BRICK)
    _rect(d, b, 0.70, 0.255, 0.77, 0.30, fill=BRICK)
    _rotated(img, b, 24, _bat, ac)
    d = ImageDraw.Draw(img)
    cx, cy = _u(b, 0.235, 0.74)
    r = 0.072 * (b[2] - b[0])
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BRICK, outline=INK,
              width=lw)
    d.arc([cx - r * 0.55, cy - r, cx + r * 0.55, cy + r], start=90,
          end=270, fill=(255, 255, 255), width=max(2, lw - 1))


ICONS = {
    "ballot": icon_ballot,
    "shield": icon_shield,
    "barrel": icon_barrel,
    "atom": icon_atom,
    "flame": icon_flame,
    "calendar": icon_calendar,
    "podium": icon_podium,
    "helmet": icon_helmet,
    "chart": icon_chart,
    "football": icon_football,
    "gavel": icon_gavel,
    "scales": icon_scales,
    "cricket": icon_cricket,
}

# ---------------------------------------------------------------- header

def status_color(label):
    head = label.split("—")[0].strip().upper()
    return STATUS_COLORS.get(head, NAVY)


def draw_header(img, d, data):
    y = 40
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=INK, width=7)
    d.line([(MARGIN, y + 11), (SIZE - MARGIN, y + 11)], fill=INK, width=2)
    y += 24
    kick = data["kicker"]
    weekday = data["date"].split()[0].upper()
    left = "ONE DAY OF WORLD NEWS, ONE PICTURE"
    right = "%d STORIES · %d REGIONS · EVERY ONE FROM THIS %s" % (
        kick["total_stories"], kick["regions"], weekday)
    kf = font(SERIF_B, 27)
    draw_spaced(d, MARGIN, y, left, kf, 2, INK)
    rw = spaced_width(d, right, kf, 2)
    draw_spaced(d, SIZE - MARGIN - rw, y, right, kf, 2, BRICK)
    y += 40
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=INK, width=2)
    y += 12
    # masthead: the full date, as large as the page allows
    mf, _, _ = fit_block(d, data["date"], PAGE_W, 1, 118, 60, path=SERIF_B)
    draw_centered(d, SIZE / 2, y, data["date"], mf, INK)
    y += int(mf.size * 1.16)
    sub = ("All %d stories were first reported today, %s — "
           "contested claims are labelled as claims."
           % (kick["total_stories"], data["date"]))
    sf = font(SERIF_I, 27)
    draw_centered(d, SIZE / 2, y, sub, sf, SOFT_INK)
    y += 42
    # region counts bar, one coloured segment per region
    counts = data["kicker"]["region_counts"]
    bf = font(SERIF_B, 27)
    segs = [("%s %d" % (r, counts[r]), REGION_COLORS[r])
            for r in REGION_ORDER if r in counts]
    sep = "  ·  "
    total = sum(text_w(d, s, bf) for s, _ in segs)
    total += text_w(d, sep, bf) * (len(segs) - 1)
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=HAIRLINE, width=2)
    y += 10
    cx = (SIZE - total) / 2
    for i, (s, col) in enumerate(segs):
        if i:
            d.text((cx, y), sep, font=bf, fill=SOFT_INK)
            cx += text_w(d, sep, bf)
        d.text((cx, y), s, font=bf, fill=col)
        cx += text_w(d, s, bf)
    y += 40
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=HAIRLINE, width=2)
    return y + 14


def section_title(d, y, title, note=None):
    tf = font(SERIF_B, 24)
    draw_spaced(d, MARGIN, y, title, tf, 3, NAVY)
    if note:
        draw_right(d, SIZE - MARGIN, y + 2, note, font(SERIF_I, 22),
                   SOFT_INK)
    d.line([(MARGIN, y + 34), (SIZE - MARGIN, y + 34)], fill=INK, width=2)
    return y + 46


def draw_timeline(d, y, slots):
    y = section_title(d, y, "THE DAY IN UTC",
                      "seven moments, in the order they happened")
    col_w = PAGE_W / len(slots)
    for i, slot in enumerate(slots):
        x = MARGIN + i * col_w
        if i:
            d.line([(x, y - 4), (x, y + 76)], fill=HAIRLINE, width=1)
        tf = font(SERIF_B, 24)
        d.text((x + 12, y), slot["time"], font=tf, fill=BRICK)
        hf, lines, lead = fit_block(d, slot["mini_headline"],
                                    col_w - 24, 2, 23, 15, leading_ratio=1.2)
        for j, ln in enumerate(lines):
            d.text((x + 12, y + 32 + j * lead), ln, font=hf, fill=INK)
    return y + 82


def draw_numbers(d, y, numbers):
    y = section_title(d, y, "THE DAY IN NUMBERS",
                      "six figures that frame the day")
    col_w = PAGE_W / len(numbers)
    for i, item in enumerate(numbers):
        x = MARGIN + i * col_w
        if i:
            d.line([(x, y - 4), (x, y + 82)], fill=HAIRLINE, width=1)
        vf, _, _ = fit_block(d, item["value"], col_w - 20, 1, 58, 26,
                             path=SERIF_B)
        d.text((x + 10, y), item["value"], font=vf, fill=BRICK)
        lf, lines, lead = fit_block(d, item["label"], col_w - 20, 2, 21,
                                    15, leading_ratio=1.18)
        for j, ln in enumerate(lines):
            d.text((x + 10, y + 56 + j * lead), ln, font=lf, fill=INK)
    return y + 106


# ---------------------------------------------------------------- cards

def draw_badge(d, cx, cy, r, number, color, fsize):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color,
              outline=(255, 255, 255), width=3)
    d.text((cx, cy - 1), str(number), font=font(SERIF_B, fsize),
           fill=(255, 255, 255), anchor="mm")


def draw_art_panel(img, d, x, y, w, h, story):
    color = REGION_COLORS[story["region"]]
    d.rectangle([x, y, x + w, y + h], fill=blend(color, PAPER, 0.82),
                outline=HAIRLINE, width=2)
    pad = h * 0.10
    box = (x + w * 0.5 - (h - 2 * pad) / 2, y + pad,
           x + w * 0.5 + (h - 2 * pad) / 2, y + h - pad)
    ICONS[story["art"]](img, d, box, color)
    d = ImageDraw.Draw(img)
    return d


def draw_lead(img, d, x, y, w, h, story):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=HAIRLINE,
                width=2)
    color = REGION_COLORS[story["region"]]
    art_h = 120
    d = draw_art_panel(img, d, x + 12, y + 12, w - 24, art_h, story)
    draw_badge(d, x + 42, y + 42, 25, story["n"], color, 28)
    ly = y + 12 + art_h + 10
    lf = font(SERIF_B, 22)
    d.text((x + 14, ly), "%s · %s" % (story["region"], story["topic"]),
           font=lf, fill=color)
    sf, _, _ = fit_block(d, story["status_label"], w - 28, 1, 20, 13,
                         path=SERIF_B)
    draw_right(d, x + w - 14, ly + 1, story["status_label"], sf,
               status_color(story["status_label"]))
    hy = ly + 30
    hf, lines, lead = fit_block_h(d, story["headline"], w - 28, 88, 39,
                                  27, path=SERIF_B, leading_ratio=1.12)
    for ln in lines:
        d.text((x + 14, hy), ln, font=hf, fill=INK)
        hy += lead
    room = (y + h - 10) - (hy + 4)
    df, dlines, dlead = fit_block_h(d, story["deck"], w - 28, room, 23,
                                    15, leading_ratio=1.2)
    for ln in dlines:
        d.text((x + 14, hy + 4), ln, font=df, fill=SOFT_INK)
        hy += dlead
    return d


def draw_card(img, d, x, y, w, h, story):
    d.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=HAIRLINE,
                width=2)
    color = REGION_COLORS[story["region"]]
    art_h = 44
    d = draw_art_panel(img, d, x + 10, y + 10, w - 20, art_h, story)
    draw_badge(d, x + 28, y + 28, 16, story["n"], color, 18)
    ly = y + 10 + art_h + 6
    lf, _, _ = fit_block(d, "%s · %s" % (story["region"], story["topic"]),
                         w - 20, 1, 17, 12, path=SERIF_B)
    d.text((x + 10, ly), "%s · %s" % (story["region"], story["topic"]),
           font=lf, fill=color)
    hy = ly + 23
    hf, lines, lead = fit_block_h(d, story["headline"], w - 20, 56, 25,
                                  17, path=SERIF_B, leading_ratio=1.14)
    for ln in lines:
        d.text((x + 10, hy), ln, font=hf, fill=INK)
        hy += lead
    room = (y + h - 8) - (hy + 2)
    df, dlines, dlead = fit_block_h(d, story["deck"], w - 20, room, 19,
                                    13, leading_ratio=1.16)
    for ln in dlines:
        d.text((x + 10, hy + 2), ln, font=df, fill=SOFT_INK)
        hy += dlead
    return d


def draw_pictured(img, d, y, pictured):
    gap = 18
    lead_w = (PAGE_W - 2 * gap) / 3
    lead_h = 348
    for i, story in enumerate(pictured[:3]):
        d = draw_lead(img, d, MARGIN + i * (lead_w + gap), y, lead_w,
                      lead_h, story)
    y += lead_h + 16
    gap = 14
    card_w = (PAGE_W - 4 * gap) / 5
    card_h = 182
    for k, story in enumerate(pictured[3:]):
        row, col = divmod(k, 5)
        d = draw_card(img, d, MARGIN + col * (card_w + gap),
                      y + row * (card_h + gap), card_w, card_h, story)
    return y + 2 * card_h + gap

# ---------------------------------------------------------------- map
# Coarse land grid of my own: 36 rows (lat +82 down to -58) x 90 cols
# (lon -180 to +180 in 4-degree steps). Each row lists (first, last)
# column spans that are land.

LAND_SPANS = {
    0: [(19, 24), (27, 31), (33, 36), (48, 49), (53, 54), (61, 63)],
    1: [(17, 29), (33, 38), (52, 58), (64, 72), (76, 82)],
    2: [(3, 9), (15, 28), (34, 40), (52, 60), (64, 86)],
    3: [(2, 10), (14, 30), (36, 39), (40, 41), (46, 50), (52, 86)],
    4: [(3, 11), (15, 31), (34, 36), (47, 52), (53, 87)],
    5: [(4, 10), (16, 32), (43, 44), (47, 52), (54, 86)],
    6: [(15, 31), (43, 45), (46, 53), (54, 84)],
    7: [(14, 29), (44, 54), (55, 83)],
    8: [(13, 28), (44, 50), (52, 58), (62, 79), (80, 81)],
    9: [(12, 27), (43, 50), (51, 55), (56, 59), (60, 66), (67, 78),
        (80, 80)],
    10: [(12, 26), (42, 45), (46, 49), (50, 54), (56, 60), (61, 68),
         (69, 78), (79, 80)],
    11: [(11, 25), (42, 50), (52, 58), (59, 63), (64, 66), (67, 77),
         (79, 79)],
    12: [(10, 16), (23, 24), (40, 53), (54, 58), (59, 62), (63, 67),
         (69, 76)],
    13: [(9, 15), (40, 52), (53, 57), (62, 66), (68, 71), (72, 74)],
    14: [(9, 14), (22, 25), (39, 50), (53, 56), (62, 65), (68, 71),
         (74, 75)],
    15: [(8, 12), (39, 48), (62, 64), (67, 70)],
    16: [(39, 46), (52, 56), (67, 69)],
    17: [(26, 31), (39, 47), (50, 56), (63, 63), (66, 68)],
    18: [(25, 32), (41, 46), (50, 54), (63, 63), (66, 74)],
    19: [(27, 35), (42, 48), (67, 76), (78, 80)],
    20: [(28, 35), (43, 47), (68, 75), (79, 83)],
    21: [(26, 34), (44, 47), (80, 84)],
    22: [(27, 35), (44, 47), (82, 83)],
    23: [(28, 35), (44, 49), (73, 80)],
    24: [(27, 33), (43, 46), (55, 56), (72, 82)],
    25: [(29, 34), (43, 47), (55, 56), (71, 83)],
    26: [(28, 31), (45, 49), (71, 82)],
    27: [(27, 30), (46, 49), (72, 81)],
    28: [(26, 29), (46, 48), (77, 80)],
    29: [(26, 28), (77, 79), (87, 88)],
    30: [(25, 27), (87, 88)],
    31: [(25, 26), (86, 87)],
    32: [(25, 26)],
    33: [(24, 25)],
    34: [(24, 24)],
}


def project(x0, y0, w, h, lat, lon):
    return (x0 + (lon + 180.0) / 360.0 * w,
            y0 + (82.0 - lat) / 140.0 * h)


def draw_map(d, x, y, w, h, pictured):
    d.rectangle([x, y, x + w, y + h], fill=MAP_BG, outline=HAIRLINE,
                width=2)
    rows, cols = 36, 90
    sx, sy = w / cols, h / rows
    r = min(sx, sy) * 0.30
    for row, spans in LAND_SPANS.items():
        cy = y + (row + 0.5) * sy
        for c0, c1 in spans:
            for c in range(c0, c1 + 1):
                cx = x + (c + 0.5) * sx
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LAND)
    pins = []
    for story in pictured:
        px, py = project(x, y, w, h, story["pin_lat"], story["pin_lon"])
        pins.append([px, py, story])
    # push overlapping pins apart so every number stays readable
    for _ in range(60):
        moved = False
        for i in range(len(pins)):
            for j in range(i + 1, len(pins)):
                dx = pins[j][0] - pins[i][0]
                dy = pins[j][1] - pins[i][1]
                dist = math.hypot(dx, dy)
                if dist < 31:
                    dist = dist or 1.0
                    push = (31 - dist) / 2 + 0.5
                    ux, uy = dx / dist, dy / dist
                    pins[i][0] -= ux * push
                    pins[i][1] -= uy * push
                    pins[j][0] += ux * push
                    pins[j][1] += uy * push
                    moved = True
        if not moved:
            break
    for pin in pins:
        pin[0] = min(max(pin[0], x + 16), x + w - 16)
        pin[1] = min(max(pin[1], y + 16), y + h - 16)
    for px, py, story in pins:
        tx, ty = project(x, y, w, h, story["pin_lat"], story["pin_lon"])
        if math.hypot(px - tx, py - ty) > 5:
            d.line([(tx, ty), (px, py)], fill=INK, width=2)
            d.ellipse([tx - 3, ty - 3, tx + 3, ty + 3], fill=INK)
        color = REGION_COLORS[story["region"]]
        d.ellipse([px - 15, py - 15, px + 15, py + 15], fill=color,
                  outline=(255, 255, 255), width=3)
        d.text((px, py - 1), str(story["n"]),
               font=font(SERIF_B, 16 if story["n"] > 9 else 18),
               fill=(255, 255, 255), anchor="mm")


def draw_date_check(d, x, y, w, checks):
    half = (w - 18) / 2
    d.text((x, y), "DATE CHECK", font=font(SERIF_B, 20), fill=BRICK)
    draw_right(d, x + w, y + 3, "checked both ways — before and after",
               font(SERIF_I, 17), SOFT_INK)
    groups = [("LEFT OUT — BROKE BEFORE FRIDAY", checks["excluded"]),
              ("STILL TO COME", checks["upcoming"])]
    end = y + 30
    for gi, (head, items) in enumerate(groups):
        gx = x + gi * (half + 18)
        gy = y + 32
        d.text((gx, gy), head, font=font(SERIF_B, 15), fill=NAVY)
        gy += 22
        for item in items:
            hf, lines, lead = fit_block(d, "· " + item, half - 4, 2, 17,
                                        12, leading_ratio=1.15)
            for ln in lines:
                d.text((gx, gy), ln, font=hf, fill=INK)
                gy += lead
            gy += 2
        end = max(end, gy)
    return end


def draw_legend(d, x, y, counts, max_x):
    f = font(SERIF_B, 18)
    cx = x
    for region in REGION_ORDER:
        if region not in counts:
            continue
        label = "%s %d" % (region, counts[region])
        w = 14 + 7 + text_w(d, label, f)
        if cx + w > max_x:
            cx = x
            y += 27
        d.rectangle([cx, y + 3, cx + 14, y + 17],
                    fill=REGION_COLORS[region])
        d.text((cx + 21, y), label, font=f, fill=INK)
        cx += w + 22
    return y + 24


# ---------------------------------------------------------------- bottom

def draw_bottom(img, d, y, data):
    left_w = 776
    right_x = MARGIN + left_w + 24
    right_w = SIZE - MARGIN - right_x
    y = section_title(d, y, "WHERE IT HAPPENED",
                      "pins carry the story numbers above")
    map_h = 250
    draw_map(d, MARGIN, y, left_w, map_h, data["pictured"])
    ly = draw_legend(d, MARGIN, y + map_h + 10,
                     data["kicker"]["region_counts"], MARGIN + left_w)
    left_end = draw_date_check(d, MARGIN, ly + 12, left_w,
                               data["date_check"])
    # briefs, two balanced columns on the right
    total = data["kicker"]["total_stories"]
    head = "ALSO ON %s — %d MORE STORIES" % (
        data["date"].split()[0].upper(),
        total - len(data["pictured"]))
    hf = font(SERIF_B, 24)
    draw_spaced(d, right_x, y - 46, head, hf, 2, NAVY)
    d.line([(right_x, y - 12), (SIZE - MARGIN, y - 12)], fill=INK,
           width=2)
    col_gap = 26
    col_w = (right_w - col_gap) / 2
    avail = 492
    size = 18
    while True:
        num_f = font(SERIF_B, size)
        bf = font(SERIF, size)
        lead = int(size * 1.15)
        measured = []
        for brief in data["briefs"]:
            prefix = "%d." % brief["n"]
            pw = text_w(d, prefix, num_f) + 7
            lines = wrap_lines(d, brief["text"], bf, col_w - pw)
            measured.append((brief, prefix, pw, lines,
                             len(lines) * lead + 4))
        half_h = sum(m[4] for m in measured) / 2
        acc, split = 0, len(measured)
        for i, m in enumerate(measured):
            if i and acc + m[4] > half_h:
                split = i
                break
            acc += m[4]
        h1 = sum(m[4] for m in measured[:split])
        h2 = sum(m[4] for m in measured[split:])
        if max(h1, h2) <= avail or size <= 15:
            break
        size -= 1
    col_x = [right_x, right_x + col_w + col_gap]
    right_end = y
    for ci, chunk in enumerate((measured[:split], measured[split:])):
        cy = y
        for brief, prefix, pw, lines, _h in chunk:
            d.text((col_x[ci], cy), prefix, font=num_f, fill=BRICK)
            for ln in lines:
                d.text((col_x[ci] + pw, cy), ln, font=bf, fill=INK)
                cy += lead
            cy += 4
        right_end = max(right_end, cy)
    return max(left_end, right_end) + 6


def draw_footer(d, y, data):
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=INK, width=2)
    y += 10
    line1 = ("Every story here happened or was first reported on %s. "
             "Contested claims are marked as claims." % data["date"])
    draw_centered(d, SIZE / 2, y, line1, font(SERIF_I, 19), INK)
    y += 25
    line2 = ("Sources: %s — Original drawings, drawn for this page."
             % " · ".join(data["sources_list"]))
    lf, _, _ = fit_block(d, line2, PAGE_W, 1, 17, 12)
    draw_centered(d, SIZE / 2, y, line2, lf, SOFT_INK)
    y += 27
    d.line([(MARGIN, y), (SIZE - MARGIN, y)], fill=INK, width=5)
    return y


# ---------------------------------------------------------------- main

def main():
    with open(os.path.join(HERE, "stories.json")) as fh:
        data = json.load(fh)
    img = Image.new("RGB", (SIZE, SIZE), PAPER)
    d = ImageDraw.Draw(img)
    y = draw_header(img, d, data)
    y = draw_timeline(d, y + 6, data["timeline"])
    y = draw_numbers(d, y + 10, data["day_in_numbers"])
    d.line([(MARGIN, y + 2), (SIZE - MARGIN, y + 2)], fill=INK, width=2)
    y = draw_pictured(img, d, y + 14, data["pictured"])
    y = draw_bottom(img, d, y + 16, data)
    draw_footer(d, y + 6, data)
    master = os.path.join(HERE, "master2048.png")
    entry = os.path.join(HERE, "entry.png")
    img.save(master)
    img.resize((1024, 1024), Image.LANCZOS).save(entry)
    print("master:", master, os.path.getsize(master), "bytes")
    print("entry: ", entry, os.path.getsize(entry), "bytes")


if __name__ == "__main__":
    main()


