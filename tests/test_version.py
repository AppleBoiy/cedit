"""
Unit tests for cedit/__init__.py's _read_version() - where cedit finds its
own version in each way it can be run.

Each test copies cedit/__init__.py into a temporary layout and runs it
there, so it sees exactly the files a real checkout or bundle would have.

Run:
    python3 -m unittest discover -s tests -v
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

import cedit  # noqa: E402


def version_in(layout):
    """Lay out `layout` ({relative path: text}) in a temp dir, put a copy of
    cedit/__init__.py at cedit/__init__.py there, and return the
    __version__ it computes."""
    with tempfile.TemporaryDirectory() as tmp:
        for rel, text in layout.items():
            path = os.path.join(tmp, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        init = os.path.join(tmp, "cedit", "__init__.py")
        os.makedirs(os.path.dirname(init), exist_ok=True)
        shutil.copy(cedit.__file__, init)
        spec = importlib.util.spec_from_file_location("_cedit_version_probe", init)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.__version__


class TestReadVersion(unittest.TestCase):
    def test_this_checkout_reads_its_version_file(self):
        with open(os.path.join(ROOT, "VERSION"), encoding="utf-8") as f:
            self.assertEqual(cedit.__version__, f.read().strip())

    def test_source_checkout(self):
        self.assertEqual(
            version_in({"VERSION": "9.9.9\n", "packaging/cedit.spec": ""}), "9.9.9"
        )

    def test_own_bundle_reads_the_copy_inside_the_package(self):
        # what packaging/*.spec ship: VERSION at cedit/VERSION
        self.assertEqual(version_in({"cedit/VERSION": "2.0.0\n"}), "2.0.0")

    def test_inside_another_apps_bundle_ignores_its_version(self):
        # e.g. hub's build, with hub's own VERSION at the bundle root and no
        # packaging/cedit.spec there: that file is not cedit's version
        self.assertNotEqual(version_in({"VERSION": "0.1.0\n"}), "0.1.0")


if __name__ == "__main__":
    unittest.main()
