#!/usr/bin/env python3
"""Build the front page for the news-image-20261127 make.fun entry.

A broadsheet front page squeezed into one square image: 46 dated
stories from Friday 27 November 2026 — 13 pictured with original
flat drawings, 33 one-line briefs — plus a UTC timeline, a
day-in-numbers strip, a world map whose numbered pins point back
to the pictured stories, a DATE CHECK panel and a sourcing footer.

Data comes from stories.json in this folder (single source of
truth). Rendering happens on a 2048x2048 canvas (master2048.png);
entry.png is the 1024x1024 downscale that ships.
"""

import json
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "stories.json"), encoding="utf-8") as fh:
    DATA = json.load(fh)

CANVAS = 2048
MARGIN = 40
PAGE_W = CANVAS - 2 * MARGIN

CREAM = (247, 243, 233)
INK = (26, 26, 26)
NAVY = (31, 58, 95)
BRICK = (179, 64, 42)
TEAL = (42, 127, 111)
OCHRE = (200, 147, 42)
MUTED = (107, 98, 87)
RULE_GREY = (201, 192, 171)
CARD_CREAM = (252, 249, 240)

SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def load_font(path, size):
    return ImageFont.truetype(path, size)


class FrontPage:
    def __init__(self):
        self.image = Image.new("RGB", (CANVAS, CANVAS), CREAM)
        self.draw = ImageDraw.Draw(self.image)

    def write(self, x, y, string, font, colour=INK, anchor="la"):
        self.draw.text((x, y), string, font=font, fill=colour, anchor=anchor)

    def rule(self, y, colour=RULE_GREY, width=2):
        self.draw.line([(MARGIN, y), (CANVAS - MARGIN, y)], fill=colour,
                       width=width)

    def wrapped(self, string, font, width):
        lines = []
        current = ""
        for word in string.split():
            trial = word if current == "" else current + " " + word
            if self.draw.textlength(trial, font=font) <= width:
                current = trial
            else:
                if current != "":
                    lines.append(current)
                current = word
        if current != "":
            lines.append(current)
        return lines


# ------------------------------------------------------------------
# Small reusable motifs.
# ------------------------------------------------------------------
def motif_flame(pen, cx, cy, s, colour=BRICK):
    pen.polygon([(cx, cy - 32 * s), (cx + 18 * s, cy + 4 * s),
                 (cx + 8 * s, cy + 16 * s), (cx - 8 * s, cy + 16 * s),
                 (cx - 18 * s, cy + 4 * s)], fill=colour)
    pen.polygon([(cx, cy - 12 * s), (cx + 8 * s, cy + 12 * s),
                 (cx - 8 * s, cy + 12 * s)], fill=OCHRE)


def motif_scales(pen, cx, cy, s, colour=NAVY):
    pen.line([(cx, cy - 32 * s), (cx, cy + 28 * s)], fill=colour, width=6)
    pen.line([(cx - 32 * s, cy - 24 * s), (cx + 32 * s, cy - 24 * s)],
             fill=colour, width=4)
    pen.line([(cx - 32 * s, cy - 24 * s), (cx - 32 * s, cy + 4 * s)],
             fill=colour, width=4)
    pen.line([(cx + 32 * s, cy - 24 * s), (cx + 32 * s, cy + 4 * s)],
             fill=colour, width=4)
    pen.polygon([(cx - 44 * s, cy + 4 * s), (cx - 20 * s, cy + 4 * s),
                 (cx - 32 * s, cy + 20 * s)], fill=colour)
    pen.polygon([(cx + 20 * s, cy + 4 * s), (cx + 44 * s, cy + 4 * s),
                 (cx + 32 * s, cy + 20 * s)], fill=colour)
    pen.rectangle([cx - 24 * s, cy + 28 * s, cx + 24 * s, cy + 34 * s],
                  fill=colour)


def motif_trend(pen, cx, cy, s, falling=False, colour=TEAL):
    if falling:
        pts = [(cx - 60 * s, cy - 28 * s), (cx - 30 * s, cy - 12 * s),
               (cx, cy - 20 * s), (cx + 30 * s, cy + 4 * s),
               (cx + 60 * s, cy + 24 * s)]
    else:
        pts = [(cx - 60 * s, cy + 8 * s), (cx - 30 * s, cy - 4 * s),
               (cx, cy + 4 * s), (cx + 30 * s, cy - 20 * s),
               (cx + 60 * s, cy - 32 * s)]
    pen.line(pts, fill=colour, width=6)
    pen.polygon([(cx + 60 * s, cy - 32 * s), (cx + 44 * s, cy - 32 * s),
                 (cx + 60 * s, cy - 16 * s)], fill=colour)


def _panel(pen, x, y, w, h, tint):
    pen.rectangle([x, y, x + w, y + h], fill=tint, outline=RULE_GREY)


def _centre(x, y, w, h):
    return x + w // 2, y + h // 2, min(w, h) / 128.0


# ------------------------------------------------------------------
# The thirteen pictures. Each paints its own tinted panel first,
# then draws inside it. All illustrations are original flat
# drawings made from Pillow primitives for this edition.
# ------------------------------------------------------------------
def art_ballot(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (228, 232, 240))
    cx, cy, s = _centre(x, y, w, h)
    pen.rectangle([cx - 46, cy - 6, cx + 46, cy + 50], fill=NAVY)
    pen.rectangle([cx - 30, cy - 14, cx + 30, cy - 6], fill=INK)
    pen.polygon([(cx - 34, cy - 44), (cx + 10, cy - 44), (cx + 10, cy - 14),
                 (cx - 34, cy - 14)], fill=(255, 255, 255), outline=NAVY)
    pen.line([(cx - 28, cy - 30), (cx - 18, cy - 20), (cx - 2, cy - 38)],
             fill=TEAL, width=6)
    pen.ellipse([cx + 34, cy - 52, cx + 54, cy - 32], fill=BRICK)
    pen.ellipse([cx - 54, cy + 30, cx - 38, cy + 46], fill=OCHRE)


def art_shield(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (222, 228, 238))
    cx, cy, s = _centre(x, y, w, h)
    pen.polygon([(cx - 44, cy - 46), (cx + 44, cy - 46), (cx + 44, cy + 2),
                 (cx, cy + 56), (cx - 44, cy + 2)], fill=NAVY)
    pen.polygon([(cx - 32, cy - 34), (cx + 32, cy - 34), (cx + 32, cy + 0),
                 (cx, cy + 40), (cx - 32, cy + 0)], fill=CREAM)
    pen.line([(cx - 18, cy - 2), (cx - 6, cy + 10), (cx + 20, cy - 18)],
             fill=TEAL, width=7)
    for sx, sy in [(-52, -36), (54, -30), (-56, 32), (56, 34)]:
        pen.ellipse([cx + sx - 4, cy + sy - 4, cx + sx + 4, cy + sy + 4],
                    fill=OCHRE)


def art_barrel(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (238, 226, 208))
    cx, cy, s = _centre(x, y, w, h)
    pen.rectangle([cx - 34, cy - 48, cx + 34, cy + 48], fill=NAVY)
    pen.rectangle([cx - 40, cy - 48, cx + 40, cy - 38], fill=INK)
    pen.rectangle([cx - 40, cy + 38, cx + 40, cy + 48], fill=INK)
    pen.line([(cx - 40, cy - 16), (cx + 40, cy - 16)], fill=INK, width=5)
    pen.line([(cx - 40, cy + 16), (cx + 40, cy + 16)], fill=INK, width=5)
    pen.ellipse([cx - 8, cy - 10, cx + 8, cy + 6], fill=OCHRE)
    motif_flame(pen, cx, cy - 58, s * 0.5)
    for dx in [-52, 52]:
        pen.ellipse([cx + dx - 6, cy + 34, cx + dx + 6, cy + 46], fill=TEAL)


def art_atom(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (226, 224, 238))
    cx, cy, s = _centre(x, y, w, h)
    for ang0 in (0, 60, 120):
        pts = []
        for k in range(37):
            a = math.radians(ang0 + k * 10)
            pts.append((cx + 56 * math.cos(a), cy + 24 * math.sin(a)))
        pen.line(pts, fill=NAVY, width=3)
    pen.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=BRICK)
    pen.ellipse([cx + 44, cy - 26, cx + 58, cy - 12], fill=OCHRE)
    pen.ellipse([cx - 52, cy + 10, cx - 38, cy + 24], fill=TEAL)
    pen.ellipse([cx - 6, cy + 34, cx + 8, cy + 48], fill=NAVY)


def art_flame(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (240, 224, 204))
    cx, cy, s = _centre(x, y, w, h)
    motif_flame(pen, cx, cy - 6, s * 1.5)
    pen.polygon([(cx - 58, cy + 40), (cx + 58, cy + 40), (cx + 58, cy + 52),
                 (cx - 58, cy + 52)], fill=INK)
    for ox, oy, r in [(-48, -38, 11), (50, -32, 9), (-52, 22, 10)]:
        pen.ellipse([cx + ox - r, cy + oy - r, cx + ox + r, cy + oy + r],
                    fill=(120, 112, 100))
    pen.line([(cx - 40, cy + 20), (cx - 24, cy + 34)], fill=BRICK, width=4)


def art_calendar(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (236, 230, 214))
    cx, cy, s = _centre(x, y, w, h)
    pen.rectangle([cx - 48, cy - 40, cx + 48, cy + 48], fill=(255, 255, 255),
                  outline=NAVY, width=3)
    pen.rectangle([cx - 48, cy - 40, cx + 48, cy - 14], fill=BRICK)
    for dx in (-28, 28):
        pen.rectangle([cx + dx - 4, cy - 52, cx + dx + 4, cy - 30], fill=INK)
    for k in range(2):
        for j in range(3):
            bx = cx - 34 + j * 34
            by = cy - 2 + k * 22
            pen.rectangle([bx, by, bx + 18, by + 14], fill=CREAM,
                          outline=RULE_GREY)
    pen.line([(cx + 8, cy + 26), (cx + 40, cy - 6)], fill=BRICK, width=6)
    pen.line([(cx + 8, cy - 6), (cx + 40, cy + 26)], fill=BRICK, width=6)


def art_podium(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (228, 230, 236))
    cx, cy, s = _centre(x, y, w, h)
    pen.polygon([(cx - 52, cy - 8), (cx + 52, cy - 8), (cx + 40, cy + 52),
                 (cx - 40, cy + 52)], fill=NAVY)
    pen.rectangle([cx - 52, cy - 16, cx + 52, cy - 8], fill=INK)
    pen.line([(cx - 20, cy - 16), (cx - 34, cy - 48)], fill=INK, width=4)
    pen.ellipse([cx - 40, cy - 56, cx - 28, cy - 44], fill=BRICK)
    pen.line([(cx + 20, cy - 16), (cx + 34, cy - 48)], fill=INK, width=4)
    pen.ellipse([cx + 28, cy - 56, cx + 40, cy - 44], fill=TEAL)
    pen.ellipse([cx - 8, cy + 12, cx + 8, cy + 28], fill=OCHRE)


def art_helmet(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (230, 232, 222))
    cx, cy, s = _centre(x, y, w, h)
    pen.pieslice([cx - 52, cy - 44, cx + 52, cy + 36], 180, 360, fill=NAVY)
    pen.rectangle([cx - 58, cy - 8, cx + 58, cy + 4], fill=NAVY)
    pen.rectangle([cx - 52, cy + 4, cx + 52, cy + 12], fill=TEAL)
    pen.polygon([(cx, cy - 30), (cx + 6, cy - 18), (cx + 18, cy - 18),
                 (cx + 8, cy - 10), (cx + 12, cy + 2), (cx, cy - 6),
                 (cx - 12, cy + 2), (cx - 8, cy - 10), (cx - 18, cy - 18),
                 (cx - 6, cy - 18)], fill=OCHRE)
    pen.line([(cx - 44, cy + 34), (cx + 44, cy + 34)], fill=INK, width=4)


def art_chart(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (232, 238, 226))
    cx, cy, s = _centre(x, y, w, h)
    for k in range(4):
        yy = y + 16 + k * (h - 32) // 3
        pen.line([(x + 10, yy), (x + w - 10, yy)], fill=RULE_GREY, width=2)
    for k, bh in enumerate([22, 40, 30, 54, 66]):
        bx = cx - 56 + k * 24
        pen.rectangle([bx, cy + 34 - bh, bx + 16, cy + 34], fill=NAVY)
    motif_trend(pen, cx, cy - 8, s * 0.9, falling=False, colour=BRICK)


def art_football(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (206, 226, 196))
    cx, cy, s = _centre(x, y, w, h)
    for k in range(5):
        yy = y + 12 + k * (h - 24) // 4
        pen.line([(x + 8, yy), (x + w - 8, yy)], fill=(255, 255, 255), width=3)
    pen.ellipse([cx - 58, cy - 30, cx + 58, cy + 30], fill=(122, 72, 32))
    pen.line([(cx - 34, cy), (cx + 34, cy)], fill=(255, 255, 255), width=5)
    for dx in [-24, -12, 0, 12, 24]:
        pen.line([(cx + dx, cy - 8), (cx + dx, cy + 8)], fill=(255, 255, 255),
                 width=4)
    pen.ellipse([cx + 40, cy - 52, cx + 58, cy - 34], fill=OCHRE)


def art_gavel(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (236, 228, 214))
    cx, cy, s = _centre(x, y, w, h)
    pen.line([(cx - 44, cy + 28), (cx + 30, cy - 46)], fill=(122, 72, 32),
             width=9)
    pen.rectangle([cx - 6, cy - 58, cx + 54, cy - 30], fill=NAVY)
    pen.rectangle([cx - 52, cy + 38, cx + 52, cy + 52], fill=(150, 132, 100))
    pen.rectangle([cx - 40, cy + 30, cx + 40, cy + 38], fill=(150, 132, 100))
    pen.ellipse([cx + 40, cy + 18, cx + 56, cy + 34], fill=OCHRE)


def art_scales(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (232, 230, 222))
    cx, cy, s = _centre(x, y, w, h)
    motif_scales(pen, cx, cy - 8, s * 0.85)
    pen.polygon([(cx - 56, cy + 30), (cx, cy + 18), (cx, cy + 48),
                 (cx - 56, cy + 60)], fill=(255, 255, 255), outline=NAVY)
    pen.polygon([(cx + 56, cy + 30), (cx, cy + 18), (cx, cy + 48),
                 (cx + 56, cy + 60)], fill=(255, 255, 255), outline=NAVY)
    for k in range(2):
        pen.line([(cx - 48, cy + 34 + k * 10), (cx - 8, cy + 26 + k * 10)],
                 fill=MUTED, width=3)
        pen.line([(cx + 8, cy + 26 + k * 10), (cx + 48, cy + 34 + k * 10)],
                 fill=MUTED, width=3)


def art_cricket(page, x, y, w, h):
    pen = page.draw
    _panel(pen, x, y, w, h, (206, 226, 196))
    cx, cy, s = _centre(x, y, w, h)
    pen.line([(x + 8, cy + 46), (x + w - 8, cy + 46)], fill=(255, 255, 255),
             width=3)
    for dx in [-14, 0, 14]:
        pen.rectangle([cx + dx - 4, cy - 6, cx + dx + 4, cy + 46], fill=OCHRE)
    pen.polygon([(cx - 52, cy - 40), (cx - 34, cy - 48), (cx - 6, cy + 6),
                 (cx - 22, cy + 14)], fill=(150, 100, 50))
    pen.ellipse([cx + 30, cy - 44, cx + 54, cy - 20], fill=BRICK)
    pen.arc([cx + 30, cy - 44, cx + 54, cy - 20], 0, 360, fill=CREAM, width=2)
    pen.ellipse([cx - 56, cy + 28, cx - 40, cy + 44], fill=TEAL)


ARTWORK = {
    "ballot": art_ballot, "shield": art_shield, "barrel": art_barrel,
    "atom": art_atom, "flame": art_flame, "calendar": art_calendar,
    "podium": art_podium, "helmet": art_helmet, "chart": art_chart,
    "football": art_football, "gavel": art_gavel, "scales": art_scales,
    "cricket": art_cricket,
}


def paint_art(page, kind, x, y, w, h):
    ARTWORK[kind](page, x, y, w, h)


# ------------------------------------------------------------------
# Page sections, painted top to bottom in reading order.
# ------------------------------------------------------------------
def region_bar():
    counts = DATA["kicker"]["region_counts"]
    order = ["ASIA", "AMERICAS", "EUROPE", "MIDDLE EAST", "GLOBAL",
             "AFRICA", "OCEANIA"]
    return "  ·  ".join(f"{r} {counts[r]}" for r in order if counts.get(r))


def draw_header(page):
    strap = load_font(SANS_BOLD, 22)
    k = DATA["kicker"]
    page.write(MARGIN, 28, "ONE DAY OF WORLD NEWS, ONE PICTURE", strap, NAVY)
    page.write(CANVAS - MARGIN, 28,
               f"{k['total_stories']} STORIES  ·  {k['regions']} REGIONS  ·  "
               "EVERY ONE FROM THIS FRIDAY",
               strap, NAVY, anchor="ra")
    page.rule(64)
    page.write(CANVAS // 2, 80, DATA["date"],
               load_font(SERIF_BOLD, 92), INK, anchor="ma")
    page.rule(176, width=4)
    page.write(CANVAS // 2, 188, region_bar(),
               load_font(SANS_BOLD, 20), MUTED, anchor="ma")
    page.rule(224)


def draw_timeline(page):
    top, height = 236, 100
    page.write(MARGIN, top - 4, "THE DAY IN UTC", load_font(SANS_BOLD, 18),
               BRICK)
    stamp_font = load_font(SANS_BOLD, 18)
    head_font = load_font(SANS, 18)
    items = DATA["timeline"]
    cell_w = (PAGE_W - (len(items) - 1) * 8) // len(items)
    for i, item in enumerate(items):
        x = MARGIN + i * (cell_w + 8)
        page.draw.rectangle([x, top + 24, x + cell_w, top + 24 + height - 24],
                            outline=RULE_GREY)
        page.write(x + 12, top + 30, item["time"], stamp_font, NAVY)
        lines = page.wrapped(item["mini_headline"], head_font, cell_w - 24)
        for j, line in enumerate(lines[:2]):
            page.write(x + 12, top + 56 + j * 22, line, head_font, INK)
    page.rule(top + 24 + height + 8)


def draw_figures(page):
    top = 356
    page.write(MARGIN, top, "THE DAY IN NUMBERS", load_font(SANS_BOLD, 18),
               BRICK)
    figure_font = load_font(SERIF_BOLD, 42)
    caption_font = load_font(SANS, 16)
    items = DATA["day_in_numbers"]
    cell_w = (PAGE_W - (len(items) - 1) * 8) // len(items)
    for i, item in enumerate(items):
        x = MARGIN + i * (cell_w + 8)
        page.write(x + 8, top + 26, item["value"], figure_font, NAVY)
        lines = page.wrapped(item["label"], caption_font, cell_w - 16)
        for j, line in enumerate(lines[:2]):
            page.write(x + 8, top + 76 + j * 20, line, caption_font, MUTED)
    page.rule(top + 120)


def _headline_and_deck(page, story, text_x, start_y, wrap_width,
                       headline_font, deck_font, headline_step, deck_step,
                       headline_max, deck_max, overflow):
    y = start_y
    hlines = page.wrapped(story["headline"], headline_font, wrap_width)
    if len(hlines) > headline_max:
        overflow.append((story["n"], "headline", story["headline"]))
    for line in hlines[:headline_max]:
        page.write(text_x, y, line, headline_font, INK)
        y += headline_step
    dlines = page.wrapped(story["deck"], deck_font, wrap_width)
    if len(dlines) > deck_max:
        overflow.append((story["n"], "deck", story["deck"]))
    for line in dlines[:deck_max]:
        page.write(text_x, y, line, deck_font, INK)
        y += deck_step
    return y


def draw_leads(page, overflow):
    top, height = 488, 296
    width = (PAGE_W - 2 * 24) // 3
    label_font = load_font(SANS_BOLD, 16)
    status_font = load_font(SANS_BOLD, 16)
    headline_font = load_font(SERIF_BOLD, 28)
    deck_font = load_font(SERIF, 18)
    number_font = load_font(SERIF_BOLD, 26)
    for i, story in enumerate(DATA["pictured"][:3]):
        x = MARGIN + i * (width + 24)
        page.draw.rectangle([x, top, x + width, top + height],
                            fill=CARD_CREAM, outline=RULE_GREY)
        paint_art(page, story["art"], x + 2, top + 2, width - 4, 108)
        page.draw.ellipse([x + 16, top + 116, x + 60, top + 160], fill=NAVY)
        page.write(x + 38, top + 120, str(story["n"]), number_font, CREAM,
                   anchor="ma")
        page.write(x + 72, top + 120,
                   story["region"] + " · " + story["topic"], label_font, BRICK)
        page.write(x + 72, top + 142, story["status_label"], status_font, TEAL)
        _headline_and_deck(page, story, x + 16, top + 168, width - 32,
                           headline_font, deck_font, 30, 22, 2, 3, overflow)


def draw_cards(page, overflow):
    top, height = 796, 256
    width = (PAGE_W - 4 * 16) // 5
    headline_font = load_font(SERIF_BOLD, 22)
    deck_font = load_font(SERIF, 18)
    number_font = load_font(SERIF_BOLD, 20)
    label_font = load_font(SANS_BOLD, 14)
    status_font = load_font(SANS_BOLD, 14)
    for i, story in enumerate(DATA["pictured"][3:]):
        row, col = divmod(i, 5)
        x = MARGIN + col * (width + 16)
        y = top + row * (height + 16)
        page.draw.rectangle([x, y, x + width, y + height],
                            fill=CARD_CREAM, outline=RULE_GREY)
        paint_art(page, story["art"], x + 2, y + 2, width - 4, 92)
        page.draw.ellipse([x + 12, y + 100, x + 44, y + 132], fill=NAVY)
        page.write(x + 28, y + 102, str(story["n"]), number_font, CREAM,
                   anchor="ma")
        page.write(x + 52, y + 102,
                   story["region"] + " · " + story["topic"], label_font, BRICK)
        page.write(x + 52, y + 120, story["status_label"], status_font, TEAL)
        _headline_and_deck(page, story, x + 12, y + 142, width - 24,
                           headline_font, deck_font, 24, 22, 2, 2, overflow)


# ------------------------------------------------------------------
# Bottom third: the pinned map on the left, the briefs on the right.
# ------------------------------------------------------------------
MAP_LEFT = MARGIN
MAP_WIDTH = 784
MAP_TOP = 1328 + 76
MAP_BOTTOM = 1328 + 392
MAP_RIGHT = MAP_LEFT + MAP_WIDTH - 16
LAND_FILL = (232, 220, 194)
LAND_EDGE = (185, 172, 141)

CONTINENT_OUTLINES = [
    [[-168, 66], [-140, 70], [-125, 72], [-110, 73], [-95, 80], [-85, 80],
     [-75, 73], [-65, 60], [-55, 52], [-60, 46], [-70, 42], [-75, 35],
     [-80, 26], [-85, 30], [-90, 21], [-97, 16], [-105, 20], [-115, 28],
     [-125, 40], [-125, 49], [-140, 60], [-155, 58], [-168, 66]],
    [[-80, 10], [-75, 11], [-70, 12], [-62, 10], [-52, 5], [-50, 0],
     [-35, -8], [-40, -20], [-48, -28], [-58, -35], [-65, -41], [-70, -54],
     [-73, -37], [-70, -20], [-80, -5], [-80, 10]],
    [[-17, 15], [-10, 31], [0, 36], [10, 37], [20, 32], [32, 31], [35, 28],
     [43, 12], [51, 11], [48, 0], [40, -10], [35, -18], [28, -33], [20, -35],
     [12, -18], [9, 4], [-8, 4], [-17, 15]],
    [[-10, 36], [-9, 43], [-2, 48], [0, 51], [5, 53], [8, 57], [10, 59],
     [18, 56], [21, 55], [24, 58], [30, 60], [30, 70], [40, 68], [55, 69],
     [70, 72], [90, 75], [110, 76], [130, 72], [150, 70], [170, 66],
     [178, 65], [170, 60], [162, 56], [158, 52], [142, 50], [140, 40],
     [135, 35], [130, 32], [122, 30], [120, 22], [110, 20], [105, 10],
     [100, 8], [98, 12], [92, 16], [88, 22], [80, 15], [77, 8], [72, 20],
     [66, 25], [60, 25], [57, 26], [52, 28], [48, 30], [44, 29], [40, 36],
     [36, 36], [30, 36], [26, 38], [23, 36], [19, 40], [15, 44], [12, 44],
     [8, 44], [3, 43], [-2, 37], [-6, 36], [-10, 36]],
    [[113, -22], [114, -30], [115, -35], [124, -33], [130, -32], [137, -35],
     [140, -38], [147, -39], [150, -37], [153, -27], [146, -19], [142, -11],
     [135, -12], [132, -11], [126, -14], [122, -17], [114, -22]],
    [[-45, 60], [-30, 68], [-20, 70], [-25, 76], [-40, 80], [-58, 76],
     [-55, 70], [-45, 60]],
]

ISLANDS = [(130, 32, 6), (137, 36, 6), (141, 40, 6), (95, 5, 6), (105, -2, 6),
           (115, -8, 6), (125, -5, 6), (135, -4, 6), (167, -16, 4),
           (174, -41, 4), (18, -34, 4), (-3, 54, 4)]

# Nudges keep clustered pins readable (Europe 9/11/12, Pyongyang-Tokyo
# 4/8, Washington-Arlington 7/10).
PIN_NUDGES = {2: (0, -30), 4: (-32, -20), 7: (0, -28), 8: (34, 16),
              9: (-36, 14), 10: (34, 22), 11: (30, 26), 12: (40, -16)}


def _project(lon, lat):
    px = MAP_LEFT + (lon + 180) * (MAP_RIGHT - MAP_LEFT) / 360.0
    py = MAP_TOP + (85 - lat) * (MAP_BOTTOM - MAP_TOP) / 145.0
    return px, py


def draw_map(page):
    section_y = 1328
    page.write(MAP_LEFT, section_y + 16, "WHERE IT HAPPENED",
               load_font(SANS_BOLD, 20), BRICK)
    page.write(MAP_LEFT, section_y + 44,
               "Pins 1–13 match the pictured stories above.",
               load_font(SANS, 16), MUTED)
    page.draw.rectangle([MAP_LEFT, MAP_TOP, MAP_RIGHT, MAP_BOTTOM],
                        fill=(233, 226, 205), outline=RULE_GREY)
    for outline in CONTINENT_OUTLINES:
        page.draw.polygon([_project(lon, lat) for lon, lat in outline],
                          fill=LAND_FILL, outline=LAND_EDGE)
    for lon, lat, r in ISLANDS:
        px, py = _project(lon, lat)
        page.draw.ellipse([px - r, py - r, px + r, py + r],
                          fill=LAND_FILL, outline=LAND_EDGE)
    pin_font = load_font(SERIF_BOLD, 18)
    for story in DATA["pictured"]:
        px, py = _project(story["pin_lon"], story["pin_lat"])
        ox, oy = PIN_NUDGES.get(story["n"], (0, 0))
        qx, qy = px + ox, py + oy
        if (ox, oy) != (0, 0):
            page.draw.line([(px, py), (qx, qy)], fill=BRICK, width=2)
        page.draw.ellipse([qx - 16, qy - 16, qx + 16, qy + 16],
                          fill=NAVY, outline=CREAM, width=2)
        page.write(qx, qy - 14, str(story["n"]), pin_font, CREAM, anchor="ma")
    page.write(MAP_LEFT, MAP_BOTTOM + 12, region_bar(),
               load_font(SANS_BOLD, 16), MUTED)


def draw_briefs(page):
    section_y = 1328
    left = MAP_LEFT + MAP_WIDTH + 24
    width = CANVAS - MARGIN - left
    briefs = DATA["briefs"]
    first, last = briefs[0]["n"], briefs[-1]["n"]
    page.write(left, section_y + 16,
               f"ALSO ON FRIDAY — STORIES {first}–{last}",
               load_font(SANS_BOLD, 20), BRICK)
    body_font = load_font(SANS, 16)
    number_font = load_font(SANS_BOLD, 16)
    column_w = (width - 20) // 2
    split = (len(briefs) + 1) // 2
    too_wide = []
    for i, brief in enumerate(briefs):
        if i < split:
            column, row = 0, i
        else:
            column, row = 1, i - split
        x = left + column * (column_w + 20)
        y = section_y + 50 + row * 21
        page.write(x, y, str(brief["n"]) + ".", number_font, NAVY)
        page.write(x + 40, y, brief["text"], body_font, INK)
        if page.draw.textlength(brief["text"], font=body_font) > column_w - 40:
            too_wide.append((brief["n"], brief["text"]))
    if too_wide:
        print("BRIEF OVERFLOW (too wide for column):")
        for num, line in too_wide:
            print(" ", num, line)


def draw_date_check(page):
    top = 1836
    page.draw.rectangle([MARGIN, top, CANVAS - MARGIN, top + 96],
                        fill=(238, 230, 208), outline=RULE_GREY)
    page.write(MARGIN + 16, top + 10, "DATE CHECK", load_font(SANS_BOLD, 18),
               BRICK)
    dc = DATA["date_check"]
    body = ("Left out on purpose — broke before Friday: " +
            " · ".join(dc["excluded"]) +
            ".  Not yet: " + " · ".join(dc["upcoming"]) + ".")
    body_font = load_font(SANS, 18)
    for j, line in enumerate(page.wrapped(body, body_font, PAGE_W - 32)):
        page.write(MARGIN + 16, top + 36 + j * 22, line, body_font, INK)


def draw_footer(page):
    top = 1944
    page.rule(top)
    body = ("Every story here happened or was first reported on Friday "
            "27 November 2026. CLAIM = one side's account, not yet "
            "verified. Sources: " + ", ".join(DATA["sources_list"]) +
            ". Original drawings.")
    body_font = load_font(SANS, 16)
    for j, line in enumerate(page.wrapped(body, body_font, PAGE_W)):
        page.write(CANVAS // 2, top + 12 + j * 20, line, body_font, MUTED,
                   anchor="ma")


def build():
    overflow = []
    page = FrontPage()
    draw_header(page)
    draw_timeline(page)
    draw_figures(page)
    draw_leads(page, overflow)
    draw_cards(page, overflow)
    page.rule(1328)
    draw_map(page)
    draw_briefs(page)
    draw_date_check(page)
    draw_footer(page)

    if overflow:
        print("TEXT OVERFLOW (truncated):")
        for num, kind, text in overflow:
            print(" ", num, kind, ":", text)

    master_path = os.path.join(HERE, "master2048.png")
    entry_path = os.path.join(HERE, "entry.png")
    page.image.save(master_path)
    shrunk = page.image.resize((1024, 1024), Image.LANCZOS)
    shrunk.save(entry_path, optimize=True)
    print("saved master", page.image.size, "entry", shrunk.size)
    print("master bytes:", os.path.getsize(master_path))
    print("entry bytes:", os.path.getsize(entry_path))
    print("stories:", len(DATA["pictured"]) + len(DATA["briefs"]),
          "=", len(DATA["pictured"]), "pictured +",
          len(DATA["briefs"]), "briefs")


if __name__ == "__main__":
    build()
