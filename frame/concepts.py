#!/usr/bin/env python3
"""Design concepts (renders only): Polaroid on top, map underneath, medal. One PNG per design."""
import math
import os
import sys

import numpy as np
import trimesh
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpx-map"))
import make_map as M  # noqa: E402

GM = os.path.join(HERE, "..", "gpx-map", "out_click_single")
OUT = os.path.join(HERE, "out", "concepts")
MAP_W, MAP_H = 180.0, 152.6
PW, PH, PIMG = 88.0, 107.0, 79.0
COL = {"white": "#f3f1ea", "red": "#c8202a", "green": "#1d8a3e", "yellow": "#f0c419", "black": "#2a2a2a",
       "photo": "#7d9bb5", "ribbon": "#c8202a", "gold": "#e8b923", "polaroid": "#fbfbf6"}


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def text(s, cap):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    g = Polygon()
    for r in TextPath((0, 0), s, size=cap / 0.73, prop=fp).to_polygons():
        if len(r) >= 3:
            g = g.symmetric_difference(Polygon(r).buffer(0))
    return M.polys_only(g)


def place_text(s, cap, cx, cy, rot=0):
    g = text(s, cap)
    x0, y0, x1, y1 = g.bounds
    g = affinity.translate(g, cx - (x0 + x1) / 2, cy - (y0 + y1) / 2)
    return affinity.rotate(g, rot, origin=(cx, cy)) if rot else g


def star(cx, cy, r, inner=0.42, rot=0):
    return Polygon([(cx + math.cos(math.radians(90 + rot + 36 * k)) * (r if k % 2 == 0 else r * inner),
                     cy + math.sin(math.radians(90 + rot + 36 * k)) * (r if k % 2 == 0 else r * inner))
                    for k in range(10)])


class Scene:
    def __init__(self):
        self.parts = []

    def add(self, colour, geom, z0, z1):
        if geom is None or geom.is_empty:
            return
        t = M.to_trimesh(M.slab(geom, z0, z1))
        name = f"{colour}_{len(self.parts)}"
        M.PREVIEW_COLOURS[name] = COL[colour]
        self.parts.append((name, t))

    def add_map(self, x, y, z):
        for f, dz, c in (("stl/body.stl", 0, "black"), ("stl/route_insert.stl", 0.8, "red"),
                         ("verify/letters_in_place.stl", 0, "white")):
            t = trimesh.load(os.path.join(GM, f))
            t.apply_translation((x, y, z + dz))
            name = f"{c}_{len(self.parts)}"
            M.PREVIEW_COLOURS[name] = COL[c]
            self.parts.append((name, t))

    def polaroid(self, cx, cy, z, rot=0):
        card = box(cx - PW / 2, cy - PH / 2, cx + PW / 2, cy + PH / 2)
        img = box(cx - PIMG / 2, cy + PH / 2 - 4.5 - PIMG, cx + PIMG / 2, cy + PH / 2 - 4.5)
        card, img = (affinity.rotate(g, rot, origin=(cx, cy)) for g in (card, img))
        self.add("polaroid", card, z, z + 1.0)
        self.add("photo", img, z + 1.0, z + 1.05)
        return card

    def medal(self, px, py, z, drop=55, r=34, ribbon="ribbon"):
        """Peg at (px, py); ribbon V down to a gold medal."""
        cy = py - drop
        for s in (-1, 1):
            strip = Polygon([(px + s * 2, py + 3), (px + s * 14, py + 3), (px + s * 5, cy + r * 0.6),
                             (px - s * 3 + s * 0, cy + r * 0.6)])
            self.add(ribbon, strip, z + 1.0, z + 1.6)
        self.add("gold", Point(px, cy).buffer(r, quad_segs=48), z + 1.6, z + 4.0)
        self.add("yellow", Point(px, cy).buffer(r - 4, quad_segs=48).difference(
            Point(px, cy).buffer(r - 6, quad_segs=48)), z + 4.0, z + 4.5)
        self.add("yellow", star(px, cy, r * 0.45), z + 4.0, z + 4.8)
        self.add("yellow", star(px, py, 8), z + 1.6, z + 6.0)            # the star peg head

    def render(self, path, title):
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        im1 = M.render(self.parts, "top", (1100, 1600))
        im2 = M.render(self.parts, "angled", (1300, 1600))
        fig, ax = plt.subplots(1, 2, figsize=(17, 11), dpi=100, gridspec_kw={"width_ratios": [11, 13]})
        for a, im in zip(ax, (im1, im2)):
            a.imshow(np.clip(im, 0, 1))
            a.axis("off")
        fig.patch.set_facecolor("#e9e6df")
        fig.suptitle(title, fontsize=20, color="#333", y=0.97)
        fig.tight_layout(rect=(0, 0, 1, 0.94))
        fig.savefig(path, facecolor=fig.get_facecolor())
        plt.close(fig)


RT = 9.8                                   # frame front face
W = 200.0


def design_gallery():
    """1 - Gallery: clean white frame, tilted Polaroid, thin red bead, medal hangs below."""
    s = Scene()
    H = 300.0
    outer = rrect(0, 0, W, H, 8)
    mapwin = rrect(10, 10, 10 + MAP_W, 10 + MAP_H, 8)
    s.add("white", outer.difference(mapwin.buffer(-2)), 0, RT)
    s.add_map(10, 10, 3.2)
    s.add("red", mapwin.buffer(1.2).difference(mapwin.buffer(0)), RT, RT + 0.8)
    card = s.polaroid(W / 2, 10 + MAP_H + 12 + PH / 2 + 4, RT - 1.0, rot=-4)
    s.add("red", place_text("FINISHER", 6.0, W / 2, H - 9), RT, RT + 0.8)
    s.medal(W / 2, 4, RT, drop=48)
    s.render(os.path.join(OUT, "design_1_gallery.png"),
             "1 · Gallery: white, red details, tilted Polaroid, medal hangs underneath")


def design_arch():
    """2 - Arch: arched top, Polaroid in the arch, medal beside it, yellow star accents."""
    s = Scene()
    H = 300.0
    body = box(0, 0, W, H - W / 2).union(Point(W / 2, H - W / 2).buffer(W / 2, quad_segs=96))
    body = body.intersection(rrect(0, 0, W, H + 50, 10))
    mapwin = rrect(10, 10, 10 + MAP_W, 10 + MAP_H, 8)
    s.add("green", body.difference(mapwin.buffer(-2)), 0, RT)
    s.add_map(10, 10, 3.2)
    arch = box(14, 0, W - 14, H - W / 2).union(Point(W / 2, H - W / 2).buffer(W / 2 - 14, quad_segs=96))
    bead = arch.difference(arch.buffer(-1.4)).intersection(box(0, 10 + MAP_H + 6, W, H))
    s.add("white", bead, RT, RT + 0.8)
    s.add("white", mapwin.buffer(1.2).difference(mapwin), RT, RT + 0.8)
    s.polaroid(W / 2 - 22, 10 + MAP_H + 16 + PH / 2, RT - 1.0, rot=3)
    for (x, y, r) in ((W / 2 + 50, H - 30, 6), (W / 2 - 66, H - 52, 4), (W / 2 + 70, H - 70, 3.5)):
        s.add("yellow", star(x, y, r), RT, RT + 0.8)
    s.add("white", place_text("2026", 7.0, W / 2 + 62, 10 + MAP_H + 14), RT, RT + 0.8)
    s.medal(W / 2 + 60, 10 + MAP_H + 100, RT, drop=50, r=26)
    s.render(os.path.join(OUT, "design_2_arch.png"),
             "2 · Arch: green arch, white details, yellow stars, medal beside the photo")


def design_finish_line():
    """3 - Finish line: red frame, checkered band between photo and map, medal on the left."""
    s = Scene()
    H = 300.0
    outer = rrect(0, 0, W, H, 6)
    mapwin = rrect(10, 10, 10 + MAP_W, 10 + MAP_H, 8)
    s.add("red", outer.difference(mapwin.buffer(-2)), 0, RT)
    s.add_map(10, 10, 3.2)
    y0 = 10 + MAP_H + 4
    sq = 6.0
    checks = [box(10 + i * sq, y0 + j * sq, 10 + (i + 1) * sq, y0 + (j + 1) * sq)
              for i in range(int(MAP_W / sq)) for j in range(2) if (i + j) % 2 == 0]
    s.add("white", unary_union(checks).buffer(-0.15, join_style="mitre"), RT, RT + 0.8)
    s.add("white", box(10, y0 - 1.0, 10 + MAP_W, y0 - 0.2).union(
        box(10, y0 + 2 * sq + 0.2, 10 + MAP_W, y0 + 2 * sq + 1.0)), RT, RT + 0.8)
    s.polaroid(W - 10 - PW / 2 - 4, H - 10 - PH / 2 - 4, RT - 1.0, rot=-2)
    s.add("white", place_text("FINISHER", 7.5, 52, H - 22), RT, RT + 0.8)
    s.add("yellow", place_text("21.1", 9.0, 52, H - 40), RT, RT + 0.8)
    s.medal(52, H - 62, RT, drop=48, r=28)
    s.render(os.path.join(OUT, "design_3_finish_line.png"),
             "3 · Finish line: red frame, white checkered band, FINISHER, medal beside the photo")


def design_tiles():
    """4 - Floating tiles: three rounded tiles with gaps (map, photo, medal), joined behind."""
    s = Scene()
    gap = 6.0
    mt = rrect(0, 0, W, MAP_H + 20, 10)
    mapwin = rrect(10, 10, 10 + MAP_W, 10 + MAP_H, 8)
    s.add("white", mt.difference(mapwin.buffer(-2)), 0, RT)
    s.add_map(10, 10, 3.2)
    s.add("green", mapwin.buffer(1.2).difference(mapwin), RT, RT + 0.8)
    y1 = MAP_H + 20 + gap
    pt = rrect(0, y1, 112, y1 + PH + 18, 10)
    s.add("white", pt, 0, RT)
    s.polaroid(56, y1 + 9 + PH / 2, RT, rot=0)
    s.add("green", pt.difference(pt.buffer(-3)).difference(pt.buffer(-4.4)) if False else
          pt.buffer(-3).difference(pt.buffer(-4.2)), RT, RT + 0.8)
    mt2 = rrect(112 + gap, y1, W, y1 + PH + 18, 10)
    s.add("green", mt2, 0, RT)
    s.add("white", place_text("FINISHER", 6.0, (112 + gap + W) / 2, y1 + PH + 6, rot=0), RT, RT + 0.8)
    s.add("white", place_text("2:16", 9.0, (112 + gap + W) / 2, y1 + 16), RT, RT + 0.8)
    s.medal((112 + gap + W) / 2, y1 + PH - 6, RT, drop=44, r=30)
    # hidden back bars (shown thin at the gaps)
    s.add("white", box(30, MAP_H + 18, 40, y1 + 2).union(box(160, MAP_H + 18, 170, y1 + 2))
          .union(box(108, y1 + 20, 122, y1 + 30)), 0, 3.0)
    s.render(os.path.join(OUT, "design_4_tiles.png"),
             "4 · Floating tiles: white + green, three tiles (photo, medal, map) with shadow gaps")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in (design_gallery, design_arch, design_finish_line, design_tiles):
        f()
        print("done", f.__name__)
