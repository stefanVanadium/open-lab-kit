"""Screen image for the bench_psu render: 4.0" 480x480 UI, 30.00 V, 5.000 A, 150.0 W, CV, OUTPUT ON. Usage: python psu_ui.py out.png"""
import sys
from PIL import Image, ImageDraw, ImageFont

S = 2                               # 960 x 960 px for the 480 x 480 panel
W = 480 * S
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def f(path, size):
    return ImageFont.truetype(path, size * S)


def main(out):
    im = Image.new("RGB", (W, W), (7, 10, 16))
    d = ImageDraw.Draw(im)
    for y in range(W):                                  # slight vertical gradient
        c = int(10 + 10 * y / W)
        d.line([(0, y), (W, y)], fill=(6, c, c + 12))
    # status bar
    d.rectangle([0, 0, W, 34 * S], fill=(14, 20, 30))
    d.text((12 * S, 6 * S), "BENCH PSU", font=f(BOLD, 15), fill=(150, 165, 185))
    d.text((190 * S, 7 * S), "CH1  0-60 V / 10 A", font=f(FONT, 13), fill=(110, 125, 145))
    d.ellipse([385 * S, 11 * S, 397 * S, 23 * S], fill=(40, 200, 90))
    d.text((402 * S, 8 * S), "CAN", font=f(FONT, 13), fill=(150, 165, 185))
    d.ellipse([440 * S, 11 * S, 452 * S, 23 * S], fill=(40, 200, 90))
    d.text((454 * S, 8 * S), "PC", font=f(FONT, 13), fill=(150, 165, 185))
    # voltage
    d.text((18 * S, 46 * S), "VOLTAGE", font=f(FONT, 15), fill=(120, 140, 165))
    d.text((18 * S, 62 * S), "30.00", font=f(MONO, 94), fill=(64, 235, 120))
    d.text((395 * S, 112 * S), "V", font=f(BOLD, 54), fill=(64, 235, 120))
    d.text((300 * S, 54 * S), "SET 30.00 V", font=f(FONT, 15), fill=(120, 140, 165))
    d.line([(18 * S, 178 * S), (462 * S, 178 * S)], fill=(30, 42, 60), width=S)
    # current
    d.text((18 * S, 188 * S), "CURRENT", font=f(FONT, 15), fill=(120, 140, 165))
    d.text((18 * S, 204 * S), "5.000", font=f(MONO, 94), fill=(255, 190, 50))
    d.text((395 * S, 254 * S), "A", font=f(BOLD, 54), fill=(255, 190, 50))
    d.text((300 * S, 196 * S), "LIMIT 10.00 A", font=f(FONT, 15), fill=(120, 140, 165))
    d.line([(18 * S, 320 * S), (462 * S, 320 * S)], fill=(30, 42, 60), width=S)
    # power and mode
    d.text((18 * S, 330 * S), "POWER", font=f(FONT, 15), fill=(120, 140, 165))
    d.text((18 * S, 348 * S), "150.0", font=f(MONO, 56), fill=(235, 240, 250))
    d.text((190 * S, 372 * S), "W", font=f(BOLD, 30), fill=(235, 240, 250))
    d.rounded_rectangle([300 * S, 340 * S, 462 * S, 396 * S], radius=10 * S, fill=(18, 90, 52))
    d.text((340 * S, 346 * S), "CV", font=f(BOLD, 40), fill=(220, 255, 232))
    # small trace
    pts = [(18 + i * 4.2, 438 - 16 * (0.5 + 0.5 * ((i * 37) % 11) / 11) * 0.12 - 6 * ((i > 40) * 0)) for i in range(106)]
    d.line([(x * S, y * S) for x, y in pts], fill=(64, 235, 120), width=2)
    # output bar
    d.rounded_rectangle([18 * S, 414 * S, 462 * S, 466 * S], radius=12 * S, fill=(30, 150, 80))
    d.text((72 * S, 420 * S), "OUTPUT  ON", font=f(BOLD, 34), fill=(240, 255, 245))
    d.ellipse([34 * S, 428 * S, 52 * S, 446 * S], fill=(240, 255, 245))
    im.save(out)


if __name__ == "__main__":
    main(sys.argv[1])
