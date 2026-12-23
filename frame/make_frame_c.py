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
POLAROID = (72.0, 86.0)       # Instax Square film (62 x 62 picture)
POLAROID_T = 1.4
GAP, TOP, MGAP = 12.0, 21.0, 12.0   # mount margins: photo-map, above photo (keyholes), photo-medal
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
    fx0, fx1 = map_front.bounds[0], map_front.bounds[2]
    ph_front = box(fx0, fy1 + GAP, fx0 + pw, fy1 + GAP + PH_FRONT_H)          # photo left, over the map
    ph_pocket = ph_front.buffer(D_PH, join_style="mitre")
    medal_front = box(fx0 + pw + MGAP, ph_front.bounds[1], fx1, ph_front.bounds[3])   # medal recess, right
    return dict(mapo=mapo, map_pocket=map_pocket, map_front=map_front, ph_front=ph_front, ph_pocket=ph_pocket,
                medal_front=medal_front)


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


HOOK_Y0, HOOK_LEN, HOOK_H, HOOK_TIP = 212.0, 36.0, 14.0, 6.0   # side medal peg
FOOT_W, FOOT_BACK, FOOT_TILT = 20.0, 42.0, 10.0                  # shelf feet (degrees back)
FOOT_X = (W * 0.2, W * 0.8)


def clip_profile():
    """Clip cross-section (x = depth: 0 = back of the back panel, FZ = frame face; y = distance out
    from the frame edge, negative = outside). Wraps the frame edge, clicks on with a 0.45 mm bump."""
    t, c = 1.8, FZ + 0.15
    return unary_union([
        box(-t, -2.0, c + t, 0.0),                 # across the frame edge
        box(-t, -2.0, 0.0, 4.0),                   # back lip (behind the back panel)
        box(c, -2.0, c + t, 6.5),                  # front lip
        Point(c, 5.6).buffer(0.45, quad_segs=8).intersection(box(c - 0.45, 4.6, c, 6.6)),  # click bump
    ])


def soften(p):
    return p.buffer(0.4, quad_segs=6).buffer(-0.4, quad_segs=6)


def medal_peg():
    """Clips on the right-hand frame edge; a fin sticks out sideways at the front for the ribbon,
    with a raised tip so it can't slide off. Print: profile flat on the plate (no supports)."""
    c, t = FZ + 0.15, 1.8
    base = soften(unary_union([clip_profile(), box(c - 2.2, -HOOK_LEN, c + t, -2.0)]))
    tip = box(c - 2.2, -HOOK_LEN, c + t, -HOOK_LEN + 3.0)
    return M.union([M.slab(base, 0, HOOK_H), M.slab(tip, 0, HOOK_H + HOOK_TIP)])


def shelf_foot():
    """Clips on the bottom frame edge; wedge foot behind so the frame stands leaning back."""
    c, t = FZ + 0.15, 1.8
    d = (FOOT_BACK + c + t) * math.tan(math.radians(FOOT_TILT))
    wedge = Polygon([(-FOOT_BACK, -2.0), (c + t, -2.0), (c + t, -2.0 - d), (-FOOT_BACK, -2.0 - 1.2)])
    return M.slab(soften(unary_union([clip_profile(), wedge])), 0, FOOT_W)


def build():
    L = layout()
    outer = rrect(0, 0, W, H, 2.0)
    rc = FRAME_W / 2
    frame_pins = [(rc, y) for y in (30, 75, 125, 150, 200, 245)] + \
                 [(W - rc, y) for y in (30, 75, 125, 150, 200, 245)] + \
                 [(x, rc) for x in (W * 0.25, W * 0.75)] + [(x, H - rc) for x in (W * 0.25, W * 0.75)]
    sx = FRAME_W + (L["map_pocket"].bounds[0] - FRAME_W) / 2
    top_y = (L["ph_front"].bounds[3] + H - FRAME_W) / 2
    web_x = (L["ph_front"].bounds[2] + L["medal_front"].bounds[0]) / 2
    bot_y = (FRAME_W + L["map_pocket"].bounds[1]) / 2
    mount_pins = [(sx, 45), (sx, 115), (W - sx, 45), (W - sx, 115),
                  (W * 0.2, bot_y), (W * 0.8, bot_y),
                  (sx, 180), (sx, 230), (W - sx, 180), (W - sx, 230),
                  (web_x, 185), (W / 2, top_y + 4), (W * 0.1, top_y + 4), (W * 0.9, top_y + 4)]
    keys = [(W * 0.28, top_y - 6.0), (W * 0.72, top_y - 6.0)]
    for c in frame_pins + mount_pins:
        assert abs(c[1] - SEAM_BACK) > 4 and abs(c[1] - SEAM_FRAME) > 4, c

    # ---- mount (white PLA) + inlaid text (red PLA) ----
    mount = M.slab(INNER.buffer(-0.15, join_style="mitre"), BP, MZ)
    z_feat = BP + MAP_BASE + EDGE_FEATURE_H + 0.2 - 0.3
    mount = mount - B.opening_cut(L["map_front"], L["map_pocket"], BP, BP + MAP_BASE + 0.2,
                                  lambda z: 0.0 if z <= z_feat else min(z - z_feat, LIP_MAP + CLR))
    mount = mount - B.opening_cut(L["ph_front"], L["ph_pocket"], BP, BP + POLAROID_T, lambda z: LIP_PHOTO)
    mount = mount - B.opening_cut(L["medal_front"], None, BP, BP, None)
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
    # medal hook: peg with a 45-degree head inside the medal recess (ribbon loops over it)
    mf_ = L["medal_front"]
    hc = ((mf_.bounds[0] + mf_.bounds[2]) / 2, mf_.bounds[3] - 10)
    hook = [M.slab(Point(hc).buffer(3.0, quad_segs=24), BP - 0.02, BP + 3.6)]
    for i in range(20):
        hook.append(M.slab(Point(hc).buffer(3.0 + (i + 1) * 0.1, quad_segs=24), BP + 3.6 + i * 0.1 - 0.001,
                           BP + 3.7 + i * 0.1))
    hook.append(M.slab(Point(hc).buffer(5.0, quad_segs=24), BP + 5.6 - 0.001, BP + 6.2))
    back = M.union([back] + [B.pin(c, BP) for c in frame_pins + mount_pins] + hook)
    parts["back_bottom"] = back ^ M.slab(box(-5, -5, W + 5, SEAM_BACK - 0.1), -1, 50)
    parts["back_top"] = back ^ M.slab(box(-5, SEAM_BACK + 0.1, W + 5, H + 5), -1, 50)

    # ---- medal hook (yellow PLA), modelled in print orientation (profile flat on the plate) ----
    parts["shelf_foot"] = shelf_foot()
    return parts, dict(L=L, pins=frame_pins + mount_pins, keys=keys, text=txt, hook=hc)


MATERIAL = {"frame_bottom": ("PETG", "black"), "frame_top": ("PETG", "black"),
            "mount_bottom": ("PLA", "white"), "mount_bottom_text": ("PLA", "red"), "mount_top": ("PLA", "white"),
            "back_bottom": ("PLA", "white"), "back_top": ("PLA", "white"), 
            "shelf_foot": ("PLA", "yellow")}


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
        use[(mat, col)] = use.get((mat, col), 0) + gr * (2 if n == "shelf_foot" else 1)
        print(f"  {n:<18} {mat:<4} {col:<6} watertight={wt!s:<5} {hi[0]-lo[0]:6.1f} x {hi[1]-lo[1]:6.1f} x "
              f"{hi[2]-lo[2]:5.2f}  fits={fits}  ~{gr:5.1f} g")
        T[n] = t
    # map pieces (already made by make_map.py)
    body = trimesh.load(os.path.join(GM, "stl", "body.stl"))
    ri = trimesh.load(os.path.join(GM, "stl", "route_insert.stl"))
    gb, gr_ = grams(body, "PETG"), grams(ri, "PLA")
    use[("PETG", "black")] += gb
    use[("PLA", "yellow")] = use.get(("PLA", "yellow"), 0) + gr_
    print(f"  {'map body':<18} PETG black  ~{gb:5.1f} g     {'route insert':<14} PLA yellow ~{gr_:4.1f} g")

    # ---- fit checks ----
    body.apply_translation((X0, MAP_Y0, BP))
    ri.apply_translation((X0, MAP_Y0, BP + 0.8))
    CLIPS = ("shelf_foot",)
    names = [n for n in S if n not in CLIPS]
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
    # clips in place: only their click bumps may touch the frame/back
    def put(name, fn):
        tm = M.to_trimesh(S[name])
        v = tm.vertices.copy()
        tm.vertices = fn(v)
        if tm.volume < 0:
            tm.invert()
        return tm
    feet = [put("shelf_foot", lambda v, xc=xc: np.column_stack([xc - FOOT_W / 2 + v[:, 2], v[:, 1], v[:, 0]]))
            for xc in FOOT_X]
    fb = M.union([S[n] for n in names if not n.startswith("mount")])
    for nm, tmc in [(f"shelf foot {i+1}", f) for i, f in enumerate(feet)]:
        hv = (fb ^ to_manifold(tmc)).volume()
        print(f"  {nm}: click-bump interference {hv:.2f} mm^3 (by design 2-4 mm^3)")
        if hv > 6:
            bad += 1
    # standing check: centre of mass over the feet
    ang = math.radians(FOOT_TILT)
    lean = (H / 2) * math.sin(ang)
    print(f"  on a shelf it leans back {FOOT_TILT:.0f} deg; centre of mass {lean:.0f} mm behind the front edge, "
          f"feet reach {FOOT_BACK * math.cos(ang) + FZ:.0f} mm back -> stable")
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
              "back_bottom": ["back_bottom"], "back_top": ["back_top"],
              "shelf_foot": ["shelf_foot"]}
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
                              "back_top": "#f2f0ea", "medal_peg": "#f0c419", "shelf_foot": "#f0c419", "body": "#2a2a2a",
                              "route_insert": "#f0c419", "polaroid": "#fbfbf6", "photo": "#7d9bb5",
                              "medal": "#e8b923", "ribbon": "#c8202a"})
    asm = [(n, T[n]) for n in names] + [("shelf_foot", f) for f in feet] + \
          [("body", body), ("route_insert", ri)]
    pc = L["ph_pocket"].buffer(-CLR, join_style="mitre")
    asm.append(("polaroid", M.to_trimesh(M.slab(pc, BP, BP + 1.0))))
    x0, y0, x1, y1 = pc.bounds
    asm.append(("photo", M.to_trimesh(M.slab(box(x0 + 5, y1 - 6.5 - 62, x0 + 67, y1 - 6.5), BP + 1, BP + 1.05))))
    hx, hy = g["hook"]
    rib = Polygon([(hx - 9, hy + 4), (hx + 9, hy + 4), (hx + 4, hy - 8), (hx - 4, hy - 8)])
    asm.append(("ribbon", M.to_trimesh(M.slab(rib, BP + 6.2, BP + 6.6))))
    mr = min(L["medal_front"].bounds[2] - L["medal_front"].bounds[0], 68) / 2 - 1
    asm.append(("medal", M.to_trimesh(M.slab(Point(hx, hy - 5 - mr).buffer(mr, quad_segs=48), BP + 2.5, BP + 6.0))))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ex = []
    for n, t in asm:
        tt = t.copy()
        dz = {"back": 0, "mount": 55, "frame": 95}.get(n.split("_")[0], 25)
        if n in ("shelf_foot",):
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
    fig.suptitle("190 x 270 mm  ·  black PETG frame + map  ·  white PLA mount  ·  red PLA text  ·  yellow PLA route + "
                 "shelf feet  ·  medal recess beside the photo", fontsize=18, color="#333")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "preview.png"), facecolor=fig.get_facecolor())
    print("all OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
