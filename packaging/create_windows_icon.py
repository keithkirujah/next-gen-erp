"""Render the official NextGen ERP SVG mark into a Windows multi-size ICO."""
from pathlib import Path
import sys

from PIL import Image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "assets" / "nextgen-erp-mark.svg"
OUTPUT = ROOT / "assets" / "nextgen-erp.ico"

def main():
    if not SOURCE.is_file():
        raise SystemExit(f"Missing official brand mark: {SOURCE}")
    renderer = QSvgRenderer(str(SOURCE))
    if not renderer.isValid():
        raise SystemExit(f"Could not render official brand mark: {SOURCE}")
    image = QImage(1024, 1024, QImage.Format.Format_ARGB32)
    image.fill(Qt.GlobalColor.transparent)
    painter = QPainter(image)
    renderer.render(painter)
    painter.end()
    rgba = image.convertToFormat(QImage.Format.Format_RGBA8888)
    # PySide6 exposes bits() as a memoryview on current releases.
    # bytes() copies the complete pixel buffer without the obsolete setsize() API.
    pixel_bytes = bytes(rgba.bits())
    base = Image.frombytes("RGBA", (rgba.width(), rgba.height()), pixel_bytes)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    base.save(OUTPUT, format="ICO", sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])
    check = Image.open(OUTPUT)
    if check.format != "ICO":
        raise SystemExit("Generated Windows icon failed validation.")
    print(f"Created official Windows icon: {OUTPUT}")

if __name__ == "__main__":
    main()
