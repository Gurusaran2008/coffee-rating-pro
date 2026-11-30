"""Generates the local SVG coffee illustrations in static/images/ (no internet needed)."""
import os

STEAM = ('<path d="M150 62c-12 16 12 26 0 44M180 56c-12 16 12 26 0 44M210 62c-12 16 12 26 0 44" '
         'stroke="#fffaf2" stroke-opacity=".6" stroke-width="5" fill="none" stroke-linecap="round"/>')

def mug(liquid):
    return (f'{STEAM}<ellipse cx="180" cy="272" rx="120" ry="16" fill="#000" opacity=".18"/>'
            f'<path d="M90 130h180v78a90 90 0 0 1-180 0z" fill="#fffaf2"/>'
            f'<ellipse cx="180" cy="130" rx="90" ry="20" fill="{liquid}"/>'
            f'<path d="M270 150h18a34 34 0 0 1 0 68h-26" fill="none" stroke="#fffaf2" stroke-width="14"/>')

def glass(liquid, foam):
    return (f'<ellipse cx="180" cy="274" rx="90" ry="12" fill="#000" opacity=".18"/>'
            f'<path d="M112 96h136l-14 164a16 16 0 0 1-16 14h-76a16 16 0 0 1-16-14z" fill="#fff" fill-opacity=".3" stroke="#fffaf2" stroke-width="4"/>'
            f'<path d="M121 150h118l-9 106a10 10 0 0 1-10 10h-80a10 10 0 0 1-10-10z" fill="{liquid}"/>'
            f'<path d="M121 118h118l-2 32h-114z" fill="{foam}"/>'
            f'<path d="M205 40l-20 140" stroke="#fffaf2" stroke-width="7" stroke-linecap="round"/>')

ITEMS = {
    "ethiopian-yirgacheffe": ("#e4b27a", "#a8672f", mug("#7a4526")),
    "sumatra-mandheling":    ("#8a5a3c", "#3b2218", mug("#2b160d")),
    "cold-brew-nitro":       ("#6b7f86", "#26343a", glass("#20120b", "#e9d3b3")),
    "vanilla-latte":         ("#f1d9b0", "#c79a63", mug("#e0b887")),
    "mexican-chiapas":       ("#c4814a", "#6a3a1d", mug("#5a301a")),
    "cold-brew":             ("#b79a7d", "#5b4130", glass("#2d1a10", "#4a2f1f")),
    "pava-ator":             ("#d8a55f", "#7b4a2a", mug("#8d5a33")),
}

os.makedirs("static/images", exist_ok=True)
for name, (c1, c2, art) in ITEMS.items():
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 360 300"><defs>'
           f'<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/>'
           f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
           f'<rect width="360" height="300" fill="url(#g)"/>{art}</svg>')
    with open(f"static/images/{name}.svg", "w", encoding="utf-8") as f:
        f.write(svg)
print("Generated", len(ITEMS), "images")
