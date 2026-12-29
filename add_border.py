#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path
from PIL import Image, ImageOps


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Add a uniform white border to images (files or directories)."
    )
    parser.add_argument(
        "inputs",
        nargs="+",
        type=Path,
        help="One or more input image files or directories containing images.",
    )
    parser.add_argument(
        "output",
        type=Path,
        help="Directory where output images will be saved.",
    )
    parser.add_argument(
        "border",
        type=float,
        help="Border percentage based on the shorter image edge (e.g., 5 for 5%%).",
    )
    return parser.parse_args()


VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}


def collect_image_paths(inputs):
    """Collect image file paths from a list of files and/or directories."""
    image_paths = set()

    # Collect files from inputs
    for item in inputs:
        if item.is_dir():
            for path in item.rglob("*"):
                if path.suffix.lower() in VALID_EXTENSIONS:
                    image_paths.add(path)
        elif item.is_file():
            if item.suffix.lower() in VALID_EXTENSIONS:
                image_paths.add(item)
            else:
                print(f"Warning: Skipping non-image file '{item}'")
        else:
            print(f"Warning: '{item}' not found, skipping.")

    return image_paths


def process_image(path, output, border):
    """Add a white border (percentage of the shorter edge) and save to output."""
    output.mkdir(parents=True, exist_ok=True)

    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img)
        w, h = img.size

        border_size = round(min(w, h) * (border / 100))

        bordered = ImageOps.expand(
            img,
            border=border_size,
            fill="white"
        )

        icc_profile = img.info.get("icc_profile")

        bordered.save(
            output / path.name,
            quality=95,
            subsampling=0,
            icc_profile=icc_profile
        )


def main():
    args = parse_arguments()

    image_paths = collect_image_paths(args.inputs)

    if not image_paths:
        print("Error: No valid images found to process.")
        sys.exit(1)

    for path in image_paths:
        process_image(path, args.output, args.border)

    print(f"Done: Processed {len(image_paths)} image(s) → {args.output.resolve()}")


if __name__ == "__main__":
    main()