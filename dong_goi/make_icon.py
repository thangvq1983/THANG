# -*- coding: utf-8 -*-
"""Tạo biểu tượng Coin Nóng: ô vuông bo góc nền chuyển màu vàng -> đỏ cam, tia sét trắng.
Dùng:  python3 make_icon.py <ra.ico> [ra.png]"""
import sys

from PIL import Image, ImageDraw


def draw(size):
    s = size * 4
    grad = Image.new("RGBA", (s, s))
    px = grad.load()
    a, b = (252, 196, 25), (240, 68, 56)
    for y in range(s):
        for x in range(s):
            t = (x + y) / (2 * s - 2)
            px[x, y] = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.24), fill=255)
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    img.paste(grad, (0, 0), mask)
    pts = [(0.58, 0.10), (0.24, 0.56), (0.47, 0.56), (0.40, 0.90), (0.77, 0.42), (0.53, 0.42), (0.62, 0.10)]
    ImageDraw.Draw(img).polygon([(x * s, y * s) for x, y in pts], fill=(255, 255, 255, 255))
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1]
    big = draw(256)
    big.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    if len(sys.argv) > 2:
        draw(128).save(sys.argv[2])
    print(out)
