# LEGO Education Grades 2–5 Lesson Reference Set

- **Status:** local reference set for owner review. Not approved curriculum content, not a rights decision, and not for redistribution.
- **Accessed:** 2026-12-06
- **Source:** <https://education.lego.com/en-us/lessons/>
- **Research report:** [`docs/research/2026-12-06-lego-education-grades-2-5-instruction-materials.md`](../../../../../../research/2026-12-06-lego-education-grades-2-5-instruction-materials.md)

## What this set contains

- **70 Markdown lesson notes** in `teacher-lessons-md/`: all 68 grade 2–5 lessons with a directly downloadable building-instruction PDF, plus two owner-requested no-PDF lessons (*Habitats* and *Your School Creation*).
- **61 lessons with PDFs** in `building-instructions/` and `teacher-lessons/`: the 68 PDF-capable lessons minus the seven owner-excluded lessons below.
- The nine owner-requested lessons are still in the Markdown set, marked `pdf_download: false` in their front matter, but have **no** BI or teacher PDF in this folder:

1. Animal Alarm
2. Treehouse Camp
3. Weightlifter
4. Winning Goal
5. Your School Creation
6. Trash Monster Machine
7. High-Tech Playground
8. Habitats
9. Literary Randomizer

The original research report still lists the full 68-lesson PDF set; this folder is the filtered working set. Any similarly named PDFs in the parent `Extended-Learning-Resources/` directory are pre-existing files and were not created by this download. The shared BricQ book B does contain the Weightlifter pages, but it is retained for the other *Winning with Science* lessons; no separate Weightlifter PDF was downloaded.

Each of the nine Markdown files also carries a `local_teacher_pdf` pointer and was reconciled against that existing parent-folder PDF. *Animal Alarm* and *Treehouse Camp* use the **FIRST® LEGO® League Explore** pages (`All Grades`, 2-lesson unit) because those are the pages their local PDFs were printed from; the other seven use the same lesson page as their PDF.

**File-level registry (2026-12-06).** `building-instruction-registry.json` / `.csv` is now the authoritative file-level index for this folder. It lists all **67** local BI-like files: 51 official BI PDFs, 4 duplicate PDFs, 2 teacher prints, and 10 written-guide files. Each record carries the SHA-256, byte size, page count, kind, duplicate link, shortlist tag and the paired written guide. Use this registry for file questions; the lesson-level counts above describe the original download set.

**Written companions (2026-12-06).** The Literary Randomizer guide now has eight companions in `building-instructions/`: `car-launcher`, `catapult`, `cooling-fan`, `crazy-floors`, `detecting-motion`, `flashing-snail`, `go-cart` and `grabber-building-guide.md`. Each follows the Literary guide format (page sections, “Pieces needed”, numbered steps) and is inferred from the page images; the original BI remains authoritative.

## Important: what “teacher instructions” means here

LEGO Education does not expose a separate teacher-guide PDF for these lessons. The sample `High-Tech Playground-lesson.pdf` is a browser print of the lesson page (Firefox → PDF). This folder therefore has two teacher-facing forms:

- `teacher-lessons/` — printable browser prints of each lesson page, produced with headless Edge.
- `teacher-lessons-md/` — the same lesson text extracted from the site’s page-data JSON into Markdown. **Use this as the primary agent-readable format.**

The Markdown includes the lesson description, key objectives, materials, standards, additional-resource links, lesson steps, warnings, images, code-stack links, and the student-material link. Each file has YAML front matter with the exact grade band, product, unit, lesson number, source URL, and access date.

## Folder layout

| Path | Contents |
|---|---|
| `building-instructions/` | Building-instruction PDFs, deduplicated by source file, plus written `*-building-guide.md` companions. |
| `teacher-lessons/` | One printed PDF per PDF-set lesson (61). |
| `teacher-lessons-md/` | One extracted Markdown file per lesson (70, including the nine Markdown-only lessons). |
| `building-instruction-registry.json` / `.csv` | File-level index of all 67 local BI-like files: hashes, page counts, kind, duplicate links and guide links. |
| `download-manifest.csv` / `.json` | Lesson-to-PDF mapping, byte sizes, status. |
| `markdown-manifest.csv` / `.json` | Lesson-to-Markdown mapping and source page-data URLs. |

## Rights

The LEGO Education legal notice limits downloads to non-commercial, home personal use and prohibits redistribution. These files are for local club reference only. Do not commit them to a public repository, republish them, or distribute them. Confirm written permission before printing or handing out copies for club use.

The owner states that this private, non-commercial use is also covered by an affiliation with First Inspire. That owner statement is recorded in the registry's `rights` block. It does not change the LEGO notice and does not permit redistribution. Keep the source PDFs and page images local; do not commit them.

## Reproduction notes

- Lesson page-data pattern: `https://education.lego.com/page-data<lesson-path>/page-data.json`.
- Building instructions come from the lesson’s `additionalResources` and/or `lessonSteps[].content[].file`.
- Teacher PDFs are headless-browser prints of the public lesson page; the Markdown is generated from the page-data JSON, not OCR.
- The generation scripts were kept outside the repository; the manifests record what was fetched.
