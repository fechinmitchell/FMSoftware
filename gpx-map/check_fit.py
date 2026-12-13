#!/usr/bin/env python3
"""Independent fit check on the exported STLs (what the slicer sees).

    python check_fit.py out_click_single          # uses stl/body.stl + stl/route_insert.stl + info.json

The insert STL lies flat at Z=0. It is moved down into the groove (by info.json's groove floor),
and both meshes are then sliced every 0.1 mm. Checks:
  * insert is one connected, watertight piece; body is watertight
  * no overlap between insert and body at any height
  * the gap between insert and groove wall at every height (min / max)
  * groove walls (body material between nearby grooves) are at least 0.4 mm thick
  * how deep the insert sits in the body, and how far it stands proud
"""
import json
import os
import sys

import numpy as np
import shapely
import shapely.ops
import manifold3d as mf
import trimesh
from shapely.geometry import MultiPolygon, Polygon
from shapely.ops import unary_union

MIN_WALL = 0.4


def to_manifold(tm):
    mesh = mf.Mesh(vert_properties=np.ascontiguousarray(tm.vertices, dtype=np.float32),
                   tri_verts=np.ascontiguousarray(tm.faces, dtype=np.uint32))
    m = mf.Manifold(mesh)
    assert m.status() == mf.Error.NoError, m.status()
    return m


def section(m, z):
    """Exact slice of a manifold at height z, as shapely."""
    g = Polygon()
    for c in m.slice(z).to_polygons():
        if len(c) >= 3:
            g = g.symmetric_difference(Polygon(c).buffer(0))
    return g


def check_letters(d, info, body_tm, check):
    """Press-in letters vs their slots in the label band."""
    from make_map import slab
    tfloor, c = info["text_floor_mm"], info["text_clearance_mm"]
    let = trimesh.load(os.path.join(d, "verify", "letters_in_place.stl"))
    flat = trimesh.load(os.path.join(d, "stl", "letters.stl"))
    print(f"Letters  (slot floor {tfloor} mm, design clearance {c} mm/side)")
    pieces = let.split(only_watertight=False)
    check(let.is_watertight and flat.is_watertight, f"letters watertight ({len(pieces)} separate bodies "
          f"for {len(info['letters'])} characters; ':' is two dots)")
    check(abs(flat.bounds[0, 2]) < 1e-6, f"letters plate lies flat on Z=0 (min Z {flat.bounds[0, 2]:.3f})")
    check(abs(let.bounds[0, 2] - tfloor) < 1e-3, f"letters sit on the slot floor (Z {let.bounds[0, 2]:.2f})")
    L = to_manifold(let)
    top = let.bounds[1, 2]
    B = to_manifold(body_tm) ^ slab(section(L, tfloor + 0.5).buffer(2.0), -1, top + 1)
    check((B ^ L).volume() < 0.01, f"3D overlap letters/body: {(B ^ L).volume():.4f} mm^3")
    gmin, thin_worst, stroke_thin = 9.0, 0.0, 0.0
    body_top = 0.0
    for z in np.arange(tfloor + 0.05, top - 0.01, 0.1):
        bs, ls = section(B, z), section(L, z)
        if ls.is_empty:
            continue
        if not bs.is_empty:
            body_top = z
            near = bs.intersection(ls.buffer(c + 0.5))
            if not near.is_empty:
                pts = np.vstack([np.asarray(r.coords) for p in getattr(ls, "geoms", [ls])
                                 for r in [p.exterior] + list(p.interiors)])
                dist = shapely.distance(near, shapely.points(pts))
                gmin = min(gmin, float(dist.min()))
            walls = bs.intersection(ls.buffer(c + 1.0))
            r = MIN_WALL / 2 - 0.01
            opened = walls.buffer(-r, join_style="mitre").buffer(r, join_style="mitre")
            thin = walls.difference(opened).intersection(ls.buffer(c + 0.6))
            thin_worst = max(thin_worst, thin.area)
        if z > tfloor + 0.5:                    # above the lead-in: letter strokes themselves
            r = MIN_WALL / 2 - 0.01
            lost = ls.difference(ls.buffer(-r).buffer(r))     # sharp tips lose tiny corners: fine;
            for gpart in getattr(lost, "geoms", [lost]):      # a thin stroke is one larger strip
                stroke_thin = max(stroke_thin, gpart.area)
    check(gmin >= c - 0.03, f"gap letter<->slot wall: min {gmin:.3f} mm")
    check(thin_worst < 0.5, f"slot walls and counters >= {MIN_WALL} mm (thin area worst slice {thin_worst:.3f} mm^2)")
    check(stroke_thin < 0.1, f"letter strokes >= {MIN_WALL} mm (largest thin spot {stroke_thin:.3f} mm^2)")
    print(f"  info  letters sit {body_top - tfloor + 0.05:.2f} mm deep and stand "
          f"{top - body_top - 0.05:.2f} mm proud")


def main(d):
    info = json.load(open(os.path.join(d, "info.json")))
    floor = info["groove_floor_mm"]
    clearance = info["insert_clearance_mm"]
    body = trimesh.load(os.path.join(d, "stl", "body.stl"))
    ins = trimesh.load(os.path.join(d, "stl", "route_insert.stl"))
    ok = True

    def check(cond, msg):
        nonlocal ok
        ok &= bool(cond)
        print(("  OK    " if cond else "  FAIL  ") + msg)

    print(f"Fit check: {d}  (groove floor {floor} mm, design clearance {clearance} mm/side)")
    check(body.is_watertight, f"body watertight ({len(body.faces):,} triangles)")
    check(ins.is_watertight, f"insert watertight ({len(ins.faces):,} triangles)")
    parts = ins.split(only_watertight=False)
    check(len(parts) == 1, f"insert is one piece ({len(parts)} found)")
    check(abs(ins.bounds[0, 2]) < 1e-6, f"insert lies flat on Z=0 (min Z {ins.bounds[0, 2]:.3f})")
    asm_tm = ins.copy()
    asm_tm.apply_translation((0, 0, floor))
    top_ins = asm_tm.bounds[1, 2]
    top_body = body.bounds[1, 2]
    body_tm = body
    body, asm = to_manifold(body_tm), to_manifold(asm_tm)
    # only the body near the route matters: crop it (2 mm around the insert) to keep slicing fast
    from make_map import slab
    crop = slab(section(asm, floor + 1.0).buffer(2.0), -1, top_body + 1)
    body = body ^ crop
    vol = (body ^ asm).volume()
    check(vol < 0.05, f"3D overlap insert/body when assembled: {vol:.4f} mm^3")

    gaps, overlap_worst, thin_worst = [], 0.0, 0.0
    zs = np.arange(floor + 0.05, top_body - 0.01, 0.1)
    ref_ins = section(asm, floor + 1.0)
    for z in zs:
        bs, is_ = section(body, z), section(asm, z)
        if is_.is_empty:
            continue
        ov = bs.intersection(is_).area
        overlap_worst = max(overlap_worst, ov)
        # gap: distance from the insert outline to body material nearby (the groove walls)
        near = bs.intersection(is_.buffer(clearance + 0.5))
        if not near.is_empty:
            pts = np.vstack([np.asarray(r.coords) for p in getattr(is_, "geoms", [is_])
                             for r in [p.exterior] + list(p.interiors)])
            dist = shapely.distance(near, shapely.points(pts))
            dist = dist[dist < clearance + 0.45]          # points that face a groove wall
            if len(dist):
                gaps.append((z, float(dist.min()), float(np.median(dist))))
        # thin walls next to the groove
        walls = bs.intersection(is_.buffer(clearance + 1.0))
        if not walls.is_empty:
            r = MIN_WALL / 2 - 0.01
            opened = walls.buffer(-r, join_style="mitre").buffer(r, join_style="mitre")
            thin = walls.difference(opened).difference(walls.boundary.buffer(0.0))
            # ignore the trivial corner trimming at the edge of the window
            thin = thin.intersection(is_.buffer(clearance + 0.6))
            thin_worst = max(thin_worst, thin.area)
    check(overlap_worst < 0.01, f"no overlap between insert and body (worst slice {overlap_worst:.4f} mm^2)")
    if gaps:
        gmin = min(g[1] for g in gaps)
        gmed = float(np.median([g[2] for g in gaps]))
        zmin = [g[0] for g in gaps if g[1] == gmin][0]
        check(gmin >= clearance - 0.03,
              f"gap insert<->groove wall: min {gmin:.3f} mm (at Z {zmin:.2f}), typical {gmed:.3f} mm")
        z_engage = max(g[0] for g in gaps)
        print(f"  info  groove walls touch the insert from Z {floor:.2f} to {z_engage:.2f} mm")
    check(thin_worst < 0.5, f"walls between/around grooves >= {MIN_WALL} mm (thin area worst slice "
                            f"{thin_worst:.3f} mm^2)")
    # engagement depth along the route: highest body material right beside the groove
    ring = ref_ins.buffer(clearance + 0.35).boundary
    pts = np.vstack([np.asarray(ls.coords) for ls in getattr(ring, "geoms", [ring])])[::2]
    h = np.full(len(pts), np.nan)
    for z in np.arange(floor + 0.05, top_body, 0.05):
        inside = shapely.contains_xy(section(body, z), pts[:, 0], pts[:, 1])
        h[inside] = z
    h = h[~np.isnan(h)]
    depth = h - floor
    print(f"  info  body beside the groove reaches Z {np.percentile(h, 5):.2f} (5th pct) / "
          f"{np.median(h):.2f} (median) -> insert sits {np.percentile(depth, 5):.2f} / "
          f"{np.median(depth):.2f} mm deep")
    check(np.percentile(depth, 5) >= 1.5, "insert sits at least 1.5 mm deep along most of the route")
    print(f"  info  insert top Z {top_ins:.2f} mm, tallest building {top_body:.2f} mm "
          f"-> route stands {top_ins - top_body:.2f} mm above the tallest building")
    lp = os.path.join(d, "verify", "letters_in_place.stl")
    if info.get("text_inserts") and os.path.exists(lp):
        check_letters(d, info, body_tm, check)
    print("RESULT:", "ALL CHECKS PASSED" if ok else "PROBLEMS FOUND")
    return ok


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1] if len(sys.argv) > 1 else "out_click_single") else 1)
