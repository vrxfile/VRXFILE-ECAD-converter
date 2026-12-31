# User Manual & Technical Reference
## Altium Designer v25 → KiCad v10 Library Converter (`VRXFILE-ALTIUM-KICAD`)

**Version:** 1.0.0  
**Author:** Rostislav Varzar (`vrxfile@mail.ru`, `vrxfile1987@gmail.com`)  
**Target Formats:** KiCad v10 — Schematic Symbols `.kicad_sym` (`20251024`), PCB Footprints `.pretty` / `.kicad_mod` (`20260206`)

---

## Table of Contents

1. [Overview and Supported Formats](#1-overview-and-supported-formats)
2. [System Requirements and Installation](#2-system-requirements-and-installation)
3. [Graphical User Interface (GUI)](#3-graphical-user-interface-gui)
   - [Top Bar, Themes, and Languages](#31-top-bar-themes-and-languages)
   - [Conversion Parameters Bar](#32-conversion-parameters-bar)
   - [Dual-Pane Library Manager](#33-dual-pane-library-manager)
   - [Conversion Progress Dialog and Log](#34-conversion-progress-dialog-and-log)
   - [2D Inspector and S-Expression Viewer (Web Version)](#35-2d-inspector-and-s-expression-viewer-web-version)
4. [Command-Line Interface (CLI)](#4-command-line-interface-cli)
5. [Conversion Algorithms and Data Mapping](#5-conversion-algorithms-and-data-mapping)
   - [Converting `.SchLib` → `.kicad_sym` (`20251024`)](#51-converting-schlib--kicad_sym-20251024)
   - [Converting `.PcbLib` → `.pretty` / `.kicad_mod` (`20260206`)](#52-converting-pcblib--pretty--kicad_mod-20260206)
   - [3D STEP Model Embedding and MurmurHash3 Checksum](#53-3d-step-model-embedding-and-murmurhash3-checksum)
   - [Altium → KiCad v10 Layer Mapping](#54-altium--kicad-v10-layer-mapping)
6. [Adding Converted Libraries in KiCad v10](#6-adding-converted-libraries-in-kicad-v10)
7. [Troubleshooting](#7-troubleshooting)

---

## 1. Overview and Supported Formats

This application directly converts **Altium Designer v24–v25** electronic component libraries (Microsoft OLE2 / Compound Binary File containers) into native **KiCad v10** library formats without requiring an Altium Designer installation or intermediate ASCII exports.

The project provides two fully aligned implementations sharing identical conversion algorithms:

1. **Desktop Python Application (`VRXFILE-ALTIUM-KICAD.py`)** — standalone utility with a dual-pane Tkinter GUI (styled after `VRXFILE-FILE-TAPE.py`) and a full command-line interface (CLI) for scripting and batch processing.
2. **Interactive Web Application** — browser-based dual-pane workstation with client-side OLE2 parsing, built-in sample binary libraries, interactive 2D SVG preview for symbols and footprints, S-expression source inspector, output downloads (`.kicad_sym`, `.pretty.zip`), and direct downloads for `VRXFILE-ALTIUM-KICAD.py` and `requirements.txt`.

| Altium v25 Source | KiCad v10 Output | Format Version | Key Capabilities |
| --- | --- | --- | --- |
| `.SchLib` | `.kicad_sym` | `20251024` | Binary & text pins, fractional `PinFrac` coordinates, Unicode `PinWideText`, `%UTF8%` overrides, overbar `~{...}` notation, solid fill Z-ordering, multi-unit symbols, aliases (`extends`) |
| `.PcbLib` | `.pretty/*.kicad_mod` | `20260206` | SMD/THT/NPTH/slotted/roundrect/chamfered pads, tracks, arcs, circles, fills, regions, `WideStrings`, mechanical layer mapping, embedded 3D STEP models (Zstd + `MurmurHash3_x64_128`) |

---

## 2. System Requirements and Installation

### Desktop Python Version (`VRXFILE-ALTIUM-KICAD.py`)
- **Python 3.10 or newer** (`tkinter` is included with standard Python on Windows/macOS; on Linux, install `python3-tk` to use the GUI).
- On headless systems without `tkinter`, the application still runs cleanly in CLI mode.

### Installing Dependencies

All required external Python packages are listed in `requirements.txt`:

```text
olefile>=0.47
zstandard>=0.23.0
```

- **`olefile`** — reads binary OLE2 compound streams and storages inside `.SchLib` and `.PcbLib` files.
- **`zstandard`** — compresses embedded 3D STEP models using Zstd for KiCad v10 (on Python 3.14+, the standard library `compression.zstd` module is used automatically if `zstandard` is not installed).

Recommended installation inside a virtual environment:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

---

## 3. Graphical User Interface (GUI)

The interface follows a cockpit-style dual-pane layout (`VRXFILE-FILE-TAPE.py`) organized into four main regions: the header bar, conversion parameters bar, dual-pane library manager, and bottom action/status bar.

### 3.1. Top Bar, Themes, and Languages

- **Title & Format Specification** — displays the active target KiCad v10 format versions (`20251024` / `20260206`).
- **Quick Downloads (Web Version)** — one-click download buttons for `VRXFILE-ALTIUM-KICAD.py` and `requirements.txt`.
- **Theme Selector (6 built-in themes):**
  - `dark` (Dark Blue) — dark cockpit palette with electric blue accents;
  - `light` (Light) — crisp high-contrast light workspace;
  - `gta-miami` (GTA Miami) — neon magenta and cyan palette;
  - `fallout-pipboy` (Pip-Boy) — monochrome phosphor green terminal;
  - `metro-2033` (Metro 2033) — dark amber industrial palette;
  - `umbrella` (Umbrella) — charcoal and crimson palette.
- **Language Selector (11 languages):** Russian (`ru`), English (`en`), German (`de`), French (`fr`), Italian (`it`), Spanish (`es`), Hebrew (`he`), Polish (`pl`), Chinese (`zh`), Arabic (`ar`), and Persian (`fa`). Right-to-left (`RTL`) layout is enabled automatically for `he`, `ar`, and `fa`.
- **About** — opens a dialog displaying version information, author contact details, and a CLI quick-start command.

### 3.2. Conversion Parameters Bar

- **Extension Filter (`All` / `.SchLib` / `.PcbLib`)** — filters visible libraries in the left pane and determines which files are processed by **Convert All**.
- **Encoding (`cp1251`, `utf-8`, `cp1252`, `latin-1`, `cp866`)** — fallback character encoding for legacy non-UTF-8 Altium strings (`%UTF8%` overrides, `PinWideText`, and `WideStrings` are always decoded as Unicode regardless of the fallback setting).
- **`3D STEP (Zstd)` Toggle Switch** — enables or disables extracting and embedding 3D STEP models during `.PcbLib` conversion (equivalent to `--no-3d` in CLI).
- **`Mech Map` Input (`--mech-map`)** — manual override for mapping Altium mechanical layers to KiCad layers using comma-separated `N=KiCadLayer` pairs (for example: `2=F.CrtYd,16=F.Fab`).
- **Algorithms Button** — opens a built-in reference dialog summarizing conversion pipelines and layer mapping rules.

### 3.3. Dual-Pane Library Manager

- **Left Pane (Altium v25 Source Libraries):**
  - In the desktop Python GUI: full filesystem navigation (double-click `..` or folders, browse directory, refresh).
  - In the web application: includes deterministic binary OLE2 sample libraries (`STM32_Power.SchLib` and `SMD_Packages.PcbLib`), an **Add .SchLib / .PcbLib** file picker, Drag-and-Drop upload, and a **Reset Samples** button.
  - Files are color-coded by extension: green for `.SchLib`, yellow/amber for `.PcbLib`.
  - Double-clicking a library file or pressing **`F5`** starts converting the selected file immediately.
- **Right Pane (KiCad v10 Output):**
  - Displays generated `.kicad_sym` files (cyan highlight) and `.pretty` / `.pretty.zip` packages (violet highlight), along with a summary (symbol, footprint, and embedded 3D model counts) and output size.
  - Double-clicking an output item in the web version opens the 2D Inspector.

### 3.4. Conversion Progress Dialog and Log

Starting a single or batch conversion opens `ConversionDialog`:
- Displays the active filename or batch summary, current status message, and progress bar (`0–100%`).
- Logs each converted symbol (pin count, aliases) and footprint (pad count, embedded 3D STEP count) along with any diagnostic error messages.
- Provides **Start**, **Pause / Resume**, **Cancel**, and **Close** controls.

### 3.5. 2D Inspector and S-Expression Viewer (Web Version)

Clicking **Inspect / 2D View** (or double-clicking an output row) opens a split-view inspector:
- **Left Panel (2D SVG Viewport):**
  - Selector tabs for every symbol in a `.kicad_sym` file or every footprint in a `.pretty` library.
  - Toggleable `2.54 mm` CAD grid, origin crosshair `(0, 0)`, and zoom controls (`+`, `-`, `Fit`).
  - For symbols: outlines, fills, pins with numbers and names (including `~{NRST}`), and linked footprint reference.
  - For footprints: KiCad layer color coding (`F.Cu` red, `B.Cu` blue, `*.Cu` gold, `F.SilkS` cyan, `F.Fab` slate, `F.CrtYd` violet, `Edge.Cuts` yellow), drill holes, and embedded 3D STEP metadata showing file size and `MurmurHash3` checksum.
- **Right Panel (S-Expression Source):**
  - Complete generated `.kicad_sym` or `.kicad_mod` source code with line counter.
  - **Copy S-Expr** and **Download** buttons.

---

## 4. Command-Line Interface (CLI)

Running the script with no positional arguments launches the desktop GUI:

```bash
python VRXFILE-ALTIUM-KICAD.py
```

Passing an input file automatically runs in headless CLI mode:

```bash
python VRXFILE-ALTIUM-KICAD.py <input> [-o OUTPUT] [--mech-map MAP] [--no-3d] [--encoding ENC]
```

### CLI Options

| Argument | Description | Default |
| --- | --- | --- |
| `input` | Path to input `.SchLib` or `.PcbLib` file (if omitted, launches GUI) | — |
| `-o`, `--output` | Output `.kicad_sym` file or `.pretty` directory | `<input>.kicad_sym` or `<input>.pretty` |
| `--mech-map` | Override Altium mechanical layer mapping (e.g. `2=F.CrtYd,16=F.Fab`) | Auto-detect + default table |
| `--no-3d` | Skip extracting and embedding 3D STEP models (`.PcbLib` only) | Off (3D models embedded) |
| `--encoding` | Fallback encoding for legacy non-UTF-8 Altium strings | `cp1251` |

### CLI Examples

Convert a schematic symbol library with an explicit output path:

```bash
python VRXFILE-ALTIUM-KICAD.py Power_IC.SchLib -o Power_IC.kicad_sym --encoding cp1251
```

Convert a PCB footprint library with custom mechanical layer overrides:

```bash
python VRXFILE-ALTIUM-KICAD.py Connectors.PcbLib -o Connectors.pretty --mech-map "1=F.Fab,15=F.CrtYd"
```

Convert a `.PcbLib` without embedding 3D STEP models (smaller `.kicad_mod` files):

```bash
python VRXFILE-ALTIUM-KICAD.py Resistors.PcbLib --no-3d
```

Batch convert all libraries in the current directory (Linux / macOS):

```bash
for f in *.SchLib *.PcbLib; do
  python VRXFILE-ALTIUM-KICAD.py "$f"
done
```

---

## 5. Conversion Algorithms and Data Mapping

### 5.1. Converting `.SchLib` → `.kicad_sym` (`20251024`)

1. **OLE2 Container Structure:** reads `FileHeader` (`LIBREF{i}`, `COMPDESCR{i}`), `SectionKeys` (maps long component names to 31-character OLE2 storage keys), component `<Dir>/Data`, and zlib sidecar streams `PinFrac` and `PinWideText` (tagged with record marker `0xD0`).
2. **Units and Coordinate Precision:**
   - Altium Schematic base unit: `1 DXP = 10 mil = 0.254 mm`.
   - Fractional offsets (`_FRAC` fields and `PinFrac`): scaled by `FRAC_SCALE = 100,000.0`, yielding `(whole + frac / 100_000) * 0.254 mm`.
   - Stroke widths (`LINEWIDTH`): `0 → 0.1524 mm`, `1 → 0.254 mm`, `2 → 0.508 mm`, `3 → 1.016 mm`.
3. **Supported Schematic Records (`RECORD`):**
   - `1` — component header (`LIBREFERENCE`, `COMPONENTDESCRIPTION`, `ALIASLIST`);
   - `2` (and binary block type `rec_type == 1`) — pins;
   - `4` — text labels (`text`);
   - `5` — cubic Bézier curves (sampled into `polyline` with 12 segments per span);
   - `6` / `7` — open polylines and closed filled polygons (`polyline`);
   - `8` — circles and ellipses (`circle` or 32-segment `polyline`);
   - `10` / `14` — rectangles and rounded rectangles (`rectangle`);
   - `11` / `12` / `13` — elliptical arcs, circular arcs (3-point `arc`: `start`, `mid`, `end`), and line segments;
   - `34` — reference designator (`Reference`, stripping trailing `?`);
   - `41` — component parameters (`Comment`, `Value`, `Datasheet`, `MPN`, and custom properties);
   - `45` — footprint linkage (`MODELTYPE=PCBLIB`, prioritizing entries with `ISCURRENT=T`).
4. **Pin Translation (`pin`):**
   - Orientation from `PINCONGLOMERATE & 0x03`: `0 → 180°` (right), `1 → 270°` (up), `2 → 0°` (left), `3 → 90°` (down). The KiCad pin connection point `tip` is projected from the body anchor along the pin length vector.
   - Electrical types (`ELECTRICAL`): `0=input`, `1=bidirectional`, `2=output`, `3=open_collector`, `4=passive`, `5=tri_state`, `6=open_emitter`, `7=power_in`.
   - Graphic styles: `line`, `inverted`, `clock`, `inverted_clock`, `input_low`, `output_low`.
   - Overbar conversion: Altium backslash notation such as `R\E\S\E\T\` and `N\R\S\T\` is translated into KiCad `~{RESET}` and `~{NRST}`.
5. **Z-Ordering, Multi-Unit Parts, and Aliases:**
   - Graphics inside each `(symbol "Name_unit_style")` block are Z-sorted by priority: `0` — solid-filled shapes (`ISSOLID=T`), `1` — strokes and labels, `2` — pins.
   - Aliases listed in `ALIASLIST` are emitted as separate symbols using `(extends "BaseName")`.

### 5.2. Converting `.PcbLib` → `.pretty` / `.kicad_mod` (`20260206`)

1. **Units and Coordinate System:**
   - Altium PCB internal units: `10,000 units = 1 mil = 0.0254 mm` (`UNIT_TO_MM = 0.0254 / 10_000.0`).
   - KiCad PCB Y-axis points downward (opposite of Altium): `y_kicad = -y_altium`.
   - All object UUIDs are generated deterministically via RFC 4122 **UUID v5** (`NAMESPACE_DNS`) for clean version-control diffs.
2. **Binary Primitives in `<Footprint>/Data`:**

| Primitive ID | Subrecords | Altium Type | KiCad v10 Element |
| --- | --- | --- | --- |
| `0x01` | 1 | Arc | `fp_arc` or `fp_circle` (full 360° sweep) |
| `0x02` | 6 | Pad | `pad` (`smd`, `thru_hole`, `np_thru_hole`) |
| `0x03` | 1 | Via | `pad "" thru_hole circle` |
| `0x04` | 1 | Track | `fp_line` |
| `0x05` | 2 | Text | `fp_text user` (with `WideStrings` Unicode support; skips `.Designator` / `.Comment`) |
| `0x06` | 1 | Fill | `fp_poly` (preserving rotation angle) |
| `0x0B` | 1 | Region | `fp_poly` (`Edge.Cuts` for `KIND=2`, `Margin` for `ISKEEPOUT`, supports `double` and `int32` vertices) |
| `0x0C` | 1 | ComponentBody | `(model "kicad-embed://...")` + `(embedded_files ...)` |

3. **Pad Geometry (`Pad`):**
   - Supports `circle`, `oval`, `rect`, `roundrect` (extracting corner radius ratio `roundrect_rratio` from extended stack data `sub5[532..595]`), and octagonal/chamfered pads (`chamfer_ratio 0.2929`).
   - Slotted drills (`hole_shape == 2`) are emitted as `(drill oval dx dy)` with relative slot rotation applied.
   - Custom solder mask expansion (`sub4[87] == 2`) maps to `(solder_mask_margin ...)`.
   - Footprint attributes (`(attr through_hole)` / `(attr smd)`) and `Reference` / `Value` placements are computed automatically from the footprint bounding box (`BBox`).

### 5.3. 3D STEP Model Embedding and MurmurHash3 Checksum

When 3D model embedding is enabled:
1. Raw STEP payloads (`ISO-10303-21`) are extracted and inflated (`zlib`) from `Library/Models/Data` and `Library/Models/{idx}`.
2. Raw STEP bytes are encoded into **Zstandard (RFC 8878)**:
   - Desktop Python uses `zstandard` (level 3) or Python 3.14+ `compression.zstd`.
   - The web converter writes a compliant RFC 8878 Zstd frame (`magic 28 B5 2F FD`, `Single_Segment_Flag=1`, uint32 LE content size, 128 KiB `Raw_Block` chunks) fully compatible with KiCad v10 `ZSTD_decompress()`.
3. Compressed bytes are wrapped in 76-character Base64 lines inside `(embedded_files (file (name "...") (type model) (data |...|) (checksum "...")))`.
4. The **`checksum`** field is computed over the uncompressed STEP bytes using KiCad v10's exact `EMBEDDED_FILES::EMBEDDED_FILE::GetChecksum()` algorithm:
   - **MurmurHash3_x64_128** with seed `0xABBA2345`;
   - any non-empty tail is zero-padded to a 4-byte boundary (`pad = 4 - (len(tail) & 3)`);
   - formatted as a 32-character uppercase hexadecimal digest (`h1` + `h2`).
5. Altium 3D rotations (`ROTX`, `ROTY`, `ROTZ`, `MODEL.2D.ROTATION`) are mapped to KiCad coordinates (`-rx`, `-ry`, `-(rz + r2d)`).

### 5.4. Altium → KiCad v10 Layer Mapping

| Altium Layer | ID / V7 Name | KiCad v10 Layer |
| --- | --- | --- |
| Top Layer | `1` / `TOP` | `F.Cu` |
| Mid Layer 1..30 | `2..31` / `MID1..30` | `In1.Cu..In30.Cu` |
| Bottom Layer | `32` / `BOTTOM` | `B.Cu` |
| Top Overlay | `33` / `TOPOVERLAY` | `F.SilkS` |
| Bottom Overlay | `34` / `BOTTOMOVERLAY` | `B.SilkS` |
| Top Paste / Bottom Paste | `35` / `36` | `F.Paste` / `B.Paste` |
| Top Solder / Bottom Solder | `37` / `38` | `F.Mask` / `B.Mask` |
| Keep-Out Layer | `56` / `KEEPOUT` | `Margin` |
| Multi-Layer | `74` / `MULTILAYER` | `*.Cu` |
| Mechanical 1 | `57` | `Edge.Cuts` *(default)* |
| Mechanical 13 / 14 | `69` / `70` | `F.Fab` / `B.Fab` *(default)* |
| Mechanical 15 / 16 | `71` / `72` | `F.CrtYd` / `B.CrtYd` *(default)* |
| Other Mechanical `N` | `57..72` | `User.1..User.9` or auto-detected from `Library/Data` |

Auto-detection inspects mechanical layer names stored in `Library/Data` (`MECHANICAL{N}NAME`, `V8_MASTERSTACK_STYLE_MECHANICAL{N}_NAME`) for keywords such as `courtyard`/`crtyd`, `assembly`/`fab`/`body`/`3d`, and `outline`/`board` (detecting `bot` for bottom layers). Explicit `--mech-map` rules always take highest priority.

---

## 6. Adding Converted Libraries in KiCad v10

### Schematic Symbols (`.kicad_sym`)
1. Open **KiCad v10 → Schematic Editor** or **Symbol Editor**.
2. Go to **Preferences → Manage Symbol Libraries**.
3. Click **Add Existing Library** and select the generated `.kicad_sym` file.

### PCB Footprints (`.pretty`)
1. If converting via the web application, extract `<Name>.pretty.zip` so that `<Name>.pretty/` contains the `.kicad_mod` files.
2. Open **KiCad v10 → Footprint Editor**.
3. Go to **Preferences → Manage Footprint Libraries**.
4. Add the `.pretty` directory with library format set to **KiCad**.
5. To verify embedded 3D STEP models, open a footprint and press **`Alt+3`** (3D Viewer) — the model loads directly from `.kicad_mod` with no external file paths required.

---

## 7. Troubleshooting

- **`ModuleNotFoundError: No module named 'olefile'` or Zstd compression error**  
  Install required packages using `pip install -r requirements.txt` in your active Python environment.
- **`Tkinter unavailable` (Linux)**  
  Install the system package `sudo apt install python3-tk` (Debian/Ubuntu), or run the script in CLI mode by passing a library file path.
- **Garbled Cyrillic or accented characters in legacy libraries**  
  Ensure the fallback encoding is set to `cp1251` (default) for Cyrillic or `cp1252` / `utf-8` / `cp866` as appropriate.
- **Courtyard or Assembly outlines appear on `User.1`..`User.9`**  
  Specify explicit mechanical layer mappings in the `Mech Map` field or via `--mech-map`, e.g. `--mech-map "1=F.Fab,13=F.CrtYd"`.
- **Embedded 3D model does not appear in KiCad**  
  Verify that you are opening the footprint in **KiCad v10** (format `20260206` and `kicad-embed://` are not supported in KiCad 7/8) and that the `3D STEP (Zstd)` toggle was enabled during conversion.
