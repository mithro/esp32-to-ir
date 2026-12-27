#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Draw the wiring of infrared receivers and senders to an ESP32-C3 SuperMini.

SPDX-License-Identifier: Apache-2.0

    uv run scripts/draw_wiring.py

Writes docs/images/wiring.svg, the 1838 receiver board, and docs/images/wiring-jack.svg,
a receiver and a sender on 3.5 mm plugs. The output is the same every time; CI checks that
it matches what is committed.

The boards are drawn here, to one scale, from above, chip side up. The SuperMini is the
one in esp32-to-uart's drawings; the receiver board was measured off a photograph of a
real one, taking its pins to be 2.54 mm apart. The plugs are larger than life, so that
there is room for the names of their contacts. Warnings and explanations belong in the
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
JACK_TITLE = "3.5 mm infrared receiver and sender to ESP32-C3 SuperMini"
# (plug contact, SuperMini pad, wire colour, fill, text on it, wording, resistor in the wire)
JACK_WIRES = [
    ("both sleeves", "G", "purple", "#7d3cb5", "#fff", "sleeves  \u2014  G", ""),
    ("receiver's ring", "3.3", "grey", "#8d939b", "#fff", "receiver ring  \u2190  3.3", "330 \u03a9"),
    ("receiver's tip", "4", "white", "#ffffff", "#111", "receiver tip  \u2192  4 (GPIO4)", ""),
    ("sender's tip", "3", "blue", "#2f6fd0", "#fff", "sender tip  \u2190  3 (GPIO3)", "100 \u03a9"),
]
# The SuperMini with its USB-C at the top, chip side up: pads from the top down.
LEFT = ["5", "6", "7", "8", "9", "10", "20", "21"]
RIGHT = ["5V", "G", "3.3", "4", "3", "2", "1", "0"]
ESP_L, ESP_W, ESP_ROWS, ESP_FIRST = 22.52, 18.0, 15.24, 1.74
IR_W, IR_H = 18.5, 15.2
PLUG_W, GOLD = 100.0, "#e8c25a"  # px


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


def draw_plug(v: Svg, ox: float, top: float, contacts: list[tuple[str, float, float]], tag: str, name: str) -> None:
    """A 3.5 mm plug pointing down, its cable and what is on the other end of it. Contacts are
    (name, where it ends, where its name stands), from the top down."""
    mid = ox + PLUG_W / 2
    head = top - 185
    v.path([(mid, head + 40), (mid, top - 90)], INK, 16)
    v.rect(mid, head + 54, 92, 32, "#fff", INK, 2, 3)
    v.text(mid + 49, head + 77, tag, 20, 700, INK, "middle")
    if name == "receiver":
        v.circle(mid, head, 44, "#4a1526", "#0b0d12", 2.5)
        v.circle(mid, head, 30, "#6b2338", "none", 0)
    else:
        v.circle(mid, head, 44, "#3a3d45", "#0b0d12", 2.5)
        v.rect(mid - 23, head - 25, 46, 46, "#8f8a66", "#0b0d12", 2)
        v.rect(mid - 8, head - 12, 16, 33, "#17181d", "#0b0d12", 1.5, 8)
    v.text(mid + 58, head + 8, name, 24, 700)
    v.rect(mid - 22, top - 100, 44, 30, "#17181d", "#0b0d12", 2, 4)
    v.rect(mid - 62, top - 74, 124, 74, "#17181d", "#0b0d12", 2.5, 8)
    for i, (contact, end, y) in enumerate(contacts):
        last = i == len(contacts) - 1
        v.rect(ox, top, PLUG_W, end - top, GOLD, "#0b0d12", 2, 16 if last else 0)
        if last:                                 # only the end of the tip is round
            v.rect(ox, top, PLUG_W, 20, GOLD, "none", 0)
            v.path([(ox, top + 20), (ox, top), (ox + PLUG_W, top), (ox + PLUG_W, top + 20)], "#0b0d12", 2)
        else:
            v.rect(ox, end, PLUG_W, 6, "#17181d", "#0b0d12", 2)
        v.text(mid, y + 6.5, contact, 19, 700, INK, "middle")
        top = end + 6


def plate(v: Svg, x: float, y: float, w: float, colour: str, fill: str, ink: str, words: str) -> None:
    """The label on a wire."""
    v.rect(x, y - 20, w, 40, "#fff", INK, 2.2, 7)
    v.rect(x + 1.5, y - 18.5, 80, 37, fill, "none", 0, 6)
    v.text(x + 41, y + 7, colour, 20, 700, ink, "middle")
    v.text(x + 94, y + 7.5, words, 20, 600)


def save(v: Svg, name: str, w: float, h: float, title: str, wires: str) -> None:
    label = title + ": " + wires
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" font-family="Inter, Helvetica, Arial, sans-serif" '
           f'role="img" aria-label="{escape(label)}"><title>{escape(title)}</title><rect width="{w:.0f}" height="{h:.0f}" fill="#fff"/>\n' + "\n".join(v.o) + "\n</svg>\n")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"wrote docs/images/{name}")


def draw_board() -> None:
    v = Svg()
    v.text(60, 62, TITLE, 36, 700)
    ex, ey, width = 60.0, 140.0, 270.0
    column = ex + ESP_W * S + 50                 # the labels stand in one column
    ix = column + width + 50 + 5.6 * S
    # Both boards list the three signals in the same order and at the same distance, so the
    # wires run straight across.
    iy = ey + (ESP_FIRST + PITCH - 5.2) * S
    pads = draw_esp(v, ex, ey, {w[1] for w in WIRES})
    ends = draw_receiver(v, ix, iy)
    for pin, pad, _, fill, *_ in WIRES:
        v.wire([pads[pad], ends[pin]], fill)
    for pin, pad, colour, fill, ink, words in WIRES:
        plate(v, column, ends[pin][1], width, colour, fill, ink, words)
        v.circle(*pads[pad], 14, fill, INK, 2.2)
        v.circle(*ends[pin], 14, fill, INK, 2.2)
    save(v, "wiring.svg", ix + IR_W * S + 60, ey + ESP_L * S + 50, TITLE,
         "; ".join(f"{c} wire, {p} to {d}" for p, d, c, *_ in WIRES))


def draw_jack() -> None:
    v = Svg()
    v.text(60, 62, JACK_TITLE, 36, 700)
    ex, ey, width = 60.0, 304.4, 366.0
    column = ex + ESP_W * S + 50                 # the labels stand in one column, the resistors in the next
    parts = column + width + 30
    rx, sx = parts + 90 + 50, parts + 90 + 50 + PLUG_W + 130
    pads = draw_esp(v, ex, ey, {w[1] for w in JACK_WIRES})
    ground, ring, tip, send = (pads[w[1]][1] for w in JACK_WIRES)
    # The contacts stand at the height of their pads, so the wires run straight across: the
    # ground on to the second plug, and the sender's under the end of the first.
    top = ground - 58
    half = PITCH * S / 2
    draw_plug(v, rx, top, [("sleeve", ground + half - 3, ground), ("ring", ring + half - 3, ring), ("tip", tip + 30, tip)], "IR IN", "receiver")
    draw_plug(v, sx, top, [("sleeve", send - 32, ground), ("tip", send + 52, send)], "IR OUT", "sender")
    ends = {"G": rx, "3.3": rx, "4": rx, "3": sx}
    for _, pad, _, fill, *_ in JACK_WIRES:
        v.wire([pads[pad], (ends[pad], pads[pad][1])], fill)
    fill = JACK_WIRES[0][3]
    v.wire([(rx + PLUG_W, ground), (sx, ground)], fill)
    for x in (rx + PLUG_W, sx):
        v.circle(x, ground, 14, fill, INK, 2.2)
    for _, pad, colour, fill, ink, words, ohms in JACK_WIRES:
        x, y = pads[pad]
        plate(v, column, y, width, colour, fill, ink, words)
        if ohms:
            v.rect(parts, y - 17, 90, 34, "#ead9b0", INK, 2.2, 12)
            v.text(parts + 45, y + 7, ohms, 20, 700, INK, "middle")
        v.circle(x, y, 14, fill, INK, 2.2)
        v.circle(ends[pad], y, 14, fill, INK, 2.2)
    save(v, "wiring-jack.svg", sx + PLUG_W + 140, ey + ESP_L * S + 50, JACK_TITLE,
         "; ".join(f"{c} wire, {p} to {d}" + (f" through {r}" if r else "") for p, d, c, *_, r in JACK_WIRES))


def main() -> None:
    draw_board()
    draw_jack()


if __name__ == "__main__":
    main()
