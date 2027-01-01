"""Generate the public site and event albums from galerie/YYYY-MM[-DD]-Name/."""
from __future__ import annotations

import hashlib
import html
import re
import shutil
import sys
import unicodedata
from datetime import date
from pathlib import Path
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "_site"
PHOTO_DIR = ROOT / "galerie"
EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MONTHS = ["Jänner", "Februar", "März", "April", "Mai", "Juni", "Juli",
          "August", "September", "Oktober", "November", "Dezember"]
KNOWN_TITLES = {
    "eroeffnungsschiessen": "Eröffnungsschießen",
    "jaegerschiessen": "Jägerschießen",
    "dorfschiessen": "Dorfschießen",
    "abschlussschiessen": "Abschlussschießen",
}

def esc(value: str) -> str:
    return html.escape(str(value), quote=True)

def natural_key(name: str):
    return [int(part) if part.isdigit() else part.casefold()
            for part in re.split(r"(\d+)", name)]

def parse_folder(name: str):
    # Date-led album names retain the precise date; year-only names do not
    # claim a month or day. A trailing year is convenient for historic albums.
    match = re.fullmatch(r"(\d{4})-(\d{2})(?:-(\d{2}))?[-_ ]+(.+)", name)
    if match:
        year, month = int(match[1]), int(match[2])
        day = int(match[3]) if match[3] else 1
        stamp = date(year, month, day)
        title = match[4]
        label = (f"{day}. " if match[3] else "") + f"{MONTHS[month-1]} {year}"
    else:
        prefix = re.fullmatch(r"(\d{4})[-_ ]+(.+)", name)
        suffix = re.fullmatch(r"(.+?)[-_ ]+(\d{4})", name)
        if prefix:
            year, title = int(prefix[1]), prefix[2]
        elif suffix:
            title, year = suffix[1], int(suffix[2])
        else:
            raise ValueError(f"Albumordner benötigt ein Jahr: {name}")
        stamp = date(year, 1, 1)
        label = str(year)
    title = re.sub(r"[-_]+", " ", title).strip()
    if not title:
        raise ValueError(f"Albumname fehlt: {name}")
    title = KNOWN_TITLES.get(title.casefold().replace(" ", ""), title)
    raw_slug = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", raw_slug).strip("-")[:70]
    slug += "-" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:10]
    return stamp, title, label, slug

def prepare_photo(src: Path, folder: Path, idx: int):
    # Re-encode without original EXIF, GPS, or other metadata.
    folder.mkdir(parents=True, exist_ok=True)
    full = folder / f"{idx:04d}.webp"
    thumb = folder / f"{idx:04d}-thumb.webp"
    with Image.open(src) as opened:
        image = ImageOps.exif_transpose(opened)
        if image.mode in ("RGBA", "LA") or "transparency" in image.info:
            rgba = image.convert("RGBA")
            clean = Image.new("RGB", rgba.size, "white")
            clean.paste(rgba, mask=rgba.getchannel("A"))
        else:
            clean = image.convert("RGB")
        clean.info.clear()
        clean.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
        clean.save(full, "WEBP", quality=86, method=5)
        clean.thumbnail((640, 640), Image.Resampling.LANCZOS)
        clean.save(thumb, "WEBP", quality=80, method=5)
    return full.relative_to(OUT).as_posix(), thumb.relative_to(OUT).as_posix()

def copy_public_files():
    # Keep the whole current website, including future public PDFs/assets,
    # except the album source folder, tooling, and repository-only files.
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    exclude = {"_site", "scripts", "galerie", "README.md", "PFLEGE.md", "GALERIE-ANLEITUNG.md"}
    for entry in ROOT.iterdir():
        if entry.name in exclude or (entry.name.startswith(".") and entry.name != ".nojekyll"):
            continue
        if entry.is_symlink():
            raise ValueError(f"Symbolischer Link nicht zulässig: {entry.name}")
        target = OUT / entry.name
        if entry.is_dir():
            shutil.copytree(entry, target, ignore=shutil.ignore_patterns(".git", "__pycache__", "Thumbs.db", ".DS_Store"))
        elif entry.is_file():
            shutil.copy2(entry, target)

def lightbox():
    return """<dialog class="lightbox" id="lightbox" aria-label="Fotoansicht">
    <div class="lightbox-bar"><p id="lightbox-counter" aria-live="polite"></p><button class="lightbox-control" id="photo-close" type="button" aria-label="Fotoansicht schließen">✕ Schließen</button></div>
    <div class="lightbox-stage"><button class="lightbox-control" id="photo-prev" type="button" aria-label="Vorheriges Foto">❮</button><img id="lightbox-image" alt=""><button class="lightbox-control" id="photo-next" type="button" aria-label="Nächstes Foto">❯</button></div>
    <div class="lightbox-bottom"><a id="lightbox-download" href="#" download>Foto herunterladen</a></div>
    </dialog>"""

def album_page(template: str, item: dict):
    title = esc(item["title"])
    label = esc(item["label"])
    photos = item["photos"]
    cards = []
    for i, (full, thumb) in enumerate(photos, 1):
        alt = esc(f'{item["title"]} – Foto {i}')
        cards.append(f'<a class="photo-link" href="{esc(full)}" aria-label="{alt} öffnen"><img src="{esc(thumb)}" alt="{alt}" loading="lazy" decoding="async"></a>')
    count = f"{len(photos)} Foto" + ("s" if len(photos) != 1 else "")
    content = f"""<section class="page-banner"><div class="wrap"><div class="breadcrumb"><a href="index.html">Startseite</a> / <a href="galerie.html">Galerie</a> / {title}</div><h1>{title}</h1><p>{label}</p></div></section>
    <section class="section page-content"><div class="wrap"><div class="album-meta"><a class="text-link" href="galerie.html">← Alle Fotoalben</a><p>{count}</p></div>
    <div class="photo-grid">{''.join(cards)}</div></div></section>{lightbox()}"""
    page = re.sub(r'<main id="inhalt">.*?</main>', lambda _: f'<main id="inhalt">{content}</main>', template, count=1, flags=re.S)
    return page.replace("<title>Galerie |", f"<title>{title} |", 1)

def overview(albums: list):
    if not albums:
        return '<div class="section-head"><div><h2>Fotoalben</h2><p>Noch keine Veranstaltungsfotos veröffentlicht.</p></div></div>'
    years = sorted({a["stamp"].year for a in albums}, reverse=True)
    options = '<option value="all">Alle Jahre</option>' + ''.join(f'<option value="{y}">{y}</option>' for y in years)
    cards = []
    for a in albums:
        count = len(a["photos"])
        count_text = f"{count} Foto" + ("s" if count != 1 else "")
        title, label = esc(a["title"]), esc(a["label"])
        cover = esc(a["photos"][0][1])
        cards.append(f'<a class="album-card" data-year="{a["stamp"].year}" href="{esc(a["path"])}"><img src="{cover}" alt="Titelbild: {title}" loading="lazy" decoding="async"><div class="album-info"><span>{label}</span><h3>{title}</h3><p>{count_text} · Album öffnen →</p></div></a>')
    count_text = f"{len(albums)} Fotoalbum" if len(albums) == 1 else f"{len(albums)} Fotoalben"
    return f'<div class="gallery-toolbar"><div><h2>Fotoalben</h2><p id="album-count" aria-live="polite">{count_text}</p></div><label id="year-filter-label" hidden>Jahr<select id="year-filter">{options}</select></label></div><div class="album-grid">{"".join(cards)}</div>'

def main():
    template = (ROOT / "galerie.html").read_text(encoding="utf-8")
    if "<!-- ALBUMS_START -->" not in template or "<!-- ALBUMS_END -->" not in template:
        raise ValueError("Galerie-Vorlage fehlt oder ist unvollständig.")
    copy_public_files()
    albums = []
    if PHOTO_DIR.is_dir():
        for directory in sorted(PHOTO_DIR.iterdir(), key=lambda p:p.name.casefold()):
            if not directory.is_dir() or directory.name.startswith("."):
                continue
            photos = sorted((p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS and not p.name.startswith(".")), key=lambda p:natural_key(p.name))
            unsupported = [p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in {".heic",".heif",".avif",".tif",".tiff",".gif",".bmp"}]
            if unsupported:
                print(f"HINWEIS: {directory.name}: nicht unterstützte Formate: " + ", ".join(p.name for p in unsupported), file=sys.stderr)
            if not photos:
                continue
            try:
                stamp,title,label,slug=parse_folder(directory.name)
            except ValueError as exc:
                print(f"WARNUNG: Album übersprungen: {exc}", file=sys.stderr)
                continue
            output_dir=OUT/"assets"/"fotoalben"/slug
            generated=[]
            for idx, photo in enumerate(photos, 1):
                try:
                    generated.append(prepare_photo(photo, output_dir, idx))
                except Exception as exc:
                    raise RuntimeError(f"Bilddatei konnte nicht verarbeitet werden: {photo.relative_to(ROOT)}") from exc
            item={"stamp":stamp,"title":title,"label":label,"photos":generated,"path":f"album-{slug}.html"}
            (OUT/item["path"]).write_text(album_page(template,item),encoding="utf-8")
            albums.append(item)
    albums.sort(key=lambda i:(i["stamp"],i["title"].casefold()),reverse=True)
    updated=re.sub(r"<!-- ALBUMS_START -->.*?<!-- ALBUMS_END -->",lambda _: overview(albums),template,count=1,flags=re.S)
    (OUT/"galerie.html").write_text(updated,encoding="utf-8")
    print(f"Fertig: {len(albums)} Fotoalben, {sum(len(a['photos']) for a in albums)} Fotos.")

if __name__=="__main__":
    main()

