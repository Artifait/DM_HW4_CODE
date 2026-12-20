#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Вспомогательный скрипт: прогоняет проверяющую программу на всех примерах
и сохраняет её вывод в виде PNG-«скриншотов терминала» в каталоге screenshots/.

Запуск (из каталога DM_HW4_CODE):
    python3 screenshots/render_shots.py
"""

import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

FONT_REGULAR = "/usr/share/fonts/TTF/DejaVuSansMono.ttf"
FONT_BOLD = "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf"
SIZE = 17
LINE_GAP = 7
PAD = 26
BAR = 40

BG = (30, 30, 46)
BAR_BG = (49, 50, 68)
FG = (205, 214, 244)
GREEN = (166, 227, 161)
RED = (243, 139, 168)
YELLOW = (249, 226, 175)
BLUE = (137, 180, 250)

SHOTS = [
    ("01_ok.png", ["python3", "check_resolution.py", "examples/ok.txt"]),
    ("02_bad_step.png", ["python3", "check_resolution.py", "examples/bad_step.txt"]),
    ("03_last_not_empty.png", ["python3", "check_resolution.py", "examples/last_not_empty.txt"]),
    ("04_ok_simple.png", ["python3", "check_resolution.py", "examples/ok_simple.txt"]),
]


def style(line):
    upper = line.upper()
    if "FAIL" in upper or "НЕКОРРЕКТЕН" in upper or "ОШИБКА" in upper:
        return RED, True
    if "ПУСТОГО ДИЗЪЮНКТА КОРРЕКТЕН" in upper or "ВЕРДИКТ: OK" in upper:
        return GREEN, True
    if "ИТОГ" in upper or "ВЕРДИКТ" in upper:
        return BLUE, True
    if "примечание" in line:
        return YELLOW, False
    return FG, False


def render(title, lines, out_path):
    fonts = {False: ImageFont.truetype(FONT_REGULAR, SIZE),
             True: ImageFont.truetype(FONT_BOLD, SIZE)}

    def font_for(line):
        return fonts[style(line)[1]]

    title_font = ImageFont.truetype(FONT_BOLD, SIZE - 1)
    widths = [title_font.getlength(title)]
    for line in lines:
        widths.append(font_for(line).getlength(line))
    width = int(max(widths)) + 2 * PAD
    height = BAR + PAD + len(lines) * (SIZE + LINE_GAP) + PAD - LINE_GAP

    image = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, 0, width, BAR], fill=BAR_BG)
    for i, color in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        x = PAD + i * 22
        draw.ellipse([x, BAR // 2 - 6, x + 12, BAR // 2 + 6], fill=color)
    draw.text((PAD + 3 * 22 + 12, BAR // 2 - SIZE // 2), title, font=title_font, fill=FG)

    y = BAR + PAD
    for line in lines:
        draw.text((PAD, y), line, font=font_for(line), fill=style(line)[0])
        y += SIZE + LINE_GAP
    image.save(out_path)
    return out_path, image.size


def main():
    made = []
    for name, cmd in SHOTS:
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        out = (proc.stdout + proc.stderr).rstrip("\n").split("\n")
        out.append(f"[код возврата: {proc.returncode}]")
        title = "artifait@arch:~/DM_HW4_CODE$ " + " ".join(cmd)
        path = os.path.join(HERE, name)
        info = render(title, out, path)
        made.append((name, proc.returncode, info[1]))
    for name, code, size in made:
        print(f"screenshots/{name}: exit={code}, {size[0]}x{size[1]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
