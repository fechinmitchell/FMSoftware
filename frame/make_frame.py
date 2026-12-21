#!/usr/bin/env python3
"""Wall frame for the race map + a Polaroid + the medal. Prints without supports, in
separate pieces so each can be its own colour (red / white / green / yellow PLA).

    ../gpx-map/.venv/bin/python make_frame.py

Pieces
  map_frame     holds the map tile (slides in from the top, chamfered lips hold its edges)
  photo_panel   Polaroid slot (slides in from the top) + "FINISHER" + hole for the medal peg
  top_cap       closes the map slot from above (gravity keeps it in; it locks the map)
  medal_peg     star-headed peg: the medal ribbon hangs on it
  key x2        bow-tie keys, pressed into the back to join frame and panel
Both main pieces have one raised accent layer (bead + text): pause for a filament change on
the layer printed in the log. Two keyholes on the back hang it on two screws/nails.
All lips and overhangs are 45 degree stair-steps (0.1 mm), so nothing needs support.
"""
import math
import os
import sys

import numpy as np
from shapely import affinity
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpx-map"))
import make_map as M  # noqa: E402

# ---------------- CONFIG ----------------
MAP_W, MAP_H, MAP_R = 180.0, 152.6, 8.0     # the printed map tile (gpx-map/out_click_single)
MAP_BASE = 3.0                              # its base plate thickness
EDGE_FEATURE_H = 0.8                        # tallest feature within 3 mm of its edge (measured)
POLAROID = (88.0, 107.0)                    # Polaroid Originals i-Type/600. Instax Mini: (54, 86)
POLAROID_T = 1.4                            # slot height (photo ~1 mm)
PANEL_TEXT = "FINISHER"
RIM = 10.0                                  # frame border width
BP = 3.2                                    # back plate
CLR = 0.25                                  # map / photo clearance per side
LIP_MAP = 2.0                               # how far the lips reach over the map edge
LIP_PHOTO = 3.4                             # ... over the Polaroid's white border
LIP_T = 0.9                                 # lip thickness above the chamfer
ACCENT_H = 0.8                              # raised accent (second colour)
STEP = 0.1                                  # stair-step size of the 45 degree chamfers
PANEL_W = 104.0
PEG_HOLE_D, PEG_D = 8.2, 7.9
KEY_CLR = 0.15
LAYER, FIRST = 0.2, 0.2
OUT = os.path.join(HERE, "out")
# ----------------------------------------

M_SLOT = MAP_BASE + CLR                     # map slot height
LIP0 = BP + MAP_BASE + EDGE_FEATURE_H - 0.1  # lip underside at the slot edge (z(d) = LIP0 + d)
RT = LIP0 + LIP_MAP + LIP_T                 # front face height
RT = math.ceil(RT / LAYER - 1e-6) * LAYER   # on a layer boundary
H = RIM + MAP_H + 2 * CLR + RIM             # overall height
W_A = RIM + MAP_W + 2 * CLR + RIM


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def sweep_up(p, ytop=H + 20):
    """Convex shape + everything above it (slots open at the top)."""
    x0, y0, x1, y1 = p.bounds
    return unary_union([p, box(x0, (y0 + y1) / 2, x1, ytop)])


def chamfer_cut(outline, z_slot0, z_lip0, reach, z_top):
    """Material to remove for a slot whose outline is `outline` from z_slot0, with 45 degree lips
    starting at z_lip0 and reaching `reach` inwards, up to z_top. Open at the top."""
    cuts = [M.slab(sweep_up(outline), z_slot0, z_lip0 + STEP)]
    z = z_lip0
    while z < z_top:
        d = min(z - z_lip0 + STEP, reach)
        cuts.append(M.slab(sweep_up(outline.buffer(-d, quad_segs=16)), z, min(z + STEP, z_top) + 0.001))
        z += STEP
    cuts.append(M.slab(sweep_up(outline.buffer(-reach, quad_segs=16)), z_lip0 + reach, z_top + 1))
    return M.union(cuts)


def text_poly(s, cap):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    g = Polygon()
    for r in TextPath((0, 0), s, size=cap / 0.73, prop=fp).to_polygons():
        if len(r) >= 3:
            g = g.symmetric_difference(Polygon(r).buffer(0))
    return M.polys_only(g)


def u_bead(window, ytop, off=1.0, w=1.2):
    """Raised bead following a window's sides and bottom (top is open)."""
    window = sweep_up(window, ytop + 50)
    ring = window.buffer(off + w, quad_segs=16).difference(window.buffer(off, quad_segs=16))
    return ring.intersection(box(-1e3, -1e3, 1e3, ytop))


def bowtie(cx, cy, clr=0.0):
    # neck 6 mm at the seam, 10 mm at the ends, 8 mm each side
    p = Polygon([(-8, -5), (0, -3), (8, -5), (8, 5), (0, 3), (-8, 5)])
    return affinity.translate(p.buffer(clr, join_style="mitre"), cx, cy)


def keyhole_cut(cx, cy):
    """Keyhole in the back face for a screw/nail head (9 mm head, 4.5 mm shank, slides up 10 mm)."""
    head = Point(cx, cy).buffer(4.6, quad_segs=24)
    shank = box(cx - 2.3, cy, cx + 2.3, cy + 10).union(Point(cx, cy + 10).buffer(2.3, quad_segs=12))
    channel = box(cx - 4.6, cy, cx + 4.6, cy + 10).union(Point(cx, cy + 10).buffer(4.6, quad_segs=24))
    return M.union([M.slab(head, -1, 2.8), M.slab(shank, -1, 1.5),
                    M.slab(channel.union(head), 1.4, 2.8)])


def build():
    keys_y = (40.0, H - 40.0)
    # ---------------- map frame ----------------
    outer_a = rrect(0, 0, W_A, H, 6)
    O = rrect(RIM, RIM, RIM + MAP_W, RIM + MAP_H, MAP_R).buffer(CLR, quad_segs=16)   # map + clearance
    frame = M.slab(outer_a, 0, RT) - chamfer_cut(O, BP, LIP0, LIP_MAP, RT)
    frame = frame - M.union([M.slab(bowtie(W_A, y, KEY_CLR), -1, 2.0) for y in keys_y])
    frame = frame - keyhole_cut(45.0, H - 32.0)
    win_a = O.buffer(-LIP_MAP, quad_segs=16)
    map_top = RIM + MAP_H + CLR
    acc_a = M.clean(u_bead(win_a, map_top - 0.3))
    frame_acc = M.slab(acc_a, RT - 0.02, RT + ACCENT_H)

    # top cap: fills the slot above the map (same stair-step profile, 0.12 mm smaller)
    cap_parts = []
    z = BP
    while z < RT - 1e-6:
        z1 = min(z + STEP, RT)
        d = 0.0 if z1 <= LIP0 + 1e-6 else min(z1 - LIP0, LIP_MAP)
        reg = sweep_up(O.buffer(-d, quad_segs=16)).difference(O).intersection(box(0, 0, W_A, H))
        reg = M.polys_only(reg.buffer(-0.12, join_style="mitre"))
        if not reg.is_empty:
            cap_parts.append(M.slab(reg, z - (0.001 if z > BP else 0), z1))
        z = z1
    cap = M.union(cap_parts)

    # ---------------- photo panel ----------------
    pw, ph = POLAROID[0] + 2 * CLR, POLAROID[1] + 2 * CLR
    px0 = (PANEL_W - pw) / 2
    py0 = H - 6.0 - ph
    outer_b = rrect(0, 0, PANEL_W, H, 6)
    P = box(px0, py0, px0 + pw, py0 + ph)
    p_lip0 = BP + POLAROID_T
    panel = M.slab(outer_b, 0, RT) - chamfer_cut(P, BP, p_lip0, LIP_PHOTO, RT)
    panel = panel - M.union([M.slab(bowtie(0, y, KEY_CLR), -1, 2.0) for y in keys_y])
    panel = panel - keyhole_cut(PANEL_W - 30.0, H - 32.0)
    peg_c = (PANEL_W / 2, 24.0)
    panel = panel - M.slab(Point(peg_c).buffer(PEG_HOLE_D / 2, quad_segs=32), -1, RT + 1)
    win_b = P.buffer(-LIP_PHOTO, join_style="mitre")
    txt = text_poly(PANEL_TEXT, 7.0)
    x0, y0, x1, y1 = txt.bounds
    txt = affinity.translate(txt, PANEL_W / 2 - (x0 + x1) / 2, (py0 - 3.5 + 38.0) / 2 + 6 - (y0 + y1) / 2)
    acc_b = M.clean(unary_union([u_bead(win_b, H - 6.0), txt]))
    panel_acc = M.slab(acc_b, RT - 0.02, RT + ACCENT_H)

    # ---------------- medal peg (print orientation: star face on the plate) ----------------
    star = Polygon([(math.cos(math.radians(90 + 36 * k)) * (12.0 if k % 2 == 0 else 5.2),
                     math.sin(math.radians(90 + 36 * k)) * (12.0 if k % 2 == 0 else 5.2)) for k in range(10)])
    peg = [M.slab(star, 0, 3.0)]
    z, r_shaft = 3.0, PEG_D / 2
    taper = 12.0 - r_shaft
    while z < 3.0 + taper - 1e-6:                 # star -> shaft, shrinking upwards (no overhang)
        f = (12.0 - (z + STEP - 3.0)) / 12.0          # star tips retreat 1 mm per mm of height
        sh = affinity.scale(star, f, f, origin=(0, 0)).union(Point(0, 0).buffer(r_shaft, quad_segs=32))
        peg.append(M.slab(sh.simplify(0.01), z - 0.02, z + STEP))
        z += STEP
    zs = z
    peg.append(M.slab(Point(0, 0).buffer(r_shaft, quad_segs=32), zs - 0.02, zs + 14.0))   # standoff
    z = zs + 14.0
    for i in range(20):                           # collar grows 45 degrees: 3.95 -> 5.95 mm radius
        peg.append(M.slab(Point(0, 0).buffer(r_shaft + (i + 1) * STEP, quad_segs=32), z - 0.02, z + STEP))
        z += STEP
    peg.append(M.slab(Point(0, 0).buffer(r_shaft + 2.0, quad_segs=32), z - 0.001, z + 1.0))
    z += 1.0
    ins = RT - 0.6                                # insert: almost the panel thickness
    peg.append(M.slab(Point(0, 0).buffer(PEG_D / 2, quad_segs=32), z - 0.001, z + ins - 0.4))
    peg.append(M.slab(Point(0, 0).buffer(PEG_D / 2 - 0.4, quad_segs=32), z + ins - 0.401, z + ins))
    peg = M.union(peg)

    key = M.slab(bowtie(0, 0), 0, 1.9)
    return dict(map_frame=frame, map_frame_accent=frame_acc, photo_panel=panel,
                photo_panel_accent=panel_acc, top_cap=cap, medal_peg=peg, key=key), \
        dict(peg_c=peg_c, P=P, O=O, py0=py0, px0=px0)


def main():
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    S, g = build()
    S["map_frame_full"] = M.union([S["map_frame"], S["map_frame_accent"]])
    S["photo_panel_full"] = M.union([S["photo_panel"], S["photo_panel_accent"]])
    T, ok = {}, True
    for n, m in S.items():
        t = M.to_trimesh(m)
        wt = t.is_watertight and t.volume > 0
        ok &= wt
        lo, hi = t.bounds
        print(f"{n:<20} watertight={wt!s:<5} {hi[0]-lo[0]:6.1f} x {hi[1]-lo[1]:6.1f} x {hi[2]-lo[2]:5.2f} mm"
              f"  {len(t.faces):>7,} tris")
        T[n] = t
    # fit checks (assembled)
    import trimesh
    gm = os.path.join(HERE, "..", "gpx-map", "out_click_single")
    body = M.slab(rrect(0, 0, MAP_W, MAP_H, MAP_R), 0, MAP_BASE).translate((RIM, RIM, BP))
    cap = S["top_cap"]
    checks = {
        "map tile vs frame": (S["map_frame"] ^ body).volume(),
        "top cap vs frame": (S["map_frame"] ^ cap).volume(),
        "top cap vs map tile": (cap ^ body).volume(),
    }
    peg_ins = S["medal_peg"]
    pb = peg_ins.bounding_box()
    # peg flipped into the panel: insert end into the hole from the front
    pegf = peg_ins.mirror((0, 0, 1))
    zb = pegf.bounding_box()
    pegf = pegf.translate((g["peg_c"][0], g["peg_c"][1], 0.6 - zb[2]))
    checks["medal peg vs panel"] = (S["photo_panel"] ^ pegf).volume()
    polaroid = M.slab(box(g["px0"] + CLR, g["py0"] + CLR, g["px0"] + CLR + POLAROID[0], g["py0"] + CLR + POLAROID[1]),
                      BP, BP + 1.0)
    checks["Polaroid vs panel"] = (S["photo_panel"] ^ polaroid).volume()
    for y in (40.0, H - 40.0):
        k = S["key"].translate((W_A, y, 0))
        checks[f"key y={y:.0f} vs frame+panel"] = (S["map_frame"] ^ k).volume() + \
            (S["photo_panel"].translate((W_A, 0, 0)) ^ k).volume()
    for n, v in checks.items():
        print(f"  {'OK  ' if v < 0.01 else 'FAIL'} overlap {n}: {v:.4f} mm^3")
        ok &= v < 0.01
    # the map is held: lips cover its edge by LIP_MAP, and leave room for edge features
    lip_at = lambda d: LIP0 + d  # noqa: E731
    print(f"  lips: map edge covered {LIP_MAP} mm; lip underside {lip_at(0.3) - BP - MAP_BASE:.2f} mm above "
          f"the map base 0.3 mm in (edge features <= {EDGE_FEATURE_H} mm); front face Z {RT:.2f}")

    # exports (each piece centred on the 256 plate)
    for n in ("map_frame_full", "photo_panel_full", "top_cap", "medal_peg", "key"):
        t = T[n].copy()
        lo, hi = t.bounds
        t.apply_translation((128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2, -lo[2]))
        t.export(os.path.join(OUT, "stl", f"{n.replace('_full', '')}.stl"))
    for n in ("map_frame", "photo_panel"):
        lo, hi = T[n].bounds
        off = (128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2)
        M.write_3mf(os.path.join(OUT, f"{n}_2colour.3mf"), [(n, T[n]), (n + "_accent", T[n + "_accent"])], off)
    k2 = trimesh.util.concatenate([T["key"].copy(), T["key"].copy().apply_translation((0, 14, 0))])
    k2.export(os.path.join(OUT, "stl", "keys_x2.stl"))
    nlay = int(round((RT - FIRST) / LAYER)) + 2
    print(f"Colour change: accents start at Z {RT:.2f} -> with {FIRST} mm first layer and {LAYER} mm layers, "
          f"pause on layer {nlay} (slider shows {RT + LAYER:.2f}).")

    # assembled preview with the real map
    def load(p):
        return trimesh.load(p) if os.path.exists(p) else None
    asm = [("map_frame", T["map_frame"]), ("map_frame_accent", T["map_frame_accent"]),
           ("top_cap", T["top_cap"])]
    for nm, t in (("photo_panel", T["photo_panel"]), ("photo_panel_accent", T["photo_panel_accent"])):
        t = t.copy()
        t.apply_translation((W_A, 0, 0))
        asm.append((nm, t))
    bm = load(os.path.join(gm, "stl", "body.stl"))
    if bm is not None:
        bm.apply_translation((RIM, RIM, BP))
        asm.append(("body", bm))
        ri = load(os.path.join(gm, "stl", "route_insert.stl"))
        ri.apply_translation((RIM, RIM, BP + 0.8))
        asm.append(("route_insert", ri))
        lt = load(os.path.join(gm, "verify", "letters_in_place.stl"))
        if lt is not None:
            lt.apply_translation((RIM, RIM, BP))
            asm.append(("text_inserts", lt))
    pol = M.to_trimesh(M.slab(box(g["px0"] + CLR + W_A, g["py0"] + CLR, g["px0"] + CLR + W_A + POLAROID[0],
                                  g["py0"] + CLR + POLAROID[1]), BP, BP + 1.0))
    img = M.to_trimesh(M.slab(box(g["px0"] + CLR + W_A + 4.5, g["py0"] + CLR + POLAROID[1] - 4.5 - 79,
                                  g["px0"] + CLR + W_A + 4.5 + 79, g["py0"] + CLR + POLAROID[1] - 4.5),
                              BP + 1.0, BP + 1.05))
    pg = M.to_trimesh(pegf.translate((W_A, 0, 0)))
    asm += [("polaroid", pol), ("photo", img), ("medal_peg", pg)]
    M.PREVIEW_COLOURS.update({"map_frame": "#f2f2ee", "photo_panel": "#f2f2ee", "map_frame_accent": "#d01c22",
                              "photo_panel_accent": "#d01c22", "top_cap": "#1f9a3c", "medal_peg": "#f2cc12",
                              "polaroid": "#fbfbf7", "photo": "#6f8fa8", "body": "#2a2a2a",
                              "text_inserts": "#f2cc12"})
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    views = [("front", M.render(asm, "top", (1500, 1000))), ("angled", M.render(asm, "angled", (1500, 1000)))]
    fig, ax = plt.subplots(1, 2, figsize=(30, 10.5), dpi=80)
    for a, (t, im) in zip(ax, views):
        a.imshow(np.clip(im, 0, 1))
        a.set_title(t, color="w", fontsize=18)
        a.axis("off")
    fig.patch.set_facecolor("#222226")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "preview.png"), facecolor=fig.get_facecolor())
    print(f"Assembled: {W_A + PANEL_W:.0f} x {H:.0f} mm.", "all OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
