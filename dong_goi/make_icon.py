# -*- coding: utf-8 -*-
"""Tạo biểu tượng ứng dụng (BinanceScanner.ico): ô vuông bo góc chia chéo xanh/đỏ với mũi tên lên/xuống."""
import sys

from PIL import Image, ImageDraw


def draw(size):
    s = size * 4  # vẽ lớn rồi thu nhỏ cho mịn
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.22), fill=255)
    bg = Image.new("RGBA", (s, s))
    d = ImageDraw.Draw(bg)
    d.polygon([(0, 0), (s, 0), (0, s)], fill=(22, 163, 74, 255))      # xanh
    d.polygon([(s, 0), (s, s), (0, s)], fill=(220, 38, 38, 255))      # đỏ
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    w = s * 0.11
    # mũi tên lên (trái) và xuống (phải), màu trắng
    lx, rx = s * 0.36, s * 0.64
    top, bot = s * 0.18, s * 0.82
    head = s * 0.17
    d.rectangle([lx - w / 2, top + head * 0.8, lx + w / 2, bot], fill="white")
    d.polygon([(lx - head, top + head), (lx + head, top + head), (lx, top)], fill="white")
    d.rectangle([rx - w / 2, top, rx + w / 2, bot - head * 0.8], fill="white")
    d.polygon([(rx - head, bot - head), (rx + head, bot - head), (rx, bot)], fill="white")
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "BinanceScanner.ico"
    sizes = [16, 24, 32, 48, 64, 128, 256]
    draw(256).save(out, sizes=[(x, x) for x in sizes])
    draw(256).save(out.replace(".ico", ".png"))
    print("Đã tạo", out)
