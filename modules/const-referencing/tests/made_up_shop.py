"""The small project of the made-up runs: a document with an id and two headings, a page that links to it, a
README, and a `CLAUDE.md` that names the check. The module's dials are its defaults."""

from __future__ import annotations

from collections.abc import Mapping

PROJECT: Mapping[str, str] = {
    "constitution.yaml": "module_prefix: const-\nconst-referencing:\n  severity: block\n",
    "README.md": "# The shop\n\nThe notes and guides of a small shop.\n",
    "docs/shelves.md": (
        "---\nid: guide-shelves\n---\n# The shelves\n\n## Counting the stock\n\nThe stock is counted each"
        " week.\n\n## Filling a shelf\n\nA shelf is filled from the back.\n"
    ),
    "docs/notes.md": (
        "# Notes\n\n## The plan\n\nIn March the shelves by the door move.\n\nThe shelves are described in"
        " [guide-shelves](shelves.md).\n"
    ),
    "CLAUDE.md": (
        "# Work in this repository\n\nBefore a merge, run the check of references:"
        ' `sh "$PLUGIN_CONST_REFERENCING/scripts/check-references.sh" --scan`.\n'
    ),
}
