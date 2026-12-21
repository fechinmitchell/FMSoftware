# Race frame: map + Polaroid + medal

Wall frame for the gpx-map city tile (180 × 152.6 mm), with a Polaroid slot and a peg for the medal ribbon.
Assembled: 304 × 173 mm, about 10 mm deep. Everything prints flat without supports. Overhangs are 45° stair-steps,
and the only bridges are 10 mm or shorter, over the pockets in the back.

```
../gpx-map/.venv/bin/python make_frame.py      # writes out/ and checks every fit against the real map STLs
```

| Piece | File | Suggested colour |
|---|---|---|
| map frame | `stl/map_frame.stl` (or `map_frame_2colour.3mf`) | white, red accents |
| photo panel | `stl/photo_panel.stl` (or `photo_panel_2colour.3mf`) | white, red accents |
| top cap | `stl/top_cap.stl` | green or red |
| medal peg | `stl/medal_peg.stl` (prints star face down) | yellow |
| 2 join keys | `stl/keys_x2.stl` | any (hidden) |

- Accents (bead and FINISHER): add a filament change on layer 50 (slider 10.00 mm) with 0.2 mm layers, or use the
  2-colour 3MF with AMS.
- Assembly:
  1. Lay the frame and panel face down and press the 2 bow-tie keys into the pockets on the back.
  2. Slide the map into the frame from the top, then drop in the top cap.
  3. Slide the Polaroid in from the top of the panel.
  4. Press the peg into its hole; the medal ribbon hangs on it.
  5. Hang the frame on two screws in the keyholes, 229.5 mm apart, 32 mm below the top edge.
- `POLAROID = (88, 107)` is Polaroid i-Type/600. Set `(54, 86)` for Instax Mini and rerun.

## Design B: black frame, white mount (`make_frame_b.py`)

Gallery-style frame: the Polaroid and medal side by side on top, the map below, with angled edges on every opening.
230 × 335 × 14 mm. Six single-colour pieces, all supportless, each fits the P1S plate; no AMS needed.

```
../gpx-map/.venv/bin/python make_frame_b.py      # writes out_b/, checks fits against the real map STLs
```

| Piece | Colour | Orientation | ~PETG |
|---|---|---|---|
| `frame_bottom`, `frame_top` | black | as exported (front face up) | 82 g |
| `mount_bottom`, `mount_top` | white | as exported (front face down, on the plate) | 90 g |
| `back_bottom`, `back_top` | white (hidden; any colour) | as exported (pins up) | 181 g |

Settings: PETG, 0.2 mm layers, 2 walls, 15% infill, no supports, textured PEI or glue stick.

**Assembly**
1. Lay both mount halves face down on a towel, butted together.
2. Put the map face down in the big pocket and the Polaroid face down in the small one.
3. Lay both back panels on top (pins down) and press every pin home. The top panel bridges the mount seam.
4. Turn it over and press the two black frame halves onto the pins round the edge.
5. Hang the medal ribbon on the hook inside the right-hand opening. Hang the frame on one screw through the keyhole
   in the middle of the back.

The seams are staggered (back panels at 120 mm, frame halves at 160 mm, mount between the map and the photo), so the
pieces lock each other. Pins press into holes with three crush ribs. If a pin is too tight, run a 4.5 mm drill
through the hole by hand.
