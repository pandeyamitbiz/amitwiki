"""Draws each app's launcher icon: one flat shape on a flat colour, in the app's own palette.
  pip install pillow && python flutter/tool/make_icons.py"""
import pathlib

from PIL import Image, ImageDraw

APPS = pathlib.Path(__file__).resolve().parents[1] / "apps"
TERRACOTTA, NAVY, FOREST, SAFFRON, WHITE = "#C4572E", "#14233C", "#2F6B4F", "#E39A2D", "#FAF7F2"
N = 768  # drawn large, then scaled down


def long_weekends(d):  # a calendar page with a run of days off
    d.rounded_rectangle((174, 194, 594, 594), 40, fill=WHITE)
    d.rounded_rectangle((174, 194, 594, 294), 40, fill=SAFFRON)
    d.rectangle((174, 254, 594, 294), fill=SAFFRON)
    d.rounded_rectangle((224, 384, 544, 484), 50, fill=FOREST)


def meeting_time(d):  # a clock
    d.ellipse((174, 174, 594, 594), fill=WHITE)
    d.line((384, 384, 384, 254), fill=NAVY, width=40)
    d.line((384, 384, 484, 444), fill=TERRACOTTA, width=40)
    d.ellipse((354, 354, 414, 414), fill=NAVY)


def golden_hour(d):  # the sun on the horizon
    d.pieslice((214, 254, 554, 594), 180, 360, fill=WHITE)
    d.rounded_rectangle((144, 444, 624, 484), 20, fill=TERRACOTTA)
    d.rounded_rectangle((224, 524, 544, 564), 20, fill=TERRACOTTA)


def moon_calendar(d):  # a crescent
    d.ellipse((194, 194, 574, 574), fill=WHITE)
    d.ellipse((294, 154, 654, 514), fill=NAVY)


def work_days(d):  # five days, one of them ticked off as a holiday
    for i in range(5):
        x = 154 + i * 96
        d.rounded_rectangle((x, 264, x + 76, 504), 20, fill=WHITE if i != 4 else FOREST)


def print_size(d):  # a sheet with a folded corner
    d.polygon([(234, 154), (454, 154), (554, 254), (554, 614), (234, 614)], fill=WHITE)
    d.polygon([(454, 154), (554, 254), (454, 254)], fill=TERRACOTTA)


ICONS = {long_weekends: FOREST, meeting_time: TERRACOTTA, golden_hour: SAFFRON, moon_calendar: NAVY, work_days: TERRACOTTA, print_size: FOREST}
if __name__ == "__main__":
    for draw, colour in ICONS.items():
        im = Image.new("RGB", (N, N), colour)
        draw(ImageDraw.Draw(im))
        for name, px in {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}.items():
            out = APPS / draw.__name__ / "android/app/src/main/res" / f"mipmap-{name}" / "ic_launcher.png"
            out.parent.mkdir(parents=True, exist_ok=True)
            im.resize((px, px), Image.LANCZOS).save(out)
