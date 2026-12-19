"""Image trimming utility script.

Trims uniform border colors from images while safely handling file descriptors,
cross-platform path resolution, and RGBA/RGB image modes.
"""

import sys
from pathlib import Path
from PIL import Image, ImageChops, UnidentifiedImageError


def trim(im: Image.Image, fuzz: int = 10) -> Image.Image:
    """Trim uniform border colors from an image based on top-left pixel color.

    Args:
        im: PIL Image object.
        fuzz: Color difference tolerance threshold (0-255).

    Returns:
        Cropped PIL Image object, or original image if no crop bbox is found.
    """
    if not 0 <= fuzz <= 255:
        raise ValueError(f"fuzz must be between 0 and 255, got {fuzz}")
    if im.width == 0 or im.height == 0:
        return im

    has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    if has_alpha:
        work = im.convert("RGBA")
        bg_color = work.getpixel((0, 0))
        if bg_color[3] == 0:
            # Fully transparent top-left border: treat any transparent pixel as background.
            max_diff = work.getchannel("A")
        else:
            diff = ImageChops.difference(work, Image.new("RGBA", work.size, bg_color))
            bands = diff.split()
            max_diff = bands[0]
            for band in bands[1:]:
                max_diff = ImageChops.lighter(max_diff, band)
    elif im.mode == "L":
        bg_color = im.getpixel((0, 0))
        max_diff = ImageChops.difference(im, Image.new("L", im.size, bg_color))
    else:
        work = im if im.mode == "RGB" else im.convert("RGB")
        bg_color = work.getpixel((0, 0))
        diff = ImageChops.difference(work, Image.new("RGB", work.size, bg_color))
        bands = diff.split()
        max_diff = bands[0]
        for band in bands[1:]:
            max_diff = ImageChops.lighter(max_diff, band)

    mask = max_diff.point(lambda p: 255 if p > fuzz else 0)
    bbox = mask.getbbox()
    if bbox:
        return im.crop(bbox)
    return im


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python crop.py [input_image_path] [output_image_path]")
        print("Trims uniform border colors from the target image.")
        return 0

    script_dir = Path(__file__).resolve().parent

    # Determine input path: explicit CLI argument (CWD-relative) > default assets
    if len(sys.argv) > 1:
        target_path = Path(sys.argv[1])
    else:
        candidate_paths = [
            script_dir / "assets" / "banner2.png",
            script_dir / "assets" / "banner.png",
        ]
        target_path = next((p for p in candidate_paths if p.exists()), candidate_paths[0])

    if not target_path.exists():
        print(f"Error: Target image file not found: {target_path}", file=sys.stderr)
        return 1

    output_path = Path(sys.argv[2]) if len(sys.argv) > 2 else target_path

    print(f"Opening image from: {target_path}")
    try:
        with Image.open(target_path) as img:
            img_loaded = img.copy()  # Ensure full image data loaded and handle closed
            orig_size = img_loaded.size
            print(f"Original size: {orig_size}")

            print("Trimming image...")
            cropped = trim(img_loaded)
            print(f"Cropped size: {cropped.size}")

            # Save to target destination (safe from Windows file-lock)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            cropped.save(output_path)
            print(f"Image successfully cropped and saved to: {output_path}")
    except (UnidentifiedImageError, OSError, ValueError) as err:
        print(f"Error processing image: {err}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
