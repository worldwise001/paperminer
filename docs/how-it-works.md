# How it works

paperminer turns a PDF into a `Paper` in four stages. Each stage is a module in
[`src/paperminer/`](../src/paperminer).

1. **Extract** (`extract.py`). pdfminer.six lays out each page. Every text line keeps its position and
   its dominant font and size.
2. **Order** (`layout.py`). Fragments on one baseline are merged. Two-column pages are detected, and
   lines are read left column first, then right, between full-width elements.
3. **Classify** (`classify.py`). Each line gets a role:
   - The body style is the most common font and size.
   - The heading style is learned from lines that read like standard headings, such as "Abstract",
     "1 Introduction" and "References".
   - Running heads and page numbers are found because they repeat at page edges.
   - Smaller text low on a page, starting with a plausible marker, is a footnote.
4. **Assemble** (`parser.py`, `references.py`, `names.py`). Roles become a `Paper`. The bibliography is
   split by labels, hanging indents or gaps. Entries are parsed in ACM, IEEE, USENIX and author-year
   styles.

## Limitations

All of this is heuristic.

- Scanned PDFs have no text layer and yield nothing.
- Unusual templates may misclassify headings, headers or footnotes. Run with `-f lines` to see the
  roles, then add a test that reproduces the problem.
- Reference parsing covers the styles listed above. Other styles keep `raw` but may leave the other
  fields empty.
