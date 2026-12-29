"""[Claude-generated]
Rebuild the publication list in publications.html from a BibTeX file.

Usage (from the top of the repo):

    python3 scripts/build_pubs.py
    python3 scripts/build_pubs.py path/to/publications.bib path/to/publications.html

With no arguments it reads context/publications.bib (not tracked in git) and
updates publications.html. Only the part of the page between the
<!-- PUBLICATIONS:START --> and <!-- PUBLICATIONS:END --> markers is replaced;
everything else on the page is left alone. Needs only Python 3, no packages.

Which section an entry goes in comes from its `keywords` field (same as the CV):
    submitted  -> Articles in the works (listed first)
    peer       -> Peer-reviewed articles
    other      -> Other writing
    inprep     -> left off the website
Add `allauthors` to keywords to always list every author.

Each entry is written as two lines:
    <b>Title</b> (Year)
    Authors. <i>Journal</i>. doi.org/... link [PDF]

Author lists follow the CV rules in context/publications-style.tex:
  - more than 10 authors: the first 6, then "[and N others]", or
    "[and N others including Zarakas, C. M.]" if Zarakas isn't among the first 6
  - an author list ending in "and others" adds `usera` hidden authors
  - `author+an = {1=cofirst; 2=cofirst}` adds an asterisk
Entries are sorted by `presort` (if set), then newest `date` first.
Entries with `pubstate` (e.g. "In revision") show that instead of a journal,
and their DOI is labelled "Preprint:" (unless `pubstate` is just "Preprint"). Articles in the works (`submitted`) show no year;
their `date` is only used for sorting.

Link text for `url`: set `urllabel = {blog post}` (or any text) on an entry to
choose it; otherwise it's "article" when there's an `addendum` link, else "link".
The CV ignores `urllabel`.

PDFs: put a file named <bib key>.pdf in the pdfs/ folder (e.g. pdfs/zarakas2024grl.pdf
for @article{zarakas2024grl, ...}) and rerun; that entry gets a [PDF] link.
Entries without a matching file get no link.
"""
import html
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_BIB = REPO / "context" / "publications.bib"
DEFAULT_PAGE = REPO / "publications.html"
PDF_DIR = "pdfs"  # folder (next to the page) holding <bib key>.pdf files

SECTIONS = [
    ("submitted", "Articles in the works"),
    ("peer", "Peer-reviewed articles"),
    ("other", "Other writing"),
]

ME = "Zarakas"                  # family name used to spot me in author lists
MEFULL = "Zarakas, C.\u00a0M."  # how I'm named in "[and N others including ...]"
MAX_AUTHORS = 10                # author lists longer than this are shortened...
SHOW_AUTHORS = 6                # ...to this many names

START = "      <!-- PUBLICATIONS:START"
END = "      <!-- PUBLICATIONS:END -->"


# ---- reading the .bib file -------------------------------------------------

def strip_comments(text):
    """Remove % comments (but not escaped \\%)."""
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def read_braced(text, start):
    """Given the index just after an opening {, return (contents, index after the matching })."""
    depth, i = 1, start
    while depth:
        depth += (text[i] == "{") - (text[i] == "}")
        i += 1
    return text[start:i - 1], i


def parse_bib(text):
    """Return a list of entries, each a dict of lower-case field name -> raw value."""
    entries = []
    for m in re.finditer(r"@(\w+)\{([^,]+),", text):
        body, _ = read_braced(text, m.end())
        fields = {"_type": m.group(1).lower(), "_key": m.group(2)}
        pos = 0
        while True:
            fm = re.compile(r"\s*([\w+]+)\s*=\s*\{").match(body, pos)
            if not fm:
                break
            value, pos = read_braced(body, fm.end())
            fields[fm.group(1).lower()] = value.strip()
            comma = re.compile(r"\s*,").match(body, pos)
            if comma:
                pos = comma.end()
        entries.append(fields)
    return entries


def keywords(e):
    return [k.strip() for k in e.get("keywords", "").split(",")]


# ---- LaTeX -> HTML ---------------------------------------------------------

def tex(s):
    """Convert the bits of LaTeX used in the .bib to HTML."""
    # \x00 / \x01 stand in for < and > so html.escape leaves our tags alone
    s = re.sub(r"\\href\{([^}]*)\}\{([^}]*)\}",
               lambda m: f'\x00a href="{m.group(1)}"\x01{m.group(2)}\x00/a\x01', s)
    s = s.replace("$_2$", "\x00sub\x012\x00/sub\x01")  # CO$_2$ -> CO<sub>2</sub>
    s = s.replace("--", "\u2013").replace("~", "\u00a0")
    s = s.replace("{", "").replace("}", "")
    return html.escape(s, quote=False).replace("\x00", "<").replace("\x01", ">")


# ---- formatting one entry --------------------------------------------------

def initials(given):
    """'Claire M.' -> 'C. M.';  'Jean-Paul' -> 'J.-P.'"""
    out = []
    for part in re.split(r"[\s~]+", given.strip()):
        if part:
            out.append("-".join(p[0] + "." for p in part.split("-") if p))
    return "\u00a0".join(out)


def format_authors(e):
    raw = [a.strip() for a in re.split(r"\s+and\s+", e["author"])]
    has_others = raw[-1] == "others"
    if has_others:
        raw = raw[:-1]

    cofirst = set()
    if "author+an" in e:
        cofirst = {int(n) for n, v in re.findall(r"(\d+)=(\w+)", e["author+an"]) if v == "cofirst"}

    names = []
    for i, author in enumerate(raw, 1):
        family, _, given = author.partition(",")
        name = f"{tex(family.strip())}, {initials(tex(given))}"
        if i in cofirst:
            name += "*"
        if family.strip() == ME:
            name = f'<span class="me">{name}</span>'
        names.append(name)

    total = len(names) + (int(e.get("usera", 0)) if has_others else 0)
    shown, hidden = names, total - len(names)
    if total > MAX_AUTHORS and "allauthors" not in keywords(e):
        shown, hidden = names[:SHOW_AUTHORS], total - SHOW_AUTHORS

    if hidden:
        me_shown = any('class="me"' in n for n in shown)
        tail = f"[and {hidden} others" + ("" if me_shown else f' including <span class="me">{MEFULL}</span>') + "]"
        return ", ".join(shown) + ", " + tail
    if len(shown) == 1:
        return shown[0]
    return ", ".join(shown[:-1]) + " and " + shown[-1]


def format_venue(e):
    if e["_type"] == "online":
        return f"<em>{tex(e.get('organization', ''))}</em>."
    if "pubstate" in e:
        return f"<em>{tex(e['pubstate'])}</em>."
    return f"<em>{tex(e.get('journaltitle', ''))}</em>."  # journal name only, no volume/issue


def format_links(e, pdfs=frozenset()):
    out = []
    if e.get("doi"):
        link = f'<a href="https://doi.org/{e["doi"]}">doi.org/{e["doi"]}</a>'
        # skip the label if pubstate is itself "Preprint", to avoid "Preprint. Preprint: ..."
        needs_label = "pubstate" in e and tex(e["pubstate"]).strip().lower() != "preprint"
        out.append(("Preprint: " + link) if needs_label else link)
    if e.get("url"):
        # link text: `urllabel` from the .bib if set (e.g. "blog post"), else "article"/"link"
        label = tex(e["urllabel"]) if e.get("urllabel") else ("article" if e.get("addendum") else "link")
        out.append(f'[<a href="{e["url"]}">{label}</a>]')
    if e.get("addendum"):
        out.append("[" + tex(e["addendum"]).replace(">Dataset<", ">dataset<") + "]")
    if e["_key"] in pdfs:
        out.append(f'<span class="pdf">[<a href="{PDF_DIR}/{e["_key"]}.pdf">PDF</a>]</span>')
    return " ".join(out)


def format_entry(e, pdfs=frozenset()):
    year = e.get("date", "")[:4]
    who = format_authors(e)
    if not re.sub(r"<[^>]+>", "", who).endswith("."):  # avoid "S.." after initials (ignoring tags like <span class="me">)
        who += "."
    if "submitted" in keywords(e):  # articles in the works: no year shown
        year = ""
    year_html = f' <span class="year">({year})</span>' if year else ""
    links = format_links(e, pdfs)
    # line 1: title (year); line 2: authors. Journal. links
    return (f'        <p class="pub"><span class="title-line"><strong class="title">{tex(e["title"])}</strong>{year_html}</span>\n'
            f'          <span class="meta">{who} {format_venue(e)}{(" " + links) if links else ""}</span></p>')


def sort_key(e):
    # presort first (ascending), then date descending (newest first)
    newest_first = "".join(chr(0x10FFFF - ord(c)) for c in e.get("date", "0000-00"))
    return (e.get("presort", ""), newest_first)


# ---- main ------------------------------------------------------------------

def main():
    args = [pathlib.Path(a) for a in sys.argv[1:3]]
    bib_path = args[0] if len(args) > 0 else DEFAULT_BIB
    page_path = args[1] if len(args) > 1 else DEFAULT_PAGE

    entries = parse_bib(strip_comments(bib_path.read_text()))

    # PDFs: pdfs/<bib key>.pdf next to the page gets a [PDF] link on that entry
    pdf_dir = page_path.parent / PDF_DIR
    pdfs = {f.stem for f in pdf_dir.glob("*.pdf")} if pdf_dir.is_dir() else set()
    shown_keys = {e["_key"] for e in entries if any(k in keywords(e) for k, _ in SECTIONS)}
    for key in sorted(pdfs - shown_keys):
        print(f"Warning: {PDF_DIR}/{key}.pdf doesn't match any listed .bib entry (check the file name)")

    blocks = []
    for kw, heading in SECTIONS:
        section = sorted((e for e in entries if kw in keywords(e)), key=sort_key)
        blocks.append(f"      <h2>{heading}</h2>\n" + "\n".join(format_entry(e, pdfs) for e in section))
        print(f"{heading}: {len(section)}")
    print(f"PDF links: {len(pdfs & shown_keys)}")

    page = page_path.read_text()
    if START not in page or END not in page:
        sys.exit(f"Couldn't find the PUBLICATIONS:START / END markers in {page_path}")
    a = page.index(START)
    b = page.index(END) + len(END)
    page = (page[:a]
            + START + " (generated from publications.bib by scripts/build_pubs.py; edit the .bib and rerun, or edit by hand) -->\n"
            + "\n\n".join(blocks) + "\n"
            + END + page[b:])
    page_path.write_text(page)
    print(f"Updated {page_path}")


if __name__ == "__main__":
    main()
