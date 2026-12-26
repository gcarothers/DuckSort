#!/usr/bin/env python3
"""Check bookkeeping that the compiler cannot see.

Run before pushing and before a release. CI runs it too. It fails when the Xcode
project and the Swift files on disk disagree (`swift test` ignores the project, so
nothing else notices), or when the version in Info.plist has no CHANGELOG.md entry.
"""
import argparse
from pathlib import Path
import plistlib
import re
import sys


def problems(root: Path) -> list[str]:
    package = root / "DuckSort"
    found = []

    project = (package / "DuckSort.xcodeproj/project.pbxproj").read_text()
    listed = set(re.findall(r"/\* (\S+\.swift) in Sources \*/", project))
    on_disk = {path.name for folder in ("DuckSort", "Tests/DuckSortTests")
               for path in (package / folder).rglob("*.swift")}
    fix = "Run `xcodegen generate` in DuckSort/."
    found += [f"{name} is missing from the Xcode project. {fix}" for name in sorted(on_disk - listed)]
    found += [f"{name} is in the Xcode project but not on disk. {fix}" for name in sorted(listed - on_disk)]

    with (package / "DuckSort/Info.plist").open("rb") as file:
        version = plistlib.load(file)["CFBundleShortVersionString"]
    if f"## [v{version}]" not in (root / "CHANGELOG.md").read_text():
        found.append(f"CHANGELOG.md has no entry for v{version}, the version in Info.plist.")
    return found


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    found = problems(Path(__file__).resolve().parents[2])
    for problem in found:
        print(problem, file=sys.stderr)
    if found:
        sys.exit(1)
    print("Xcode project and changelog are up to date.")
