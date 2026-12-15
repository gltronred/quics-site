# QuICS Lab website

Source for <https://quics.unime.it>, the site of the Quantum Computing and Information Systems lab
(Dept. MIFT, University of Messina). The site runs on UniMe's WordPress multisite and is built with
**core blocks only**: no page builder, no custom CSS, no plugins of its own. This repository holds the
content drafts, the design (global styles, header, footer, templates) and small scripts that turn them
into a WordPress import file.

```
content/pages/   page drafts (block markup)          site/parts/       header, footer
site/templates/  page + front-page templates         site/styles.json  palette, type, spacing
site/site.toml   title, URLs, page list              data/             people, publications
scripts/         orcid.py, build.py (stdlib only)    preview/          local WordPress preview + checks
assets/          logo mark; media/ = uploaded images  docs/             APPLY.md, EDITING.md
```

## Design

Majolica: an original tile (`assets/src/tile.svg`) in cobalt and ochre on lime-wash white, used as bands
under the header and above the footer and behind the photo placeholders; serif headings; a photo of the
Strait of Messina (Capo Peloro) in the home hero. `scripts/make_media.py` regenerates `assets/media/`
(tile, placeholders, transparent UniMe seal, resized hero photo; credits in `assets/media/CREDITS.md`).

## Build

```sh
python3 scripts/build.py              # → dist/quics-import.xml (+ dist/pages, dist/parts)
python3 scripts/build.py --release    # also refuses while any TODO is left
```

## Two theme shells, one content

The live site can only use the classic theme **Twenty Twenty-One** (with the Twentig plugin), so that is
the default (`theme` in `site/site.toml`). The pages are theme-neutral (literal colours and sizes, no
theme presets), and the build wraps them in either shell:

| | Twenty Twenty-One + Twentig (default) | Twenty Twenty-Five (`--theme twentytwentyfive`) |
|---|---|---|
| Header | Customizer: combined logo `assets/media/logo-quics-unime*.png`, menu "QuICS main" | template part `site/parts/header.html` |
| Footer | synced pattern "QuICS footer" (= `site/parts/footer.html`), shown by Twentig | template part `site/parts/footer.html` |
| Colours, fonts, widths | Customizer settings `site/tt21/customizer.json` → `dist/tt21-customizer.md` | global styles `site/styles.json` |
| Home hero | Twentig template "Transparent header light" | `site/templates/front-page.html` |

## Preview locally (Node ≥ 18, no PHP or Docker needed)

```sh
preview/run.sh                              # WordPress Playground on http://127.0.0.1:9400, TT21 + Twentig
THEME=twentytwentyfive preview/run.sh       # the block-theme shell
(cd preview && npm install)                 # once, for the checks below
node preview/validate.mjs                   # every block must pass the editor's strict validation
node preview/validate.mjs --shots           # + desktop/mobile screenshots in preview/.screens/
node preview/validate.mjs --fix-sources     # rewrite sources into the editor's canonical markup
```

The preview imports the same WXR file as the live site, with the multisite restriction on
`unfiltered_html` simulated, and (for TT21) applies `site/tt21/customizer.json` the way the checklist
asks a person to. The first editor load can be slow; if `validate.mjs` times out, run it again.

## Going live, and editing later

- [docs/APPLY.md](docs/APPLY.md): one-time switch-over on quics.unime.it.
- [docs/EDITING.md](docs/EDITING.md): everyday editing for colleagues, plus publications upkeep.

`quantumcomputingandinformationsystems.WordPress.2026-12-14.xml` is the export of the old placeholder site, kept for reference.
