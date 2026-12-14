# Christmas photo ornament

Two-piece bauble with a photo window, printed flat without supports, in two PLA colours (cream + red).

```
../gpx-map/.venv/bin/python make_ornament.py      # writes out/
```

| File | What |
|---|---|
| `out/ornament_front_2colour.3mf` | front as two parts (cream base + red details) for AMS |
| `out/stl/ornament_front.stl` | front as one body, for a single nozzle and one filament change |
| `out/stl/ornament_back.stl` | back with photo pocket, 4 pins, engraved "F ♥ S · 2026" |
| `out/photo_template.pdf` | 57 mm circles to cut the photo (print at 100%) |

Settings: 0.2 mm layers, 2 walls, 15% infill, no supports, front face up. Without AMS, add a filament change on
layer 13 (slider Z 2.60): cream below, red above. Print the back in red (or cream), engraved face down.
Assembly: photo in the pocket, front pressed onto the pins. Edit TOP_TEXT / BOTTOM_TEXT / BACK_TEXT to change the words.
