#!/usr/bin/env python3
"""Two-piece Christmas photo ornament: no supports, two PLA colours (one filament swap).

    ../gpx-map/.venv/bin/python make_ornament.py

Pieces (both print flat, no supports):
  front  - lace-edged bauble frame with a round photo window. Base in colour 1 (cream);
           the raised details (F ♥ S, MERRY CHRISTMAS, snowflakes, rims, cap) switch to colour 2 (red)
           with ONE filament change at the layer printed in the log.
  back   - solid back in one colour, a shallow pocket for the photo and 4 pins; the outside face
           (on the plate) carries "F ♥ S · 2026" engraved.
Put the photo (cut with photo_template.pdf) in the pocket, press the front onto the pins.
"""
import math
import os
import sys

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import unary_union

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "gpx-map"))
import make_map as M  # noqa: E402  (slab, union, to_trimesh, write_3mf, render, polys_only)

# ---------------- CONFIG ----------------
TOP_TEXT = "F ♥ S"
BOTTOM_TEXT = "MERRY CHRISTMAS"
BACK_TEXT = "F ♥ S · 2026"
OUT_DIR = "out"

R_BODY = 38.5            # bauble radius (scallops add ~2.4 mm)
N_SCALLOPS = 30
R_WINDOW = 26.0          # visible photo circle (52 mm)
R_PHOTO = 28.5           # photo is cut to 57 mm
FRONT_BASE = 2.4         # front plate thickness (colour 1)
DETAIL_H = 0.8           # raised details (colour 2)
BACK_T = 2.6             # back plate thickness
PHOTO_POCKET = 0.45      # photo paper is ~0.25 mm
PIN_D, PIN_H = 3.0, 1.6
PIN_HOLE_D = 3.25        # snug press fit in PLA
PIN_R, PIN_ANGLES = 33.0, (30, 150, 210, 330)
LAYER = 0.2              # 0.2 mm layers recommended (0.2 mm first layer)
# ----------------------------------------


def glyphs(text, cap):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    g = Polygon()
    for r in TextPath((0, 0), text, size=cap / 0.73, prop=fp).to_polygons():
        if len(r) >= 3:
            g = g.symmetric_difference(Polygon(r).buffer(0))
    return M.polys_only(g)


def warp(g, fn):
    """Apply a point mapping to every vertex of a (multi)polygon (densified first)."""
    g = g.segmentize(0.25)
    out = []
    for p in getattr(g, "geoms", [g]):
        ext = [fn(x, y) for x, y in p.exterior.coords]
        holes = [[fn(x, y) for x, y in r.coords] for r in p.interiors]
        out.append(Polygon(ext, holes).buffer(0))
    return unary_union(out)


def arc_text(text, cap, r_base, top=True, track=1.0):
    g = glyphs(text, cap)
    x0, _, x1, _ = g.bounds
    g = affinity.translate(g, -(x0 + x1) / 2, 0)
    if top:   # reads left->right over the top, letters point outward
        return warp(g, lambda u, v: ((r_base + v) * math.cos(math.pi / 2 - u * track / r_base),
                                     (r_base + v) * math.sin(math.pi / 2 - u * track / r_base)))
    # bottom: reads left->right under the window, letters point to the centre
    return warp(g, lambda u, v: ((r_base - v) * math.cos(-math.pi / 2 + u * track / r_base),
                                 (r_base - v) * math.sin(-math.pi / 2 + u * track / r_base)))


def snowflake(c, size):
    arms = []
    for k in range(6):
        a = math.radians(90 + 60 * k)
        tip = (c[0] + size * math.cos(a), c[1] + size * math.sin(a))
        arms.append(LineString([c, tip]))
        for f, l in ((0.55, 0.38), (0.8, 0.24)):            # little side branches
            b = (c[0] + f * size * math.cos(a), c[1] + f * size * math.sin(a))
            for s in (-1, 1):
                aa = a + s * math.radians(45)
                arms.append(LineString([b, (b[0] + l * size * math.cos(aa), b[1] + l * size * math.sin(aa))]))
    return unary_union(arms).buffer(0.45, cap_style="round").union(Point(c).buffer(1.1))


def outline():
    body = Point(0, 0).buffer(R_BODY, quad_segs=64)
    sc = [Point(R_BODY * math.cos(2 * math.pi * k / N_SCALLOPS),
                R_BODY * math.sin(2 * math.pi * k / N_SCALLOPS)).buffer(2.6, quad_segs=16)
          for k in range(N_SCALLOPS)]
    body = unary_union([body] + sc)
    cap = box(-8, R_BODY - 2, 8, R_BODY + 6.5).buffer(1.2, quad_segs=8)
    loop = Point(0, R_BODY + 10.0).buffer(5.0, quad_segs=32)
    hole = Point(0, R_BODY + 10.5).buffer(2.4, quad_segs=32)
    return unary_union([body, cap, loop]).difference(hole), hole


def build():
    shape, hole = outline()
    window = Point(0, 0).buffer(R_WINDOW, quad_segs=96)
    pins = [Point(PIN_R * math.cos(math.radians(a)), PIN_R * math.sin(math.radians(a))) for a in PIN_ANGLES]

    # ---- raised details (colour 2) ----
    det = [
        Point(0, 0).buffer(R_WINDOW + 1.3).difference(window),                         # window rim
        Point(0, 0).buffer(R_BODY - 1.0).difference(Point(0, 0).buffer(R_BODY - 2.2)),  # outer rim
        arc_text(TOP_TEXT, 6.0, 29.7, top=True, track=1.15),
        arc_text(BOTTOM_TEXT, 4.6, 35.4, top=False),
        snowflake((-32.0, 0.0), 3.6), snowflake((32.0, 0.0), 3.6),
    ]
    # dots between the snowflakes and the text
    for s in (-1, 1):
        for a in (22, 158):
            ang = math.radians(a if s > 0 else -a)
            det.append(Point(32.0 * math.cos(ang), 32.0 * math.sin(ang)).buffer(0.9))
    # bauble cap: raised with three grooves, plus a ring round the hanging hole
    cap = box(-8, R_BODY - 0.6, 8, R_BODY + 6.5).buffer(1.2, quad_segs=8)
    for x in (-4, 0, 4):
        cap = cap.difference(box(x - 0.45, R_BODY + 0.9, x + 0.45, R_BODY + 5.6))
    det += [cap, Point(0, R_BODY + 10.5).buffer(4.2).difference(hole.buffer(0.6))]
    det = unary_union(det).intersection(shape.buffer(-0.6)).difference(window)
    det = M.clean(det)

    front = M.slab(shape.difference(window), 0, FRONT_BASE)
    front = front - M.union([M.slab(p.buffer(PIN_HOLE_D / 2, quad_segs=24), -1, PIN_H + 0.3) for p in pins])
    detail = M.slab(det, FRONT_BASE - 0.02, FRONT_BASE + DETAIL_H)

    # ---- back ----
    back = M.slab(shape, 0, BACK_T)
    back = back - M.slab(Point(0, 0).buffer(R_PHOTO + 0.3, quad_segs=96), BACK_T - PHOTO_POCKET, BACK_T + 1)
    # thumb notch so the photo lifts out
    back = back - M.slab(Point(0, -(R_PHOTO + 0.3)).buffer(2.5), BACK_T - PHOTO_POCKET, BACK_T + 1)
    pin_m = []
    for p in pins:
        pin_m += [M.slab(p.buffer(PIN_D / 2, quad_segs=24), BACK_T - 0.02, BACK_T + PIN_H - 0.3),
                  M.slab(p.buffer(PIN_D / 2 - 0.3, quad_segs=24), BACK_T + PIN_H - 0.32, BACK_T + PIN_H)]
    back = M.union([back] + pin_m)
    # engraved on the outside face (which prints on the plate): mirrored so it reads from behind
    bt = glyphs(BACK_TEXT, 5.0)
    x0, y0, x1, y1 = bt.bounds
    bt = affinity.translate(bt, -(x0 + x1) / 2, -(y0 + y1) / 2)
    bt = affinity.scale(bt, -1, 1, origin=(0, 0))
    back = back - M.slab(M.clean(bt), -1, 0.6)
    return {"front_base": front, "front_details": detail, "back": back}, shape


def photo_template(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    w, h = 210 / 25.4, 297 / 25.4
    fig = plt.figure(figsize=(w, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 210)
    ax.set_ylim(0, 297)
    ax.set_aspect("equal")
    ax.axis("off")
    for cx, cy in ((60, 200), (150, 200), (60, 110), (150, 110)):
        ax.add_patch(plt.Circle((cx, cy), R_PHOTO, fill=False, lw=0.6, color="k"))
        ax.add_patch(plt.Circle((cx, cy), R_WINDOW, fill=False, lw=0.4, ls="--", color="0.5"))
    ax.text(105, 265, "Photo template - print at 100% / actual size", ha="center", fontsize=12)
    ax.text(105, 255, f"Cut on the solid line ({2*R_PHOTO:.0f} mm). Dashed = visible window "
            f"({2*R_WINDOW:.0f} mm): keep faces inside it.", ha="center", fontsize=8)
    ax.plot([20, 70], [40, 40], "k", lw=1)
    ax.text(45, 43, "50 mm check line", ha="center", fontsize=8)
    fig.savefig(path)
    plt.close(fig)


def main():
    os.makedirs(os.path.join(OUT_DIR, "stl"), exist_ok=True)
    S, shape = build()
    front = M.union([S["front_base"], S["front_details"]])
    parts = {"front": front, **S}
    meshes = {}
    ok = True
    for n, m in parts.items():
        tm = M.to_trimesh(m)
        wt = tm.is_watertight and tm.volume > 0
        ok &= wt
        lo, hi = tm.bounds
        print(f"{n:<14} watertight={wt}  {hi[0]-lo[0]:.1f} x {hi[1]-lo[1]:.1f} x {hi[2]-lo[2]:.2f} mm  "
              f"{len(tm.faces):,} tris")
        meshes[n] = tm
    # pins vs holes when assembled (front sits on top of the back)
    asm = S["front_base"].translate((0, 0, BACK_T))
    ov = (asm ^ S["back"]).volume()
    print(f"overlap front/back when assembled: {ov:.4f} mm^3")
    ok &= ov < 0.01
    # exports: lay back next to front on a 256 plate
    off_f, off_b = (128 - 45, 128), (128 + 45, 128)
    for n in ("front", "front_base", "front_details", "back"):
        t = meshes[n].copy()
        t.apply_translation((*(off_b if n == "back" else off_f), 0))
        t.export(os.path.join(OUT_DIR, "stl", f"ornament_{n}.stl"))
    M.write_3mf(os.path.join(OUT_DIR, "ornament_front_2colour.3mf"),
                [("front_base", meshes["front_base"]), ("front_details", meshes["front_details"])], off_f)
    photo_template(os.path.join(OUT_DIR, "photo_template.pdf"))
    n = int(round(FRONT_BASE / LAYER)) + 1
    print(f"Colour change: with {LAYER} mm layers the details start at Z {FRONT_BASE:.2f}: "
          f"add the filament change (pause) on layer {n} (slider shows {FRONT_BASE + LAYER:.2f}).")

    # preview
    M.PREVIEW_COLOURS.update({"front_base": "#efe6d2", "front_details": "#c4161c", "back": "#c4161c"})
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fb, fd, bk = meshes["front_base"], meshes["front_details"], meshes["back"]
    back_flip = bk.copy()
    back_flip.apply_transform(np.diag([-1, 1, -1, 1]))   # view the back from behind
    back_flip.apply_translation((0, 0, BACK_T))
    views = [("front", M.render([("front_base", fb), ("front_details", fd)], "top", (1200, 1200))),
             ("angled", M.render([("front_base", fb), ("front_details", fd)], "angled", (1200, 1200))),
             ("back (seen from behind)", M.render([("back", back_flip)], "top", (1200, 1200))),
             ("back as printed (pocket + pins)", M.render([("back", bk)], "angled", (1200, 1200)))]
    fig, ax = plt.subplots(1, 4, figsize=(32, 8.6), dpi=90)
    for a, (t, im) in zip(ax, views):
        a.imshow(np.clip(im, 0, 1))
        a.set_title(t, color="w", fontsize=16)
        a.axis("off")
    fig.patch.set_facecolor("#222226")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT_DIR, "preview.png"), facecolor=fig.get_facecolor())
    print("all OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
