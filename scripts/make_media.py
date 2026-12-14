#!/usr/bin/env python3
"""Generate the images in assets/media/ (all uploaded to the WordPress media library).

    scripts/make_media.py

  quics-tile.png             majolica tile (from assets/src/tile.svg), used as a repeating band
  placeholder-<initials>.png photo placeholder for each person in data/people.toml without a photo
  unime-seal.png             UniMe seal with a transparent background (from the site's existing logo)
  hero-strait.jpg            hero photo, resized (source and licence in assets/media/CREDITS.md)

Needs rsvg-convert and ImageMagick (magick). Downloads the seal and the photo on first run only.
"""
import html
import subprocess
import tomllib
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "assets" / "src", ROOT / "assets" / "media"
UA = {"User-Agent": "quics-site-builder/1.0"}

UNIME_SEAL = "https://portale2.unime.it/quics/wp-content/uploads/sites/47/2023/05/RESTYLING-2020-LOGO-UNIME_1_BN-1.png"
HERO = "https://upload.wikimedia.org/wikipedia/commons/3/39/Capo_Peloro_%28Messina%29_02.jpg"


def run(*cmd):
    subprocess.run(cmd, check=True)


def download(url, dest):
    if not dest.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
            dest.write_bytes(r.read())
    return dest


def initials(name):
    return "".join(w[0] for w in name.split()[:2]).upper()


def placeholder(name, dest):
    """Initials on a calce plate, over a field of the tile pattern."""
    tile = (SRC / "tile.svg").read_text()
    inner = tile[tile.index(">", tile.index("<svg")) + 1: tile.rindex("</svg>")]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" viewBox="0 0 300 300" width="600" height="600">
  <defs><pattern id="t" width="100" height="100" patternUnits="userSpaceOnUse" x="0" y="0">{inner}</pattern></defs>
  <rect width="300" height="300" fill="url(#t)"/>
  <rect x="70" y="70" width="160" height="160" rx="6" fill="#FAF6EE" stroke="#1F3A8A" stroke-width="3"/>
  <text x="150" y="150" dy="0.35em" text-anchor="middle" font-family="Palatino, 'TeX Gyre Pagella', 'URW Palladio L', Georgia, 'DejaVu Serif', serif"
        font-size="68" fill="#1F3A8A" letter-spacing="2">{html.escape(initials(name))}</text>
</svg>"""
    tmp = OUT / ".tmp.svg"
    tmp.write_text(svg)
    run("rsvg-convert", "-w", "600", "-h", "600", str(tmp), "-o", str(dest))
    tmp.unlink()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cache = ROOT / "data" / "cache"
    cache.mkdir(parents=True, exist_ok=True)

    run("rsvg-convert", "-w", "96", "-h", "96", str(SRC / "tile.svg"), "-o", str(OUT / "quics-tile.png"))

    people = tomllib.loads((ROOT / "data" / "people.toml").read_text())["person"]
    for p in people:
        if not p.get("photo"):
            placeholder(p["name"], OUT / f"placeholder-{initials(p['name']).lower()}.png")

    seal = download(UNIME_SEAL, cache / "unime-seal-original.png")
    run("magick", str(seal), "-fuzz", "12%", "-transparent", "white", "-trim", "+repage", str(OUT / "unime-seal.png"))

    photo = download(HERO, cache / "hero-original.jpg")
    run("magick", str(photo), "-auto-orient", "-resize", "2400x", "-strip", "-interlace", "Plane",
        "-quality", "78", str(OUT / "hero-strait.jpg"))
    print("assets/media:", ", ".join(sorted(f.name for f in OUT.iterdir() if f.suffix in (".png", ".jpg"))))


if __name__ == "__main__":
    main()
