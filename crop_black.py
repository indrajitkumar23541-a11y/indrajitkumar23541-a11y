"""Dark border trimming utility script.

Trims dark/black letterbox margins from images using luminance thresholding.
Includes CLI argument support, Windows-safe file handles, and proper module guards.
"""

import sys
from pathlib import Path
from PIL import Image, UnidentifiedImageError


def trim_dark_borders(im: Image.Image, threshold: int = 15) -> Image.Image:
    """Trim dark borders from an image.

    Args:
        im: PIL Image object.
        threshold: Luminance value (0-255) below which pixels are treated as black.

    Returns:
        Cropped PIL Image object, or original image if no crop bbox is found.
    """
    if not 0 <= threshold <= 255:
        raise ValueError(f"threshold must be between 0 and 255, got {threshold}")
    if im.width == 0 or im.height == 0:
        return im

    # Composite transparent pixels onto black so transparent margins are treated as dark borders.
    has_alpha = im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info
    if has_alpha:
        rgba = im.convert("RGBA")
        black_bg = Image.new("RGBA", rgba.size, (0, 0, 0, 255))
        gray = Image.alpha_composite(black_bg, rgba).convert("L")
    else:
        gray = im.convert("L")

    # Create binary mask where pixels > threshold are white (255), else black (0)
    mask = gray.point(lambda p: 255 if p > threshold else 0)
    bbox = mask.getbbox()
    if bbox:
        return im.crop(bbox)
    return im


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] in ("-h", "--help"):
        print("Usage: python crop_black.py [image_path] [threshold] [output_path]")
        print("Trims pure black/dark borders from the target image.")
        return 0

    script_dir = Path(__file__).resolve().parent

    # Optional CLI arguments: python crop_black.py [image_path] [threshold] [output_path]
    target_path = Path(sys.argv[1]) if len(sys.argv) > 1 else script_dir / "assets" / "banner2.png"

    threshold = 15
    if len(sys.argv) > 2:
        try:
            threshold = int(sys.argv[2])
        except ValueError:
            print(f"Error: threshold must be an integer (0-255), got '{sys.argv[2]}'", file=sys.stderr)
            return 1
        if not 0 <= threshold <= 255:
            print(f"Error: threshold must be between 0 and 255, got {threshold}", file=sys.stderr)
            return 1

    if not target_path.exists():
        print(f"Error: Image file not found: {target_path}", file=sys.stderr)
        return 1

    output_path = Path(sys.argv[3]) if len(sys.argv) > 3 else target_path

    print(f"Opening image: {target_path}")
    try:
        with Image.open(target_path) as img:
            img_loaded = img.copy()  # Release file descriptor for safe overwriting
            print(f"Original size: {img_loaded.size}")
            print(f"Trimming dark borders (threshold={threshold})...")
            cropped = trim_dark_borders(img_loaded, threshold=threshold)
            print(f"Cropped size: {cropped.size}")

            output_path.parent.mkdir(parents=True, exist_ok=True)
            cropped.save(output_path)
            print(f"Image successfully cropped and saved to: {output_path}")
    except (UnidentifiedImageError, OSError, ValueError) as err:
        print(f"Error processing image: {err}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
