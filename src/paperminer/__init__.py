"""paperminer: recover the structure of research papers (title, authors, sections, references) from PDFs.

Typical use::

    from paperminer import parse
    paper = parse("paper.pdf")
    print(paper.title, [ref.doi for ref in paper.references])
"""

from importlib.metadata import version

from paperminer.model import Paper, Reference, Section
from paperminer.parser import parse, parse_lines

__all__ = ["Paper", "Reference", "Section", "parse", "parse_lines"]
__version__ = version("paperminer")
