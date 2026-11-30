"""Crop UI screenshots to the fragments used in the explanatory note.

Full-width screenshots at 16 cm width make the interface text unreadable, so every
figure keeps only the meaningful region.  Run from the repository root:

    python docs/prepare_screenshots.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

SOURCE = Path(__file__).resolve().parent / "screenshots"
TARGET = Path(__file__).resolve().parent / "images"

CROPS = {
    "01-catalog.png": ("fig-landing.png", (90, 90, 1140, 810)),
    "01b-catalog-grid.png": ("fig-catalog.png", (140, 90, 1300, 520)),
    "02-workspace-guest.png": ("fig-workspace.png", (150, 350, 1290, 1000)),
    "03-login.png": ("fig-login.png", (470, 100, 970, 620)),
    "04-workspace-proved.png": ("fig-proved.png", (610, 0, 1410, 720)),
    "05-autoproof.png": ("fig-autoproof.png", (610, 0, 1410, 640)),
    "06-attempts.png": ("fig-attempts.png", (140, 120, 1300, 430)),
}


def main() -> None:
    TARGET.mkdir(parents=True, exist_ok=True)
    for source_name, (target_name, box) in CROPS.items():
        image = Image.open(SOURCE / source_name)
        cropped = image.crop(box)
        cropped.save(TARGET / target_name, dpi=(200, 200))
        print(f"{source_name} -> {target_name} {cropped.size}")


if __name__ == "__main__":
    main()
