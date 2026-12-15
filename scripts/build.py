#!/usr/bin/env python3
"""Build the QuICS Lab site into WordPress-ready files.

    scripts/build.py                     build dist/ (pages, parts, styles, quics-import.xml)
    scripts/build.py --release           same, but fail if any TODO or unresolved token remains
    scripts/build.py --page publications print one page's block markup (to paste into the editor)
    scripts/build.py --theme twentytwentyone   build for the classic theme (live site) instead
    scripts/build.py --base-url URL --media-base URL --out DIR   overrides for previews

Generated content is inserted where a page contains a placeholder block:
    <!-- wp:quics/people /-->                person cards        (data/people.toml)
    <!-- wp:quics/people-strip /-->          compact person list (data/people.toml)
    <!-- wp:quics/publications /-->          full list by year   (data/publications.toml)
    <!-- wp:quics/selected-publications /--> featured papers     (data/publications.toml)
and {{base}} / {{media}} are replaced with values from site/site.toml.

Publication metadata comes from doi.org (CSL-JSON), cached in data/cache/doi/. Stdlib only.
"""
import argparse
import hashlib
import html
import json
import re
import sys
import tomllib
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOI_CACHE = ROOT / "data" / "cache" / "doi"
UA = "quics-site-builder/1.0"

# Literal design values used in generated blocks. Page content is theme-neutral (no named presets),
# so it renders the same under Twenty Twenty-Five and Twenty Twenty-One (whose palettes differ).
MUTED, LINE, INK = "#5E574C", "#E2D7C3", "#1C1A17"
SMALL = "0.875rem"
MEDIUM = "clamp(1rem, 0.95rem + 0.25vw, 1.125rem)"
LARGE = "clamp(1.1875rem, 1.1rem + 0.45vw, 1.375rem)"
SP30, SP50 = "1rem", "clamp(2rem, 5vw, 3.5rem)"


def muted_small(html_text, margin_top=None):
    """Paragraph in small, muted text (the most common block in generated content)."""
    if margin_top:
        return f"""<!-- wp:paragraph {{"style":{{"color":{{"text":"{MUTED}"}},"spacing":{{"margin":{{"top":"{margin_top}"}}}},"typography":{{"fontSize":"{SMALL}"}}}}}} -->
<p class="has-text-color" style="color:{MUTED};margin-top:{margin_top};font-size:{SMALL}">{html_text}</p>
<!-- /wp:paragraph -->"""
    return f"""<!-- wp:paragraph {{"style":{{"color":{{"text":"{MUTED}"}},"typography":{{"fontSize":"{SMALL}"}}}}}} -->
<p class="has-text-color" style="color:{MUTED};font-size:{SMALL}">{html_text}</p>
<!-- /wp:paragraph -->"""


def small(html_text):
    return f"""<!-- wp:paragraph {{"style":{{"typography":{{"fontSize":"{SMALL}"}}}}}} -->
<p style="font-size:{SMALL}">{html_text}</p>
<!-- /wp:paragraph -->"""


def load_toml(rel):
    with open(ROOT / rel, "rb") as f:
        return tomllib.load(f)


def esc(s):
    return html.escape(str(s), quote=False)


# ---------------------------------------------------------------- publications

def fetch_doi(doi):
    """CSL-JSON for a DOI via content negotiation (works for Crossref and DataCite)."""
    DOI_CACHE.mkdir(parents=True, exist_ok=True)
    cached = DOI_CACHE / (hashlib.sha1(doi.encode()).hexdigest() + ".json")
    if cached.exists():
        return json.loads(cached.read_text())
    req = urllib.request.Request(
        "https://doi.org/" + doi,
        headers={"Accept": "application/vnd.citationstyles.csl+json", "User-Agent": UA},
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
    except (urllib.error.URLError, json.JSONDecodeError) as e:
        print(f"warning: cannot resolve DOI {doi}: {e}", file=sys.stderr)
        return None
    cached.write_text(json.dumps(data))
    return data


def initials(given):
    parts = re.split(r"([\s-])", given.strip())
    return "".join(p[0] + "." if p.strip(" -") else p for p in parts if p)


def format_authors(csl, members):
    names = []
    for a in csl.get("author", []):
        if "family" in a:
            name = (initials(a["given"]) + " " if a.get("given") else "") + a["family"].title() \
                if a["family"].isupper() else (initials(a["given"]) + " " if a.get("given") else "") + a["family"]
        else:
            name = a.get("literal", "")
        name = esc(name)
        if any(m.lower() in name.lower() for m in members):
            name = f"<strong>{name}</strong>"
        names.append(name)
    if len(names) > 8:
        names = names[:7] + ["et al."]
    return ", ".join(names)


def publication(doi, members):
    csl = fetch_doi(doi)
    if not csl:
        return {"doi": doi, "title": f"TODO: unresolved DOI {doi}", "authors": "", "venue": "",
                "year": 0, "url": "https://doi.org/" + doi}
    title = csl.get("title") or ""
    title = re.sub(r"<[^>]+>", "", title if isinstance(title, str) else title[0])
    venue = csl.get("container-title") or ""
    venue = venue if isinstance(venue, str) else (venue[0] if venue else "")
    venue = venue.title() if venue.isupper() else venue
    if csl.get("volume"):
        venue += f" {csl['volume']}"
    date = (csl.get("issued") or csl.get("published") or {}).get("date-parts", [[0]])[0]
    return {
        "doi": doi,
        "title": title.strip(),
        "authors": format_authors(csl, members),
        "venue": venue.strip(),
        "year": int(date[0] or 0),
        "url": "https://doi.org/" + doi,
    }


def all_publications(pubs, members):
    items, seen = [], set()
    for doi in pubs.get("include", []):
        d = doi.lower()
        if d in seen:
            sys.exit(f"error: duplicate DOI in include list: {doi}")
        seen.add(d)
        items.append(publication(d, members))
    for x in pubs.get("extra", []):
        items.append({"doi": None, "title": x["title"], "authors": esc(x.get("authors", "")),
                      "venue": x.get("venue", ""), "year": int(x.get("year", 0)), "url": x.get("url", "")})
    items.sort(key=lambda p: (-p["year"], p["title"]))
    return items


def pub_block(p):
    title = esc(p["title"])
    if p["url"] and not p["url"].startswith("TODO"):
        title = f'<a href="{esc(p["url"])}">{title}</a>'
    meta = " · ".join(x for x in (p["authors"], f"<em>{esc(p['venue'])}</em>" if p["venue"] else "",
                                  str(p["year"]) if p["year"] else "") if x)
    if p["url"].startswith("TODO"):
        meta += " · " + esc(p["url"])
    return f"""<!-- wp:group {{"style":{{"spacing":{{"padding":{{"top":"{SP30}","bottom":"{SP30}"}},"blockGap":"0.25rem"}},"border":{{"bottom":{{"color":"{LINE}","width":"1px"}}}}}},"layout":{{"type":"default"}}}} -->
<div class="wp-block-group" style="border-bottom-color:{LINE};border-bottom-width:1px;padding-top:{SP30};padding-bottom:{SP30}"><!-- wp:paragraph {{"style":{{"typography":{{"fontWeight":"600"}},"elements":{{"link":{{"color":{{"text":"{INK}"}}}}}}}}}} -->
<p class="has-link-color" style="font-weight:600">{title}</p>
<!-- /wp:paragraph -->

{muted_small(meta)}</div>
<!-- /wp:group -->"""


def pub_list(items):
    inner = "\n\n".join(pub_block(p) for p in items)
    return f"""<!-- wp:group {{"style":{{"spacing":{{"blockGap":"0"}}}},"layout":{{"type":"default"}}}} -->
<div class="wp-block-group">{inner}</div>
<!-- /wp:group -->"""


def publications_page(items, people):
    out, year = [], None
    by_year = {}
    for p in items:
        by_year.setdefault(p["year"], []).append(p)
    for year, ps in by_year.items():
        out.append(f"""<!-- wp:heading {{"style":{{"spacing":{{"margin":{{"top":"{SP50}"}}}},"typography":{{"fontSize":"{LARGE}"}}}}}} -->
<h2 class="wp-block-heading" style="margin-top:{SP50};font-size:{LARGE}">{year or "Undated"}</h2>
<!-- /wp:heading -->""")
        out.append(pub_list(ps))
    links = " · ".join(f'<a href="https://orcid.org/{p["orcid"]}">{esc(p["name"])}</a>' for p in people)
    out.append(muted_small(f"Full publication lists on ORCID: {links}", margin_top=SP50))
    return "\n\n".join(out)


# ---------------------------------------------------------------- people

def profile_link(p):
    url = p.get("profile", "")
    if not url or url.startswith("TODO"):
        return esc(url or "TODO: profile link")
    label = "UniMe profile" if "unime.it" in url else "Website"
    return f'<a href="{esc(url)}">{label}</a>'


def name_initials(name):
    return "".join(w[0] for w in name.split()[:2]).lower()


def photo_url(p):
    """The person's photo in the media library, or the generated majolica placeholder."""
    return "{{media}}/" + (p.get("photo") or f"placeholder-{name_initials(p['name'])}.png")


def photo_block(p, width=None):
    size = (f',"width":"{width}"' if width else "") + ',"style":{"border":{"radius":"4px"}}'
    style = f"width:{width};height:auto" if width else ""
    return f"""<!-- wp:image {{"aspectRatio":"1","scale":"cover","sizeSlug":"full","linkDestination":"none"{size}}} -->
<figure class="wp-block-image size-full{' is-resized' if width else ''} has-custom-border"><img src="{photo_url(p)}" alt="{esc(p['name'])}" style="border-radius:4px;aspect-ratio:1;object-fit:cover;{style}"/></figure>
<!-- /wp:image -->"""


def person_card(p):
    interests = " · ".join(esc(i) for i in p.get("interests", []))
    return f"""<!-- wp:group {{"style":{{"spacing":{{"blockGap":"0.75rem"}}}},"layout":{{"type":"default"}}}} -->
<div class="wp-block-group">{photo_block(p)}

<!-- wp:group {{"style":{{"spacing":{{"blockGap":"0.15rem","margin":{{"top":"{SP30}"}}}}}},"layout":{{"type":"default"}}}} -->
<div class="wp-block-group" style="margin-top:{SP30}"><!-- wp:heading {{"style":{{"typography":{{"fontSize":"{LARGE}"}}}}}} -->
<h2 class="wp-block-heading" style="font-size:{LARGE}">{esc(p["name"])}</h2>
<!-- /wp:heading -->

{muted_small(esc(p["role"]))}</div>
<!-- /wp:group -->

{small(esc(p["bio"]))}

{muted_small(interests)}

{small(f'<a href="https://orcid.org/{p["orcid"]}">ORCID</a> · ' + profile_link(p))}</div>
<!-- /wp:group -->"""


def person_strip_item(p):
    interests = " · ".join(esc(i) for i in p.get("interests", []))
    return f"""<!-- wp:group {{"style":{{"spacing":{{"blockGap":"0.5rem"}}}},"layout":{{"type":"default"}}}} -->
<div class="wp-block-group">{photo_block(p, "96px")}

<!-- wp:heading {{"level":3,"style":{{"spacing":{{"margin":{{"top":"0.75rem"}}}},"typography":{{"fontSize":"{MEDIUM}"}}}}}} -->
<h3 class="wp-block-heading" style="margin-top:0.75rem;font-size:{MEDIUM}">{esc(p["name"])}</h3>
<!-- /wp:heading -->

{muted_small(interests)}</div>
<!-- /wp:group -->"""


def grid(items, min_width, wide=False):
    align = ',"align":"wide"' if wide else ""
    cls = " alignwide" if wide else ""
    inner = "\n\n".join(items)
    return f"""<!-- wp:group {{"style":{{"spacing":{{"blockGap":"{SP30}"}}}}{align},"layout":{{"type":"grid","minimumColumnWidth":"{min_width}"}}}} -->
<div class="wp-block-group{cls}">{inner}</div>
<!-- /wp:group -->"""


# ---------------------------------------------------------------- assembly

def render(text, gen, site):
    for name, value in gen.items():
        text = text.replace(f"<!-- wp:quics/{name} /-->", value)
    for token, value in (("{{base}}", site["base_url"].rstrip("/")), ("{{media}}", site["media_base"].rstrip("/"))):
        text = text.replace(token, value)
    return text


def cdata(s):
    return "<![CDATA[" + s.replace("]]>", "]]]]><![CDATA[>") + "]]>"


CLASSIC_THEMES = {"twentytwentyone"}  # themes without Site Editor: header/footer/styles come from the Customizer


def wxr_item(pid, title, slug, ptype, content, date, order=0, terms=(), meta=()):
    cats = "".join(f'\n\t\t<category domain="{d}" nicename="{n}">{cdata(n)}</category>' for d, n in terms)
    metas = "".join(f"\n\t\t<wp:postmeta><wp:meta_key>{cdata(k)}</wp:meta_key><wp:meta_value>{cdata(str(v))}</wp:meta_value></wp:postmeta>"
                    for k, v in meta)
    return f"""
	<item>
		<title>{cdata(title)}</title>
		<dc:creator>{cdata("admin")}</dc:creator>
		<description></description>
		<content:encoded>{cdata(content)}</content:encoded>
		<excerpt:encoded>{cdata("")}</excerpt:encoded>
		<wp:post_id>{pid}</wp:post_id>
		<wp:post_date>{cdata(date)}</wp:post_date>
		<wp:post_date_gmt>{cdata(date)}</wp:post_date_gmt>
		<wp:comment_status>{cdata("closed")}</wp:comment_status>
		<wp:ping_status>{cdata("closed")}</wp:ping_status>
		<wp:post_name>{cdata(slug)}</wp:post_name>
		<wp:status>{cdata("publish")}</wp:status>
		<wp:post_parent>0</wp:post_parent>
		<wp:menu_order>{order}</wp:menu_order>
		<wp:post_type>{cdata(ptype)}</wp:post_type>
		<wp:post_password>{cdata("")}</wp:post_password>
		<wp:is_sticky>0</wp:is_sticky>{cats}{metas}
	</item>"""


def nav_links(header):
    """(label, url) of the navigation links in the block header: the one place the menu is defined."""
    out = []
    for m in re.finditer(r"<!-- wp:navigation-link (\{.*?\}) /-->", header):
        a = json.loads(m.group(1))
        out.append((a["label"], a["url"]))
    return out


def block_theme_items(pages, parts, templates, styles, theme, date, pid):
    """Twenty Twenty-Five / Twenty Twenty-Three: template parts, templates and global styles."""
    items, terms = [], []
    for slug, content in parts.items():
        items.append(wxr_item(pid, slug.title(), slug, "wp_template_part", content, date,
                              terms=[("wp_theme", theme), ("wp_template_part_area", slug)]))
        pid += 1
    for slug, (title, content) in templates.items():
        items.append(wxr_item(pid, title, slug, "wp_template", content, date, terms=[("wp_theme", theme)]))
        pid += 1
    # User global styles store presets keyed by origin ("custom"), as the Site Editor saves them;
    # flat preset arrays are stripped on import by sites without unfiltered_html (e.g. multisite).
    user_styles = json.loads(json.dumps(styles))
    user_styles["isGlobalStylesUserThemeJSON"] = True
    for group, key in (("color", "palette"), ("typography", "fontFamilies"),
                       ("typography", "fontSizes"), ("spacing", "spacingSizes")):
        if key in user_styles["settings"].get(group, {}):
            user_styles["settings"][group][key] = {"custom": user_styles["settings"][group][key]}
    items.append(wxr_item(pid, "Custom Styles", f"wp-global-styles-{theme}", "wp_global_styles",
                          json.dumps(user_styles), date, terms=[("wp_theme", theme)]))
    return items, terms


def classic_theme_items(parts, date, pid):
    """Twenty Twenty-One + Twentig: the footer as a synced pattern (Twentig shows it as the site footer)
    and the header links as a classic menu. The Customizer does the rest (site/tt21/customizer.json)."""
    items = [wxr_item(pid, "QuICS footer", "quics-footer", "wp_block", parts["footer"], date)]
    pid += 1
    menu = "quics-main"
    terms = [f"""
	<wp:term><wp:term_id>{pid}</wp:term_id><wp:term_taxonomy>nav_menu</wp:term_taxonomy><wp:term_slug>{cdata(menu)}</wp:term_slug><wp:term_name>{cdata("QuICS main")}</wp:term_name></wp:term>"""]
    for i, (label, url) in enumerate(nav_links(parts["header"]), 1):
        pid += 1
        items.append(wxr_item(pid, label, f"quics-menu-{i}", "nav_menu_item", "", date, order=i,
                              terms=[("nav_menu", menu)],
                              meta=[("_menu_item_type", "custom"), ("_menu_item_menu_item_parent", 0),
                                    ("_menu_item_object_id", pid), ("_menu_item_object", "custom"),
                                    ("_menu_item_target", ""), ("_menu_item_classes", 'a:1:{i:0;s:0:"";}'),
                                    ("_menu_item_xfn", ""), ("_menu_item_url", url)]))
    return items, terms


def wxr(site, pages, parts, templates, styles, theme):
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    items, pid = [], 90001
    classic = theme in CLASSIC_THEMES
    for i, (meta, content) in enumerate(pages):
        template = meta.get("classic_template") if classic else None
        items.append(wxr_item(pid, meta["title"], meta["slug"], "page", content, date, order=i,
                              meta=[("_wp_page_template", template)] if template else ()))
        pid += 1
    extra, terms = (classic_theme_items(parts, date, pid) if classic
                    else block_theme_items(pages, parts, templates, styles, theme, date, pid))
    items += extra
    base = site["base_url"].rstrip("/")
    return f"""<?xml version="1.0" encoding="UTF-8" ?>
<!-- Generated by scripts/build.py for {theme}. Import via Tools > Import > WordPress. -->
<rss version="2.0"
	xmlns:excerpt="http://wordpress.org/export/1.2/excerpt/"
	xmlns:content="http://purl.org/rss/1.0/modules/content/"
	xmlns:wfw="http://wellformedweb.org/CommentAPI/"
	xmlns:dc="http://purl.org/dc/elements/1.1/"
	xmlns:wp="http://wordpress.org/export/1.2/">
<channel>
	<title>{esc(site["title"])}</title>
	<link>{base}</link>
	<description>{esc(site["tagline"])}</description>
	<language>en-GB</language>
	<wp:wxr_version>1.2</wp:wxr_version>
	<wp:base_site_url>{base}</wp:base_site_url>
	<wp:base_blog_url>{base}</wp:base_blog_url>
	<wp:author><wp:author_id>1</wp:author_id><wp:author_login>{cdata("admin")}</wp:author_login><wp:author_email>{cdata("")}</wp:author_email><wp:author_display_name>{cdata("admin")}</wp:author_display_name></wp:author>{"".join(terms)}
{"".join(items)}
</channel>
</rss>
"""


def customizer_checklist(site, theme):
    """Markdown checklist of the Customizer settings for the classic theme, from site/tt21/customizer.json."""
    data = json.loads((ROOT / "site/tt21/customizer.json").read_text())
    media = site["media_base"].rstrip("/")
    lines = [f"# Customizer settings for {theme} + Twentig", "",
             "Generated from `site/tt21/customizer.json` by `scripts/build.py`. "
             "In wp-admin open *Appearance → Customize* and set:", ""]
    for s in data["settings"]:
        v = s["value"]
        if isinstance(v, dict) and "media" in v:
            v = f"select `{v['media']}` from the media library ({media}/{v['media']})"
        elif isinstance(v, dict) and "wp_block" in v:
            v = f"select the pattern “{v['wp_block']}”"
        elif isinstance(v, dict) and "nav_menu" in v:
            v = "; ".join(f"{loc}: menu “{slug}”" for loc, slug in v["nav_menu"].items())
        elif isinstance(v, bool):
            v = "on" if v else "off"
        if v == "":  # a default choice: `where` already names it
            lines.append(f"- [ ] **{s['where']}**")
            continue
        lines.append(f"- [ ] **{s['where']}**: `{v}`" if not isinstance(v, str) or not v.startswith(("select", "primary"))
                     else f"- [ ] **{s['where']}**: {v}")
    lines += ["", "Then **Publish**, and outside the Customizer:", ""]
    lines += [f"- [ ] {o}" for o in data.get("other", [])]
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--release", action="store_true", help="fail if TODOs remain")
    ap.add_argument("--page", help="print one page (by slug) to stdout and exit")
    ap.add_argument("--base-url", help="override base_url from site/site.toml")
    ap.add_argument("--media-base", help="override media_base from site/site.toml")
    ap.add_argument("--theme", help="override theme slug from site/site.toml")
    ap.add_argument("--out", default="dist", help="output directory (default: dist)")
    ap.add_argument("--skip-pages", action="store_true",
                    help="leave pages out of the WXR (switching theme on a site whose pages are already live)")
    args = ap.parse_args()

    site = load_toml("site/site.toml")
    if args.base_url:
        site["base_url"] = args.base_url
    if args.media_base:
        site["media_base"] = args.media_base
    theme = args.theme or site["theme"]
    people = load_toml("data/people.toml")["person"]
    pubs = load_toml("data/publications.toml")
    members = [n for p in people for n in [p["name"].split()[-1], *p.get("aliases", [])]]

    items = all_publications(pubs, members)
    selected = {d.lower() for d in pubs.get("selected", [])}
    gen = {
        "people": grid([person_card(p) for p in people], "16rem", wide=True),
        "people-strip": grid([person_strip_item(p) for p in people], "11rem"),
        "publications": publications_page(items, people),
        "selected-publications": pub_list([p for p in items if p["doi"] in selected]),
    }

    pages = [(meta, render((ROOT / "content/pages" / meta["file"]).read_text(), gen, site))
             for meta in site["page"]]
    parts = {s: render((ROOT / f"site/parts/{s}.html").read_text(), gen, site) for s in ("header", "footer")}
    templates = {"page": ("Pages", (ROOT / "site/templates/page.html").read_text()),
                 "front-page": ("Front Page", (ROOT / "site/templates/front-page.html").read_text())}
    styles = json.loads((ROOT / "site/styles.json").read_text())

    if args.page:
        print(dict((m["slug"], c) for m, c in pages)[args.page])
        return

    problems = []
    for name, text in [(m["slug"], c) for m, c in pages] + list(parts.items()):
        for token in ("TODO", "wp:quics/", "{{"):
            for line_no, line in enumerate(text.splitlines(), 1):
                if token in line:
                    problems.append(f"{name}:{line_no}: {token} … {re.sub(r'<[^>]+>', '', line).strip()[:90]}")
    out = ROOT / args.out
    (out / "pages").mkdir(parents=True, exist_ok=True)
    (out / "parts").mkdir(exist_ok=True)
    for meta, content in pages:
        (out / "pages" / f"{meta['slug']}.html").write_text(content)
    for slug, content in parts.items():
        (out / "parts" / f"{slug}.html").write_text(content)
    (out / "styles.json").write_text(json.dumps(styles, indent=2))
    (out / "quics-import.xml").write_text(wxr(site, [] if args.skip_pages else pages, parts, templates, styles, theme))
    if theme in CLASSIC_THEMES:
        (out / "tt21-customizer.md").write_text(customizer_checklist(site, theme))
    print(f"Built {len(pages)} pages, {len(items)} publications → {out}/quics-import.xml (theme {theme})")
    if problems:
        print(f"\n{len(problems)} open items:", *problems, sep="\n  ", file=sys.stderr)
        if args.release:
            sys.exit("release build refused: resolve the items above")


if __name__ == "__main__":
    main()
