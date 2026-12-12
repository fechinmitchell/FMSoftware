#!/usr/bin/env python3
"""Rebuild the 2026 hella hamburg halbmarathon course as a GPX (route.gpx).

No official GPX is published. This follows the official course map
(hamburg-halbmarathon.com, "Course Preview: Your 2026 race route", map dated 21 May 2026,
including the 4 June 2026 change for road works: Altona loop via Lobuschstrasse /
Hohenzollernring, turnaround just beyond Krugkoppelbruecke around km 17.5) street by street
on OpenStreetMap:

  each leg runs along one named street until it reaches the next street on the list;
  leaving the named street costs 8x, so the path sticks to the course streets.

The official 21.0975 km is measured on the shortest legal line (corners cut); road centre lines
come out a few hundred metres longer, like every GPS watch (Sara's recorded 21.43 km).
Timestamps are synthetic (even pace, 2:16 total) - only the geometry matters for the print.

    python make_hella_route.py            # -> route.gpx
"""
import datetime as dt
import os
import pickle

import gpxpy.gpx
import networkx as nx
import numpy as np
import osmnx as ox

import make_map

OSM_EXTRACT = os.path.join(make_map.CACHE_DIR, "hella_course_area.osm")
BBOX = (9.905, 53.537, 10.022, 53.595)          # W, S, E, N - covers the whole course
OFFICIAL_KM = 21.0975
FINISH_TIME_S = 2 * 3600 + 16 * 60
START_UTC = dt.datetime(2026, 10, 25, 9, 36, tzinfo=dt.timezone.utc)

# The course, in running order (street names exactly as in OSM).
COURSE = [
    "Reeperbahn",               # start between Davidwache and the Tanzende Tuerme, run west
    "Nobistor",
    "Königstraße",              # km 1
    "Max-Brauer-Allee",         # km 2, north past Platz der Republik
    "Lobuschstraße",
    "Arnoldstraße",
    "Keplerstraße",
    "Bleickenallee",            # km 3
    "Hohenzollernring",
    "Bernadottestraße",         # km 4
    "Holländische Reihe",
    "Max-Brauer-Allee",         # back south past Altona Town Hall
    "Palmaille",                # km 5
    "Breite Straße",
    "Pepermölenbek",            # km 6
    "St. Pauli Fischmarkt",
    "St. Pauli Hafenstraße",    # km 7, Landungsbruecken
    "Johannisbollwerk",
    "Vorsetzen",
    "Baumwall",                 # km 8, Elbphilharmonie
    "Kajen",
    "Bei den Mühren",           # Speicherstadt
    "Dovenfleet",               # km 9
    "Willy-Brandt-Straße",
    "Deichtorplatz",
    "Wallringtunnel",           # km 10, under the Hauptbahnhof
    "Glockengießerwall",
    "Lombardsbrücke",           # km 11
    "Esplanade",                # turn at the west end of the bridges
    "Kennedybrücke",
    "An der Alster",            # km 12
    "Schwanenwik",              # km 13
    "Schöne Aussicht",          # km 14
    "Fährhausstraße",
    "Herbert-Weichmann-Straße",  # km 15
    "Sierichstraße",            # km 16
    "Maria-Louisen-Straße",
    "Agnesstraße",              # km 17
    "Fernsicht",
    "Krugkoppel",               # over Krugkoppelbruecke -> turnaround (km 17.5)
    "Harvestehuder Weg",        # km 18, 19
    "Alsterufer",               # km 20, former US consulate
    "Esplanade",
    "Gorch-Fock-Wall",          # km 21
    "Jungiusstraße",            # finish by the Messehallen
]
START_NEAR = "Davidstraße"      # start: on Reeperbahn, this far east of the Davidstrasse corner
START_OFFSET_M = 120
TURN_SPUR_M = 80                # turnaround "just beyond Krugkoppelbruecke": out this far and back
PENALTY = 8.0
ROAD = {"motorway", "trunk", "primary", "secondary", "tertiary", "unclassified", "residential",
        "living_street", "pedestrian", "service", "motorway_link", "trunk_link", "primary_link",
        "secondary_link", "tertiary_link"}
CAR_FREE = {"cycleway", "footway", "path", "pedestrian"}


def names_of(d):
    n = d.get("name")
    return set(n if isinstance(n, list) else [n]) - {None}


def load_graph():
    pkl = os.path.join(make_map.CACHE_DIR, "hella_graph.pkl")
    if os.path.exists(pkl):
        with open(pkl, "rb") as f:
            G = pickle.load(f)
    else:
        if not os.path.exists(OSM_EXTRACT):
            make_map._fetch_osm_api_xml(BBOX, OSM_EXTRACT)
        G = ox.graph_from_xml(OSM_EXTRACT, simplify=False, retain_all=True)
        with open(pkl, "wb") as f:
            pickle.dump(G, f)
    H = nx.Graph()
    for u, v, d in G.edges(data=True):
        hw = d.get("highway")
        hw = hw[0] if isinstance(hw, list) else hw
        # course streets keep their car-free stretches too (e.g. Alsterufer by the former US
        # consulate is a cycleway in OSM, but the race runs along it)
        if hw not in ROAD and not (hw in CAR_FREE and names_of(d) & set(COURSE)):
            continue
        if not H.has_edge(u, v) or H[u][v]["length"] > d["length"]:
            H.add_edge(u, v, length=d["length"], names=names_of(d))
    for n in H.nodes:
        H.nodes[n]["x"], H.nodes[n]["y"] = G.nodes[n]["x"], G.nodes[n]["y"]
    return H


def street_nodes(H, name):
    return {n for u, v, d in H.edges(data=True) if name in d["names"] for n in (u, v)}


def leg(H, src, street, targets):
    """Cheapest path from src to any target node, cheap only along `street`."""
    def w(u, v, d):
        return d["length"] * (1.0 if street in d["names"] else PENALTY)
    dist, paths = nx.single_source_dijkstra(H, src, weight=w)
    best = min((t for t in targets if t in dist), key=lambda t: dist[t])
    return paths[best]


def path_len(H, p):
    return sum(H[a][b]["length"] for a, b in zip(p, p[1:]))


def main():
    H = load_graph()
    # start node: walk east along Reeperbahn from the Davidstrasse corner
    reeper = street_nodes(H, "Reeperbahn")
    corner = sorted(reeper & street_nodes(H, START_NEAR), key=lambda n: H.nodes[n]["x"])[-1]
    sub = H.edge_subgraph([(u, v) for u, v, d in H.edges(data=True) if "Reeperbahn" in d["names"]])
    d_from = nx.single_source_dijkstra_path_length(sub, corner, weight="length")
    east = [n for n in d_from if H.nodes[n]["x"] > H.nodes[corner]["x"]]
    start = min(east, key=lambda n: abs(d_from[n] - START_OFFSET_M))

    path = [start]
    turn_at = None
    for i, street in enumerate(COURSE[:-1]):
        nxt = COURSE[i + 1]
        targets = street_nodes(H, nxt) - {path[-1]}
        p = leg(H, path[-1], street, targets)
        path += p[1:]
        if street == "Krugkoppel":
            turn_at = len(path) - 1          # junction Krugkoppel / Harvestehuder Weg
    # finish: far end of Jungiusstrasse
    jung = street_nodes(H, "Jungiusstraße")
    sub = H.edge_subgraph([(u, v) for u, v, d in H.edges(data=True) if "Jungiusstraße" in d["names"]])
    dj = nx.single_source_dijkstra_path_length(sub, path[-1], weight="length")
    finish = max((n for n in jung if n in dj), key=lambda n: dj[n])
    path += nx.shortest_path(sub, path[-1], finish, weight="length")[1:]

    # turnaround spur just beyond the bridge: out along Krugkoppel (west) and back
    need = 2 * TURN_SPUR_M
    j = path[turn_at]
    prev, nxt = path[turn_at - 1], path[turn_at + 1]
    xy = lambda n: np.array([H.nodes[n]["x"] * 0.594, H.nodes[n]["y"]])   # cos(53.6 deg)
    on_course = set(path[turn_at - 5:turn_at + 6])
    # head straight on, away from both the way we came and the way we leave
    first = max((n for n in H.neighbors(j) if n not in on_course),
                key=lambda n: -np.dot(xy(n) - xy(j), xy(nxt) - xy(j)) /
                (np.linalg.norm(xy(n) - xy(j)) * np.linalg.norm(xy(nxt) - xy(j)) + 1e-12))
    spur, acc, cur, last = [j, first], H[j][first]["length"], first, j
    while acc < need / 2:
        d0 = xy(cur) - xy(last)
        nb = [n for n in H.neighbors(cur) if n not in spur]
        if not nb:
            break
        nb.sort(key=lambda n: -np.dot(xy(n) - xy(cur), d0) / (np.linalg.norm(xy(n) - xy(cur)) + 1e-12))
        last, cur = cur, nb[0]
        acc += H[last][cur]["length"]
        spur.append(cur)
    if need > 0 and len(spur) > 1:
        out_back = spur[1:] + spur[-2::-1]
        path = path[:turn_at + 1] + out_back + path[turn_at + 1:]
    total = path_len(H, path)
    print(f"course: {total/1000:.3f} km along road centre lines (official {OFFICIAL_KM} km on the "
          f"ideal line; Sara's watch 21.43 km), turnaround spur {acc:.0f} m out and back")

    # GPX with even-pace synthetic timestamps
    g = gpxpy.gpx.GPX()
    g.name = "hella hamburg halbmarathon 2026 (course rebuilt from the official map)"
    trk = gpxpy.gpx.GPXTrack(name=g.name)
    g.tracks.append(trk)
    seg = gpxpy.gpx.GPXTrackSegment()
    trk.segments.append(seg)
    cum = np.concatenate([[0], np.cumsum([H[a][b]["length"] for a, b in zip(path, path[1:])])])
    for n, c in zip(path, cum):
        t = START_UTC + dt.timedelta(seconds=float(c / total * FINISH_TIME_S))
        seg.points.append(gpxpy.gpx.GPXTrackPoint(H.nodes[n]["y"], H.nodes[n]["x"], time=t))
    with open("route.gpx", "w") as f:
        f.write(g.to_xml())
    print(f"route.gpx: {len(path)} points")


if __name__ == "__main__":
    main()
