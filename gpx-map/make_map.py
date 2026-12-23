#!/usr/bin/env python3
"""
make_map.py - turn a running GPX file into a multicolour, 3D printable city relief map.

    python make_map.py                     # uses the CONFIG block below
    python make_map.py --gpx other.gpx --label "MY RUN 2026" --out my_run
    python make_map.py --no-ams            # single body + route, for a filament-change print

Outputs (in OUT_DIR):
    <OUT_NAME>.3mf        one named object per part, shared origin (assign filaments per part)
    stl/<part>.stl        one STL per part (backup)
    preview.png           rendered top-down + angled view
"""

# =============================================================================
# CONFIG
# =============================================================================
GPX_FILE = "route.gpx"
OUT_DIR = "out"
OUT_NAME = "hamburg_halfmarathon"
LABEL = "HELLA HALBMARATHON 2026 · 21.1 KM · 2:16"

UTM_EPSG = 32632              # UTM zone 32N (Hamburg). Change for other cities.
SIMPLIFY_TOL_M = 5.0          # Douglas-Peucker tolerance on the GPX track, metres
MARGIN = 0.10                 # margin around the route bbox (fraction of each side)

TILE_LONG_MM = 180.0          # longest side of the whole tile (map + label band)
CORNER_R_MM = 8.0
LABEL_BAND_MM = 12.0          # plain strip under the map that carries the text
TEXT_SIZE_MM = 5.5            # cap height-ish of the label font

BASE_MM = 3.0                 # solid plate
WATER_RECESS_MM = 0.6         # water surface sits this far below the land top
WATER_THICK_MM = 0.6          # thickness of the blue water inlay
PARK_H_MM = 0.4
ROAD_H_MM = 0.4
BLD_MIN_MM = 0.8
BLD_MAX_MM = 3.0
BLD_REAL_MAX_M = 60.0         # real height that maps to BLD_MAX_MM (taller is clamped)
BLD_DEFAULT_LEVELS = 4        # used when a building has no height/levels tag
BLD_MIN_AREA_MM2 = 1.5
BLD_HEIGHT_STEP_MM = 0.2      # quantise building heights (fewer distinct meshes)
BLD_CLOSE_MM = 0.35           # merge buildings closer than 2x this into solid blocks
ROUTE_ABOVE_BLD_MM = 1.2      # route top = tallest building top + this
ROUTE_W_MM = 2.0
ROUTE_MAX_WATER_M = 150.0     # warn if the track crosses water for longer than this (bridges)
MARKER_R_MM = 2.6             # start/finish disc radius
TEXT_H_MM = 0.6
TEXT_INSERTS = False          # True: label is cut as slots, letters are separate press-in pieces
TEXT_INSERT_BAND_MM = 21.0    # label band height in text-insert mode (two lines, bigger letters)
TEXT_LINE_CAPS_MM = (7.0, 6.0)  # cap height of line 1 / line 2 in text-insert mode
TEXT_SLOT_DEPTH_MM = 2.0      # letter slots go this deep into the 3 mm base
TEXT_PROUD_MM = 0.6           # letters stand this far above the band when pressed in
TEXT_CLEARANCE_MM = 0.15      # gap per side between letter and slot (tune with fit_test.3mf)
TEXT_LEADIN_MM = (0.15, 0.3)  # letter bottom inset per side / height (elephant foot + lead-in)
TEXT_FIT_CLEARANCES = (0.10, 0.15, 0.20)

MIN_FEATURE_MM = 0.4          # 0.4 mm nozzle: nothing thinner than this survives
ROAD_WIDTH_MM = {             # by highway class (min 0.6)
    "motorway": 1.6, "trunk": 1.4, "primary": 1.2, "secondary": 1.0,
    "tertiary": 0.85, "unclassified": 0.7, "residential": 0.6,
    "living_street": 0.6, "pedestrian": 0.6,
}
ROAD_MIN_MM = 0.6

NO_AMS = False                # True: merge everything except route+text into one body
CLICK_ROUTE = False           # True: route is a separate insert that clicks into a groove
CITY_GROOVE_FLOOR_MM = 0.8    # city mode: flat floor of the route groove (insert prints on it)

# --- terrain mode (--mode terrain): elevation relief + separate snap-in route insert ---------
MODE = "city"                 # "city" (OSM buildings/roads) or "terrain" (elevation relief)
DEM_URL = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
DEM_ZOOM = 14                 # Terrarium tiles (public AWS terrain tiles, no key needed)
TERRAIN_RES_MM = 0.4          # heightfield grid spacing on the model
TERRAIN_SMOOTH_MM = 1.6       # gaussian smoothing of the elevation data (removes DEM noise)
TERRAIN_BASE_MM = 4.0         # lowest land surface height
TERRAIN_RELIEF_MM = 6.0       # lowest -> highest land spans this much (auto exaggeration)
TERRAIN_EXAGGERATION = None   # or a number to fix the vertical exaggeration instead
TERRAIN_WATER_DROP_MM = 0.4   # lakes/rivers sit flat, this far below their lowest shore
TERRAIN_TEXT_DEPTH_MM = 0.6   # label engraved into the band (plate stays one filament)
GROOVE_FLOOR_MM = 2.0         # flat floor of the route groove (insert prints flat on this face)
GROOVE_MIN_DEPTH_MM = 1.2     # groove is at least this deep everywhere
INSERT_CLEARANCE_MM = 0.20    # gap per side between insert and groove (PETG; tune with fit_test.3mf)
INSERT_LEADIN_MM = (0.2, 0.4)  # insert bottom inset 0.2 mm/side for 0.4 mm: elephant foot + lead-in
INSERT_RAISE_MM = 1.2         # insert stands this far above the terrain surface
FIT_TEST_CLEARANCES = (0.15, 0.20, 0.25)
FIRST_LAYER_MM = 0.2          # Bambu "0.12mm Fine" profile: 0.2 first layer, 0.12 after
LAYER_MM = 0.12
MAX_TRIANGLES = 1_500_000

CACHE_DIR = "cache"
OVERPASS_URLS = [             # tried in order; on failure we fall back to the OSM API
    "https://overpass-api.de/api",
    "https://overpass.kumi.systems/api",
]
OSM_API_URL = "https://api.openstreetmap.org/api/0.6"
OSM_API_TILE_DEG = 0.012      # tile size for the OSM API fallback (it caps nodes per call)
USER_AGENT = "gpx-relief-map/1.0"

PREVIEW_COLOURS = {
    "base": "#7a7a7a", "body": "#7a7a7a", "water": "#3f7fd0", "parks": "#4fa64f", "roads": "#f2f2f2",
    "buildings": "#c4c4c4", "route": "#e02020", "text": "#ffffff",
    "plate": "#d8d8d4", "route_insert": "#e02020", "text_inserts": "#f4f4f4",
}
# =============================================================================

import argparse
import hashlib
import io
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
import zipfile

import gpxpy
import manifold3d as mf
import numpy as np
import shapely
from pyproj import Transformer
from shapely import affinity
from shapely.geometry import (LineString, MultiPolygon, Point, Polygon, box,
                              mapping)
from shapely.geometry.polygon import orient
from shapely.ops import unary_union

PARTS = ["base", "water", "parks", "roads", "buildings", "route", "text"]


def log(*a):
    print(*a, flush=True)


# -----------------------------------------------------------------------------
# 1. GPX
# -----------------------------------------------------------------------------
def load_route(path):
    if not os.path.exists(path):
        sys.exit(f"GPX file not found: {path}  (put it next to make_map.py or pass --gpx FILE)")
    with open(path, encoding="utf-8") as f:
        g = gpxpy.parse(f)
    pts = [(p.longitude, p.latitude) for t in g.tracks for s in t.segments for p in s.points]
    if not pts:
        pts = [(p.longitude, p.latitude) for r in g.routes for p in r.points]
    if len(pts) < 2:
        sys.exit(f"{path}: no track points")
    to_utm = Transformer.from_crs(4326, UTM_EPSG, always_xy=True)
    xs, ys = to_utm.transform(*zip(*pts))
    line = LineString(zip(xs, ys))
    simple = line.simplify(SIMPLIFY_TOL_M, preserve_topology=False)
    log(f"GPX: {len(pts)} points, {line.length/1000:.2f} km -> {len(simple.coords)} points after "
        f"{SIMPLIFY_TOL_M:g} m Douglas-Peucker")
    return simple


# -----------------------------------------------------------------------------
# 2. Tile geometry / scaling
# -----------------------------------------------------------------------------
class Frame:
    """Maps UTM metres to model millimetres. Model origin = tile lower-left corner."""

    def __init__(self, route):
        minx, miny, maxx, maxy = route.bounds
        w, h = maxx - minx, maxy - miny
        minx, maxx = minx - w * MARGIN, maxx + w * MARGIN
        miny, maxy = miny - h * MARGIN, maxy + h * MARGIN
        self.map_bounds_m = (minx, miny, maxx, maxy)
        w, h = maxx - minx, maxy - miny
        # total tile = map + label band below; longest side = TILE_LONG_MM
        s_w = TILE_LONG_MM / w
        s_h = (TILE_LONG_MM - LABEL_BAND_MM) / h
        self.scale = min(s_w, s_h)                       # mm per metre
        self.map_w = w * self.scale
        self.map_h = h * self.scale
        self.tile_w = self.map_w
        self.tile_h = self.map_h + LABEL_BAND_MM
        self.ox, self.oy = minx, miny
        r = CORNER_R_MM
        self.tile = box(r, r, self.tile_w - r, self.tile_h - r).buffer(r, quad_segs=16)
        # map area: everything above the label band, inside the rounded tile
        self.map_area = self.tile.intersection(box(0, LABEL_BAND_MM, self.tile_w, self.tile_h))
        # bbox (lon/lat) to fetch
        to_ll = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
        lo, la = to_ll.transform([minx, maxx, minx, maxx], [miny, miny, maxy, maxy])
        self.bbox_ll = (min(lo), min(la), max(lo), max(la))   # west, south, east, north

    def to_mm(self, geom):
        g = affinity.translate(geom, -self.ox, -self.oy)
        g = affinity.scale(g, self.scale, self.scale, origin=(0, 0))
        return affinity.translate(g, 0, LABEL_BAND_MM)


# -----------------------------------------------------------------------------
# 3. OpenStreetMap data (cached)
# -----------------------------------------------------------------------------
LAYER_TAGS = {
    "buildings": {"building": True},
    "roads": {"highway": list(ROAD_WIDTH_MM.keys()) + [k + "_link" for k in
                                                         ("motorway", "trunk", "primary", "secondary", "tertiary")]},
    "water": {"natural": ["water", "bay"], "waterway": ["riverbank", "river", "canal", "dock"],
              "landuse": ["basin", "reservoir"], "water": True},
    "parks": {"leisure": ["park", "garden", "nature_reserve", "golf_course"],
              "landuse": ["grass", "forest", "meadow", "recreation_ground", "village_green", "cemetery"],
              "natural": ["wood", "scrub", "grassland"]},
}


def _http_get(url, timeout=180):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _fetch_osm_api_xml(bbox, path):
    """Download a bbox from the main OSM API in tiles and merge into one .osm file."""
    w, s, e, n = bbox
    nodes, ways, rels = {}, {}, {}

    def grab(w, s, e, n, depth=0):
        url = f"{OSM_API_URL}/map?bbox={w:.6f},{s:.6f},{e:.6f},{n:.6f}"
        for attempt in range(4):
            try:
                data = _http_get(url)
                break
            except urllib.error.HTTPError as ex:
                if ex.code == 400 and depth < 4:          # too many nodes: split
                    mx, my = (w + e) / 2, (s + n) / 2
                    for q in ((w, s, mx, my), (mx, s, e, my), (w, my, mx, n), (mx, my, e, n)):
                        grab(*q, depth=depth + 1)
                    return
                if attempt == 3:
                    raise
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt == 3:
                    raise
            time.sleep(2 * (attempt + 1))
        root = ET.fromstring(data)
        for el in root:
            d = {"node": nodes, "way": ways, "relation": rels}.get(el.tag)
            if d is not None:
                d[el.get("id")] = el

    nx_ = max(1, math.ceil((e - w) / OSM_API_TILE_DEG))
    ny_ = max(1, math.ceil((n - s) / OSM_API_TILE_DEG))
    dx, dy = (e - w) / nx_, (n - s) / ny_
    k = 0
    for i in range(nx_):
        for j in range(ny_):
            k += 1
            log(f"  OSM API tile {k}/{nx_*ny_}")
            grab(w + i * dx, s + j * dy, w + (i + 1) * dx, s + (j + 1) * dy)

    # multipolygon water/park relations are often only partially inside the bbox: fetch them whole
    want = {"natural", "waterway", "landuse", "leisure", "water"}
    for rid, rel in list(rels.items()):
        tags = {t.get("k"): t.get("v") for t in rel.findall("tag")}
        if tags.get("type") != "multipolygon" or not (want & tags.keys()) or "building" in tags:
            continue
        try:
            root = ET.fromstring(_http_get(f"{OSM_API_URL}/relation/{rid}/full"))
        except Exception as ex:                                  # noqa: BLE001
            log(f"  (could not fetch relation {rid}: {ex})")
            continue
        for el in root:
            d = {"node": nodes, "way": ways, "relation": rels}.get(el.tag)
            if d is not None:
                d[el.get("id")] = el

    out = ET.Element("osm", version="0.6", generator="make_map.py")
    for d in (nodes, ways, rels):
        for el in d.values():
            out.append(el)
    ET.ElementTree(out).write(path, encoding="utf-8", xml_declaration=True)
    with open(path + ".bbox.json", "w") as fh:
        json.dump(list(bbox), fh)
    log(f"  merged {len(nodes)} nodes, {len(ways)} ways, {len(rels)} relations -> {path}")


def _covering_xml(bbox):
    """An already-downloaded OSM API extract (with .bbox.json sidecar) that contains bbox."""
    w, s, e, n = bbox
    for f in sorted(os.listdir(CACHE_DIR)):
        if f.endswith(".osm") and os.path.exists(os.path.join(CACHE_DIR, f + ".bbox.json")):
            with open(os.path.join(CACHE_DIR, f + ".bbox.json")) as fh:
                W, S, E, N = json.load(fh)
            if W <= w and S <= s and E >= e and N >= n:
                return os.path.join(CACHE_DIR, f)
    return None


def fetch_osm(bbox, layers=None):
    """Return {layer: GeoDataFrame (EPSG:4326)}. Raw data is cached in CACHE_DIR."""
    import geopandas as gpd
    import osmnx as ox

    os.makedirs(CACHE_DIR, exist_ok=True)
    key = hashlib.sha1(json.dumps([round(v, 5) for v in bbox]).encode()).hexdigest()[:10]
    out = {}
    missing = []
    layers = list(layers or LAYER_TAGS)
    for layer in layers:
        p = os.path.join(CACHE_DIR, f"{layer}_{key}.geojson")
        if os.path.exists(p):
            out[layer] = gpd.read_file(p)
        else:
            missing.append(layer)
    if not missing:
        log(f"OSM: loaded all layers from cache ({CACHE_DIR}/*_{key}.geojson)")
        return out

    ox.settings.use_cache = True
    ox.settings.cache_folder = os.path.join(CACHE_DIR, "overpass_http")
    ox.settings.requests_timeout = 300
    ox.settings.http_user_agent = USER_AGENT
    ox.settings.overpass_rate_limit = False
    xml_path = _covering_xml(bbox) or os.path.join(CACHE_DIR, f"osm_api_{key}.osm")
    overpass_ok = not os.path.exists(xml_path)
    if not overpass_ok:
        log(f"OSM: using downloaded extract {xml_path}")

    for layer in missing:
        tags = LAYER_TAGS[layer]
        gdf = None
        if overpass_ok:
            for url in OVERPASS_URLS:
                ox.settings.overpass_url = url
                try:
                    log(f"OSM: {layer} via Overpass {url}")
                    gdf = ox.features_from_bbox(bbox, tags)
                    break
                except Exception as ex:                          # noqa: BLE001
                    log(f"  Overpass failed: {type(ex).__name__}: {str(ex)[:120]}")
            if gdf is None:
                overpass_ok = False
        if gdf is None:
            if not os.path.exists(xml_path):
                log("OSM: falling back to the main OSM API (tiled download)")
                _fetch_osm_api_xml(bbox, xml_path)
            try:
                gdf = ox.features_from_xml(xml_path, tags=tags, polygon=box(*bbox))
            except Exception as ex:                              # noqa: BLE001
                log(f"  no {layer} features ({ex})")
                gdf = gpd.GeoDataFrame(geometry=[], crs=4326)
        keep = [c for c in ("geometry", "building", "height", "building:levels", "highway",
                            "natural", "waterway", "landuse", "leisure", "water", "name",
                            "tunnel", "layer", "area") if c in gdf.columns]
        gdf = gdf[keep].reset_index(drop=True)
        gdf = gdf[~gdf.geometry.is_empty & gdf.geometry.notna()]
        p = os.path.join(CACHE_DIR, f"{layer}_{key}.geojson")
        gdf.to_file(p, driver="GeoJSON")
        log(f"  {layer}: {len(gdf)} features cached -> {p}")
        out[layer] = gpd.read_file(p)
    return out


# -----------------------------------------------------------------------------
# 4. 2D layers (mm, clipped to tile, cleaned to the minimum feature size)
# -----------------------------------------------------------------------------
def polys_only(g):
    if g is None or g.is_empty:
        return Polygon()
    if isinstance(g, (Polygon, MultiPolygon)):
        return g
    parts = [p for p in getattr(g, "geoms", []) if isinstance(p, (Polygon, MultiPolygon))]
    return unary_union(parts) if parts else Polygon()


def clean(g, min_feat=MIN_FEATURE_MM, min_area=0.0):
    """Morphological opening: removes anything narrower than min_feat; drops tiny bits."""
    g = polys_only(g)
    if g.is_empty:
        return g
    r = min_feat / 2.0
    for _ in range(2):            # second pass catches slivers created by the intersection
        orig = g
        g = g.buffer(-r, quad_segs=4, join_style="mitre").buffer(r, quad_segs=4, join_style="mitre")
        g = polys_only(polys_only(shapely.make_valid(g)).intersection(orig))  # never grow past input
    if min_area > 0:
        g = unary_union([p for p in getattr(g, "geoms", [g]) if p.area >= min_area])
        g = polys_only(g)
    # drop holes that are too small to print
    out = []
    for p in getattr(g, "geoms", [g]):
        holes = [h for h in p.interiors if Polygon(h).area > min_feat * min_feat * 2]
        out.append(Polygon(p.exterior, holes))
    return polys_only(unary_union(out))


def simplify_mm(g, tol=0.05):
    return polys_only(g.simplify(tol, preserve_topology=True))


def _to_utm(gdf):
    return gdf.to_crs(UTM_EPSG) if len(gdf) else gdf


def _parse_height(row):
    def num(v):
        try:
            return float(str(v).split(";")[0].replace("m", "").strip())
        except (TypeError, ValueError):
            return None
    h = num(row.get("height"))
    if h is None or h <= 0:
        lv = num(row.get("building:levels"))
        h = (lv if lv and lv > 0 else BLD_DEFAULT_LEVELS) * 3.2
    return h


def groove_polygon(route_poly):
    """Groove = insert + clearance, with slots between nearby grooves closed when the wall
    left between them would be thinner than MIN_FEATURE_MM (e.g. parallel bridges)."""
    g = route_poly.buffer(INSERT_CLEARANCE_MM, quad_segs=8)
    r = MIN_FEATURE_MM / 2 + 0.01
    return g.buffer(r, quad_segs=6).buffer(-r, quad_segs=6)


def route_polygon(frame, route_m, width=None):
    """Route ribbon (round joins/caps) plus a start disc and, if apart, a finish bar."""
    width = width or ROUTE_W_MM
    route_line = frame.to_mm(route_m)
    route_poly = route_line.buffer(width / 2, quad_segs=8, cap_style="round", join_style="round")
    start, end = Point(route_line.coords[0]), Point(route_line.coords[-1])
    markers = [start.buffer(MARKER_R_MM, quad_segs=12)]
    if start.distance(end) > MARKER_R_MM * 2.5:
        (x0, y0), (x1, y1) = route_line.coords[-2], route_line.coords[-1]
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        bar = affinity.rotate(box(-0.9, -MARKER_R_MM * 1.3, 0.9, MARKER_R_MM * 1.3), ang, origin=(0, 0))
        markers.append(affinity.translate(bar, x1, y1))
    route_poly = unary_union([route_poly] + markers)
    # close slots narrower than the minimum feature (e.g. two parallel bridges 2.3 mm apart)
    r = MIN_FEATURE_MM / 2 + 0.01
    route_poly = route_poly.buffer(r, quad_segs=4).buffer(-r, quad_segs=4)
    route_poly = route_poly.intersection(frame.map_area.buffer(-1.0))
    return clean(route_poly), route_line


def build_layers(frame, route_m, osm):
    tile, map_area = frame.tile, frame.map_area
    L = {}

    # route ----------------------------------------------------------------------------
    L["route"], L["route_line"] = route_polygon(frame, route_m)
    # tiny gap so parts never share faces (plus the insert clearance in click-route mode)
    keep_out = (groove_polygon(L["route"]) if CLICK_ROUTE else L["route"]).buffer(0.05)

    # water ------------------------------------------------------------------------------
    w = _to_utm(osm["water"])
    wp = []
    for _, r in w.iterrows():
        g = r.geometry
        if g.geom_type in ("Polygon", "MultiPolygon"):
            if str(r.get("tunnel")) in ("yes", "culvert"):
                continue
            wp.append(g)
        elif g.geom_type in ("LineString", "MultiLineString") and r.get("waterway") in ("river", "canal"):
            if str(r.get("tunnel")) in ("yes", "culvert"):
                continue
            wp.append(g.buffer(0.8 / frame.scale / 2 + 0.01))   # thin waterways -> 0.8 mm channel
    water = frame.to_mm(unary_union(wp)) if wp else Polygon()
    water = water.intersection(map_area.buffer(-0.8))
    water = clean(water, min_area=1.0)
    # also make sure the land between water bodies is never thinner than MIN_FEATURE
    land = clean(tile.difference(water))
    water = clean(tile.difference(land).intersection(map_area.buffer(-0.8)), min_area=1.0)
    L["water"] = clean(simplify_mm(water), min_area=1.0)
    if CLICK_ROUTE:
        # land left between the groove and the water thinner than MIN_FEATURE would print as a
        # fragile sliver: give it to the water (the groove then opens straight into the water)
        groove = groove_polygon(L["route"])
        land = map_area.difference(L["water"]).difference(groove)
        slivers = land.difference(clean(land))
        slivers = polys_only(slivers).buffer(0.02).intersection(map_area.buffer(-0.8))
        L["water"] = polys_only(unary_union([L["water"], slivers]).difference(groove.buffer(-0.01)))

    # roads ------------------------------------------------------------------------------
    rd = _to_utm(osm["roads"])
    rp = []
    for _, r in rd.iterrows():
        g = r.geometry
        if g.geom_type not in ("LineString", "MultiLineString"):
            continue
        if str(r.get("tunnel")) in ("yes", "building_passage"):
            continue
        hw = str(r.get("highway"))
        wmm = ROAD_WIDTH_MM.get(hw.replace("_link", ""), ROAD_MIN_MM)
        if hw.endswith("_link"):
            wmm = max(ROAD_MIN_MM, wmm * 0.75)
        wmm = max(wmm, ROAD_MIN_MM)
        rp.append(frame.to_mm(g).buffer(wmm / 2, quad_segs=3, cap_style="flat", join_style="round"))
    roads = unary_union(rp) if rp else Polygon()
    roads = clean(simplify_mm(roads.intersection(map_area.buffer(-0.6)).difference(keep_out)), min_area=0.5)
    L["roads"] = roads

    # buildings --------------------------------------------------------------------------
    # Touching buildings (terraces, Hamburg's perimeter blocks) are merged into blocks first;
    # the 1.5 mm^2 minimum is applied to those blocks. Every block is solid at BLD_MIN_MM and
    # taller buildings rise out of it, so blocks never get cracks between neighbours.
    b = _to_utm(osm["buildings"])
    by_h = {}
    for _, r in b.iterrows():
        g = r.geometry
        if g.geom_type not in ("Polygon", "MultiPolygon"):
            continue
        real_h = min(_parse_height(r), BLD_REAL_MAX_M)
        hmm = BLD_MIN_MM + (BLD_MAX_MM - BLD_MIN_MM) * max(0.0, real_h - 3.0) / (BLD_REAL_MAX_M - 3.0)
        hmm = round(hmm / BLD_HEIGHT_STEP_MM) * BLD_HEIGHT_STEP_MM
        hmm = min(max(hmm, BLD_MIN_MM), BLD_MAX_MM)
        by_h.setdefault(round(hmm, 3), []).append(frame.to_mm(g))
    bld_area = map_area.buffer(-0.6).difference(keep_out)
    all_fp = unary_union([g for gs in by_h.values() for g in gs]) if by_h else Polygon()
    # closing: fill courtyards / gaps narrower than 2*BLD_CLOSE_MM, then roads cut streets back in
    blocks = all_fp.buffer(BLD_CLOSE_MM, quad_segs=2, join_style="mitre").buffer(
        -BLD_CLOSE_MM, quad_segs=2, join_style="mitre")
    blocks = blocks.intersection(bld_area).difference(roads.buffer(0.05)).difference(water)
    blocks = clean(simplify_mm(blocks), min_area=BLD_MIN_AREA_MM2)
    buildings = {BLD_MIN_MM: blocks} if not blocks.is_empty else {}
    taken = Polygon()
    for h in sorted((h for h in by_h if h > BLD_MIN_MM), reverse=True):  # taller wins on overlap
        g = unary_union(by_h[h]).intersection(blocks).difference(taken)
        g = clean(simplify_mm(g), min_area=0.5)
        if not g.is_empty:
            buildings[h] = g
            taken = unary_union([taken, g])
    L["buildings"] = buildings
    bld_all = blocks

    # parks -----------------------------------------------------------------------------
    pk = _to_utm(osm["parks"])
    pp = [g for g in pk.geometry if g.geom_type in ("Polygon", "MultiPolygon")]
    parks = frame.to_mm(unary_union(pp)) if pp else Polygon()
    parks = (parks.intersection(map_area.buffer(-0.6))
             .difference(L["water"].buffer(0.05)).difference(L["roads"].buffer(0.05))
             .difference(bld_all.buffer(0.05)).difference(keep_out))
    L["parks"] = clean(simplify_mm(parks), min_area=2.0)

    # text ------------------------------------------------------------------------------
    if TEXT_INSERTS:
        glyphs = text_glyphs(LABEL, frame)
        c = TEXT_CLEARANCE_MM
        # slot = letter + clearance; slots closer than 0.4 mm merge, tiny islands are dropped
        slot = clean(unary_union([g.buffer(c, quad_segs=6) for _, g in glyphs]))
        L["text"] = slot
        inner = slot.buffer(-c, quad_segs=6)
        L["glyphs"] = [(n, clean(inner.intersection(g.buffer(0.01)))) for n, g in glyphs]
    elif LABEL.strip():
        L["text"] = text_polygons(LABEL, frame)
    else:
        L["text"] = Polygon()
    return L


def text_polygons(label, frame):
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath

    fp = FontProperties(family="DejaVu Sans", weight="bold")
    tp = TextPath((0, 0), label, size=TEXT_SIZE_MM / 0.73, prop=fp)   # ~0.73 cap height ratio
    rings = [Polygon(r) for r in tp.to_polygons() if len(r) >= 3]
    # even-odd: XOR all rings (handles counters in O, A, 8 ...)
    g = Polygon()
    for r in rings:
        r = r.buffer(0)
        g = g.symmetric_difference(r)
    g = polys_only(g)
    minx, miny, maxx, maxy = g.bounds
    avail = frame.tile_w - 2 * CORNER_R_MM - 4
    if maxx - minx > avail:
        f = avail / (maxx - minx)
        g = affinity.scale(g, f, f, origin=(minx, miny))
        minx, miny, maxx, maxy = g.bounds
    cx = frame.tile_w / 2 - (minx + maxx) / 2
    cy = LABEL_BAND_MM / 2 + 0.6 - (miny + maxy) / 2
    g = affinity.translate(g, cx, cy)
    return clean(g, min_feat=MIN_FEATURE_MM)


_CHAR_NAMES = {"·": "dot", ".": "point", ":": "colon", ",": "comma", "-": "dash", "/": "slash",
               "'": "apos", "&": "and", "!": "excl", "?": "q"}


def _line_glyph_groups(line, cap):
    """Letter shapes of one text line, one entry per visible character (':' is two dots).
    Each character's outline rings are the ones its prefix adds, so kerned pairs stay apart."""
    from matplotlib.font_manager import FontProperties
    from matplotlib.textpath import TextPath
    fp = FontProperties(family="DejaVu Sans", weight="bold")

    def rings(txt):
        if not txt:
            return []
        return [r for r in TextPath((0, 0), txt, size=cap / 0.73, prop=fp).to_polygons() if len(r) >= 3]

    out, prev = [], 0
    for i, ch in enumerate(line):
        rs = rings(line[:i + 1])
        new, prev = rs[prev:], len(rs)
        if ch.isspace() or not new:
            continue
        g = Polygon()
        for r in new:                                   # even-odd inside one glyph
            g = g.symmetric_difference(Polygon(r).buffer(0))
        out.append((ch, polys_only(g)))
    return out


def text_glyphs(label, frame):
    """Two-line label for text-insert mode: list of (name, polygon) per character, in mm."""
    if "\n" in label:
        lines = label.split("\n", 1)
    elif " · " in label:
        lines = label.split(" · ", 1)
    else:
        lines = [label]
    caps = TEXT_LINE_CAPS_MM[:len(lines)]
    rows = [_line_glyph_groups(ln.strip(), c) for ln, c in zip(lines, caps)]
    avail = frame.tile_w - 2 * CORNER_R_MM - 4
    widths = [max(p.bounds[2] for _, p in r) - min(p.bounds[0] for _, p in r) for r in rows]
    f = min(1.0, avail / max(widths))
    gap = 3.0 * f
    total_h = sum(caps) * f + gap * (len(caps) - 1)
    y = (LABEL_BAND_MM - total_h) / 2 + 0.3 + total_h       # top of the first line
    out = []
    for li, (row, cap) in enumerate(zip(rows, caps)):
        y -= cap * f
        x0 = min(p.bounds[0] for _, p in row)
        dx = frame.tile_w / 2 - widths[li] * f / 2
        for ci, (ch, p) in enumerate(row):
            p = affinity.scale(p, f, f, origin=(x0, 0))
            p = affinity.translate(p, dx - x0, y)
            nm = _CHAR_NAMES.get(ch, ch if ch.isalnum() else "g")
            out.append((f"L{li + 1}_{ci + 1:02d}_{nm}", p))
        y -= gap
    return out


def check_route_on_land(route_m, osm, max_bridge_m=ROUTE_MAX_WATER_M):
    """Report where the GPX track runs over OSM water. Short stretches are bridges; anything
    longer usually means a bad GPX (GPS drift, a ferry leg, a drawn route)."""
    w = _to_utm(osm["water"])
    wp = [g for g in w.geometry if g.geom_type in ("Polygon", "MultiPolygon")]
    if not wp:
        return
    water = unary_union(wp).buffer(-3)                     # ignore shoreline jitter
    over = route_m.intersection(water)
    parts = [g for g in getattr(over, "geoms", [over]) if g.length > 1]
    long_ = [g for g in parts if g.length > max_bridge_m]
    log(f"Route over water: {over.length:.0f} m of {route_m.length:.0f} m in {len(parts)} stretches "
        f"(longest {max((g.length for g in parts), default=0):.0f} m)")
    to_ll = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
    for g in long_:
        lon, lat = to_ll.transform(*g.coords[0])
        log(f"  WARNING: {g.length:.0f} m over water starting near {lat:.5f}, {lon:.5f} - "
            f"longer than a bridge, check the GPX")


# -----------------------------------------------------------------------------
# 5. 3D: extrude + boolean with manifold3d
# -----------------------------------------------------------------------------
def to_cross_section(g, e=0.01):
    """shapely -> manifold CrossSection.

    Pieces (or holes) that touch at a single vertex would give edges shared by four faces
    once extruded, which slicers report as non-manifold. Clipper2 offsets (shrink by e, grow
    by e/2) separate every such touch; the outline moves by only 5 microns."""
    g = polys_only(g)
    if g.is_empty:
        return mf.CrossSection()
    g = polys_only(shapely.make_valid(shapely.set_precision(g.simplify(0.002), 0.001)))
    contours = []
    for p in getattr(g, "geoms", [g]):
        if p.is_empty:
            continue
        p = orient(p, 1.0)        # outer CCW, holes CW -> correct with Positive fill
        contours.append(np.asarray(p.exterior.coords)[:-1])
        for h in p.interiors:
            contours.append(np.asarray(h.coords)[:-1])
    if not contours:
        return mf.CrossSection()
    cs = mf.CrossSection(contours)
    return cs.offset(-e, mf.JoinType.Miter, 2.0).offset(e / 2, mf.JoinType.Miter, 2.0)


def slab(g, z0, z1):
    if g is None or g.is_empty or z1 <= z0:
        return mf.Manifold()
    cs = to_cross_section(g)
    if cs.is_empty():
        return mf.Manifold()
    return mf.Manifold.extrude(cs, z1 - z0).translate((0, 0, z0))


def union(ms):
    ms = [m for m in ms if not m.is_empty()]
    if not ms:
        return mf.Manifold()
    return mf.Manifold.batch_boolean(ms, mf.OpType.Add)


def build_solids(L, frame):
    top = BASE_MM
    water_top = BASE_MM - WATER_RECESS_MM
    water_bot = water_top - WATER_THICK_MM
    water = L["water"]
    # NO_AMS: map features are fused into one body, so give them a little overlap (grow 0.06 mm
    # sideways, sink 0.05 mm into the ground) - overlapping volumes union cleanly, touching
    # ones would leave slits and non-manifold edges.
    grow, sink = (0.06, 0.05) if NO_AMS else (0.0, 0.0)
    groove = groove_polygon(L["route"]) if CLICK_ROUTE else L["route"]
    inner = frame.map_area.buffer(-0.3).difference(groove.buffer(0.01))

    def g2(g):
        return g.buffer(grow, join_style="mitre").intersection(inner) if grow and not g.is_empty else g

    def raised(g, h, fuse=True):
        """Feature standing on the ground; over water it reaches down to the water surface."""
        s_ = sink if fuse else 0.0
        if fuse:
            g = g2(g)
        # full footprint at land level + an overlapping foot down to the water surface where it
        # crosses water (overlapping volumes keep the boolean union free of touching edges)
        foot = g.intersection(water.buffer(grow) if fuse and grow else water)
        return union([slab(g, top - s_, top + h), slab(foot, water_top - s_, top + 0.05)])

    S = {}
    if NO_AMS:
        S["base"] = slab(frame.tile, 0, top) - slab(water, water_top, top + 1)
    else:
        S["base"] = slab(frame.tile, 0, top) - slab(water, water_bot, top + 1)
        S["water"] = slab(water, water_bot, water_top)
    S["parks"] = slab(g2(L["parks"]).difference(water), top - sink, top + PARK_H_MM)
    S["roads"] = raised(L["roads"], ROAD_H_MM)
    S["buildings"] = union([raised(g, h) for h, g in L["buildings"].items()])
    max_bld = max(L["buildings"], default=0.0)
    route_top = top + max(max_bld, ROAD_H_MM, PARK_H_MM) + ROUTE_ABOVE_BLD_MM
    text_top = top + TEXT_H_MM
    if CLICK_ROUTE:
        # groove with a flat floor through base and water; the route is a separate insert
        floor = CITY_GROOVE_FLOOR_MM
        cut = slab(groove, floor, 100)
        S["base"] = S["base"] - cut
        if "water" in S:
            S["water"] = S["water"] - cut
        inset, h_in = INSERT_LEADIN_MM
        foot = L["route"].buffer(-inset, quad_segs=8, join_style="round")
        S["route_insert"] = union([slab(foot, floor, floor + h_in + 0.05),
                                   slab(L["route"], floor + h_in, route_top)])
        S["text"] = slab(L["text"], top - sink, text_top)
    else:
        S["route"] = raised(L["route"], route_top - top, fuse=False)
        if NO_AMS:
            # lettering grows up to the colour-change height so its face shows the route colour
            text_top = route_top
        S["text"] = slab(L["text"], top, text_top)
    info = {"route_top": route_top, "max_bld": max_bld, "colour_change_z": top + max_bld,
            "groove_floor": CITY_GROOVE_FLOOR_MM if CLICK_ROUTE else None}
    if TEXT_INSERTS:
        # letter slots cut into the band; each letter is its own press-in piece
        tfloor = top - TEXT_SLOT_DEPTH_MM
        S.pop("text", None)
        S["base"] = S["base"] - slab(L["text"], tfloor, 100)
        inset, h_in = TEXT_LEADIN_MM
        letters = []
        for n_, g in L["glyphs"]:
            if g.is_empty:
                continue
            foot = g.buffer(-inset, quad_segs=6)
            letters.append((n_, union([slab(foot, tfloor, tfloor + h_in + 0.05),
                                       slab(g, tfloor + h_in, top + TEXT_PROUD_MM)])))
        S["text_inserts"] = union([m_ for _, m_ in letters])
        info["text_floor"] = tfloor
        info["letters"] = letters
    return S, info


def to_trimesh(m):
    import trimesh
    mesh = m.to_mesh()
    # quantise to 0.1 micron so the mesh we verify is exactly what STL/3MF will contain
    v = np.round(np.asarray(mesh.vert_properties)[:, :3].astype(np.float64), 4)
    f = np.asarray(mesh.tri_verts).astype(np.int64)
    tm = trimesh.Trimesh(v, f, process=True)
    f = tm.faces
    tm.update_faces((f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2]))
    tm.remove_unreferenced_vertices()
    return tm


# -----------------------------------------------------------------------------
# 6. Export
# -----------------------------------------------------------------------------
def write_3mf(path, meshes, offset):
    """Plain 3MF core: one named <object> per part, all with the same build transform."""
    ns = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
    buf = io.StringIO()
    buf.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{ns}">\n')
    buf.write(' <metadata name="Application">make_map.py</metadata>\n <resources>\n')
    for i, (name, m) in enumerate(meshes, start=1):
        buf.write(f'  <object id="{i}" name="{name}" type="model">\n   <mesh>\n    <vertices>\n')
        buf.write("".join(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>\n' for x, y, z in m.vertices))
        buf.write('    </vertices>\n    <triangles>\n')
        buf.write("".join(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in m.faces))
        buf.write('    </triangles>\n   </mesh>\n  </object>\n')
    buf.write(' </resources>\n <build>\n')
    tx, ty = offset
    for i, _ in enumerate(meshes, start=1):
        buf.write(f'  <item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {tx:.4f} {ty:.4f} 0"/>\n')
    buf.write(' </build>\n</model>\n')
    ct = ('<?xml version="1.0" encoding="UTF-8"?>\n'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Target="/3D/3dmodel.model" Id="rel0" '
            'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ct)
        z.writestr("_rels/.rels", rels)
        z.writestr("3D/3dmodel.model", buf.getvalue())


# -----------------------------------------------------------------------------
# Preview: small numpy z-buffer rasteriser (renders the actual meshes)
# -----------------------------------------------------------------------------
def render(meshes, view, size, z_split=None):
    W, H = size
    allv = np.vstack([m.vertices for _, m in meshes])
    if view == "top":
        R = np.eye(3)
        light = np.array([-0.3, 0.4, 1.0])
    else:
        # look from the front-bottom edge, tilted 55 deg from vertical, turned 25 deg
        az, el = math.radians(-25), math.radians(55)
        Rz = np.array([[math.cos(az), -math.sin(az), 0], [math.sin(az), math.cos(az), 0], [0, 0, 1]])
        Rx = np.array([[1, 0, 0], [0, math.cos(el), -math.sin(el)], [0, math.sin(el), math.cos(el)]])
        R = Rx @ Rz
        light = np.array([-0.4, 0.5, 1.0])
    light = light / np.linalg.norm(light)
    c = allv.mean(axis=0)
    P = (allv - c) @ R.T
    pad = 0.04
    sx = (W * (1 - 2 * pad)) / (P[:, 0].max() - P[:, 0].min())
    sy = (H * (1 - 2 * pad)) / (P[:, 1].max() - P[:, 1].min())
    s = min(sx, sy)
    cx = (P[:, 0].max() + P[:, 0].min()) / 2
    cy = (P[:, 1].max() + P[:, 1].min()) / 2
    zbuf = np.full(W * H, -np.inf)
    img = np.ones((W * H, 3)) * np.array([0.13, 0.13, 0.15])

    def hexrgb(h):
        h = h.lstrip("#")
        return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

    red = hexrgb(PREVIEW_COLOURS["route"])
    for name, m in meshes:
        col = hexrgb(PREVIEW_COLOURS["base" if z_split is not None else name])
        V = (m.vertices - c) @ R.T
        X = (V[:, 0] - cx) * s + W / 2
        Y = H / 2 - (V[:, 1] - cy) * s
        Z = V[:, 2]
        F = m.faces
        n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
        nl = np.linalg.norm(n, axis=1)
        ok = nl > 1e-12
        n[ok] /= nl[ok, None]
        front = n[:, 2] > 1e-6
        F, n = F[front], n[front]
        shade = 0.35 + 0.65 * np.clip(n @ light, 0, 1)
        tx, ty, tz = X[F], Y[F], Z[F]
        wz = m.vertices[:, 2][F]                          # world height, for z_split colouring
        x0 = np.floor(tx.min(1)).astype(int)
        y0 = np.floor(ty.min(1)).astype(int)
        bw = np.ceil(tx.max(1)).astype(int) - x0 + 1
        bh = np.ceil(ty.max(1)).astype(int) - y0 + 1
        # bucket triangles by power-of-two bbox size, then test every pixel centre in the bbox
        kw = 2 ** np.ceil(np.log2(np.maximum(bw, 1))).astype(int)
        kh = 2 ** np.ceil(np.log2(np.maximum(bh, 1))).astype(int)
        keys = kw.astype(np.int64) * 100000 + kh
        for key in np.unique(keys):
            idx = np.nonzero(keys == key)[0]
            gw, gh = int(key // 100000), int(key % 100000)
            ox_, oy_ = np.meshgrid(np.arange(gw), np.arange(gh))
            ox_, oy_ = ox_.ravel(), oy_.ravel()
            chunk = max(1, 3_000_000 // len(ox_))
            for a in range(0, len(idx), chunk):
                ii = idx[a:a + chunk]
                px = x0[ii, None] + ox_[None, :] + 0.5
                py = y0[ii, None] + oy_[None, :] + 0.5
                ax_, ay_ = tx[ii, 0:1], ty[ii, 0:1]
                bx_, by_ = tx[ii, 1:2], ty[ii, 1:2]
                cx_, cy_ = tx[ii, 2:3], ty[ii, 2:3]
                den = (by_ - cy_) * (ax_ - cx_) + (cx_ - bx_) * (ay_ - cy_)
                den = np.where(np.abs(den) < 1e-12, 1e-12, den)
                l1 = ((by_ - cy_) * (px - cx_) + (cx_ - bx_) * (py - cy_)) / den
                l2 = ((cy_ - ay_) * (px - cx_) + (ax_ - cx_) * (py - cy_)) / den
                l3 = 1 - l1 - l2
                inside = (l1 >= -1e-4) & (l2 >= -1e-4) & (l3 >= -1e-4)
                pz = l1 * tz[ii, 0:1] + l2 * tz[ii, 1:2] + l3 * tz[ii, 2:3]
                xi, yi = px.astype(int), py.astype(int)
                good = inside & (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                lin = (yi * W + xi)[good]
                pz = pz[good]
                sh = np.broadcast_to(shade[ii, None], good.shape)[good]
                if z_split is not None:
                    pw = (l1 * wz[ii, 0:1] + l2 * wz[ii, 1:2] + l3 * wz[ii, 2:3])[good]
                    above = pw > z_split + 1e-3
                else:
                    above = np.zeros(len(lin), bool)
                o = np.argsort(pz, kind="stable")       # far first, near written last
                lin, pz, sh, above = lin[o], pz[o], sh[o], above[o]
                upd = pz >= zbuf[lin] - 1e-6
                lin, pz, sh, above = lin[upd], pz[upd], sh[upd], above[upd]
                zbuf[lin] = pz
                pix = np.where(above[:, None], red[None, :], col[None, :])
                img[lin] = pix * sh[:, None]
    return img.reshape(H, W, 3)


def make_preview(path, meshes, title, z_split=None, lift=0.0):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    views = [("top-down", render(meshes, "top", (1400, 1400), z_split)),
             ("angled", render(meshes, "angled", (1400, 1400), z_split))]
    if lift:
        moved = []
        for n_, m_ in meshes:
            if n_ in ("route_insert", "text_inserts"):
                m_ = m_.copy()
                m_.apply_translation((0, 0, lift))
            moved.append((n_, m_))
        views.append(("inserts lifted out", render(moved, "angled", (1400, 1400), z_split)))
    fig, ax = plt.subplots(1, len(views), figsize=(10 * len(views), 10.4), dpi=100)
    for a, (t, im) in zip(ax, views):
        a.imshow(np.clip(im, 0, 1))
        a.set_title(t, color="w")
        a.axis("off")
    fig.patch.set_facecolor("#222226")
    fig.suptitle(title, color="w", fontsize=14, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    fig.savefig(path, facecolor=fig.get_facecolor())
    plt.close(fig)



# -----------------------------------------------------------------------------
# TERRAIN MODE: elevation relief plate with a groove + separate snap-in route insert
# -----------------------------------------------------------------------------
def _lonlat_to_tile(lon, lat, z):
    n = 2 ** z
    x = (np.asarray(lon) + 180.0) / 360.0 * n
    lat_r = np.radians(np.asarray(lat))
    y = (1.0 - np.arcsinh(np.tan(lat_r)) / math.pi) / 2.0 * n
    return x, y


def fetch_dem(bbox_ll, z=None):
    """Mosaic of Terrarium tiles covering bbox -> (heights in m, x0_tile, y0_tile, z)."""
    import matplotlib.image as mpimg
    z = z or DEM_ZOOM
    w, s_, e, n = bbox_ll
    tx0, ty1 = _lonlat_to_tile(w, s_, z)
    tx1, ty0 = _lonlat_to_tile(e, n, z)
    xs = range(int(math.floor(tx0)), int(math.floor(tx1)) + 1)
    ys = range(int(math.floor(ty0)), int(math.floor(ty1)) + 1)
    d = os.path.join(CACHE_DIR, "dem", str(z))
    os.makedirs(d, exist_ok=True)
    rows = []
    for ty in ys:
        row = []
        for tx in xs:
            p = os.path.join(d, f"{tx}_{ty}.png")
            if not os.path.exists(p):
                for attempt in range(4):
                    try:
                        data = _http_get(DEM_URL.format(z=z, x=tx, y=ty), timeout=60)
                        break
                    except Exception:                            # noqa: BLE001
                        if attempt == 3:
                            raise
                        time.sleep(2 * (attempt + 1))
                with open(p, "wb") as f:
                    f.write(data)
            im = mpimg.imread(p)[:, :, :3] * 255.0
            row.append(im[:, :, 0] * 256.0 + im[:, :, 1] + im[:, :, 2] / 256.0 - 32768.0)
        rows.append(np.hstack(row))
    log(f"DEM: {len(xs)}x{len(ys)} Terrarium tiles at zoom {z} (cached in {d})")
    return np.vstack(rows), xs[0], ys[0], z


def _gauss(a, sigma):
    if sigma <= 0.3:
        return a
    r = int(math.ceil(3 * sigma))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k /= k.sum()
    p = np.pad(a, r, mode="edge")
    p = np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 0, p)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="valid"), 1, p)


def terrain_grid(frame, water_mm):
    """Heights (model mm) on a regular grid over the map area. Returns (x0, y0, res, Z, info)."""
    res = TERRAIN_RES_MM
    x0, y0 = 0.0, LABEL_BAND_MM - 1.0                    # 1 mm under the band for overlap
    nx = int(math.ceil(frame.tile_w / res)) + 1
    ny = int(math.ceil((frame.tile_h - y0) / res)) + 1
    gx = x0 + np.arange(nx) * res
    gy = y0 + np.arange(ny) * res
    GX, GY = np.meshgrid(gx, gy)                          # (ny, nx)
    # model mm -> UTM -> lon/lat -> DEM pixel
    ux = frame.ox + GX / frame.scale
    uy = frame.oy + (GY - LABEL_BAND_MM) / frame.scale
    to_ll = Transformer.from_crs(UTM_EPSG, 4326, always_xy=True)
    lon, lat = to_ll.transform(ux.ravel(), uy.ravel())
    w, s_, e, n = frame.bbox_ll
    pad = 0.01
    dem, tx0, ty0, z = fetch_dem((w - pad, s_ - pad, e + pad, n + pad))
    px, py = _lonlat_to_tile(lon, lat, z)
    px = (px - tx0) * 256 - 0.5
    py = (py - ty0) * 256 - 0.5
    i0 = np.clip(np.floor(px).astype(int), 0, dem.shape[1] - 2)
    j0 = np.clip(np.floor(py).astype(int), 0, dem.shape[0] - 2)
    fx, fy = np.clip(px - i0, 0, 1), np.clip(py - j0, 0, 1)
    h = (dem[j0, i0] * (1 - fx) * (1 - fy) + dem[j0, i0 + 1] * fx * (1 - fy)
         + dem[j0 + 1, i0] * (1 - fx) * fy + dem[j0 + 1, i0 + 1] * fx * fy).reshape(ny, nx)
    h = _gauss(h, TERRAIN_SMOOTH_MM / res)

    # water: flat, per water body, at its low shore level
    wmask = np.zeros_like(h, bool)
    levels = []
    for poly in getattr(water_mm, "geoms", [water_mm]):
        if poly.is_empty or poly.area < 4:
            continue
        m = shapely.contains_xy(poly, GX, GY)
        if m.sum() < 4:
            continue
        ring = shapely.contains_xy(poly.buffer(1.0), GX, GY) & ~m
        lvl = np.percentile(h[ring], 10) if ring.any() else np.percentile(h[m], 10)
        h[m] = lvl
        wmask |= m
        levels.append(lvl)
    land = h[~wmask] if (~wmask).any() else h
    lo, hi = np.percentile(land, 0.5), np.percentile(land, 99.5)
    lo = min(lo, min(levels, default=lo))
    span = max(hi - lo, 1.0)
    if TERRAIN_EXAGGERATION:
        k = frame.scale * TERRAIN_EXAGGERATION              # mm per m of elevation
    else:
        k = TERRAIN_RELIEF_MM / span
    Z = TERRAIN_BASE_MM + (np.clip(h, lo, hi + span) - lo) * k
    Z[wmask] -= TERRAIN_WATER_DROP_MM
    Z = np.maximum(Z, GROOVE_FLOOR_MM + GROOVE_MIN_DEPTH_MM)
    info = {"elev_min_m": float(lo), "elev_max_m": float(hi), "mm_per_m": float(k),
            "exaggeration": float(k / frame.scale), "z_max": float(Z.max())}
    log(f"Terrain: elevation {lo:.0f}..{hi:.0f} m -> {Z.min():.2f}..{Z.max():.2f} mm, vertical "
        f"exaggeration x{k / frame.scale:.1f}, grid {nx}x{ny} @ {res} mm")
    return x0, y0, res, Z, info


def heightfield_solid(x0, y0, res, Z):
    """Closed manifold: top = height grid, flat bottom at z=0, vertical sides."""
    ny, nx = Z.shape
    gx = x0 + np.arange(nx) * res
    gy = y0 + np.arange(ny) * res
    GX, GY = np.meshgrid(gx, gy)
    top = np.column_stack([GX.ravel(), GY.ravel(), Z.ravel()])
    idx = np.arange(nx * ny).reshape(ny, nx)
    a, b = idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel()
    c, d = idx[1:, 1:].ravel(), idx[1:, :-1].ravel()
    faces = [np.column_stack([a, b, c]), np.column_stack([a, c, d])]
    # perimeter, counter-clockwise seen from above
    ring = np.concatenate([idx[0, :], idx[1:, -1], idx[-1, -2::-1], idx[-2:0:-1, 0]])
    nt = len(top)
    bot = top[ring].copy()
    bot[:, 2] = 0.0
    centre = np.array([[gx.mean(), gy.mean(), 0.0]])
    verts = np.vstack([top, bot, centre])
    nb = len(ring)
    bi = nt + np.arange(nb)
    bj = nt + (np.arange(nb) + 1) % nb
    ti, tj = ring, np.roll(ring, -1)
    faces += [np.column_stack([bi, bj, tj]), np.column_stack([bi, tj, ti]),
              np.column_stack([np.full(nb, nt + nb), bj, bi])]
    F = np.vstack(faces).astype(np.uint32)
    mesh = mf.Mesh(vert_properties=np.ascontiguousarray(verts, dtype=np.float32),
                   tri_verts=np.ascontiguousarray(F))
    m = mf.Manifold(mesh)
    if m.status() != mf.Error.NoError:
        raise RuntimeError(f"heightfield not manifold: {m.status()}")
    return m


def sample_grid(x0, y0, res, Z, pts):
    """Bilinear height at model points (N,2)."""
    p = np.asarray(pts)
    fx = (p[:, 0] - x0) / res
    fy = (p[:, 1] - y0) / res
    i = np.clip(np.floor(fx).astype(int), 0, Z.shape[1] - 2)
    j = np.clip(np.floor(fy).astype(int), 0, Z.shape[0] - 2)
    u, v = np.clip(fx - i, 0, 1), np.clip(fy - j, 0, 1)
    return (Z[j, i] * (1 - u) * (1 - v) + Z[j, i + 1] * u * (1 - v)
            + Z[j + 1, i] * (1 - u) * v + Z[j + 1, i + 1] * u * v)


def build_terrain(frame, route_m, osm):
    water = Polygon()
    w = _to_utm(osm["water"])
    wp = [g for g in w.geometry if g.geom_type in ("Polygon", "MultiPolygon")] if len(w) else []
    if wp:
        water = clean(frame.to_mm(unary_union(wp)).intersection(frame.map_area), min_area=4.0)
    x0, y0, res, Z, info = terrain_grid(frame, water)

    insert_fp, route_line = route_polygon(frame, route_m)
    groove_fp = insert_fp.buffer(INSERT_CLEARANCE_MM, quad_segs=8, join_style="round")
    # flat groove floor, deep enough under the lowest terrain along the groove
    edge = np.vstack([np.asarray(r.coords) for p in getattr(groove_fp, "geoms", [groove_fp])
                      for r in [p.exterior] + list(p.interiors)])
    inside = np.asarray([pt for pt in route_line.coords])
    zmin_route = float(min(sample_grid(x0, y0, res, Z, edge).min(),
                           sample_grid(x0, y0, res, Z, inside).min()))
    floor = min(GROOVE_FLOOR_MM, zmin_route - GROOVE_MIN_DEPTH_MM)

    band = frame.tile.intersection(box(0, 0, frame.tile_w, LABEL_BAND_MM + 0.5))
    band_top = TERRAIN_BASE_MM - 0.2
    hf = heightfield_solid(x0, y0, res, Z)
    plate = union([hf ^ slab(frame.map_area, -1, 100), slab(band, 0, band_top)])
    plate = plate - slab(groove_fp, floor, 100)
    text = text_polygons(LABEL, frame)
    plate = plate - slab(text, band_top - TERRAIN_TEXT_DEPTH_MM, band_top + 1)

    hf_ins = heightfield_solid(x0, y0, res, Z + INSERT_RAISE_MM)
    insert = hf_ins ^ slab(insert_fp, floor, 100)
    info.update({"groove_floor_mm": floor, "route_min_surface_mm": zmin_route,
                 "insert_height_mm": [float(INSERT_RAISE_MM + zmin_route - floor),
                                      float(info["z_max"] + INSERT_RAISE_MM - floor)]})
    return {"plate": plate, "route_insert": insert}, info


def build_fit_test(floor=None, top=None, insert_top=None, route=True, letters=False):
    """Block with L-shaped grooves (one per clearance) at the real groove depth, plus one
    L-shaped insert identical in section to the real one (incl. the lead-in step)."""
    floor = GROOVE_FLOOR_MM if floor is None else floor
    top = 5.0 if top is None else top
    insert_top = top + INSERT_RAISE_MM if insert_top is None else insert_top
    n = len(FIT_TEST_CLEARANCES)
    pitch = 9.0
    path = LineString([(0, 0), (0, 22), (8, 22)])               # straight + 90 degree bend
    W = 6 + pitch * (n - 1) + 14
    H = (34 if route else 0) + (14 if letters else 0)
    block = slab(box(0, 0, W, H), 0, top)
    marks = []
    out = {}
    if letters:
        # letter 'R' (counter + diagonal) at the real cap height, slot depth and clearances
        (_, R), = _line_glyph_groups("R", TEXT_LINE_CAPS_MM[0])
        R = affinity.translate(R, -R.bounds[0], -R.bounds[1])
        y0 = H - 11.5
        tf = top - TEXT_SLOT_DEPTH_MM
        for i, c in enumerate(TEXT_FIT_CLEARANCES):
            x = 4 + i * 10.0
            slot = clean(affinity.translate(R, x, y0).buffer(c, quad_segs=6))
            block = block - slab(slot, tf, top + 1)
            for k in range(i + 1):
                marks.append(Point(x + 2.5 - (i * 1.2) / 2 + k * 1.2, y0 - 1.6).buffer(0.45, quad_segs=6))
        inset, h_in = TEXT_LEADIN_MM
        r_ins = union([slab(R.buffer(-inset, quad_segs=6), 0, h_in + 0.05),
                       slab(R, h_in, TEXT_SLOT_DEPTH_MM + TEXT_PROUD_MM)])
        out["fit_letter"] = r_ins.translate((W + 6, H - 10, 0))
    ins_poly = path.buffer(ROUTE_W_MM / 2, quad_segs=8, cap_style="round", join_style="round")
    for i, c in enumerate(FIT_TEST_CLEARANCES if route else ()):
        x = 5 + i * pitch
        g = affinity.translate(ins_poly.buffer(c, quad_segs=8), x, 6)
        block = block - slab(g, floor, top + 1)
        for k in range(i + 1):                           # 1, 2, 3 dots = clearance order
            marks.append(Point(x - (i * 1.2) / 2 + k * 1.2, 2.5).buffer(0.45, quad_segs=6))
    block = block - slab(unary_union(marks), top - 0.6, top + 1)
    out["fit_block"] = block
    if route:
        inset, h_in = INSERT_LEADIN_MM
        bar = union([slab(ins_poly.buffer(-inset, quad_segs=8), 0, h_in + 0.05),
                     slab(ins_poly, h_in, insert_top - floor)])
        out["fit_insert"] = bar.translate((W + 6, 6, 0))
    return {k: out[k] for k in ("fit_block", "fit_insert", "fit_letter") if k in out}


def run_terrain(route, frame, t0):
    osm = fetch_osm(frame.bbox_ll, layers=["water"])
    check_route_on_land(route, osm)
    S, info = build_terrain(frame, route, osm)
    os.makedirs(os.path.join(OUT_DIR, "stl"), exist_ok=True)

    log("\nVerification")
    log(f"  {'part':<13} {'watertight':<10} {'triangles':>10}   bbox min (mm)            bbox max (mm)")
    meshes, total, ok_all = {}, 0, True
    for name, m in S.items():
        tm = to_trimesh(m)
        wt = bool(tm.is_watertight and tm.is_winding_consistent and tm.volume > 0)
        ok_all &= wt
        total += len(tm.faces)
        lo, hi = tm.bounds
        log(f"  {name:<13} {str(wt):<10} {len(tm.faces):>10,}   "
            f"({lo[0]:6.1f},{lo[1]:6.1f},{lo[2]:5.2f})  ({hi[0]:6.1f},{hi[1]:6.1f},{hi[2]:5.2f})")
        meshes[name] = tm
    log(f"  total triangles: {total:,} (limit {MAX_TRIANGLES:,}) -> "
        f"{'OK' if total <= MAX_TRIANGLES else 'TOO MANY'}")
    clash = (S["plate"] ^ S["route_insert"]).volume()
    log(f"  insert/plate overlap when assembled: {clash:.4f} mm^3 (should be ~0)")
    log(f"  groove: floor Z {info['groove_floor_mm']:.2f} mm, clearance {INSERT_CLEARANCE_MM} mm/side; "
        f"insert {info['insert_height_mm'][0]:.1f}-{info['insert_height_mm'][1]:.1f} mm tall, "
        f"{INSERT_RAISE_MM} mm proud of the terrain")
    ok_all &= clash < 0.05

    plate_xy = (256 - frame.tile_w) / 2, (256 - frame.tile_h) / 2
    base = os.path.join(OUT_DIR, OUT_NAME)
    ins = meshes["route_insert"].copy()
    ins.apply_translation((0, 0, -info["groove_floor_mm"]))       # print flat on its floor face
    fit = {k: to_trimesh(v) for k, v in build_fit_test().items()}
    files = {
        f"{base}_terrain_plate.3mf": [("plate", meshes["plate"])],
        f"{base}_route_insert.3mf": [("route_insert", ins)],
        f"{base}_assembled.3mf": [("plate", meshes["plate"]), ("route_insert", meshes["route_insert"])],
    }
    for path, ms in files.items():
        write_3mf(path, ms, plate_xy)
    write_3mf(os.path.join(OUT_DIR, "fit_test.3mf"), list(fit.items()), (100, 100))
    meshes["plate"].export(os.path.join(OUT_DIR, "stl", "plate.stl"))
    ins.export(os.path.join(OUT_DIR, "stl", "route_insert.stl"))
    for k, v in fit.items():
        v.export(os.path.join(OUT_DIR, "stl", f"{k}.stl"))
    import trimesh
    re_ok = all(g.is_watertight for p in list(files) + [os.path.join(OUT_DIR, "fit_test.3mf")]
                for g in trimesh.load(p).geometry.values())
    log(f"\nWrote {', '.join(os.path.basename(p) for p in files)}, fit_test.3mf and STLs in {OUT_DIR}/")
    log(f"Re-loaded all 3MFs: watertight = {re_ok}")
    ok_all &= re_ok

    # preview: top, angled assembled, angled exploded
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    asm = [("plate", meshes["plate"]), ("route_insert", meshes["route_insert"])]
    lifted = meshes["route_insert"].copy()
    lifted.apply_translation((0, 0, 14))
    views = [("top-down", render(asm, "top", (1300, 1300))),
             ("assembled", render(asm, "angled", (1300, 1300))),
             ("route insert lifted out", render([("plate", meshes["plate"]), ("route_insert", lifted)],
                                                 "angled", (1300, 1300)))]
    fig, ax = plt.subplots(1, 3, figsize=(27, 9.6), dpi=100)
    for a_, (t, im) in zip(ax, views):
        a_.imshow(np.clip(im, 0, 1))
        a_.set_title(t, color="w", fontsize=14)
        a_.axis("off")
    fig.patch.set_facecolor("#222226")
    fig.suptitle(f"{LABEL}   terrain x{info['exaggeration']:.1f}   ({frame.tile_w:.0f} x {frame.tile_h:.0f} mm)",
                 color="w", fontsize=15, y=0.985)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    pv = os.path.join(OUT_DIR, "preview.png")
    fig.savefig(pv, facecolor=fig.get_facecolor())
    plt.close(fig)
    log(f"Wrote {pv}   [{time.time()-t0:.0f} s]")
    info.update({"tile_mm": [frame.tile_w, frame.tile_h], "triangles": total, "watertight": bool(ok_all)})
    with open(os.path.join(OUT_DIR, "info.json"), "w") as f:
        json.dump(info, f, indent=2)
    if not ok_all or total > MAX_TRIANGLES:
        sys.exit("verification failed")

# -----------------------------------------------------------------------------
# main
# -----------------------------------------------------------------------------
def write_letters(info, frame, plate):
    """Letters laid out flat for printing, in reading order (rows), one named object each.
    Also writes verify/letters_in_place.stl (assembled position) for check_fit.py."""
    import trimesh
    tfloor = info["text_floor"]
    placed, inplace = [], []
    x, y, row_h, row = 0.0, 0.0, 0.0, None
    for n_, m in info["letters"]:
        tm = to_trimesh(m)
        inplace.append(tm.copy())
        tm.apply_translation((0, 0, -tfloor))
        lo, hi = tm.bounds
        line = n_.split("_")[0]
        if row is not None and (line != row or x + (hi[0] - lo[0]) > 200):
            x, y, row_h = 0.0, y - row_h - 5.0, 0.0
        row = line
        tm.apply_translation((x - lo[0], y - hi[1], 0))
        x += hi[0] - lo[0] + 3.0
        row_h = max(row_h, hi[1] - lo[1])
        placed.append((n_, tm))
    allv = np.vstack([t.vertices for _, t in placed])
    lo, hi = allv.min(0), allv.max(0)
    off = (128 - (lo[0] + hi[0]) / 2, 128 - (lo[1] + hi[1]) / 2)
    p = os.path.join(OUT_DIR, f"{OUT_NAME}_letters.3mf")
    write_3mf(p, placed, off)
    one = trimesh.util.concatenate([t for _, t in placed])
    one.apply_translation((off[0], off[1], 0))
    one.export(os.path.join(OUT_DIR, "stl", "letters.stl"))
    os.makedirs(os.path.join(OUT_DIR, "verify"), exist_ok=True)
    trimesh.util.concatenate(inplace).export(os.path.join(OUT_DIR, "verify", "letters_in_place.stl"))
    log(f"  letters plate: {len(placed)} pieces, {hi[0]-lo[0]:.0f} x {hi[1]-lo[1]:.0f} mm")
    return [p]


def main():
    global GPX_FILE, OUT_NAME, LABEL, NO_AMS, OUT_DIR, MODE, CLICK_ROUTE, TEXT_INSERTS, LABEL_BAND_MM
    global TILE_LONG_MM
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gpx", default=GPX_FILE)
    ap.add_argument("--out", default=OUT_NAME, help="output base name")
    ap.add_argument("--out-dir", default=OUT_DIR)
    ap.add_argument("--label", default=LABEL)
    ap.add_argument("--no-ams", action="store_true", default=NO_AMS)
    ap.add_argument("--mode", choices=["city", "terrain"], default=MODE)
    ap.add_argument("--click-route", action="store_true", default=CLICK_ROUTE,
                    help="city mode: route as a separate insert that clicks into a groove")
    ap.add_argument("--tile-long", type=float, default=TILE_LONG_MM, help="longest side of the tile (mm)")
    ap.add_argument("--no-label", action="store_true", help="no label band (map only, e.g. for a frame)")
    ap.add_argument("--text-inserts", action="store_true", default=TEXT_INSERTS,
                    help="city mode: label as slots + separate press-in letters (any colours)")
    a = ap.parse_args()
    CLICK_ROUTE = a.click_route
    TEXT_INSERTS = a.text_inserts and a.mode == "city"
    if TEXT_INSERTS:
        LABEL_BAND_MM = TEXT_INSERT_BAND_MM
    TILE_LONG_MM = a.tile_long
    GPX_FILE, OUT_NAME, LABEL, NO_AMS, OUT_DIR, MODE = (a.gpx, a.out, a.label, a.no_ams,
                                                       a.out_dir, a.mode)
    if a.no_label:
        LABEL_BAND_MM, TEXT_INSERTS, LABEL = 0.0, False, ""

    t0 = time.time()
    route = load_route(GPX_FILE)
    frame = Frame(route)
    log(f"Tile: {frame.tile_w:.1f} x {frame.tile_h:.1f} mm (map {frame.map_w:.1f} x {frame.map_h:.1f}, "
        f"label band {LABEL_BAND_MM:g}), scale 1:{1000/frame.scale:,.0f}")
    log("bbox (W,S,E,N): " + ", ".join(f"{v:.5f}" for v in frame.bbox_ll))
    if MODE == "terrain":
        return run_terrain(route, frame, t0)
    osm = fetch_osm(frame.bbox_ll)
    L = build_layers(frame, route, osm)
    check_route_on_land(route, osm)
    S, info = build_solids(L, frame)

    if NO_AMS:
        keys = ["base", "parks", "roads", "buildings"] + (["text"] if CLICK_ROUTE and "text" in S else [])
        S2 = {"body": union([S[k] for k in keys])}
        for k in ("route_insert", "route", "text", "text_inserts"):
            if k in S and k not in keys:
                S2[k] = S[k]
        S = S2

    meshes = []
    total = 0
    ok_all = True
    log("\nVerification")
    log(f"  {'part':<10} {'watertight':<10} {'triangles':>10}   bbox min (mm)            bbox max (mm)")
    for name, m in S.items():
        if m.is_empty():
            log(f"  {name:<10} (empty - skipped)")
            continue
        if m.status() != mf.Error.NoError:
            log(f"  {name:<10} manifold status {m.status()}")
        tm = to_trimesh(m)
        wt = tm.is_watertight and tm.is_winding_consistent and tm.volume > 0
        ok_all &= wt
        total += len(tm.faces)
        lo, hi = tm.bounds
        log(f"  {name:<10} {str(wt):<10} {len(tm.faces):>10,}   "
            f"({lo[0]:6.1f},{lo[1]:6.1f},{lo[2]:5.2f})  ({hi[0]:6.1f},{hi[1]:6.1f},{hi[2]:5.2f})")
        meshes.append((name, tm))
    log(f"  total triangles: {total:,} (limit {MAX_TRIANGLES:,}) -> "
        f"{'OK' if total <= MAX_TRIANGLES else 'TOO MANY'}")
    log(f"  all watertight: {ok_all}")
    # parts must not overlap each other (each is its own filament/object)
    names = [k for k in S if not S[k].is_empty()]
    worst = 0.0
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            v = (S[names[i]] ^ S[names[j]]).volume()
            if v > 0.01:
                log(f"  overlap {names[i]} / {names[j]}: {v:.3f} mm^3")
            worst = max(worst, v)
    log(f"  largest overlap between parts: {worst:.4f} mm^3")
    # thin-feature check on the 2D layers that become visible colour regions
    L["buildings_all"] = unary_union(list(L["buildings"].values())) if L["buildings"] else Polygon()
    for nm in ("water", "parks", "roads", "buildings_all", "route", "text"):
        g = L[nm]
        if not g.is_empty:
            lost = max(0.0, g.area - clean(g).area)
            log(f"  {nm:<10} area {g.area:8.1f} mm^2, features thinner than {MIN_FEATURE_MM} mm: "
                f"{lost:.3f} mm^2")

    os.makedirs(os.path.join(OUT_DIR, "stl"), exist_ok=True)
    plate = (256 - frame.tile_w) / 2, (256 - frame.tile_h) / 2
    suffix = ("_no_ams" if NO_AMS else "") + ("_click" if CLICK_ROUTE else "") + (
        "_slots" if TEXT_INSERTS else "")
    p3mf = os.path.join(OUT_DIR, f"{OUT_NAME}{suffix}.3mf")
    INSERTS = ("route_insert", "text_inserts")
    map_meshes = [(n_, t_) for n_, t_ in meshes if n_ not in INSERTS]
    write_3mf(p3mf, map_meshes, plate)
    extra, stl_names = [], [n_ for n_, _ in meshes if n_ != "text_inserts"]
    if TEXT_INSERTS:
        extra += write_letters(info, frame, plate)
        stl_names.append("letters")
        if "route_insert" not in S:
            pasm = os.path.join(OUT_DIR, f"{OUT_NAME}{suffix}_assembled_view_only.3mf")
            write_3mf(pasm, meshes, plate)
            extra.append(pasm)
    if CLICK_ROUTE or TEXT_INSERTS:
        fit = {k: to_trimesh(v) for k, v in build_fit_test(
            info["groove_floor"], BASE_MM, info["route_top"], route=CLICK_ROUTE,
            letters=TEXT_INSERTS).items()}
        write_3mf(os.path.join(OUT_DIR, "fit_test.3mf"), list(fit.items()), (100, 100))
        for k, v in fit.items():
            v.export(os.path.join(OUT_DIR, "stl", f"{k}.stl"))
        extra.append(os.path.join(OUT_DIR, "fit_test.3mf"))
    for name, tm in meshes:
        if name == "text_inserts":
            continue
        if name == "route_insert":
            tm = tm.copy()
            tm.apply_translation((0, 0, -info["groove_floor"]))     # print flat on its floor
            pins = os.path.join(OUT_DIR, f"{OUT_NAME}_route_insert.3mf")
            write_3mf(pins, [("route_insert", tm)], plate)
            pasm = os.path.join(OUT_DIR, f"{OUT_NAME}{suffix}_assembled_view_only.3mf")
            write_3mf(pasm, meshes, plate)
            extra += [pins, pasm]
        tm.export(os.path.join(OUT_DIR, "stl", f"{name}.stl"))
    log(f"\nWrote {p3mf}{''.join(', ' + os.path.basename(e) for e in extra)} and "
        f"{len(stl_names)} STLs in {OUT_DIR}/stl/")
    # re-read what was written (this is what the slicer will see)
    import trimesh
    sc = trimesh.load(p3mf)
    re_ok = all(g.is_watertight for g in sc.geometry.values()) and len(sc.geometry) == len(map_meshes)
    for e in extra:
        re_ok &= all(g.is_watertight for g in trimesh.load(e).geometry.values())
    for name in stl_names:
        re_ok &= trimesh.load(os.path.join(OUT_DIR, "stl", f"{name}.stl")).is_watertight
    log(f"Re-loaded 3MF ({len(sc.geometry)} objects: {', '.join(sc.geometry)}) and STLs: "
        f"all watertight = {re_ok}")
    ok_all &= re_ok

    # filament change height (layer whose bottom is at/above the tallest building top)
    cz = info["colour_change_z"]
    n = max(1, math.ceil((cz - FIRST_LAYER_MM) / LAYER_MM - 1e-6) + 1)
    z_bottom = FIRST_LAYER_MM + (n - 2) * LAYER_MM
    z_top = FIRST_LAYER_MM + (n - 1) * LAYER_MM
    log(f"\nRoute top: {info['route_top']:.2f} mm; tallest building top: {cz:.2f} mm")
    if TEXT_INSERTS:
        log(f"Letter slots: {TEXT_SLOT_DEPTH_MM} mm deep (floor Z {info['text_floor']:.2f}), clearance "
            f"{TEXT_CLEARANCE_MM} mm per side; {len(info['letters'])} letters, each "
            f"{TEXT_SLOT_DEPTH_MM + TEXT_PROUD_MM:.1f} mm tall, standing {TEXT_PROUD_MM} mm proud.")
    if CLICK_ROUTE:
        log(f"Click-in route: groove floor Z {info['groove_floor']:.2f} mm, clearance "
            f"{INSERT_CLEARANCE_MM} mm per side; insert is {info['route_top'] - info['groove_floor']:.2f} mm "
            f"tall and stands {info['route_top'] - cz:.2f} mm above the tallest building. "
            f"No filament change needed: print the map, then the insert in the route colour.")
    else:
        log(f"Above Z = {cz:.2f} mm only the route{' and text' if NO_AMS else ''} "
            f"{'remain' if NO_AMS else 'remains'}. "
            f"With a {FIRST_LAYER_MM} mm first layer and {LAYER_MM} mm layers that is layer {n} "
            f"(Z {z_bottom:.2f} -> {z_top:.2f} mm; the slider shows {z_top:.2f}). "
            f"Add the filament-change pause on layer {n}.")

    pv = os.path.join(OUT_DIR, "preview.png")
    title = f"{LABEL}   ({frame.tile_w:.0f} x {frame.tile_h:.0f} mm)"
    if TEXT_INSERTS:
        title += "   press-in letters"
    if CLICK_ROUTE:
        title += "   click-in route" + ("   (map in one filament)" if NO_AMS else "")
    elif NO_AMS:
        title += f"   NO_AMS: base filament, pause at layer {n} -> route filament"
    make_preview(pv, meshes, title, z_split=(n - 1.5) * LAYER_MM + FIRST_LAYER_MM
                 if NO_AMS and not CLICK_ROUTE else None,
                 lift=14.0 if CLICK_ROUTE or TEXT_INSERTS else 0.0)
    log(f"Wrote {pv}   [{time.time()-t0:.0f} s]")
    with open(os.path.join(OUT_DIR, "info.json"), "w") as f:
        json.dump({"tile_mm": [frame.tile_w, frame.tile_h], "scale_mm_per_m": frame.scale,
                   "bbox_ll": frame.bbox_ll, "triangles": total, "watertight": bool(ok_all),
                   "route_top_mm": info["route_top"], "colour_change_z_mm": cz,
                   "colour_change_layer": n,
                   "groove_floor_mm": info["groove_floor"], "insert_clearance_mm": INSERT_CLEARANCE_MM,
                   "click_route": CLICK_ROUTE, "text_inserts": TEXT_INSERTS,
                   "text_floor_mm": info.get("text_floor"), "text_clearance_mm": TEXT_CLEARANCE_MM,
                   "letters": [n_ for n_, _ in info.get("letters", [])]}, f, indent=2)
    if not ok_all or total > MAX_TRIANGLES:
        sys.exit("verification failed")


if __name__ == "__main__":
    main()
