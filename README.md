# Altium v25 → KiCad v10 Library Converter

Dual-pane desktop (Python Tkinter GUI + CLI) and web converter for migrating **Altium Designer v24–v25** libraries into native **KiCad v10** formats.

- **Schematic Symbols**: `.SchLib` → `.kicad_sym` (format `20251024`)
- **PCB Footprints**: `.PcbLib` → `.pretty/*.kicad_mod` (format `20260206`) with embedded Zstd 3D STEP models and exact KiCad v10 `MurmurHash3_x64_128` checksums

---

## Features

- **`.SchLib` → `.kicad_sym` (`20251024`)**
  - Parses OLE2 `FileHeader`, `SectionKeys`, component `Data`, and zlib sidecars (`PinFrac`, `PinWideText`).
  - Supports binary & text pins, `%UTF8%` overrides, DXP-to-mm conversion (`0.254 mm`), Altium overbar notation (`R\E\S\E\T\` → `~{RESET}`), solid fill Z-ordering, multi-unit symbols, and aliases (`extends`).
- **`.PcbLib` → `.pretty` / `.kicad_mod` (`20260206`)**
  - Converts tracks, arcs, circles, fills, regions, vias, text (`WideStrings`), and pads (SMD, THT, NPTH, slotted drills, rounded-rect, chamfered).
  - Extracts embedded zlib 3D STEP models, re-compresses with Zstandard (`zstandard` / Python 3.14 `compression.zstd`), embeds via `kicad-embed://`, and computes exact KiCad v10 `MurmurHash3_x64_128` (`seed = 0xABBA2345`) checksums.
  - Auto-detects mechanical layers from `Library/Data` with customizable `--mech-map` overrides.
- **Cockpit Dual-Pane Desktop GUI (`VRXFILE-ALTIUM-KICAD.py`)**
  - Total Commander–style two-pane file manager with extension filters, `F5` conversion shortcut, batch processing, and Start / Pause / Cancel progress dialog.
  - 6 themes (`dark`, `light`, `gta-miami`, `fallout-pipboy`, `metro-2033`, `umbrella`) and 11 languages (`ru`, `en`, `de`, `fr`, `it`, `es`, `he`, `pl`, `zh`, `ar`, `fa`).

---

## Installation

Python 3.10+ with Tkinter (`python3-tk` on Linux) is required for the desktop GUI.

```bash
pip install -r requirements.txt
```

Dependencies (`requirements.txt`):
- `olefile>=0.47` — OLE2 compound file reading (`.SchLib` / `.PcbLib`)
- `zstandard>=0.23.0` — Zstd compression for embedded KiCad v10 3D STEP models

---

## Usage

### Desktop GUI

```bash
python VRXFILE-ALTIUM-KICAD.py
```

### Command-Line Interface (CLI)

Convert a schematic symbol library:

```bash
python VRXFILE-ALTIUM-KICAD.py MyParts.SchLib -o MyParts.kicad_sym --encoding cp1251
```

Convert a PCB footprint library with embedded 3D STEP models:

```bash
python VRXFILE-ALTIUM-KICAD.py MyFootprints.PcbLib -o MyFootprints.pretty
```

CLI options:

| Option | Description |
| --- | --- |
| `-o`, `--output` | Output `.kicad_sym` file or `.pretty` directory |
| `--mech-map` | Override Altium mechanical layers (e.g. `2=F.CrtYd,16=F.Fab`) |
| `--no-3d` | Skip embedding 3D STEP models (`.PcbLib` only) |
| `--encoding` | Fallback encoding for non-UTF-8 strings (default: `cp1251`) |

---

## Default Mechanical Layer Mapping

| Altium Layer | KiCad v10 Layer |
| --- | --- |
| Mechanical 1 | `Edge.Cuts` |
| Mechanical 13 | `F.Fab` |
| Mechanical 14 | `B.Fab` |
| Mechanical 15 | `F.CrtYd` |
| Mechanical 16 | `B.CrtYd` |

---

## Author

- **Rostislav Varzar**
- Email: `vrxfile@mail.ru`, `vrxfile1987@gmail.com`
