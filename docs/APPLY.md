# Applying the site to quics.unime.it

The live site is site #47 of UniMe's WordPress multisite (`portale2.unime.it/quics`, served as
`https://quics.unime.it`). It currently runs the classic theme **Twenty Twenty-One** with Elementor.
These steps replace it with a block theme and the pages built in this repository.

Time needed: about 30 minutes. Nothing here needs a super-admin, custom CSS or raw HTML.

## 0. Pre-flight

1. **Your role.** *Users → Profile*. You need the *Administrator* role for this site.
2. **Themes.** *Appearance → Themes*. Is **Twenty Twenty-Five** listed? If not, use **Twenty Twenty-Three**
   and build with `--theme twentytwentythree` (step 3). If neither is listed, ask the network admin
   to enable Twenty Twenty-Five for site 47.
3. **Importer.** *Tools → Import → WordPress*: it must say "Run Importer" (or "Install Now").
4. **Backup.** *Tools → Export → All content*. Keep the file next to the old export in this repo.

## 1. Upload the media

*Media → Add New*: upload **all** files from `assets/media/` (hero photo, majolica tile, UniMe seal,
photo placeholders) plus `assets/quics-mark.png` and `assets/site-icon-512.png`, all on the same day so
they land in one month folder. Open any of them and copy its "File URL" without the file name, e.g.
`https://quics.unime.it/wp-content/uploads/sites/47/2027/01`. Put it in `site/site.toml` as `media_base`.

## 2. Build

```sh
python3 scripts/orcid.py fetch          # optional: refresh ORCID data
python3 scripts/build.py --release      # refuses to build while TODOs remain
# fallback theme:  python3 scripts/build.py --release --theme twentytwentythree
```

The output is `dist/quics-import.xml`, plus `dist/pages/*.html` and `dist/parts/*.html` for manual pasting.

## 3. Clear the old content

Move these to the trash, then **empty the trash** (*Trash → Empty Trash*) so their URLs are free:

- Pages: HOME, IL GRUPPO, RICERCA, STAFF, PUBBLICAZIONI, DIDATTICA, COLLABORAZIONI, LINK, BLOG, Pagina di esempio
- Posts: Ciao mondo!, NOTIZIA 1, NOTIZIA 2, NOTIZIA 3

**Keep COOKIE POLICY**: the footer links to it at `/privacy-policy/`.
Optional: delete the Elementor templates (*Templates → Saved Templates*).

## 4. Switch theme

*Appearance → Themes → Twenty Twenty-Five → Activate.*

## 5. Import

*Tools → Import → WordPress → Run Importer*, choose `dist/quics-import.xml`.
Assign posts to your own user. Do not tick "Download and import file attachments".

The import creates the 8 pages, the header and footer, the page templates, and the global styles
(palette, type, spacing) for the active theme.

## 6. Settings

- *Settings → Reading*: "Your homepage displays" → **A static page**, Homepage → **Home**.
- *Settings → General*: Site Title **QuICS Lab**, Tagline **Quantum Computing and Information Systems · University of Messina**.
- *Settings → Permalinks*: **Post name**, if it isn't already set.
- *Appearance → Editor → (any page) → click the logo placeholder in the header* → choose the uploaded `quics-mark.png`.
  *Settings → General → Site Icon* → `site-icon-512.png`.

## 7. Elementor

If *Plugins* lets you deactivate Elementor for this site, do it. The new pages don't use it.
If it's network-activated you can't, and that's fine: it only loads on pages built with it.

## 8. Smoke test (logged out, e.g. a private window)

- Every menu item opens; the mobile menu (narrow window) opens and closes.
- Header: UniMe seal | QuICS mark | "QuICS Lab", with the majolica band below it; the home page opens with the photo of the Strait.
- Footer: majolica band, seal, department, address, cookie policy link and the photo credit.
- The cookie banner (Complianz) still appears.
- `https://quics.unime.it/` shows the new home page.

## If something didn't import

- **Header/footer look like the stock theme** → *Appearance → Editor → Patterns → Template parts → Header*
  → ⋮ → *Code editor*: paste `dist/parts/header.html`. Same for the footer.
- **Colours/fonts are the theme's defaults** → *Appearance → Editor → Styles*, then set:
  Colors → Palette (custom): Calce `#FAF6EE`, Stone `#F1E9DA`, Line `#E2D7C3`, Muted `#5E574C`,
  Ink `#1C1A17`, Cobalt `#1F3A8A`, Cobalt dark `#162A66`, Ochre `#D99A2B`, White `#FFFFFF`;
  Background Calce, Text Ink, Links Cobalt, Buttons Cobalt; Typography: system sans for text,
  a serif (Palatino/Georgia) for headings, weight 500;
  Layout: content 720px, wide 1120px.
- **A page's content is wrong** → open the page → ⋮ → *Code editor* → paste `dist/pages/<slug>.html`.

Old URLs (`/ricerca-2/`, `/staff/`, `/pubblicazioni/`, …) will return 404 after the switch.
The old site was placeholder-only, so nothing of value is lost.
