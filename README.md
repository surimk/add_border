# add_border

Add a uniform white border to images, with either a CLI or a native desktop
GUI. The border size is a percentage of the shorter edge of the image, so
output proportions stay consistent across a batch of differently-sized
photos.

Built for batch-processing film scans (e.g., from VueScan / NegPy) into
bordered prints.

## Features

- Batch processing: files or whole folders
- Live preview in the GUI (follows your list selection)
- Preserves EXIF orientation and ICC color profiles
- High-quality JPEG output (`quality=95`, no chroma subsampling)
- Zero required dependencies beyond Pillow (GUI uses stdlib `tkinter`)
- Optional drag & drop from Finder (`tkinterdnd2`)

## Requirements

- Python 3.9+
- [Pillow](https://pillow.readthedocs.io/) (`pip install Pillow`)
- Optional: `pip install tkinterdnd2` for drag & drop support

## Usage

### GUI

```bash
python3 add_border_gui.py
```

1. Add image files or folders (buttons, or drag & drop if `tkinterdnd2` is installed)
2. Adjust the border slider (1–30%, default 5%)
3. Choose an output folder (default: `<first image's folder>/output`)
4. Click **Run** — progress is shown and you can open the output in Finder

### CLI

```bash
python3 add_border.py INPUTS... OUTPUT BORDER
```

- `INPUTS` — one or more image files or directories containing images
- `OUTPUT` — output directory (created if it doesn't exist)
- `BORDER` — border percentage of the shorter edge (e.g., `5` for 5%)

```bash
# one file
python3 add_border.py photo.jpg out 5

# a whole folder
python3 add_border.py ~/scans/2026/june out 10
```

## Supported formats

`.jpg` `.jpeg` `.png` `.webp` `.tif` `.tiff`

## Files

| File | Description |
|---|---|
| `add_border.py` | Core logic + CLI (argparse) |
| `add_border_gui.py` | Tkinter desktop UI, reuses the core functions |
