"""Frozen-binary entry point for PyInstaller.

PyInstaller executes its entry file as a top-level script, so the relative
import in ``tdd_dsl/__main__.py`` (``from .cli import main``) fails there.
This launcher uses an absolute import instead; ``python -m tdd_dsl`` keeps
using ``__main__.py``.
"""

from tdd_dsl.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
