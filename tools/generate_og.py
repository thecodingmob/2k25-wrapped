#!/usr/bin/env python3
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
stats = json.loads((ROOT / "public/stats.json").read_text())
W, H = 1200, 630
img = Image.new("RGB", (W, H), "#5b00d6")
d = ImageDraw.Draw(img, "RGBA")
# Decorative circles and dots
for box, fill in [((820,-260,1420,340),(255,46,136,255)),((-220,360,260,840),(0,155,114,220)),((930,390,1280,740),(255,107,0,210))]:
    d.ellipse(box, fill=fill)
for x in range(40, W, 44):
    for y in range(36, H, 44):
        d.ellipse((x,y,x+5,y+5), fill=(255,255,255,52))
bold = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
reg = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
def font(size, path=bold): return ImageFont.truetype(path, size)
d.rounded_rectangle((64,54,430,112), radius=29, fill="white")
d.text((92,68), "2K25 WRAPPED", font=font(30), fill="#160033")
d.text((64,142), "OUR GROUP", font=font(92), fill="white")
d.text((64,238), "CHAT, WRAPPED", font=font(92), fill="white")
d.text((68,356), f"{stats['total']:,} messages  ·  {stats['members']} members  ·  {stats['activeDays']} active days", font=font(34, reg), fill=(255,255,255,235))
top = stats["top"][0]
d.rounded_rectangle((64,438,760,548), radius=28, fill="white")
d.text((96,462), f"#1  {top['name']}  ·  {top['count']:,} messages", font=font(38), fill="#160033")
d.text((68,570), "2k25-wrapped.vercel.app", font=font(28), fill=(255,255,255,230))
img.save(ROOT / "public/og.png", optimize=True)
print(ROOT / "public/og.png")
