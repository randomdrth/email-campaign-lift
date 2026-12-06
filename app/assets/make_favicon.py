"""Regenerate app/assets/favicon.png: white envelope plus an up-chevron badge on the app's blue tile.

Run: uv run python app/assets/make_favicon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

BLUE = (37, 125, 224, 255)  # same blue as the Mens email series in the charts
WHITE = (255, 255, 255, 255)
S = 512  # draw large, downsample for crisp edges
W = int(S * 0.058)  # one stroke width for every mark


def poly(d, pts, w, color):
    """Polyline with round caps and joins (PIL lines are square-ended)."""
    for a, b in zip(pts, pts[1:]):
        d.line([a, b], fill=color, width=w)
    r = w / 2
    for x, y in pts:
        d.ellipse((x - r, y - r, x + r, y + r), fill=color)


def main() -> None:
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, S - 1, S - 1), radius=S * 0.22, fill=BLUE)

    # envelope
    x0, y0, x1, y1 = S * 0.14, S * 0.33, S * 0.68, S * 0.75
    d.rounded_rectangle((x0, y0, x1, y1), radius=W * 1.1, outline=WHITE, width=W)
    inset = W * 0.9
    poly(d, [(x0 + inset, y0 + inset), ((x0 + x1) / 2, y0 + (y1 - y0) * 0.55), (x1 - inset, y0 + inset)], W, WHITE)

    # badge with up-chevron, separated from the envelope by a ring of tile color
    cx, cy, r, ring = S * 0.71, S * 0.30, S * 0.15, W * 0.9
    assert cx + r + ring < S * 0.92 and cy - r - ring > S * 0.08, "badge outside safe area"
    d.ellipse((cx - r - ring, cy - r - ring, cx + r + ring, cy + r + ring), fill=BLUE)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=WHITE)
    c = r * 0.5
    poly(d, [(cx - c, cy + c * 0.45), (cx, cy - c * 0.6), (cx + c, cy + c * 0.45)], int(W * 1.05), BLUE)

    im.resize((256, 256), Image.LANCZOS).save(Path(__file__).with_name("favicon.png"))


if __name__ == "__main__":
    main()
