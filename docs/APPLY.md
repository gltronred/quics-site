# Applying the site to quics.unime.it

The live site is site #47 of UniMe's WordPress multisite (`portale2.unime.it/quics`, served as
`https://quics.unime.it`). It runs the classic theme **Twenty Twenty-One** with the **Twentig** plugin
and Elementor. Newer block themes (Twenty Twenty-Three/Five) are not enabled on the network, so the
main path below keeps Twenty Twenty-One and uses Twentig's Customizer options for the design.
The pages themselves are theme-neutral: the same import works under a block theme later
(see "Alternative: a block theme" at the end).

Time needed: about 45 minutes. Nothing here needs a super-admin, custom CSS or raw HTML.

## 0. Pre-flight

1. **Your role.** *Users → Profile*. You need the *Administrator* role for this site.
2. **Twentig.** *Appearance → Customize* shows Twentig's panels (Fonts, Header, Footer, Page…).
3. **Importer.** *Tools → Import → WordPress*: it must say "Run Importer" (or "Install Now").
4. **Backup.** *Tools → Export → All content*. Keep the file next to the old export in this repo.

## 1. Upload the media

*Media → Add New*: upload **all** files from `assets/media/` (hero photo, majolica tile, header logos,
UniMe seal, photo placeholders) plus `assets/site-icon-512.png`, on the same day so they land in one
month folder. Open any of them and copy its "File URL" without the file name, e.g.
`https://quics.unime.it/wp-content/uploads/sites/47/2027/01`. Put it in `site/site.toml` as `media_base`.

## 2. Build

```sh
python3 scripts/orcid.py fetch          # optional: refresh ORCID data
python3 scripts/build.py --release      # refuses to build while TODOs remain
```

Output in `dist/`:
- `quics-import.xml`: the 8 pages, the "QuICS footer" pattern and the "QuICS main" menu;
- `tt21-customizer.md`: the checklist for step 6, generated from `site/tt21/customizer.json`;
- `pages/*.html`, `parts/*.html`: block markup for pasting by hand if needed.

## 3. Clear the old content

Move these to the trash, then **empty the trash** (*Trash → Empty Trash*) so their URLs are free:

- Pages: HOME, IL GRUPPO, RICERCA, STAFF, PUBBLICAZIONI, DIDATTICA, COLLABORAZIONI, LINK, BLOG, Pagina di esempio
- Posts: Ciao mondo!, NOTIZIA 1, NOTIZIA 2, NOTIZIA 3

**Keep COOKIE POLICY**: the footer links to it at `/privacy-policy/`.
Optional: delete the Elementor templates (*Templates → Saved Templates*) and the old menu (*Appearance → Menus*).

## 4. Import

*Tools → Import → WordPress → Run Importer*, choose `dist/quics-import.xml`.
Assign posts to your own user. Do not tick "Download and import file attachments".

The Home page arrives with the template "Twentig - Transparent header light": the header sits over the
photo of the Strait, and the page has no title bar.

## 5. Settings

- *Settings → Reading*: "Your homepage displays" → **A static page**, Homepage → **Home**.
- *Settings → General*: Site Title **QuICS Lab**, Tagline **Quantum Computing and Information Systems · University of Messina**.
  *Site Icon* → `site-icon-512.png`.
- *Settings → Permalinks*: **Post name**, if it isn't already set.

## 6. Customizer (Twenty Twenty-One + Twentig)

Open *Appearance → Customize* and go through **`dist/tt21-customizer.md`** line by line: logo and white
logo, colours, fonts (Source Serif 4 for headings, hosted locally), widths, footer = "QuICS footer"
pattern, primary menu = "QuICS main". Press **Publish**. Then empty the footer widget area
(*Appearance → Widgets → Footer*): Twenty Twenty-One shows those widgets above the footer.

## 7. Elementor

If *Plugins* lets you deactivate Elementor for this site, do it. The new pages don't use it.
If it's network-activated you can't, and that's fine: it only loads on pages built with it.

## 8. Smoke test (logged out, e.g. a private window)

- Home: the header (white logo and menu) sits over the photo of the Strait.
- Other pages: logo "UniMe seal | QuICS Lab" on the left, menu on the right, serif page title.
- Every menu item opens; the mobile menu (narrow window) opens and closes.
- Footer: majolica band, seal, department, address, cookie policy link and the photo credit;
  no "Proudly powered by WordPress", no Search/Archives widgets.
- The cookie banner (Complianz) still appears.

## If something didn't import

- **A page's content is wrong** → open the page → ⋮ → *Code editor* → paste `dist/pages/<slug>.html`.
- **The footer pattern is missing** → *Patterns* (wp-admin → `edit.php?post_type=wp_block`) → Add New,
  title "QuICS footer", ⋮ → *Code editor* → paste `dist/parts/footer.html`, then select it in the Customizer.
- **The menu is missing** → *Appearance → Menus*: create "QuICS main" with custom links (Research,
  People, Publications, Theses, Collaborations, Contact, IT → `/research/`, `/people/`, …, `/it/`).

Old URLs (`/ricerca-2/`, `/staff/`, `/pubblicazioni/`, …) will return 404 after the switch.
The old site was placeholder-only, so nothing of value is lost.

## Alternative: a block theme (Twenty Twenty-Five)

If the network admins enable Twenty Twenty-Five for the site later, build with
`python3 scripts/build.py --release --theme twentytwentyfive`, activate the theme, and import. That
WXR carries the header and footer template parts (with the majolica band under the header), the page
templates and the global styles instead of a menu and a footer pattern, so no Customizer step is needed.
If the pages are already live, add `--skip-pages`: the file then carries only the theme items, so
content edited in WordPress in the meantime is kept.
Fallbacks if parts don't take effect: *Appearance → Editor → Patterns → Template parts → Header* →
⋮ → *Code editor* → paste `dist/parts/header.html` (same for the footer).
