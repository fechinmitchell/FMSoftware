#!/usr/bin/env python3
"""Pack the 190 x 270 frame parts onto as few P1S plates as possible, one colour/material per plate
(PLA and PETG never share a plate; colours aren't mixed except the 3-layer red text inlay).

    ../gpx-map/.venv/bin/python make_plates.py

Reads the checked STLs from ../deliverables/hella_frame_190x270 and writes one 3MF per plate (parts at
their packed positions) plus plates.png. Each layout is checked: footprints >= 4 mm apart and inside
the 256 mm bed with a 4 mm margin.
"""
import os
import sys

import numpy as np
import trimesh
from shapely.geometry import MultiPoint, Polygon, box
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "gpx-map"))
import make_map as M  # noqa: E402

D = os.path.join(HERE, "..", "deliverables", "hella_frame_190x270")
OUT = os.path.join(D, "plates")
BED, MARGIN, GAP = 256.0, 4.0, 4.0

P = {
    "map_body": "1_map/map_body_BLACK_PETG.stl",
    "route_line": "1_map/route_line_YELLOW_PLA.stl",
    "frame_bottom": "2_frame/frame_bottom_BLACK_PETG.stl",
    "frame_top": "2_frame/frame_top_BLACK_PETG.stl",
    "mount_bottom": "2_frame/mount_bottom_WHITE_PLA.stl",
    "mount_bottom_text": "2_frame/mount_bottom_text_RED_PLA.stl",
    "mount_top": "2_frame/mount_top_WHITE_PLA.stl",
    "back_bottom": "2_frame/back_bottom_WHITE_PLA.stl",
    "back_top": "2_frame/back_top_WHITE_PLA.stl",
    "ribbon_toggle": "2_frame/ribbon_toggle_YELLOW_PLA.stl",
}
COL = {"map_body": "#2a2a2a", "frame_bottom": "#1c1c1e", "frame_top": "#1c1c1e", "route_line": "#f0c419",
       "ribbon_toggle": "#f0c419", "mount_bottom": "#f4f2ec", "mount_top": "#f4f2ec", "back_bottom": "#ecebe6",
       "back_top": "#ecebe6", "mount_bottom_text": "#c8202a"}


def load(n):
    t = trimesh.load(os.path.join(D, P[n]))
    t.apply_translation(-t.bounds[0] * [1, 1, 1])          # min corner to origin
    return t


def footprint(t):
    """2D footprint of the first 0.6 mm and of the whole part (union of projected triangles)."""
    tri = t.vertices[t.faces][:, :, :2]
    polys = [Polygon(p) for p in tri if Polygon(p).area > 1e-6]
    return unary_union(polys).buffer(0)


# plate name -> (material/colours, [(part, x, y, rotate_deg)])  x/y = min corner after rotation
def layouts(T):
    fb, mp = T["frame_bottom"], T["map_body"]
    fbw, fbh = fb.extents[:2]
    # frame_bottom is a U; its opening faces +y. The map sits inside the U.
    PL = {
        "plate1_BLACK_PETG_frame_bottom+map": ("black PETG", [
            ("frame_bottom", (BED - fbw) / 2, (BED - fbh) / 2, 0),
            ("map_body", (BED - mp.extents[0]) / 2, (BED - fbh) / 2 + 9.0 + 14.0, 0)]),
        "plate2_BLACK_PETG_frame_top": ("black PETG", [
            ("frame_top", (BED - T["frame_top"].extents[0]) / 2, (BED - T["frame_top"].extents[1]) / 2, 0)]),
        "plate3_WHITE+RED_PLA_mount_bottom+back_bottom": ("white PLA + red PLA (AMS, text in first 3 layers)", [
            ("mount_bottom", None, None, 0), ("mount_bottom_text", None, None, 0), ("back_bottom", None, None, 0)]),
        "plate4_WHITE_PLA_back_top": ("white PLA", [
            ("back_top", (BED - T["back_top"].extents[0]) / 2, (BED - T["back_top"].extents[1]) / 2, 0)]),
        "plate5_WHITE_PLA_mount_top": ("white PLA", [
            ("mount_top", (BED - T["mount_top"].extents[0]) / 2, (BED - T["mount_top"].extents[1]) / 2, 0)]),
        "plate6_YELLOW_PLA_route+toggle": ("yellow PLA", [
            ("route_line", (BED - T["route_line"].extents[0]) / 2, 60.0, 0),
            ("ribbon_toggle", (BED - 46.0) / 2, 30.0, 0)]),
    }
    return PL


def main():
    os.makedirs(OUT, exist_ok=True)
    T = {n: load(n) for n in P}
    # mount_bottom and its text keep their registration (same offset): shift text by the
    # difference of their original min corners
    raw_mb = trimesh.load(os.path.join(D, P["mount_bottom"]))
    raw_tx = trimesh.load(os.path.join(D, P["mount_bottom_text"]))
    text_off = raw_tx.bounds[0] - raw_mb.bounds[0]
    PL = layouts(T)
    ok = True
    placed_all = {}
    for pname, (mat, items) in PL.items():
        placed = []
        if pname.startswith("plate3"):
            mb, bb = T["mount_bottom"], T["back_bottom"]
            tot = mb.extents[1] + GAP + bb.extents[1]
            y0 = (BED - tot) / 2
            pos = {"mount_bottom": ((BED - mb.extents[0]) / 2, y0 + bb.extents[1] + GAP),
                   "back_bottom": ((BED - bb.extents[0]) / 2, y0)}
            pos["mount_bottom_text"] = (pos["mount_bottom"][0] + text_off[0], pos["mount_bottom"][1] + text_off[1])
            items = [(n, *pos[n], 0) for n, *_ in items]
        for n, x, y, rot in items:
            t = T[n].copy()
            t.apply_translation((x, y, 0))
            placed.append((n, t))
        # checks
        fps = {n: footprint(t) for n, t in placed}
        bed = box(MARGIN, MARGIN, BED - MARGIN, BED - MARGIN)
        msgs = []
        for n, f in fps.items():
            if not bed.contains(f):
                msgs.append(f"{n} outside bed")
        names = [n for n in fps if n != "mount_bottom_text"]
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                d = fps[names[i]].distance(fps[names[j]])
                if d < GAP - 0.01:
                    msgs.append(f"{names[i]}-{names[j]} only {d:.1f} mm apart")
        if "mount_bottom_text" in fps:
            ov = fps["mount_bottom_text"].difference(fps["mount_bottom"].buffer(0.01)).area
            if ov > 0.5:
                msgs.append(f"text not registered in the mount ({ov:.1f} mm^2 outside)")
        ok &= not msgs
        allv = np.vstack([t.vertices for _, t in placed])
        lo, hi = allv.min(0), allv.max(0)
        print(f"{pname:<48} {mat:<44} {len(placed)} objects, footprint {hi[0]-lo[0]:.0f} x {hi[1]-lo[1]:.0f} mm, "
              f"{'OK' if not msgs else 'PROBLEM: ' + '; '.join(msgs)}")
        M.write_3mf(os.path.join(OUT, pname + ".3mf"), placed, (0, 0))
        placed_all[pname] = (mat, placed, fps)

    # overview picture
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MPoly, Rectangle
    fig, ax = plt.subplots(2, 3, figsize=(18, 12.6), dpi=90)
    for a, (pname, (mat, placed, fps)) in zip(ax.flat, placed_all.items()):
        a.add_patch(Rectangle((0, 0), BED, BED, fc="#d9d6cf", ec="#888"))
        for n, f in sorted(fps.items(), key=lambda kv: kv[0] == "mount_bottom_text"):
            for g in getattr(f, "geoms", [f]):
                a.add_patch(MPoly(np.array(g.exterior.coords), fc=COL[n], ec="#555", lw=0.6))
                for h in g.interiors:
                    a.add_patch(MPoly(np.array(h.coords), fc="#d9d6cf", ec="#555", lw=0.6))
        a.set_xlim(-5, BED + 5)
        a.set_ylim(-5, BED + 5)
        a.set_aspect("equal")
        a.axis("off")
        a.set_title(pname.replace("_", " ") + "\n" + mat, fontsize=12)
    fig.suptitle("6 plates (was 10 separate prints) - Bambu P1S 256 x 256 bed", fontsize=16)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(os.path.join(OUT, "plates.png"), facecolor="white")
    print("all plates OK" if ok else "PROBLEMS")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
