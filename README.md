# Photo Organizer

Small Python utility to organize media files into date-based folders.

- Photos are placed in `YYYY/MM/` using EXIF metadata.
- Videos are placed in `videos/YYYY/MM/` using container creation metadata when available.
- Files without a usable metadata date are placed in `no-date/`.
- Name collisions are handled by appending `_2`, `_3`, and so on.

## Requirements

- Python 3.10+
- `Pillow` for image metadata
- `hachoir` optional, for video creation dates

Install dependencies:

```bash
pip install Pillow hachoir
```

If you only need photo support:

```bash
pip install Pillow
```

## Usage

Basic in-place organization:

```bash
python organize_photos.py /path/to/media
```

Organize into a separate destination:

```bash
python organize_photos.py /path/to/media /path/to/output
```

Preview changes without moving files:

```bash
python organize_photos.py /path/to/media --dry-run
```

Copy instead of move:

```bash
python organize_photos.py /path/to/media /path/to/output --copy
```

Show CLI help:

```bash
python organize_photos.py --help
```

## Folder Layout

Example output:

```text
output/
  2024/
    07/
      IMG_1234.jpg
  videos/
    2023/
      12/
        clip.mov
  no-date/
    scanned.png
```

## Notes

- `--copy` requires a destination directory different from the source.
- When the destination is inside the source tree, the script skips that destination during scanning to avoid reprocessing output files.
- If `hachoir` is not installed, videos are still processed but will fall back to `no-date/` unless their date can be determined another way in the future.
- Supported photo extensions: `.jpg`, `.jpeg`, `.png`, `.tiff`, `.tif`, `.heic`, `.heif`, `.bmp`, `.webp`, `.raw`, `.cr2`, `.nef`, `.arw`, `.dng`
- Supported video extensions: `.mp4`, `.mov`, `.avi`

## Tests

Run the test suite with:

```bash
python -m unittest -v
```
