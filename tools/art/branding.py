"""Generate original launcher artwork and a drag-to-install DMG background."""
from math import cos, sin, tau
from pathlib import Path
from PIL import Image, ImageDraw

ART = Path(__file__).resolve().parents[2] / "packaging/artwork"
INK, EDGE, ORANGE, PAPER = "#101c24", "#375063", "#ff762e", "#ebf2ed"
badge = Image.new("RGBA", (1024, 1024))
draw = ImageDraw.Draw(badge)
draw.rounded_rectangle((24, 24, 1000, 1000), 194, fill=INK, outline=EDGE, width=22)
for i in range(4):
    draw.arc((145, 145, 879, 879), i*90+6, i*90+84, EDGE, width=23)
for i in range(48):
    angle = i*tau/48
    outer = 421 if i % 12 else 460
    inner = 394 if i % 12 else 332
    draw.line([(512 + r*cos(angle), 512 + r*sin(angle)) for r in (inner, outer)],
              fill=EDGE if i % 12 else PAPER, width=10 if i % 12 else 26)
draw.polygon([(229, 262), (794, 262), (794, 367), (445, 650), (796, 650),
              (796, 762), (229, 762), (229, 659), (577, 374), (229, 374)], fill=ORANGE)
draw.polygon([(229, 262), (630, 262), (491, 374), (229, 374)],fill=PAPER)
draw.ellipse((775, 132, 877, 234),fill=ORANGE)
for size in (16, 24, 32, 48, 64, 128, 256, 512, 1024):
    badge.resize((size, size), Image.Resampling.LANCZOS).save(ART / f"icon_{size}x{size}.png")

background = Image.new("RGB", (1200, 900), INK)
draw = ImageDraw.Draw(background)
for x in range(0, 1200, 50):
    draw.line((x, 0, x, 900), "#162933", width=2)
for y in range(0, 900, 50):
    draw.line((0, y, 1200, y), "#162933", width=2)
for x in (536, 593, 650):
    draw.line([(x-20, 382), (x+12, 416), (x-20, 450)], ORANGE, width=15, joint="curve")
background.paste(badge.resize((140, 140), Image.Resampling.LANCZOS), (530, 78),
                 badge.getchannel("A").resize((140, 140), Image.Resampling.LANCZOS))
background.save(ART / "macos-background-2x.png", dpi=(144, 144))
background.resize((600, 450), Image.Resampling.LANCZOS).save(ART / "macos-background.png", dpi=(72, 72))
