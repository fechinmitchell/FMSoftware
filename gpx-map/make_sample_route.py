#!/usr/bin/env python3
"""Make a STAND-IN test GPX (~21 km loop through central Hamburg on real OSM streets).

This is NOT the race recording. It only exists so make_map.py can be tested without
the real route.gpx. Usage:  python make_sample_route.py  -> sample_route.gpx
"""
import datetime as dt
import os

import gpxpy.gpx
import networkx as nx
import numpy as np
import osmnx as ox

import make_map

# waypoints (lat, lon): Rathaus, Jungfernstieg, Alster east bank, Alster north, Alster west bank,
# Dammtor, Reeperbahn, Altona Fischmarkt, Elbe shore west, back east along the river,
# Landungsbruecken, Speicherstadt, HafenCity, Deichtor, Rathaus
WAYPOINTS = [(53.5503, 9.9925), (53.5530, 9.9935), (53.5620, 10.0030), (53.5760, 10.0070),
             (53.5800, 10.0000), (53.5700, 9.9940), (53.5600, 9.9890), (53.5495, 9.9620),
             (53.5455, 9.9530), (53.5440, 9.9380), (53.5448, 9.9600), (53.5455, 9.9700),
             (53.5435, 9.9900), (53.5415, 10.0020), (53.5470, 10.0040), (53.5503, 9.9925)]
BBOX = (9.930, 53.536, 10.016, 53.584)   # W, S, E, N

os.makedirs(make_map.CACHE_DIR, exist_ok=True)
xml = os.path.join(make_map.CACHE_DIR, "sample_route_streets.osm")
if not os.path.exists(xml):
    make_map._fetch_osm_api_xml(BBOX, xml)
G = ox.graph_from_xml(xml, simplify=False, retain_all=True)
G = G.to_undirected()
G = G.subgraph(max(nx.connected_components(G), key=len)).copy()
ids = list(G.nodes)
xy = np.array([(G.nodes[n]["x"], G.nodes[n]["y"]) for n in ids])
nodes = [ids[int(np.argmin(((xy - (lon, lat)) * (0.6, 1.0)) ** 2 @ (1, 1)))] for lat, lon in WAYPOINTS]
path = []
for a, b in zip(nodes, nodes[1:]):
    p = nx.shortest_path(G, a, b, weight="length")
    path += p if not path else p[1:]

g = gpxpy.gpx.GPX()
trk = gpxpy.gpx.GPXTrack(name="STAND-IN test route - not the real race recording")
g.tracks.append(trk)
seg = gpxpy.gpx.GPXTrackSegment()
trk.segments.append(seg)
t0 = dt.datetime(2026, 10, 25, 9, 0, tzinfo=dt.timezone.utc)
for i, n in enumerate(path):
    seg.points.append(gpxpy.gpx.GPXTrackPoint(G.nodes[n]["y"], G.nodes[n]["x"],
                                              time=t0 + dt.timedelta(seconds=3 * i)))
with open("sample_route.gpx", "w") as f:
    f.write(g.to_xml())
print(f"sample_route.gpx: {g.length_2d()/1000:.2f} km, {len(path)} points")
