#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Draw the wiring of an 1838 infrared receiver board to an ESP32-C3 SuperMini.

SPDX-License-Identifier: Apache-2.0

    uv run scripts/draw_wiring.py

Writes docs/images/wiring.svg. The output is the same every time; CI checks that it
matches what is committed.

Both boards are drawn here, to one scale, from above, chip side up. The SuperMini is the
one in esp32-to-uart's drawings; the receiver board was measured off a photograph of a
real one, taking its pins to be 2.54 mm apart. Warnings and explanations belong in the
docs, not in here.
"""
from __future__ import annotations

import pathlib
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent / "docs" / "images"
S = 20.0  # px per mm
PITCH = 2.54
INK, OFF = "#1a1a2e", "#9aa0a6"
TITLE = "1838 infrared receiver to ESP32-C3 SuperMini"
# (receiver pin, SuperMini pad, wire colour, fill, text on it, wording)
WIRES = [
    ("G", "G", "purple", "#7d3cb5", "#fff", "G  \u2014  G"),
    ("R", "3.3", "grey", "#8d939b", "#fff", "R  \u2190  3.3"),
    ("Y", "4", "white", "#ffffff", "#111", "Y  \u2192  4 (GPIO4)"),
]
# The SuperMini with its USB-C at the top, chip side up: pads from the top down.
LEFT = ["5", "6", "7", "8", "9", "10", "20", "21"]
RIGHT = ["5V", "G", "3.3", "4", "3", "2", "1", "0"]
ESP_L, ESP_W, ESP_ROWS, ESP_FIRST = 22.52, 18.0, 15.24, 1.74
IR_W, IR_H = 18.5, 15.2


class Svg:
    def __init__(self) -> None:
        self.o: list[str] = []

    def rect(self, x, y, w, h, fill="none", stroke=INK, sw=2.0, rx=0.0, dash=""):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.1f}"{d}/>')

    def circle(self, x, y, r, fill="none", stroke=INK, sw=2.0):
        self.o.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw:.1f}"/>')

    def text(self, x, y, s, size=24.0, weight=400, fill=INK, anchor="start"):
        self.o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size:.0f}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(s)}</text>')

    def path(self, pts, stroke, sw):
        d = "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
        self.o.append(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw:.1f}" stroke-linejoin="round" stroke-linecap="round"/>')

    def wire(self, pts, fill):
        self.path(pts, "#fff", 19)
        self.path(pts, INK, 12)
        self.path(pts, fill, 8.4)


def draw_esp(v: Svg, ox: float, oy: float, used: set[str]) -> dict[str, tuple[float, float]]:
    v.rect(ox, oy, ESP_W * S, ESP_L * S, "#1f2430", "#0b0d12", 2.5, 8)
    v.rect(ox + (ESP_W - 9) / 2 * S, oy - 1.5 * S, 9 * S, 7.4 * S, "#b9bdc5", "#0b0d12", 1.5, 10)
    v.text(ox + ESP_W / 2 * S, oy + 3.0 * S, "USB-C", 20, 600, INK, "middle")
    v.rect(ox + 6 * S, oy + 9.5 * S, 6 * S, 6 * S, "#30384a", "#0b0d12", 1.5, 3)
    v.text(ox + 9 * S, oy + 12.4 * S, "ESP32", 19, 600, "#fff", "middle")
    v.text(ox + 9 * S, oy + 13.9 * S, "C3", 19, 600, "#fff", "middle")
    v.rect(ox + 5.5 * S, oy + (ESP_L - 3.2) * S, 7 * S, 2.6 * S, "none", OFF, 1.5, 2, "5 4")
    v.text(ox + 9 * S, oy + (ESP_L - 1.6) * S, "antenna", 16, 400, OFF, "middle")
    pads = {}
    for names, x, side in ((LEFT, (ESP_W - ESP_ROWS) / 2, 1), (RIGHT, ESP_W - (ESP_W - ESP_ROWS) / 2, -1)):
        for i, name in enumerate(names):
            px, py = ox + x * S, oy + (ESP_FIRST + i * PITCH) * S
            pads[name] = (px, py)
            on = name in used and side < 0
            v.circle(px, py, 13, "#e8c25a" if on else OFF, "#0b0d12", 1.5)
            v.circle(px, py, 6, "#fff", "#0b0d12", 1)
            v.text(px + side * 21, py + 7, name, 20, 700, "#fff" if on else OFF, "start" if side > 0 else "end")
    return pads


def draw_receiver(v: Svg, ox: float, oy: float) -> dict[str, tuple[float, float]]:
    """The board with its three pins to the left. Returns the pins' ends."""
    v.rect(ox, oy, IR_W * S, IR_H * S, "#17181d", "#0b0d12", 2.5, 4)
    for y in (2.9, IR_H - 2.4):
        v.circle(ox + 16.1 * S, oy + y * S, 1.1 * S, "#fff", "#0b0d12", 1.5)
    for x, label, fill, ink in ((4.7, "102", "#26262e", "#fff"), (9.7, "LED", "#f3ead2", INK)):
        v.rect(ox + x * S, oy + 1.0 * S, 4 * S, 2.3 * S, "none", "#d8dade", 2, 1)
        v.rect(ox + (x + 0.6) * S, oy + 1.4 * S, 2.8 * S, 1.5 * S, fill, "#b9bdc5", 1.5, 2)
        v.text(ox + (x + 2) * S, oy + 2.5 * S, label, 15, 600, ink, "middle")
    ends = {}
    for i, name in enumerate("GRY"):
        y = oy + (5.2 + i * PITCH) * S
        v.rect(ox - 5.6 * S, y - 5, 7.4 * S, 10, "#c9ced6", "#0b0d12", 1.5, 1)
        v.rect(ox + 0.8 * S, y - 1.2 * S, 2.3 * S, 2.4 * S, "#2a2c34", "#0b0d12", 1.5, 3)
        v.text(ox + 4.6 * S, y + 9, name, 26, 700, "#fff", "middle")
        ends[name] = (ox - 5.0 * S, y)
        for x in (6.9, 13.5):                    # the empty holes on either side of the receiver
            if name == "Y":
                v.rect(ox + (x - 0.95) * S, y - 0.95 * S, 1.9 * S, 1.9 * S, "#c9ced6", "#0b0d12", 1.2)
            else:
                v.circle(ox + x * S, y, 0.95 * S, "#c9ced6", "#0b0d12", 1.2)
            v.circle(ox + x * S, y, 0.45 * S, "#17181d", "#0b0d12", 1)
    top = oy + 4.6 * S
    v.o.append(f'<path d="M{ox + 11.7 * S:.1f} {top + 1.0 * S:.1f} a{2.1 * S:.1f} {2.1 * S:.1f} 0 0 1 0 {4.4 * S:.1f} z" fill="#0b0d12" stroke="#c9ced6" stroke-width="5"/>')
    v.rect(ox + 8.5 * S, top, 3.4 * S, 6.4 * S, "#b9bdc5", "#0b0d12", 1.5, 4)
    v.o.append(f'<text transform="translate({ox + 10.2 * S + 8:.1f} {top + 3.2 * S:.1f}) rotate(-90)" font-size="24" font-weight="700" fill="{INK}" text-anchor="middle">1838</text>')
    return ends


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    v = Svg()
    v.text(60, 62, TITLE, 36, 700)
    ex, ey, plate = 60.0, 140.0, 270.0
    column = ex + ESP_W * S + 50                 # the labels stand in one column
    ix = column + plate + 50 + 5.6 * S
    # Both boards list the three signals in the same order and at the same distance, so the
    # wires run straight across.
    iy = ey + (ESP_FIRST + PITCH - 5.2) * S
    pads = draw_esp(v, ex, ey, {w[1] for w in WIRES})
    ends = draw_receiver(v, ix, iy)
    for pin, pad, _, fill, *_ in WIRES:
        v.wire([pads[pad], ends[pin]], fill)
    for pin, pad, colour, fill, ink, words in WIRES:
        y = ends[pin][1]
        v.rect(column, y - 20, plate, 40, "#fff", INK, 2.2, 7)
        v.rect(column + 1.5, y - 18.5, 80, 37, fill, "none", 0, 6)
        v.text(column + 41, y + 7, colour, 20, 700, ink, "middle")
        v.text(column + 94, y + 7.5, words, 20, 600)
        v.circle(*pads[pad], 14, fill, INK, 2.2)
        v.circle(*ends[pin], 14, fill, INK, 2.2)
    w, h = ix + IR_W * S + 60, ey + ESP_L * S + 50
    label = TITLE + ": " + "; ".join(f"{c} wire, {p} to {d}" for p, d, c, *_ in WIRES)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" font-family="Inter, Helvetica, Arial, sans-serif" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(TITLE)}</title><rect width="{w:.0f}" height="{h:.0f}" fill="#fff"/>\n' + "\n".join(v.o) + "\n</svg>\n")
    (OUT / "wiring.svg").write_text(svg, encoding="utf-8")
    print("wrote docs/images/wiring.svg")


if __name__ == "__main__":
    main()
