# Paper PDFs

Name each PDF after the paper's key in `context/publications.bib` (the word right after `@article{`):

    pdfs/zarakas2024grl.pdf   →   @article{zarakas2024grl, ...}

Then rerun `python3 scripts/build_pubs.py` from the top of the repo. Papers with a matching file get a **[PDF]** link; others don't. The script warns if a file name doesn't match any entry.
