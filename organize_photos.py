#!/usr/bin/env python3
"""
Photo organizer: moves photos into YYYY/MM folders based on EXIF date.
Video files are moved into videos/YYYY/MM folders based on container metadata date.
Photos/videos without metadata date go into a 'no-date' folder.
"""

import sys
import shutil
import argparse
from pathlib import Path

try:
    from PIL import Image
    from PIL.ExifTags import TAGS
except ImportError:
    print("Error: Pillow is required. Install with: pip install Pillow")
    sys.exit(1)

try:
    from hachoir.parser import createParser
    from hachoir.metadata import extractMetadata
    HACHOIR_AVAILABLE = True
except ImportError:
    HACHOIR_AVAILABLE = False

PHOTO_EXTENSIONS = {".jpg", ".jpeg", ".png", ".tiff", ".tif", ".heic", ".heif", ".bmp", ".webp", ".raw", ".cr2", ".nef", ".arw", ".dng"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi"}

EXIF_DATE_TAGS = [
    "DateTimeOriginal",   # When the photo was taken (preferred)
    "DateTimeDigitized",  # When digitized
    "DateTime",           # File change date (fallback)
]


def is_subpath(path: Path, parent: Path) -> bool:
    """Return True if path is inside parent or equal to it."""
    try:
        path.relative_to(parent)
        return True
    except ValueError:
        return False


def get_exif_date(image_path: Path) -> tuple[int, int] | None:
    """Extract (year, month) from EXIF data. Returns None if not available."""
    try:
        with Image.open(image_path) as img:
            exif_data = img._getexif()
            if not exif_data:
                return None

            tag_map = {TAGS.get(tag, tag): value for tag, value in exif_data.items()}

            for tag_name in EXIF_DATE_TAGS:
                date_str = tag_map.get(tag_name)
                if date_str:
                    # EXIF date format: "YYYY:MM:DD HH:MM:SS"
                    parts = str(date_str).split(":")
                    if len(parts) >= 2:
                        year = int(parts[0])
                        month = int(parts[1])
                        if 1900 <= year <= 2100 and 1 <= month <= 12:
                            return (year, month)
    except Exception:
        pass
    return None


def get_destination(source: Path, dest_root: Path, year: int, month: int) -> Path:
    return dest_root / f"{year:04d}" / f"{month:02d}" / source.name


def get_video_destination(source: Path, dest_root: Path, year: int, month: int) -> Path:
    return dest_root / "videos" / f"{year:04d}" / f"{month:02d}" / source.name


def get_video_date(file_path: Path) -> tuple[int, int] | None:
    """Extract (year, month) from video container metadata. Returns None if not available."""
    if HACHOIR_AVAILABLE:
        try:
            parser = createParser(str(file_path))
            if parser:
                with parser:
                    metadata = extractMetadata(parser)
                if metadata and metadata.has("creation_date"):
                    dt = metadata.get("creation_date")
                    if 1900 <= dt.year <= 2100 and 1 <= dt.month <= 12:
                        return (dt.year, dt.month)
        except Exception:
            pass
    return None


def find_unique_path(path: Path) -> Path:
    """If path exists, append _2, _3, etc. to the stem until unique."""
    if not path.exists():
        return path
    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 2
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def organize_photos(source_dir: Path, dest_dir: Path, dry_run: bool = False, copy: bool = False):
    moved = 0
    skipped = 0
    no_date = 0
    errors = 0

    action = "Copy" if copy else "Move"

    if copy and source_dir == dest_dir:
        print("Error: --copy with an in-place destination would reprocess copied files.")
        print("Provide a separate destination directory when using --copy.")
        return

    media_files = []
    for f in source_dir.rglob("*"):
        if not f.is_file():
            continue
        if f.suffix.lower() not in PHOTO_EXTENSIONS.union(VIDEO_EXTENSIONS):
            continue
        if dest_dir != source_dir and is_subpath(f, dest_dir):
            continue
        media_files.append(f)

    if not media_files:
        print("No supported media files found.")
        return

    if any(f.suffix.lower() in VIDEO_EXTENSIONS for f in media_files) and not HACHOIR_AVAILABLE:
        print("Warning: hachoir is not installed, so video creation dates cannot be read.")
        print("Install with: pip install hachoir")
        print("")

    print(f"Found {len(media_files)} media file(s). Processing...\n")

    for photo in media_files:
        if photo.suffix.lower() in VIDEO_EXTENSIONS:
            date = get_video_date(photo)
            if date:
                year, month = date
                dest = get_video_destination(photo, dest_dir, year, month)
            else:
                dest = dest_dir / "no-date" / photo.name
        else:
            date = get_exif_date(photo)

            if date:
                year, month = date
                dest = get_destination(photo, dest_dir, year, month)
            else:
                dest = dest_dir / "no-date" / photo.name

        # Skip if already in correct location
        if photo.resolve() == dest.resolve():
            skipped += 1
            continue

        if date is None:
            no_date += 1

        dest = find_unique_path(dest)

        print(f"{'[DRY RUN] ' if dry_run else ''}{action}: {photo} -> {dest}")

        if not dry_run:
            try:
                dest.parent.mkdir(parents=True, exist_ok=True)
                if copy:
                    shutil.copy2(photo, dest)
                else:
                    shutil.move(str(photo), dest)
                moved += 1
            except Exception as e:
                print(f"  ERROR: {e}")
                errors += 1
        else:
            moved += 1

    print(f"\nDone.")
    print(f"  {'Would process' if dry_run else 'Processed'}: {moved}")
    print(f"  No metadata date (-> no-date/): {no_date}")
    print(f"  Skipped (already in place): {skipped}")
    if errors:
        print(f"  Errors: {errors}")


def main():
    parser = argparse.ArgumentParser(
        description="Organize photos into YYYY/MM folders using EXIF date and videos into videos/YYYY/MM."
    )
    parser.add_argument("source", help="Source directory containing photos and videos")
    parser.add_argument(
        "dest",
        nargs="?",
        help="Destination directory (default: same as source)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without moving files",
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy files instead of moving them",
    )
    args = parser.parse_args()

    source_dir = Path(args.source).resolve()
    dest_dir = Path(args.dest).resolve() if args.dest else source_dir

    if not source_dir.is_dir():
        print(f"Error: source '{source_dir}' is not a directory.")
        sys.exit(1)

    organize_photos(source_dir, dest_dir, dry_run=args.dry_run, copy=args.copy)


if __name__ == "__main__":
    main()
