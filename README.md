# Wizard’s Bane reading edition

A text-first, responsive reader for J Adams’s current manuscript: a prologue, 46 numbered chapters, and an epilogue. The same static bundle runs at the GitHub Pages address used by CrownPages and under `/wizards-bane/read/` on LifePorch.

The reader provides chapter search, direct chapter links, adjustable text and spacing, paper/sepia/night colors, browser-local reading progress and bookmarks, plus EPUB and UTF-8 text downloads. It has no external libraries, trackers, or font requests. It fetches the narrative once and renders one chapter at a time. It requires an internet connection to first open the site; the downloadable EPUB is the offline edition. Bookmarks do not sync between devices or between the two sites.

The source prose and emphasis are preserved. Blank print-layout pages, five decorative rules, document comments, author reference notes following the epilogue, and all manuscript pictures are excluded. The Word original is retained separately and is never included in this repository.

Serve this directory with an ordinary static HTTP server. GitHub Pages can serve it from the root of `main`. Run `npm test` for edition boundaries, chapter routes, and saved-place validation.

To rebuild from an author-approved Word copy, install Pillow and run `python3 scripts/build_edition.py SOURCE.docx OUTPUT --date YYYY-MM-DD --story-end LAST_STORY_PARAGRAPH --report PRIVATE_REPORT.json`. Review the source boundary and chapter structure before rebuilding; do not publish the source file or report. Validate the full text sequence and EPUB structure before release. The edition identifier changes when the source changes, preventing bookmarks from an older manuscript from pointing to unrelated passages.

For the current manuscript, also pass `--chapter-titles chapter-titles.json`. The source omits titles for Chapters III–XXXIII. The supplement restores the 31 existing titles from the earlier published EPUB, matched by chapter narrative after the addition of Power and Choices. The builder checks the manuscript hash and rejects conflicting or unmatched mappings. All 46 numbered chapters show their title in contents, search, chapter headings, navigation, and EPUB contents. The edition identifier changes when the source changes so saved places cannot drift into unrelated text.
