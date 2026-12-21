#!/usr/bin/env python3
"""Design B, print-ready: black frame, white mount with bevelled openings. Polaroid and medal
side by side on top, the race map below.

    ../gpx-map/.venv/bin/python make_frame_b.py

Stack (front view, back to front):
  back panel (2 pieces)  2.4 mm plate with press-fit pins, a keyhole and the medal hook
  mount (2 pieces)       white, printed FACE DOWN: bevelled openings, pockets on the back for
                         the map tile and the Polaroid (held from behind by the back panel)
  frame (2 pieces)       black U-shaped halves, sit on the back panel round the mount
Seams are staggered (back 120 mm, frame 160 mm, mount between map and photo), so the pieces
lock each other. Every piece is one colour: no AMS needed (AMS just lets you batch plates).
Assembly is all from the front, face up: panels flat -> map + Polaroid on the panel -> mount
halves onto the pins -> frame halves onto the pins. Pins go into holes with crush ribs.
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
MAP_W, MAP_H, MAP_R, MAP_BASE = 180.0, 152.6, 8.0, 3.0
EDGE_FEATURE_H = 0.8          # tallest map feature within 3 mm of its edge (measured)
POLAROID = (88.0, 107.0)      # Polaroid i-Type/600; Instax Mini = (54, 86)
POLAROID_T = 1.4
FRAME_W = 13.0                # black frame width
SIDE, GAP, TOP, BOTTOM = 12.0, 16.0, 14.0, 22.0   # white mount margins (inside the frame)
BP = 2.4                      # back panel
MZ = 10.4                     # mount front face
FZ = 14.0                     # frame front face
BEVEL = 1.6                   # 45 degree bevel on every opening
LIP_MAP, LIP_PHOTO = 2.0, 3.4
CLR = 0.3
PIN_D, PIN_H, HOLE_D, HOLE_H, RIB = 4.0, 3.0, 4.4, 3.4, 0.35
SEAM_BACK, SEAM_FRAME = 120.0, 160.0
OUT = os.path.join(HERE, "out_b")
DENS = 1.27                   # PETG g/cm^3
# ----------------------------------------

X0 = FRAME_W + SIDE           # map left (outline)
W = X0 + MAP_W + SIDE + FRAME_W
MAP_Y0 = FRAME_W + BOTTOM
MAP_OPEN = box(X0, MAP_Y0, X0 + MAP_W, MAP_Y0 + MAP_H)          # used for alignment only
ROW_Y = MAP_Y0 + MAP_H - 0.4 + GAP + 0.4                         # bottom of the top-row openings
OPEN_H = POLAROID[1] + 2 * CLR - 2 * (LIP_PHOTO - BEVEL)         # photo front-opening height
H = ROW_Y - 0.4 + OPEN_H + 0.4 + TOP + FRAME_W
SEAM_MOUNT = MAP_Y0 + MAP_H + GAP / 2


def rrect(x0, y0, x1, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=16)


def layout():
    mapo = rrect(X0, MAP_Y0, X0 + MAP_W, MAP_Y0 + MAP_H, MAP_R)          # map tile outline
    map_pocket = mapo.buffer(CLR, quad_segs=16)
    map_front = mapo.buffer(-(LIP_MAP - BEVEL), quad_segs=16)            # front opening
    fx0, _, fx1, fy1 = map_front.bounds
    # photo: front opening aligned with the map opening's left edge
    pw, ph = POLAROID[0] + 2 * CLR, POLAROID[1] + 2 * CLR
    d_ph = LIP_PHOTO - BEVEL
    ph_front = box(fx0, fy1 + GAP, fx0 + pw - 2 * d_ph, fy1 + GAP + ph - 2 * d_ph)
    ph_pocket = ph_front.buffer(d_ph, join_style="mitre")
    medal_front = box(ph_front.bounds[2] + GAP, ph_front.bounds[1], fx1, ph_front.bounds[3])
    return dict(mapo=mapo, map_pocket=map_pocket, map_front=map_front, ph_front=ph_front,
                ph_pocket=ph_pocket, medal_front=medal_front)


def opening_cut(front, pocket_poly, pocket_z0, pocket_z1, lip_inset_fn, step=0.1):
    """Cut for one opening in the mount (assembled coords, z up = front).
    front: opening outline at the front face; lip_inset_fn(z) -> inset of the lip relative to the
    pocket outline at height z (None = pocket outline)."""
    cuts = []
    if pocket_poly is not None:
        cuts.append(M.slab(pocket_poly, pocket_z0 - 1, pocket_z1))
    z = pocket_z1
    while z < MZ - 1e-6:
        z1 = min(z + step, MZ)
        g = []
        if pocket_poly is not None:
            d = lip_inset_fn(z1)
            g.append(pocket_poly.buffer(-d, join_style="mitre" if pocket_poly.area and len(pocket_poly.exterior.coords) < 10 else "round", quad_segs=16))
        # bevel: front opening grows 45 degrees towards the front face
        js = "mitre" if len(front.exterior.coords) < 10 else "round"
        b = min(max(0.0, z1 - (MZ - BEVEL)), BEVEL)
        g.append(front.buffer(-BEVEL, join_style=js, quad_segs=16).buffer(b, join_style=js, quad_segs=16))
        cuts.append(M.slab(unary_union(g), z - 0.001, z1 + (1 if z1 >= MZ - 1e-6 else 0.001)))
        z = z1
    return M.union(cuts)


def hole_with_ribs(c):
    h = Point(c).buffer(HOLE_D / 2, quad_segs=24)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        rib = Point(c[0] + (HOLE_D / 2) * math.cos(a), c[1] + (HOLE_D / 2) * math.sin(a)).buffer(
            RIB + 0.25, quad_segs=8).intersection(Point(c).buffer(HOLE_D / 2, quad_segs=24)).difference(
            Point(c).buffer(HOLE_D / 2 - RIB, quad_segs=24))
        h = h.difference(rib)
    return h


def pin(c, z0):
    p = Point(c)
    return M.union([M.slab(p.buffer(PIN_D / 2, quad_segs=24), z0 - 0.02, z0 + PIN_H - 0.6),
                    M.slab(p.buffer(PIN_D / 2 - 0.3, quad_segs=24), z0 + PIN_H - 0.62, z0 + PIN_H - 0.3),
                    M.slab(p.buffer(PIN_D / 2 - 0.6, quad_segs=24), z0 + PIN_H - 0.32, z0 + PIN_H)])


def build():
    L = layout()
    outer = rrect(0, 0, W, H, 2.0)
    inner = box(FRAME_W, FRAME_W, W - FRAME_W, H - FRAME_W)

    # -------- pin positions --------
    ring_c = FRAME_W / 2
    frame_pins = [(ring_c, y) for y in (40, 95, 145, 185, 245, 300)] + \
                 [(W - ring_c, y) for y in (40, 95, 145, 185, 245, 300)] + \
                 [(x, ring_c) for x in (W * 0.3, W * 0.7)] + [(x, H - ring_c) for x in (W * 0.3, W * 0.7)]
    bx = FRAME_W + SIDE / 2 - 0.3                                    # side band centre
    web_x = (L["ph_front"].bounds[2] + L["medal_front"].bounds[0]) / 2
    bot_y = (FRAME_W + L["map_pocket"].bounds[1]) / 2
    top_y = (L["ph_pocket"].bounds[3] + H - FRAME_W) / 2
    mount_pins = [(bx, 60), (bx, 105), (bx, 170), (W - bx, 60), (W - bx, 105), (W - bx, 170),
                  (W * 0.3, bot_y), (W * 0.5, bot_y), (W * 0.7, bot_y),
                  (bx, 230), (bx, 290), (W - bx, 230), (W - bx, 290),
                  (web_x, ROW_Y + 22), (W * 0.3, top_y), (W * 0.7, top_y)]
    key_c = (web_x, ROW_Y + 70)

    # -------- mount --------
    mount = M.slab(inner.buffer(-0.15, join_style="mitre"), BP, MZ)
    z_feat = BP + MAP_BASE + EDGE_FEATURE_H + 0.2 - 0.3              # lip underside 0.3 mm in
    mount = mount - opening_cut(L["map_front"], L["map_pocket"], BP, BP + MAP_BASE + 0.2,
                                lambda z: -0.0 if z <= z_feat else min(z - z_feat, LIP_MAP + CLR))
    mount = mount - opening_cut(L["ph_front"], L["ph_pocket"], BP, BP + POLAROID_T,
                                lambda z: LIP_PHOTO)
    mount = mount - opening_cut(L["medal_front"], None, BP, BP, None)
    mount = mount - M.union([M.slab(hole_with_ribs(c), BP - 1, BP + HOLE_H) for c in mount_pins])
    # keyhole: room for the screw head behind the back panel
    kh = box(key_c[0] - 4.9, key_c[1] - 5.2, key_c[0] + 4.9, key_c[1] + 12.5)
    mount = mount - M.slab(kh, BP - 1, BP + 3.0)
    mounts = {"mount_bottom": mount ^ M.slab(box(-5, -5, W + 5, SEAM_MOUNT - 0.1), -1, 50),
              "mount_top": mount ^ M.slab(box(-5, SEAM_MOUNT + 0.1, W + 5, H + 5), -1, 50)}

    # -------- frame --------
    frame = M.slab(outer.difference(inner), BP, FZ)
    # soft 45 degree chamfer on the inner top edge (1 mm) and outer top edge (0.6 mm)
    steps = []
    for i in range(10):
        z = FZ - 1.0 + i * 0.1
        steps.append(M.slab(inner.buffer((i + 1) * 0.1, join_style="mitre"), z, FZ + 1))
    for i in range(6):
        z = FZ - 0.6 + i * 0.1
        steps.append(M.slab(box(-10, -10, W + 10, H + 10).difference(
            outer.buffer(-(i + 1) * 0.1, join_style="mitre")), z, FZ + 1))
    frame = frame - M.union(steps)
    frame = frame - M.union([M.slab(hole_with_ribs(c), BP - 1, BP + HOLE_H) for c in frame_pins])
    frames = {"frame_bottom": frame ^ M.slab(box(-5, -5, W + 5, SEAM_FRAME), -1, 50),
              "frame_top": frame ^ M.slab(box(-5, SEAM_FRAME, W + 5, H + 5), -1, 50)}

    # -------- back panel --------
    back = M.slab(outer, 0, BP)
    # keyhole (through): 9.4 mm head hole, 4.6 mm slot going up 10 mm
    k = Point(key_c).buffer(4.7, quad_segs=24).union(box(key_c[0] - 2.3, key_c[1], key_c[0] + 2.3, key_c[1] + 10))
    k = k.union(Point(key_c[0], key_c[1] + 10).buffer(2.3, quad_segs=12))
    back = back - M.slab(k, -1, BP + 1)
    pins = [pin(c, BP) for c in frame_pins + mount_pins]
    # medal hook: peg with a 45 degree head inside the medal opening
    mf_ = L["medal_front"]
    hc = ((mf_.bounds[0] + mf_.bounds[2]) / 2, mf_.bounds[3] - 12)
    hook = [M.slab(Point(hc).buffer(3.0, quad_segs=24), BP - 0.02, BP + 3.6)]
    for i in range(20):
        hook.append(M.slab(Point(hc).buffer(3.0 + (i + 1) * 0.1, quad_segs=24), BP + 3.6 + i * 0.1 - 0.001,
                           BP + 3.7 + i * 0.1))
    hook.append(M.slab(Point(hc).buffer(5.0, quad_segs=24), BP + 5.6 - 0.001, BP + 6.2))
    back = M.union([back] + pins + hook)
    backs = {"back_bottom": back ^ M.slab(box(-5, -5, W + 5, SEAM_BACK - 0.1), -1, 50),
             "back_top": back ^ M.slab(box(-5, SEAM_BACK + 0.1, W + 5, H + 5), -1, 50)}
    # pins must not straddle a back seam
    for c in frame_pins + mount_pins:
        assert abs(c[1] - SEAM_BACK) > PIN_D, c
    S = {**backs, **mounts, **frames}
    return S, dict(L=L, hook=hc, key=key_c, pins=frame_pins + mount_pins)


def filament_g(tm):
    """Rough slicer-style estimate: 2 walls + 4 top/bottom layers solid, 15% gyroid inside."""
    vol = tm.volume / 1000.0
    shell = min(vol, tm.area * 0.8 / 1000.0)
    return (shell + (vol - shell) * 0.15) * DENS * 1.05


def main():
    import trimesh
    os.makedirs(os.path.join(OUT, "stl"), exist_ok=True)
    S, g = build()
    L = g["L"]
    T, ok = {}, True
    colour = {"back": "white", "mount": "white", "frame": "black"}
    grams = {}
    print(f"Frame overall {W:.1f} x {H:.1f} mm, {FZ:.0f} mm deep")
    for n, m in S.items():
        t = M.to_trimesh(m)
        wt = t.is_watertight and t.volume > 0
        lo, hi = t.bounds
        fits = (hi[0] - lo[0]) <= 250 and (hi[1] - lo[1]) <= 250
        ok &= wt and fits
        gr = filament_g(t)
        grams[n] = gr
        print(f"  {n:<13} watertight={wt!s:<5} {hi[0]-lo[0]:6.1f} x {hi[1]-lo[1]:6.1f} x {hi[2]-lo[2]:5.2f} mm"
              f"  fits plate={fits}  ~{gr:4.0f} g")
        T[n] = t
    # ---- fit checks ----
    gm = os.path.join(HERE, "..", "gpx-map", "out_click_single")
    from check_fit import to_manifold
    checks = {}
    parts = list(S)
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            v = (S[parts[i]] ^ S[parts[j]]).volume()
            checks[f"{parts[i]} / {parts[j]}"] = v
    body = trimesh.load(os.path.join(gm, "stl", "body.stl"))
    body.apply_translation((X0, MAP_Y0, BP))
    ri = trimesh.load(os.path.join(gm, "stl", "route_insert.stl"))
    ri.apply_translation((X0, MAP_Y0, BP + 0.8))
    lt = trimesh.load(os.path.join(gm, "verify", "letters_in_place.stl"))
    lt.apply_translation((X0, MAP_Y0, BP))
    mount_all = M.union([S["mount_bottom"], S["mount_top"]])
    for nm, t in (("map body", body), ("route insert", ri), ("letters", lt)):
        mm = to_manifold(t)
        checks[f"{nm} / mount"] = (mount_all ^ mm).volume()
        checks[f"{nm} / back panel"] = (M.union([S['back_bottom'], S['back_top']]) ^ mm).volume()
    for dz in (0.2, 0.4):
        checks[f"map lifted {dz} mm / mount (room in front of edge features)"] = \
            (mount_all ^ to_manifold(body).translate((0, 0, dz))).volume()
    pol = M.slab(L["ph_pocket"].buffer(-CLR, join_style="mitre"), BP, BP + 1.0)
    checks["Polaroid / mount"] = (mount_all ^ pol).volume()
    # pins are meant to press into crush ribs: overlap inside a pin hole is the press fit
    pin_zone = M.slab(unary_union([Point(c).buffer(HOLE_D / 2 + 0.05, quad_segs=24) for c in g["pins"]]),
                      -1, 30)
    rib_total = 0.0
    for i in range(len(parts)):
        for j in range(i + 1, len(parts)):
            k = f"{parts[i]} / {parts[j]}"
            ov = S[parts[i]] ^ S[parts[j]]
            rib_total += ov.volume()
            checks[k] = (ov - pin_zone).volume()
    print(f"  pin press-fit (crush ribs): {rib_total:.1f} mm^3 over {len(g['pins'])} pins, all inside pin holes")
    bad = 0
    for n, v in checks.items():
        if v > 0.01:
            print(f"  FAIL overlap {n}: {v:.4f} mm^3")
            bad += 1
    print(f"  overlap checks: {len(checks)} pairs, {bad} problems")
    ok &= bad == 0
    # map is held: lip covers its edge
    room = 0.0
    for dz in np.arange(0.1, 2.0, 0.1):
        if (mount_all ^ to_manifold(body).translate((0, 0, dz))).volume() > 0.01:
            break
        room = dz
    print(f"  map edge covered by {LIP_MAP} mm lip, Polaroid border by {LIP_PHOTO} mm; the map has "
          f"{room:.1f} mm of room before its edge features would touch the lips")
    # overhangs, in print orientation (mount flipped face down)
    for n, t in T.items():
        tt = t.copy()
        if n.startswith("mount"):
            tt.apply_transform(np.diag([1, -1, -1, 1]))
        tt.apply_translation((0, 0, -tt.bounds[0][2]))
        fn, c = tt.face_normals, tt.triangles_center
        down = (fn[:, 2] < -0.7072) & (c[:, 2] > 0.05)
        a = tt.area_faces[down]
        print(f"  {n:<13} print-orientation downward faces: {a.sum():7.1f} mm^2 "
              f"(steps/bridges at {sorted(set(np.round(c[down, 2], 1)))[:4]}...)")
    # ---- exports ----
    for n, t in T.items():
        tt = t.copy()
        if n.startswith("mount"):
            tt.apply_transform(np.diag([1, -1, -1, 1]))      # face down
        lo, hi = tt.bounds
        tt.apply_translation((128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2, -lo[2]))
        tt.export(os.path.join(OUT, "stl", f"{n}.stl"))
    tot = {}
    for n, gr in grams.items():
        tot[colour[n.split("_")[0]]] = tot.get(colour[n.split("_")[0]], 0) + gr
    print("Filament (PETG, 15% infill, 2 walls):", ", ".join(f"{k} ~{v:.0f} g" for k, v in tot.items()),
          f"| total ~{sum(tot.values()):.0f} g")

    # ---- previews ----
    M.PREVIEW_COLOURS.update({"back_bottom": "#f2f0ea", "back_top": "#f2f0ea", "mount_bottom": "#f4f2ec",
                              "mount_top": "#f4f2ec", "frame_bottom": "#1c1c1e", "frame_top": "#1c1c1e",
                              "polaroid": "#fbfbf6", "photo": "#7d9bb5", "medal": "#e8b923", "ribbon": "#c8202a",
                              "body": "#2a2a2a", "text_inserts": "#f3f1ea"})
    asm = [(n, T[n]) for n in S] + [("body", body), ("route_insert", ri), ("text_inserts", lt)]
    pc = L["ph_pocket"].buffer(-CLR, join_style="mitre")
    asm.append(("polaroid", M.to_trimesh(M.slab(pc, BP, BP + 1.0))))
    x0, y0, x1, y1 = pc.bounds
    asm.append(("photo", M.to_trimesh(M.slab(box(x0 + 4.5, y1 - 4.5 - 79, x0 + 83.5, y1 - 4.5), BP + 1, BP + 1.05))))
    hc = g["hook"]
    rib = unary_union([Polygon([(hc[0] - 3, hc[1] + 2), (hc[0] - 14, hc[1] + 4), (hc[0] - 4, hc[1] - 40),
                                (hc[0] + 1, hc[1] - 40)]),
                       Polygon([(hc[0] + 3, hc[1] + 2), (hc[0] + 14, hc[1] + 4), (hc[0] + 4, hc[1] - 40),
                                (hc[0] - 1, hc[1] - 40)])])
    asm.append(("ribbon", M.to_trimesh(M.slab(rib, BP + 5.0, BP + 5.6))))
    asm.append(("medal", M.to_trimesh(M.slab(Point(hc[0], hc[1] - 52).buffer(30, quad_segs=48), BP + 2, BP + 5))))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ex = []
    for n, t in asm:
        tt = t.copy()
        dz = {"back": 0, "mount": 55, "frame": 95}.get(n.split("_")[0], 25)
        if n in ("body", "route_insert", "text_inserts", "polaroid", "photo", "medal", "ribbon"):
            dz = 25
        tt.apply_translation((0, 0, dz))
        ex.append((n, tt))
    views = [("front", M.render(asm, "top", (1100, 1600))), ("angled", M.render(asm, "angled", (1300, 1600))),
             ("exploded", M.render(ex, "angled", (1300, 1600)))]
    fig, ax = plt.subplots(1, 3, figsize=(27, 11.5), dpi=90, gridspec_kw={"width_ratios": [11, 13, 13]})
    for a, (t, im) in zip(ax, views):
        a.imshow(np.clip(im, 0, 1))
        a.set_title(t, fontsize=18, color="#333")
        a.axis("off")
    fig.patch.set_facecolor("#e9e6df")
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "preview.png"), facecolor=fig.get_facecolor())
    print("all OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
