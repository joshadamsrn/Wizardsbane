# Wizard’s Bane reading edition

An illustrated, responsive reader for J Adams’s October 30, 2026 manuscript: a prologue, 46 numbered chapters, and an epilogue. The same static bundle runs at the GitHub Pages address used by CrownPages and under `/wizards-bane/read/` on LifePorch.

The reader provides chapter search, direct chapter links, adjustable text and spacing, paper/sepia/night colors, optional illustrations, browser-local reading progress and bookmarks, plus EPUB and UTF-8 text downloads. It has no external libraries, trackers, or font requests. It fetches the narrative once and renders one chapter at a time. It requires an internet connection to first open the site; the downloadable EPUB is the offline edition. Bookmarks do not sync between devices or between the two sites.

The source prose and emphasis are preserved. Blank print-layout pages, five decorative rules, document comments, and author reference notes following the epilogue are excluded. Source illustrations are optimized for the screen. The Word original is retained separately and is never included in this repository.

Serve this directory with an ordinary static HTTP server. GitHub Pages can serve it from the root of `main`. Run `npm test` for edition boundaries, chapter routes, and saved-place validation.

To rebuild from an author-approved Word copy, install Pillow and run `python3 scripts/build_edition.py SOURCE.docx OUTPUT --date YYYY-MM-DD --story-end LAST_STORY_PARAGRAPH --report PRIVATE_REPORT.json`. Review the source boundary and chapter structure before rebuilding; do not publish the source file or report. Validate the full text sequence and EPUB structure before release. The edition identifier changes when the source changes, preventing bookmarks from an older manuscript from pointing to unrelated passages.
