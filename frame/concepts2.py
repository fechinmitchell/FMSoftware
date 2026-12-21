#!/usr/bin/env python3
"""Design concepts, round 2: gallery-style (mount board look), photo + medal on top, map below.
Based on the common pattern of commercial race frames: one frame colour, a mount with bevelled
apertures on a grid, generous even margins, minimal text."""
import os
import sys

import numpy as np
from shapely.geometry import Point, Polygon, box

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import concepts as C  # noqa: E402
M = C.M

OUT = C.OUT
MAP_W, MAP_H = C.MAP_W, C.MAP_H
PW, PH = C.PW, C.PH
C.COL.update({"black_pla": "#1c1c1e", "mat": "#f4f2ec", "frame_white": "#e9e6de", "redline": "#b81d25"})

MARGIN, GAP, FRAME_W, BOTTOM = 24.0, 16.0, 13.0, 34.0
W = MAP_W + 2 * MARGIN                   # 228
H = BOTTOM + MAP_H + GAP + PH + MARGIN   # ~334
MAT_Z, FRAME_Z = 6.0, 11.0


def bevel_cut(scene, colour, poly, z_top, depth=2.4, step=0.2):
    """Draw the mat surface with a 45 degree bevel down into `poly` (as stacked rings)."""
    z = z_top
    d = 0.0
    while d < depth - 1e-6:
        ring = poly.buffer(d + step, join_style="mitre").difference(poly.buffer(d, join_style="mitre"))
        scene.add(colour, ring, 0, z_top - (depth - d - step))
        d += step


def layout():
    map_r = box(MARGIN, BOTTOM, MARGIN + MAP_W, BOTTOM + MAP_H)
    ytop = BOTTOM + MAP_H + GAP
    photo = box(MARGIN, ytop, MARGIN + PW, ytop + PH)
    medal = box(MARGIN + PW + GAP, ytop, MARGIN + MAP_W, ytop + PH)
    return map_r, photo, medal


def build(frame_col, mat_col, accent=None, caption=None, medal_ribbon="ribbon", fname="", title=""):
    s = C.Scene()
    outer = C.rrect(0, 0, W, H, 3)
    map_r, photo, medal = layout()
    mat_inner = outer.buffer(-FRAME_W, join_style="mitre")
    # frame moulding (raised border)
    s.add(frame_col, outer.difference(mat_inner), 0, FRAME_Z)
    # mat with bevelled apertures
    holes = map_r.union(photo).union(medal)
    s.add(mat_col, mat_inner.difference(holes.buffer(2.4, join_style="mitre")), 0, MAT_Z)
    for ap in (map_r, photo, medal):
        bevel_cut(s, mat_col, ap, MAT_Z)
    if accent:
        for ap in (map_r, photo, medal):
            s.add(accent, ap.buffer(5.0, join_style="mitre").difference(ap.buffer(4.4, join_style="mitre")),
                  MAT_Z, MAT_Z + 0.4)
    # back board inside the medal aperture
    s.add(mat_col, medal, 0, 1.0)
    # contents
    s.add_map(MARGIN, BOTTOM, 0.0)
    s.polaroid(photo.centroid.x, photo.centroid.y, 1.0)
    mx, my = medal.centroid.x, medal.bounds[3] - 6
    s.add("yellow", Point(mx, my).buffer(2.0), 1.0, 4.0)          # small hidden hook
    s.medal(mx, my, 1.0, drop=60, r=30, ribbon=medal_ribbon)
    s.parts = [p for p in s.parts if not (p[0].startswith("yellow") and p[1].bounds[1][2] > 6.5)]
    if caption:
        g = C.text(caption, 3.2)
        # letter-spaced caption under the medal aperture
        from shapely import affinity
        x0, y0, x1, y1 = g.bounds
        g = affinity.scale(g, 1.0, 1.0)
        g = affinity.translate(g, W / 2 - (x0 + x1) / 2, (FRAME_W + BOTTOM - 2.4) / 2 - (y0 + y1) / 2)
        s.add(accent or "black", g, MAT_Z, MAT_Z + 0.4)
    s.render(os.path.join(OUT, fname), title)


def spaced(t):
    return " ".join(t)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    build("frame_white", "mat", caption=spaced("FINISHER"), fname="v2_a_all_white.png",
          title="A · All white gallery frame: bevelled mount, photo + medal on top, map below")
    build("black_pla", "mat", caption=spaced("FINISHER"), fname="v2_b_black_frame_white_mount.png",
          title="B · Black frame (your black PETG), white mount: classic gallery")
    build("frame_white", "mat", accent="redline", caption=spaced("FINISHER") + "   ·   " + spaced("2:16"), fname="v2_c_white_red_line.png",
          title="C · White with one fine red line round each opening, small spaced caption")
    build("green", "mat", caption=spaced("FINISHER"), fname="v2_d_green_frame.png",
          title="D · Deep green frame, white mount")
    print("done")
