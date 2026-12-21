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
