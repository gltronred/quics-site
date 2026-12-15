# Editing the QuICS Lab site

**Where things live after launch**

| What | Edit in |
|---|---|
| Text of Home, Research, People, Theses, Collaborations, Contact, IT | WordPress (*Pages*) |
| Publications list (and "Recent work" on Home) | this repository: `data/publications.toml` |
| Menu | WordPress (*Appearance → Menus → QuICS main*) |
| Footer | WordPress (*Patterns → QuICS footer*; edit it like a page) |
| Logo, colours, fonts | WordPress (*Appearance → Customize*). Please don't change them casually |

The page files in `content/pages/` are the **launch drafts**. Once the site is live, WordPress is the
reference for those pages. Don't re-import them, or you'll overwrite colleagues' edits.

## Everyday edits (no technical knowledge needed)

Open *Pages*, click the page, edit the text, and press **Save**.

- **Change a sentence**: click it and type.
- **Add a research theme, thesis topic, partner or project**: click an existing card. In the toolbar,
  click the "Select parent" arrow until the whole card is selected, then ⋮ → **Duplicate**.
  Edit the copy. Cards keep their style automatically.
- **Add a person**: on *People*, duplicate a card the same way. Update `data/people.toml` too,
  so the next build keeps the Home "Team" strip in sync (or ask the maintainer).
- **Photos**: the People page and the home page show a majolica tile with initials until a real photo
  is added. Click the tile → *Replace* → upload a square portrait (at least 600×600 px) and set its
  *Alternative text* to the person's name. Tell the maintainer the file name so it also goes into
  `photo` in `data/people.toml`.
- **Hero photo**: the home page photo is "Capo Peloro" by Xxlstier (CC BY 4.0), credited in the footer.
  If you replace it with your own photo, remove the credit line from the footer.
- **Links**: select text → link icon (Ctrl+K). Use full addresses for external sites.

Please don't:
- set colours or font sizes by hand; use the existing blocks, which already have the right style;
- paste text straight from Word (use Ctrl+Shift+V to paste as plain text);
- add Elementor sections.

## Publications (maintainer)

```sh
python3 scripts/orcid.py fetch        # refresh members' ORCID works
python3 scripts/orcid.py candidates   # DOIs not yet reviewed
# add each DOI to `include` (show) or `exclude` (skip) in data/publications.toml,
# and to `selected` if it should appear on the home page
python3 scripts/build.py --page publications > /tmp/publications.html
```

Then in WordPress: *Pages → Publications* → ⋮ → *Code editor* → replace everything with the file's content
→ *Save*. For the home page "Recent work", rebuild and paste `dist/pages/home.html` only if Home hasn't
been edited in WordPress since launch. Otherwise edit the three items by hand.

Items without a DOI (preprints) go in `[[extra]]` blocks in `data/publications.toml`.
A member's name is shown in bold. If a paper spells it differently, add the spelling to `aliases` in `data/people.toml`.
