#!/usr/bin/env python3
"""Design C: 190 x 270 mm gallery frame. Black PETG frame, white PLA mount with the race name
inlaid in red PLA (flush, printed on the plate face), Polaroid on top, 152 mm map below,
yellow PLA clip-on hook under the frame for the medal.

    ../gpx-map/.venv/bin/python make_frame_c.py

Needs the map from:  gpx-map/make_map.py --click-route --no-ams --no-label --tile-long 152
                     --out-dir out_frame190
PLA and PETG never share a piece (they don't bond): black PETG = frame + map body only.
Everything presses together with pins into crush-ribbed holes; the hook clips on. No supports.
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
sys.path.insert(0, HERE)
import make_map as M  # noqa: E402
import make_frame_b as B  # noqa: E402  (opening_cut, hole_with_ribs, pin; same MZ/BEVEL/pin sizes)

# ---------------- CONFIG ----------------
W, H = 190.0, 270.0
FRAME_W = 9.0
MAP_W, MAP_H, MAP_R, MAP_BASE = 152.0, 111.1, 8.0, 3.0
EDGE_FEATURE_H = 0.8           # measured on out_frame190 (1.6 mm at 2 mm in on the bottom edge)
POLAROID = (88.0, 107.0)
POLAROID_T = 1.4
GAP, TOP = 11.0, 10.0          # mount margins: between photo and map, above the photo
BP, MZ, FZ = B.BP, B.MZ, B.FZ  # 2.4 / 10.4 / 14.0
BEVEL, CLR = B.BEVEL, B.CLR
LIP_MAP, LIP_PHOTO = 1.6, 3.4
TEXT1, TEXT2 = "HELLA HALBMARATHON 2026", "21.1 KM  ·  2:16"
TEXT_CAPS = (4.2, 3.2)
INLAY = 0.6                    # red text depth (3 layers at 0.2 mm), flush with the face
SEAM_BACK, SEAM_FRAME = 95.0, 170.0
GM = os.path.join(HERE, "..", "gpx-map", "out_frame190")
OUT = os.path.join(HERE, "out_c")
DENS = {"PETG": 1.27, "PLA": 1.24}
# ----------------------------------------

INNER = box(FRAME_W, FRAME_W, W - FRAME_W, H - FRAME_W)
X0 = (W - MAP_W) / 2
D_PH = LIP_PHOTO - BEVEL
PH_FRONT_H = POLAROID[1] + 2 * CLR - 2 * D_PH
MAP_FRONT_H = MAP_H - 2 * (LIP_MAP - BEVEL)
BOTTOM = (H - 2 * FRAME_W) - TOP - PH_FRONT_H - GAP - MAP_FRONT_H
MAP_Y0 = FRAME_W + BOTTOM - (LIP_MAP - BEVEL)


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def layout():
    mapo = rrect(X0, MAP_Y0, X0 + MAP_W, MAP_Y0 + MAP_H, MAP_R)
    map_pocket = mapo.buffer(CLR, quad_segs=16)
    map_front = mapo.buffer(-(LIP_MAP - BEVEL), quad_segs=16)
    fy1 = map_front.bounds[3]
    pw = POLAROID[0] + 2 * CLR - 2 * D_PH
    ph_front = box(W / 2 - pw / 2, fy1 + GAP, W / 2 + pw / 2, fy1 + GAP + PH_FRONT_H)
    ph_pocket = ph_front.buffer(D_PH, join_style="mitre")
    return dict(mapo=mapo, map_pocket=map_pocket, map_front=map_front, ph_front=ph_front, ph_pocket=ph_pocket)


def text_block():
    g1 = B.M.polys_only(_text(TEXT1, TEXT_CAPS[0]))
    g2 = B.M.polys_only(_text(TEXT2, TEXT_CAPS[1]))
    gap = 2.2
    cy = FRAME_W + BOTTOM / 2
    tot = TEXT_CAPS[0] + gap + TEXT_CAPS[1]
    out = []
    for g, ytop_off in ((g1, 0.0), (g2, TEXT_CAPS[0] + gap)):
        x0, y0, x1, y1 = g.bounds
        cap = TEXT_CAPS[0] if g is g1 else TEXT_CAPS[1]
        out.append(affinity.translate(g, W / 2 - (x0 + x1) / 2, cy + tot / 2 - ytop_off - cap))
    return M.clean(unary_union(out))


def _text(s, cap):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="DejaVu Sans", weight="bold")
    g = Polygon()
    for r in TextPath((0, 0), s, size=cap / 0.73, prop=fp).to_polygons():
        if len(r) >= 3:
            g = g.symmetric_difference(Polygon(r).buffer(0))
    return g


def medal_hook():
    """Clip profile (x = depth from the wall, y = height), extruded 14 mm. Clips over the bottom
    frame bar (0..FZ deep) with a 0.3 mm bump; J-hook in front for the medal ribbon."""
    t, c = 1.8, FZ + 0.15
    p = unary_union([
        box(-t, -2.0, c + t, 0.0),                 # under the frame
        box(-t, -2.0, 0.0, 4.0),                   # back lip (behind the back panel)
        box(c, -2.0, c + t, 6.5),                  # front lip
        Point(c, 5.6).buffer(0.45, quad_segs=8).intersection(box(c - 0.45, 4.6, c, 6.6)),  # click bump
        box(c - 2.0, -12.0, c + t, -2.0),          # stem
        box(c - 2.0, -14.0, c + 10.0, -11.0),      # arm (ribbon hangs here)
        box(c + 7.5, -14.0, c + 10.0, -8.0),       # upturned tip
    ]).buffer(0.4, quad_segs=6).buffer(-0.4, quad_segs=6)
    # round the outside a little
    return p


def build():
    L = layout()
    outer = rrect(0, 0, W, H, 2.0)
    rc = FRAME_W / 2
    frame_pins = [(rc, y) for y in (30, 75, 125, 150, 200, 245)] + \
                 [(W - rc, y) for y in (30, 75, 125, 150, 200, 245)] + \
                 [(x, rc) for x in (W * 0.25, W * 0.75)] + [(x, H - rc) for x in (W * 0.25, W * 0.75)]
    sx = FRAME_W + (L["map_pocket"].bounds[0] - FRAME_W) / 2
    side_x = (FRAME_W + L["ph_pocket"].bounds[0]) / 2
    bot_y = (FRAME_W + L["map_pocket"].bounds[1]) / 2
    mount_pins = [(sx, 45), (sx, 115), (W - sx, 45), (W - sx, 115),
                  (W * 0.2, bot_y), (W * 0.8, bot_y),
                  (side_x, 160), (side_x, 240), (W - side_x, 160), (W - side_x, 240),
                  (W / 2, (L["ph_pocket"].bounds[3] + H - FRAME_W) / 2)]
    keys = [(side_x, 200.0), (W - side_x, 200.0)]
    for c in frame_pins + mount_pins:
        assert abs(c[1] - SEAM_BACK) > 4 and abs(c[1] - SEAM_FRAME) > 4, c

    # ---- mount (white PLA) + inlaid text (red PLA) ----
    mount = M.slab(INNER.buffer(-0.15, join_style="mitre"), BP, MZ)
    z_feat = BP + MAP_BASE + EDGE_FEATURE_H + 0.2 - 0.3
    mount = mount - B.opening_cut(L["map_front"], L["map_pocket"], BP, BP + MAP_BASE + 0.2,
                                  lambda z: 0.0 if z <= z_feat else min(z - z_feat, LIP_MAP + CLR))
    mount = mount - B.opening_cut(L["ph_front"], L["ph_pocket"], BP, BP + POLAROID_T, lambda z: LIP_PHOTO)
    mount = mount - M.union([M.slab(B.hole_with_ribs(c), BP - 1, BP + B.HOLE_H) for c in mount_pins])
    for k in keys:
        mount = mount - M.slab(box(k[0] - 4.9, k[1] - 5.2, k[0] + 4.9, k[1] + 12.5), BP - 1, BP + 3.0)
    txt = text_block()
    text_m = M.slab(txt, MZ - INLAY, MZ)
    mount = mount - M.slab(txt, MZ - INLAY, MZ + 1)
    seam_m = (L["map_front"].bounds[3] + L["ph_front"].bounds[1]) / 2
    cut_lo = M.slab(box(-5, -5, W + 5, seam_m - 0.1), -1, 50)
    cut_hi = M.slab(box(-5, seam_m + 0.1, W + 5, H + 5), -1, 50)
    parts = {"mount_bottom": mount ^ cut_lo, "mount_bottom_text": text_m ^ cut_lo, "mount_top": mount ^ cut_hi}

    # ---- frame (black PETG) ----
    frame = M.slab(outer.difference(INNER), BP, FZ)
    steps = [M.slab(INNER.buffer((i + 1) * 0.1, join_style="mitre"), FZ - 1.0 + i * 0.1, FZ + 1) for i in range(10)]
    steps += [M.slab(box(-10, -10, W + 10, H + 10).difference(outer.buffer(-(i + 1) * 0.1, join_style="mitre")),
                     FZ - 0.6 + i * 0.1, FZ + 1) for i in range(6)]
    frame = frame - M.union(steps)
    frame = frame - M.union([M.slab(B.hole_with_ribs(c), BP - 1, BP + B.HOLE_H) for c in frame_pins])
    parts["frame_bottom"] = frame ^ M.slab(box(-5, -5, W + 5, SEAM_FRAME), -1, 50)
    parts["frame_top"] = frame ^ M.slab(box(-5, SEAM_FRAME, W + 5, H + 5), -1, 50)

    # ---- back panel (white PLA) ----
    back = M.slab(outer, 0, BP)
    for k in keys:
        kh = Point(k).buffer(4.7, quad_segs=24).union(box(k[0] - 2.3, k[1], k[0] + 2.3, k[1] + 10))
        kh = kh.union(Point(k[0], k[1] + 10).buffer(2.3, quad_segs=12))
        back = back - M.slab(kh, -1, BP + 1)
    back = M.union([back] + [B.pin(c, BP) for c in frame_pins + mount_pins])
    parts["back_bottom"] = back ^ M.slab(box(-5, -5, W + 5, SEAM_BACK - 0.1), -1, 50)
    parts["back_top"] = back ^ M.slab(box(-5, SEAM_BACK + 0.1, W + 5, H + 5), -1, 50)

    # ---- medal hook (yellow PLA), modelled in print orientation (profile flat on the plate) ----
    parts["medal_hook"] = M.slab(medal_hook(), 0, 14.0)
    return parts, dict(L=L, pins=frame_pins + mount_pins, keys=keys, text=txt)


MATERIAL = {"frame_bottom": ("PETG", "black"), "frame_top": ("PETG", "black"),
            "mount_bottom": ("PLA", "white"), "mount_bottom_text": ("PLA", "red"), "mount_top": ("PLA", "white"),
            "back_bottom": ("PLA", "white"), "back_top": ("PLA", "white"), "medal_hook": ("PLA", "yellow")}


def grams(tm, mat):
    vol = tm.volume / 1000.0
    shell = min(vol, tm.area * 0.8 / 1000.0)
    return (shell + (vol - shell) * 0.15) * DENS[mat] * 1.05


def main():
    import trimesh
    from check_fit import to_manifold
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    S, g = build()
    L = g["L"]
    T, ok = {}, True
    use = {}
    print(f"Frame {W:.0f} x {H:.0f} x {FZ:.0f} mm; map {MAP_W} x {MAP_H}; mount bottom margin {BOTTOM:.1f} mm")
    for n, m in S.items():
        t = M.to_trimesh(m)
        wt = t.is_watertight and t.volume > 0
        lo, hi = t.bounds
        fits = (hi[0] - lo[0]) <= 250 and (hi[1] - lo[1]) <= 250
        ok &= wt and fits
        mat, col = MATERIAL[n]
        gr = grams(t, mat) if n != "mount_bottom_text" else t.volume / 1000 * DENS[mat] * 1.05
        use[(mat, col)] = use.get((mat, col), 0) + gr
        print(f"  {n:<18} {mat:<4} {col:<6} watertight={wt!s:<5} {hi[0]-lo[0]:6.1f} x {hi[1]-lo[1]:6.1f} x "
              f"{hi[2]-lo[2]:5.2f}  fits={fits}  ~{gr:5.1f} g")
        T[n] = t
    # map pieces (already made by make_map.py)
    body = trimesh.load(os.path.join(GM, "stl", "body.stl"))
    ri = trimesh.load(os.path.join(GM, "stl", "route_insert.stl"))
    gb, gr_ = grams(body, "PETG"), grams(ri, "PLA")
    use[("PETG", "black")] += gb
    use[("PLA", "red")] = use.get(("PLA", "red"), 0) + gr_
    print(f"  {'map body':<18} PETG black  ~{gb:5.1f} g     {'route insert':<14} PLA red ~{gr_:4.1f} g")

    # ---- fit checks ----
    body.apply_translation((X0, MAP_Y0, BP))
    ri.apply_translation((X0, MAP_Y0, BP + 0.8))
    names = [n for n in S if n != "medal_hook"]
    pin_zone = M.slab(unary_union([Point(c).buffer(B.HOLE_D / 2 + 0.05, quad_segs=24) for c in g["pins"]]), -1, 30)
    bad = 0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = ((S[names[i]] ^ S[names[j]]) - pin_zone).volume()
            if v > 0.01:
                print(f"  FAIL overlap {names[i]} / {names[j]}: {v:.3f} mm^3")
                bad += 1
    mount_all = M.union([S["mount_bottom"], S["mount_top"], S["mount_bottom_text"]])
    backs = M.union([S["back_bottom"], S["back_top"]])
    for nm, t in (("map body", body), ("route insert", ri)):
        for pn, pm in (("mount", mount_all), ("back", backs), ("frame", M.union([S["frame_bottom"], S["frame_top"]]))):
            v = (pm ^ to_manifold(t)).volume()
            if v > 0.01:
                print(f"  FAIL overlap {nm} / {pn}: {v:.3f}")
                bad += 1
    room = 0.0
    bm = to_manifold(body)
    for dz in np.arange(0.1, 2.0, 0.1):
        if (mount_all ^ bm.translate((0, 0, dz))).volume() > 0.01:
            break
        room = dz
    pol = M.slab(L["ph_pocket"].buffer(-CLR, join_style="mitre"), BP, BP + 1.0)
    if (mount_all ^ pol).volume() > 0.01:
        print("  FAIL Polaroid / mount")
        bad += 1
    # hook on the frame bar (centre of the bottom edge): only the click bump may overlap
    # assembled: profile x (depth) -> z, profile y (height) -> y, extrusion -> x (centred)
    tm = M.to_trimesh(S["medal_hook"])
    v = tm.vertices.copy()
    tm.vertices = np.column_stack([v[:, 2] + W / 2 - 7.0, v[:, 1], v[:, 0]])
    if tm.volume < 0:
        tm.invert()
    hook_m = to_manifold(tm)
    frame_back = M.union([S["frame_bottom"], S["back_bottom"]])
    hv = (frame_back ^ hook_m).volume()
    print(f"  hook click bump interference with the frame: {hv:.2f} mm^3 (by design, ~2 mm^3)")
    print(f"  overlap problems: {bad}; map has {room:.1f} mm room before edge features touch the lips")
    ok &= bad == 0 and room >= 0.3

    # ---- exports ----
    def place(t, flip=False):
        tt = t.copy()
        if flip:
            tt.apply_transform(np.diag([1, -1, -1, 1]))
        return tt
    plates = {}
    for n, t in T.items():
        flip = n.startswith("mount")
        tt = place(t, flip)
        plates[n] = tt
    # centre pieces that print together on the same offset
    def centre(ms):
        allv = np.vstack([m.vertices for _, m in ms])
        lo, hi = allv.min(0), allv.max(0)
        return (128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2, -lo[2])
    groups = {"frame_bottom": ["frame_bottom"], "frame_top": ["frame_top"],
              "mount_bottom": ["mount_bottom", "mount_bottom_text"], "mount_top": ["mount_top"],
              "back_bottom": ["back_bottom"], "back_top": ["back_top"], "medal_hook": ["medal_hook"]}
    for gname, members in groups.items():
        ms = [(m, plates[m]) for m in members]
        off = centre(ms)
        for m, t in ms:
            t.apply_translation(off)
            t.export(os.path.join(OUT, "stl", f"{m}.stl"))
        if len(ms) > 1:
            M.write_3mf(os.path.join(OUT, f"{gname}_white+red_text.3mf"), ms, (0, 0))
    print("Filament:", ", ".join(f"{c} {m} ~{v:.0f} g" for (m, c), v in sorted(use.items(), key=lambda kv: -kv[1])))

    # ---- preview ----
    M.PREVIEW_COLOURS.update({"frame_bottom": "#1c1c1e", "frame_top": "#1c1c1e", "mount_bottom": "#f4f2ec",
                              "mount_top": "#f4f2ec", "mount_bottom_text": "#c8202a", "back_bottom": "#f2f0ea",
                              "back_top": "#f2f0ea", "medal_hook": "#f0c419", "body": "#2a2a2a",
                              "route_insert": "#d4222a", "polaroid": "#fbfbf6", "photo": "#7d9bb5",
                              "medal": "#e8b923", "ribbon": "#c8202a"})
    asm = [(n, T[n]) for n in S if n != "medal_hook"] + [("medal_hook", tm), ("body", body), ("route_insert", ri)]
    pc = L["ph_pocket"].buffer(-CLR, join_style="mitre")
    asm.append(("polaroid", M.to_trimesh(M.slab(pc, BP, BP + 1.0))))
    x0, y0, x1, y1 = pc.bounds
    asm.append(("photo", M.to_trimesh(M.slab(box(x0 + 4.5, y1 - 4.5 - 79, x0 + 83.5, y1 - 4.5), BP + 1, BP + 1.05))))
    hx, hy = W / 2, -12.5
    rib = unary_union([Polygon([(hx - 4, hy), (hx - 12, hy), (hx - 5, hy - 38), (hx, hy - 38)]),
                       Polygon([(hx + 4, hy), (hx + 12, hy), (hx + 5, hy - 38), (hx, hy - 38)])])
    asm.append(("ribbon", M.to_trimesh(M.slab(rib, FZ + 3, FZ + 3.6))))
    asm.append(("medal", M.to_trimesh(M.slab(Point(hx, hy - 62).buffer(32, quad_segs=48), FZ + 3.6, FZ + 6.5))))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ex = []
    for n, t in asm:
        tt = t.copy()
        dz = {"back": 0, "mount": 55, "frame": 95}.get(n.split("_")[0], 25)
        if n in ("medal_hook", "ribbon", "medal"):
            dz = 95
        tt.apply_translation((0, 0, dz))
        ex.append((n, tt))
    views = [("front", M.render(asm, "top", (1150, 1650))), ("angled", M.render(asm, "angled", (1300, 1650))),
             ("exploded", M.render(ex, "angled", (1300, 1650)))]
    fig, ax = plt.subplots(1, 3, figsize=(27, 12), dpi=90, gridspec_kw={"width_ratios": [11.5, 13, 13]})
    for a, (t, im) in zip(ax, views):
        a.imshow(np.clip(im, 0, 1))
        a.set_title(t, fontsize=18, color="#333")
        a.axis("off")
    fig.patch.set_facecolor("#e9e6df")
    fig.suptitle("190 x 270 mm  ·  black PETG frame + map  ·  white PLA mount  ·  red PLA text + route  ·  "
                 "yellow PLA medal hook", fontsize=18, color="#333")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "preview.png"), facecolor=fig.get_facecolor())
    print("all OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
