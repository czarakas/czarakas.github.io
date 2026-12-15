# czarakas.github.io

Personal website of Claire Zarakas, served by GitHub Pages at <https://czarakas.github.io>.

It's in plain HTML and CSS, assisted by Claude (including the generation of this README.md).

## What's where

| Path | What it is |
|---|---|
| `index.html` | Home page (About text) |
| `research.html` | Research page |
| `publications.html` | Publications page |
| `publications/index.html` | Redirect from the old address `/publications/` to `/publications.html` |
| `style.css` | All styling. Page width, sidebar width and text size are near the top |
| `images/profile.jpg` | Sidebar photo |
| `fonts/` | Open Sans (text) and icon fonts. |
| `pdfs/` | Paper PDFs, named `<bib key>.pdf` (see `pdfs/README.md`) |
| `scripts/build_pubs.py` | Rebuilds the publication list from a `.bib` file |
| `_not_used/` | Pages set aside for now (CV, old Research drafts) |
| `_old_jekyll_site/` | The previous Jekyll (academicpages) site, kept for reference |

Folders starting with `_` aren't published on the website, but they're still visible in this repo on GitHub.

## Preview locally

From the top of the repo:

```
python3 -m http.server 8000
```

Then open <http://localhost:8000>. Save a file and refresh the browser to see changes. Stop the server with Ctrl+C.

## Editing

- **Text:** edit the HTML files directly. Paragraphs are `<p>...</p>`, links are `<a href="URL">text</a>`.
- **Sidebar and footer:** these are repeated in each page (`index.html`, `research.html`, `publications.html`). Change them in every page.
- **Menu:** the links in `<nav class="site-nav">` in each page.

## Updating publications

1. Edit `context/publications.bib`. The `keywords` field picks the section: `peer`, `submitted`, `other`. Entries marked `inprep` are left off.
   To add a **[PDF]** link, save the PDF as `pdfs/<bib key>.pdf` (for example `pdfs/zarakas2024grl.pdf`).
2. From the top of the repo, run:

   ```
   python3 scripts/build_pubs.py
   ```

   This replaces only the list between the `PUBLICATIONS:START` and `PUBLICATIONS:END` markers in `publications.html`. The rest of the page is untouched.
3. Preview, then commit `publications.html`.

The formatting rules (author-list shortening, section headings) are described at the top of `scripts/build_pubs.py`.
