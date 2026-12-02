"""cedit - a multi-game save editor whose game knowledge lives in per-game profiles.

    cedit.app    the PySide6 GUI (`python3 -m cedit`)
    cedit.cli    the headless command line (`python3 -m cedit.cli`, built as cedit-cli)
    cedit.games  one module per game, each exposing PROFILE
    cedit.lib    the GameProfile contract and shared parsing code
    cedit/data   per-game data files, found relative to each module

Importing this package (or cedit.games, cedit.lib, cedit.cli) never imports PySide6; only cedit.app
and the games/*_window.py modules do.
"""

import os


def _read_version():
    """The repo-root VERSION file is the single source of truth, found in one of three places:

    - inside this package, where packaging/*.spec bundle it for cedit.app and cedit-cli;
    - at the root of a source checkout (recognised by packaging/cedit.spec beside it), when cedit
      runs straight from the repo or from an editable install;
    - in the package metadata of a pip install, which pyproject.toml fills from the same file.

    Never a bare VERSION one level up: inside another app's bundle (hub's, say) that would be the
    other app's version. "dev" if none of these exist."""
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(here)
    candidates = [os.path.join(here, "VERSION")]
    if os.path.isfile(os.path.join(root, "packaging", "cedit.spec")):
        candidates.append(os.path.join(root, "VERSION"))
    for path in candidates:
        try:
            with open(path, encoding="utf-8") as f:
                return f.read().strip()
        except OSError:
            pass
    try:
        from importlib.metadata import PackageNotFoundError, version

        return version("cedit")
    except PackageNotFoundError:
        return "dev"


__version__ = _read_version()
