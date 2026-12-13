# GPX → multicolour 3D city relief map

`make_map.py` turns a running GPX file into a 3D printable relief map: an OpenStreetMap city
plate with water, parks, roads and buildings, plus your route standing out on top. It is set up for a Bambu Lab P1S
(256 mm plate) and Bambu Studio.

## Setup (once)

```bash
cd gpx-map
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
.venv/bin/python make_map.py                       # route.gpx -> out/hamburg_halfmarathon.3mf
.venv/bin/python make_map.py --no-ams              # single-filament version (see below)
```

### Another GPX

```bash
.venv/bin/python make_map.py --gpx berlin.gpx --out berlin_marathon \
    --label "BERLIN MARATHON 2027 · 42.2 KM · 4:05" --out-dir out_berlin
```

Everything else is in the **CONFIG block** at the top of `make_map.py`. For a city in a
different UTM zone, change `UTM_EPSG` (326xx, where xx is the zone; e.g. 32633 for Berlin, 32630 for London).
Other useful settings: `TILE_LONG_MM`, `ROUTE_W_MM`, `ROAD_WIDTH_MM`, `BLD_CLOSE_MM` (how hard buildings
merge into blocks) and `PREVIEW_COLOURS`.

OSM data is downloaded once and cached in `cache/`, keyed by bounding box, so reruns with the
same GPX work offline. The script tries Overpass first. If Overpass is unreachable, it falls back to a tiled
download from the main OSM API. Delete `cache/*_<key>.geojson` to force a refresh.

### Outputs (`out/`)

| file | what |
|---|---|
| `hamburg_halfmarathon.3mf` | 7 named objects: base, water, parks, roads, buildings, route, text. They share one origin and are centred on the 256 mm plate |
| `stl/<part>.stl` | the same parts as separate STLs (backup) |
| `preview.png` | rendered from the actual meshes: top-down and angled views |
| `info.json` | tile size, scale, triangle count, colour-change layer |

Each run prints a verification table: watertight status, bounding box in mm and triangle count for every part. It also prints the total (the limit is 1.5 M), the overlap between
parts, and how much area falls below the 0.4 mm minimum feature. Finally it re-reads the written 3MF and STLs
and checks them again. The script exits non-zero if anything fails.

### Layer stack (mm)

| part | Z | note |
|---|---|---|
| base | 0 – 3.0 | rounded rectangle, 8 mm corners; water pocket cut in |
| water | 1.8 – 2.4 | inlay; its surface sits 0.6 below the land |
| parks | 3.0 – 3.4 | |
| roads | 3.0 – 3.4 | width by class, min 0.6; footways/service roads excluded |
| buildings | 3.0 – 3.8 … 6.0 | height from OSM `height` / `building:levels`; touching buildings merged into blocks, blocks < 1.5 mm² dropped |
| route | 3.0 – 7.2 | 2.0 mm wide, round joins/caps, start/finish marker; top = tallest building + 1.2 |
| text | 3.0 – 3.6 | label in the 12 mm band under the map |

Where roads, buildings or the route cross water, they reach down to the water surface, so nothing is printed
over air.

## Bambu Studio

1. **File → Import → Import 3MF/STL** and pick `hamburg_halfmarathon.3mf`.
   When Bambu Studio asks *"load these files as a single object with multiple parts?"*, answer
   **Yes**. That keeps all parts aligned. If you answer No, each part drops to the bed separately.
2. In the object list, expand the object and set a filament on each part (base, water, …).
3. Printer: P1S, 0.4 mm nozzle. Process: **0.12 mm Fine @BBL P1S**, then:
   - Walls: **3**
   - Sparse infill: **15 %** (grid or gyroid)
   - Top shell layers: 5 or more, so the thin colour layers fully cover the base
   - Supports: off (nothing overhangs)
   - Prime tower: on (default for multicolour). "Flush into objects' infill" saves filament.
   - Plate: textured PEI, brim off

### Filaments

Preview colours are grey base, light grey buildings, blue water, green parks, red route and
white text and roads. That is 6 colours, and one AMS holds 4. A good 4-slot mapping:

| slot | filament | parts |
|---|---|---|
| 1 | grey | base, parks |
| 2 | white / light grey | roads, buildings, text |
| 3 | blue | water |
| 4 | red | route |

### NO_AMS mode (single extruder, one pause)

`--no-ams` (or `NO_AMS = True`) merges base, water recess, parks, roads and buildings into one
body. Only `route` and `text` stay separate, and the text is extruded up to the route top so its face
picks up the route colour. The script prints the layer where only the route is left, e.g.

```
Above Z = 6.00 mm only the route and text remain. ... Add the filament-change pause on layer 50.
```

In Bambu Studio, slice, drag the layer slider to that layer, right-click **+** and choose **Add pause**
(or "Change filament"). Print in grey, and swap to red when the printer pauses. The preview for this mode shows the
result of that one swap.

## City map with a click-in route

```bash
.venv/bin/python make_map.py --click-route --no-ams --out-dir out_click_single   # map in one filament
.venv/bin/python make_map.py --click-route --out-dir out_click                   # map in AMS colours
```

The route becomes a separate insert. A groove with a flat floor at `CITY_GROOVE_FLOOR_MM` (0.8 mm) is cut through the base
and the water, `INSERT_CLEARANCE_MM` (0.20 mm, set for PETG) wider than the insert on each side. Roads, parks and
buildings stay clear of it. Where two grooves would leave a wall thinner than 0.4 mm between them (the Lombardsbrücke and
Kennedybrücke run side by side), they are merged into one slot. Land slivers thinner than 0.4 mm between the groove and
the water become water. The insert is 2 mm wide and 6.4 mm tall. Its bottom 0.4 mm is 0.2 mm narrower on each side, as a
lead-in and to allow for elephant's foot. It sits 1.6 mm deep at the water's edge and 2.6 mm deep typically, and stands
1.2 mm above the tallest building.

Check the fit of the exported parts with `.venv/bin/python check_fit.py out_click_single`. It checks that both parts are
watertight, that there is no overlap, the gap per side, the wall thickness next to the groove and the seating depth.

PETG tips: print the insert on its flat bottom at 0.12–0.16 mm layers. Use glue stick on a smooth PEI plate as a release
layer, because PETG can bond too strongly to it. The textured PEI plate also works without glue. Print `fit_test.3mf`
first, in the same PETG: one, two and three dots = 0.15, 0.20 and 0.25 mm per side. The grooves are at the real depth,
with a 90° bend. Pick the one that pushes in with light thumb pressure, set `INSERT_CLEARANCE_MM` to it and rerun.

- `--no-ams`: `stl/body.stl` is the whole map plus label as one body (one filament), and `stl/route_insert.stl` is the
  route. No filament-change pause is needed.
- Without `--no-ams`: `<name>_click.3mf` holds the map parts for AMS colours, and the insert is in its own
  `<name>_route_insert.3mf`.
- `*_assembled_view_only.3mf` shows both together. Don't print it: the insert would fuse into the groove.

## Press-in letters (`--text-inserts`)

```
.venv/bin/python make_map.py --click-route --no-ams --text-inserts --out-dir out_click_single
```

The label is cut into the band as letter slots, 2 mm deep. Every character is its own press-in piece, so you can print
each letter in any colour. The label is set in two lines to keep the strokes thick enough to print and hold: line 1 at
7 mm cap height, line 2 at 6 mm. The band grows to 21 mm, so the tile is 180 × 153 mm. Letters are 2.6 mm tall and
stand 0.6 mm proud when pressed in. They have 0.15 mm clearance per side (`TEXT_CLEARANCE_MM`) and a small lead-in
step at the bottom.

- `stl/letters.stl`: all letters on one plate, in reading order (row 1, then row 2).
- `<name>_letters.3mf`: the same letters, one named object each (`L1_01_H`, `L1_02_E`, …, `L2_09_colon`). Assign a
  filament per object in Bambu Studio, or print them in batches per colour.
- `fit_test.3mf` adds three `R` slots (one, two and three dots = 0.10, 0.15 and 0.20 mm) and one `R` letter.
- `check_fit.py` also checks the letters against their slots.

Press each letter in flat with a fingertip. If one is loose after printing, a tiny drop of superglue in the slot fixes it.

## Terrain mode (relief + snap-in route)

```bash
.venv/bin/python make_map.py --mode terrain --out-dir out_terrain
```

This builds an elevation relief map in the style of the topographic prints: one plate with the landscape, plus the route as a **separate
insert that presses into a groove**.

- Elevation comes from the public AWS Terrain Tiles (Terrarium PNGs, no key needed). The tiles are cached in `cache/dem/`.
  The relief is smoothed and exaggerated so the lowest to highest land spans `TERRAIN_RELIEF_MM` (6 mm). The run
  prints the resulting vertical exaggeration; Hamburg is flat, so it comes out at roughly 4–6x. Set `TERRAIN_EXAGGERATION` to fix it
  yourself instead.
- Lakes and rivers from OSM are flattened and dropped `TERRAIN_WATER_DROP_MM` below their shore. That makes the Alster
  and the Elbe read clearly without a second colour.
- The groove has a **flat floor** (`GROOVE_FLOOR_MM`, at least `GROOVE_MIN_DEPTH_MM` deep everywhere). The insert therefore
  has a flat bottom and prints flat on the bed with no supports. Its top follows the terrain and stands
  `INSERT_RAISE_MM` (1.2 mm) above it.
- Fit: the groove is `INSERT_CLEARANCE_MM` (0.20 mm) wider than the insert on each side. The many bends of the route
  hold it in. Print `fit_test.3mf` first. It has three grooves (one, two and three dots = 0.15, 0.20 and 0.25 mm) and one
  L-shaped insert. If the 0.20 mm groove isn't snug, set `INSERT_CLEARANCE_MM` to the one that is, and rerun.
- The label is engraved into the band, so the plate is a single filament.

Outputs in `out_terrain/`:

| file | what |
|---|---|
| `*_terrain_plate.3mf` | the relief plate with groove and engraved label: print in white or grey |
| `*_route_insert.3mf` | the route insert, flat side down: print in red (or any contrast colour) |
| `*_assembled.3mf` | both together, for viewing only |
| `fit_test.3mf` | tolerance test |
| `stl/` | the same parts as STLs |
| `preview.png` | top-down, assembled, and with the insert lifted out |

Print settings: 0.12 mm Fine, 3 walls, 15 % infill, no supports. For the insert, 2–3 walls are enough (it is
only 2 mm wide); add a brim if it lifts.

## The real course (`route.gpx`)

No official GPX is published, so `make_hella_route.py` rebuilds the 2026 course from the
[official course map](https://www.hamburg-halbmarathon.com/2026/06/04/course-preview-your-2026-race-route/).
That is the 21 May 2026 map with the 4 June change for road works: the Altona loop via Lobuschstraße and Hohenzollernring, and a
turnaround past Krugkoppelbrücke around km 17.5. The script routes street by street along OSM in the order on the
map. The result is 21.57 km along road centre lines. The official 21.0975 km is measured on the shortest legal line, and
Sara's watch recorded 21.43 km. The km markers line up with the official ones. Timestamps in the GPX are
synthetic (even pace, 2:16). If you have the real recording from Strava or Garmin, export it and use that
as `route.gpx` instead.

## Test route

`sample_route.gpx` is an older **stand-in** made by `make_sample_route.py`. It is about 21 km of real Hamburg streets (Rathaus → Alster → Dammtor → Altona
→ Elbe → Landungsbrücken → HafenCity), used only to test the pipeline. It is not the race course.
