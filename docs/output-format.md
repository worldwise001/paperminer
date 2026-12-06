# Output format

`parse(path)` returns a `Paper`. Every class is a dataclass defined in
[`model.py`](../src/paperminer/model.py). `Paper.to_dict()` and `Paper.to_json()` give the JSON form
used by `paperminer paper.pdf`; `Paper.to_markdown()` gives the `-f markdown` text.

Fields that could not be recognised are `None` or empty, so check before use.

## Paper

| Field | Type | Meaning |
| --- | --- | --- |
| `title` | `str \| None` | Paper title |
| `authors` | `list[str]` | Author names |
| `abstract` | `str \| None` | Abstract text |
| `keywords` | `list[str]` | Keywords, when the paper lists them |
| `sections` | `list[Section]` | Body sections in reading order |
| `references` | `list[Reference]` | Bibliography entries |
| `footnotes` | `list[str]` | Footnote text |
| `captions` | `list[str]` | Figure and table captions |
| `pages` | `int` | Page count |

## Section

| Field | Type | Meaning |
| --- | --- | --- |
| `heading` | `str` | Heading text, without the number |
| `number` | `str \| None` | Section number such as `2.1` |
| `level` | `int` | Nesting depth, starting at 1 |
| `paragraphs` | `list[str]` | Body paragraphs under this heading |

`Section.text` joins the paragraphs with blank lines.

## Reference

| Field | Type | Meaning |
| --- | --- | --- |
| `raw` | `str` | The entry as printed. Always set |
| `label` | `str \| None` | Bibliography marker without brackets, such as `3` for `[3]` |
| `authors` | `list[str]` | Author names |
| `title` | `str \| None` | Title of the cited work |
| `venue` | `str \| None` | Journal or conference |
| `year` | `int \| None` | Publication year |
| `doi` | `str \| None` | DOI |
| `url` | `str \| None` | URL |
| `cited` | `int` | Times the body text cites this entry |

## The `lines` format

`paperminer paper.pdf -f lines` prints every text line with the role the classifier gave it. It is
not a stable format. Use it to find out why a layout parses badly.
