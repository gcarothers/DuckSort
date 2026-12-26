"""Test that the repository check names each bookkeeping problem it finds."""
from pathlib import Path
import plistlib
from tempfile import TemporaryDirectory
import unittest

from check_repo import problems


class CheckRepoTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.package = self.root / "DuckSort"
        for folder in ("DuckSort/Views", "Tests/DuckSortTests", "DuckSort.xcodeproj"):
            (self.package / folder).mkdir(parents=True)
        (self.package / "DuckSort/Views/Grid.swift").touch()
        (self.package / "Tests/DuckSortTests/GridTests.swift").touch()
        self.project("Grid.swift", "GridTests.swift")
        self.version("2.2.6")
        (self.root / "CHANGELOG.md").write_text("# Changelog\n\n## [v2.2.6] — 2026-12-26\n")

    def project(self, *names):
        (self.package / "DuckSort.xcodeproj/project.pbxproj").write_text(
            "".join(f"\t\tA1 /* {name} in Sources */ = {{isa = PBXBuildFile; }};\n" for name in names))

    def version(self, value):
        with (self.package / "DuckSort/Info.plist").open("wb") as file:
            plistlib.dump({"CFBundleShortVersionString": value}, file)

    def test_consistent_repository_has_no_problems(self):
        self.assertEqual(problems(self.root), [])

    def test_names_swift_file_missing_from_project(self):
        self.project("Grid.swift")
        found = problems(self.root)
        self.assertEqual(len(found), 1)
        self.assertIn("GridTests.swift is missing from the Xcode project", found[0])

    def test_names_project_entry_without_a_file(self):
        self.project("Grid.swift", "GridTests.swift", "Gone.swift")
        found = problems(self.root)
        self.assertEqual(len(found), 1)
        self.assertIn("Gone.swift is in the Xcode project but not on disk", found[0])

    def test_version_needs_its_own_changelog_heading(self):
        for value in ("2.2.7", "2.2"):
            with self.subTest(value):
                self.version(value)
                found = problems(self.root)
                self.assertEqual(len(found), 1)
                self.assertIn(f"no entry for v{value}", found[0])


if __name__ == "__main__":
    unittest.main()
