# DuckSort

A native macOS app for culling, tagging and sorting photos into folders. Swift 6,
SwiftUI, macOS 27+, Xcode 27+. How photographers use it is described in
[.github/copilot-instructions.md](.github/copilot-instructions.md). Read that before
changing a workflow.

This file is shared by every coding agent. `CLAUDE.md` links here, and
`.claude/skills/` links to `.agents/skills/`. Edit the real files.

## Repo map

The Swift package is in `DuckSort/`, one level below the repository root.

- `DuckSort/DuckSort/`: the app
  - `Models/`: `PhotoSet` (one photo and all its files), tags, export rules, preferences
  - `ViewModels/`: `PhotoLibraryViewModel` holds most app state. `PeopleReview` holds face review.
  - `Views/`: SwiftUI. The large viewer and its `LargeImageLoader` are in `Views/Layout/LargeImagePane.swift`.
  - `Utilities/`: `Metadata/` (EXIF, XMP, SQLite cache), `Transfers/` (copy, move, undo),
    `Cache/` (thumbnails, RAW previews), `Scanner/`, `AI/`, `Updates/`
- `DuckSort/Tests/DuckSortTests/`: Swift Testing suites
- `DuckSort/MetadataHelper/`: builds the bundled Perl and ExifTool
- `DuckSort/scripts/`: repository check and face model tools
- `DuckSort/docs/`: measurements and interoperability results. Files under
  `docs/superpowers/` and `docs/security/` are dated records. Leave them as written.

## Commands

Run from `DuckSort/`.

```sh
MetadataHelper/prepare-stamping.sh   # once per checkout, and after deleting .build
swift build
swift test
swift test --filter SidecarWriteTests
xcodegen generate                    # after adding, renaming or deleting a Swift file
python3 -B scripts/check_repo.py     # Xcode project and changelog are up to date
```

Before calling work done, run `swift test` and `check_repo.py` and read the output.
After pushing, check the CI result too: passing on one Mac does not prove the timing
is safe on a slower one.

## Rules

### Never lose a photographer's work

- A photo is a family: RAW, HEIF, JPEG, `.photo-edit`, `.duckdevelop`,
  `.duckdevelop-fx` and `.xmp`. Copy, move, undo and count them together. A new
  sidecar type must work in folder scans, single-file imports, live updates and
  transfers (`0717061` fixed the places the first version missed).
- Delete an original only after every file in its family has been copied (`649b15d`).
- Leave an unreadable or conflicting sidecar untouched and tell the user
  (`96458cb`, `a49d01c`). Change only the fields being edited, and keep the rest of
  the file's bytes (`6a8cfd2`).
- Refuse symlinked sidecars, and keep routed output inside the chosen destination
  (`1de46d4`, `435909e`).

### Treat photo files as untrusted input

- Check offsets and lengths in RAW files by subtracting from the space left. Adding
  first can overflow. Reject short reads (`af1a8fe`). Test with truncated and
  corrupt files.

### Keep the main thread free

- No file, SQLite or image decoding work on the main actor. Even `stat()` stalled
  scrolling (`3cd7239`). For an immediate answer, use an in-memory lookup such as
  `ThumbnailSource.peek`, then verify in the background.
- Cancel work for photos the user has scrolled past.
- Measure performance changes and record the numbers. The thumbnail pack cache was
  added in `57cf99d` and removed in `3cd7239`. Benchmarks live in
  `docs/CullingWritePerformance.md`.

### Keep every cache honest

- Thumbnails, large images, face crops and SQLite metadata are cached separately. A
  change to a photo or its sidecar must reach each one that holds it. Undo, clear and
  captions once skipped SQLite (`af1a8fe`).
- Key caches by file version with `ThumbnailSource`, captured before decoding (`297028f`).
- Any cache can be emptied at any moment by a memory warning. Use the value you were
  given. Do not store it and look it up again.

### Keep tests away from real user data

- Pass temporary locations: `TagStore(storeURL:)`, `TagPackLibrary(storeURL:)`,
  `SQLiteMetadataCache(databaseURL:)`, and `TempDir.make()` for files. The default
  initializers open the user's own data.
- Use `PhotoLibraryViewModel.isRunningUnitTests` for startup work that tests must
  skip. Checking for XCTest alone misses the Swift Testing runner (`f346edd`).
- Suites run in parallel. Tests that empty or depend on `LargeImageLoader`'s shared
  cache belong in the serialized `PeopleWorkspaceTests`.
- Wait for a condition with a deadline. A fixed sleep fails on slower CI machines.

### SwiftUI

- Give views a stable identity. Putting the photo ID in a toolbar item's identity
  rebuilt it on every photo (`40ab4b1`).
- Keep `.commands` blocks to ten children. A longer one built locally and broke CI
  for several releases (`9180d0c`).
- Split large expressions the compiler struggles to type-check.

## Workflow

- Work on a branch and open a pull request. CI runs on pull requests and on `main`.
- Keep `main` green. If it is red, fix that first.
- Use the `commit-messages` skill for every commit and the `release` skill for every release.
- Review against [REVIEW.md](REVIEW.md) before asking for a merge.
- `PhotoLibraryViewModel.swift` is over 4,500 lines and changes in most fixes. Put new
  logic in its own type where it can be tested alone.
