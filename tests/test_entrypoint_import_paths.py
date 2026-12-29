"""Regression tests for running application entry points from the repository root."""

import ast
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
ENTRY_POINTS = (
    ROOT / "morse_sound_generator" / "main.py",
    ROOT / "morse_sound_generator" / "tk_main.py",
    ROOT / "morse_decoader" / "main.py",
)


class EntryPointImportPathTests(unittest.TestCase):
    def test_entry_points_add_repository_root_before_shared_import(self):
        for path in ENTRY_POINTS:
            with self.subTest(entry_point=path.name):
                source = path.read_text(encoding="utf-8")
                tree = ast.parse(source, filename=str(path))
                statements = tree.body

                bootstrap_index = next(
                    (
                        index
                        for index, node in enumerate(statements)
                        if isinstance(node, ast.If)
                        and any(
                            isinstance(child, ast.Call)
                            and isinstance(child.func, ast.Attribute)
                            and child.func.attr == "insert"
                            for child in ast.walk(node)
                        )
                    ),
                    None,
                )
                shared_modules = {
                    "morse_common",
                    "morse_decoder_core",
                    "morse_signal",
                    "morse_encoding",
                    "morse_wabun_text",
                }
                shared_import_index = next(
                    (
                        index
                        for index, node in enumerate(statements)
                        if (
                            isinstance(node, ast.ImportFrom)
                            and node.module in shared_modules
                        )
                        or (
                            isinstance(node, ast.Import)
                            and any(alias.name in shared_modules for alias in node.names)
                        )
                    ),
                    None,
                )

                self.assertIsNotNone(bootstrap_index, "repository-root bootstrap missing")
                self.assertIsNotNone(shared_import_index, "shared module import missing")
                self.assertLess(
                    bootstrap_index,
                    shared_import_index,
                    "repository root must be added before importing shared modules",
                )


if __name__ == "__main__":
    unittest.main()
