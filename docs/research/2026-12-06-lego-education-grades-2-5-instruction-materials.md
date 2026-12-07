# LEGO Education Lessons, Grades 2–5, with Downloadable Building Instructions

- **Status:** Research input for owner review. Not a rights decision, content approval, or implementation authorization.
- **Date / access date:** 2026-12-06
- **Question:** Which LEGO Education lessons/units for grades 2–5 expose directly downloadable building-instruction PDFs (not teacher guides, worksheets, rubrics, or videos), and what are the exact resource URLs?
- **Scope:** the public `en-us` LEGO Education lessons catalogue and its official product-resource pages. Includes every grade band that overlaps grades 2–5. Excludes grade 1, PreK–K, grades 6–12, login-gated content, and third-party copies.
- **Primary surface:** <https://education.lego.com/en-us/lessons/>
- **Basis:** public site review, site API and Gatsby page-data, official product-resource pages, and the LEGO Education legal notice. No login-gated content, no PDFs committed to the repository, no copyrighted content reproduced.
- **Working set:** see [`2026-12-06-lego-education-grades-2-5-filtered-set.md`](2026-12-06-lego-education-grades-2-5-filtered-set.md) for the 70 Markdown notes, 61-lesson PDF set, and 9 Markdown-only lessons.

---

## 1. Executive answer

The site’s own search API returned **464 lessons** and **41 unit plans** for `en-us` on 2026-12-06. Filtering to every grade label that overlaps grades 2–5 (`K-2`, `Grades 1-2`, `Grade 2`, `Grades 3-5`, `Grade 3`, `Grade 4`, `Grade 5`, `Grades 1-5`) produced **118 lessons** directly; two more *Great Adventures* lessons whose search records are mislabelled `All Grades` were resolved from the unit page, for **120 lessons** total.

Of those 120 lessons:

- **68 lessons** expose at least one **directly downloadable building-instruction PDF** in the lesson page or on the official SPIKE Essential building-instructions page.
- **52 lessons** do not. Four of those 52 link only to *other* models’ building instructions as design inspiration; the other 48 have no building-instruction PDF at all.
- The 68 lessons point to **56 distinct PDF files** (some PDFs are shared across lessons, notably the BricQ Motion Essential instruction books). All 68 lesson-to-PDF links returned `HTTP 200` with `content-type: application/pdf` on 2026-12-06. The distinct files total about **433 MB**, dominated by the two BricQ Motion Essential books (99 MB and 58 MB).
- **The grade-specific SPIKE Essential units are the exception.** The 20 lessons labelled `Grade 2`, `Grade 3`, `Grade 4`, or `Grade 5` (the units *Science in Nature and Our Daily Life*, *Animals and their Environments*, *Science Connections*, and *Science We Cannot See*) have **zero** downloadable building-instruction PDFs in their lesson resources. Their building instructions appear to live in the SPIKE App; that inference is marked unverified below.
- Building-instruction PDFs cluster in the **band-labelled** SPIKE Essential units (`Grades 1-2`, `Grades 3-5`), the two BricQ Motion Essential units (`K-2`, `Grades 3-5`), and the legacy `Grades 1-5` WeDo 2.0 / Simple Machines / Early Simple Machines lessons.

**Recommended shortlist for a club:** *Simple Machines* (8/8 lessons, small PDFs, no coding), *Early Simple Machines* (8/12), BricQ Motion Essential *Train to Win* (7/7) and *Winning with Science* (7/7), then the SPIKE Essential units *Quirky Creations* (6/8), *Happy Traveler* (6/7), *Crazy Carnival Games* (6/7), *Amazing Amusement Park* (6/8), and *Great Adventures* (6/7). See §11.

**Rights caveat:** the LEGO Education legal notice limits downloads to “non-commercial, home personal use” and prohibits redistribution. A school club is not obviously “home personal use”. Link to the PDFs; do not commit them; confirm permission before printing or redistributing for a club. See §9.

---

## 2. Methodology

### 2.1 The lessons index is client-rendered

`https://education.lego.com/en-us/lessons/` is a Gatsby 5.16.1 page. The raw HTML is about 91 KB and contains no lesson cards or lesson links; only navigation and page shell. A plain fetch therefore cannot enumerate the catalogue.

- Index: <https://education.lego.com/en-us/lessons/>
- Sitemap index referenced by `robots.txt`: <https://education.lego.com/sitemap/sitemap-index.xml>
- Sitemap file: <https://education.lego.com/sitemap/sitemap-0.xml> — 13,023 URLs, but only **one** `en-us/lessons` URL (the index itself). Lesson detail pages are not in the sitemap.

### 2.2 GraphQL endpoint and operation

The application bundle configures an Apollo client at `/api/v1/graphql`:

- Endpoint: <https://education.lego.com/api/v1/graphql>
- Introspection is disabled (the server replied `{"errors":[{"message":"Introspection is disabled"}]}`).
- The `lessonsLandingPage` operation was recovered from the lessons page component chunk: `component---src-app-pages-lessons-landing-page-lessons-landing-page-tsx-c710b36c9a588398816e.js` (served from the site root).
- Variables used: `locale: "en-us"`, empty `searchTerm`, `lessonsLimit: 500`, `unitPlansLimit: 200`, no product/subject/grade filters. Response: `searchLessons.totalHits = 464`, `searchUnitPlans.totalHits = 41`.

The operation returns, per lesson: `title`, `url`, `description`, `imageUrl`, `grades.value`, `product.value`, `subjects.value`, `duration`, `level`, `index`, `unitPlanTitle`, `isHybrid`. Per unit: title, URL, grade, products, subjects, `numberOfLessons`, STEAM counts.

The grade filter facet returned these exact labels and counts: `Grade 2` (6), `Grade 3` (6), `Grade 4` (6), `Grade 5` (6), `K-2` (8), `Grades 1-2` (31), `Grades 3-5` (36), `Grades 1-5` (31), plus `PreK-K`, `Grades 6-8`, `Grades 9-12`, `All Grades`, `Grade 1`. Facet counts do not sum to the 464 returned lessons (they sum to 505), so they were used only to discover labels, not as totals.

### 2.3 Lesson detail extraction

Each lesson has a Gatsby page-data JSON at `https://education.lego.com/page-data<lesson-path>/page-data.json`. Example:

- <https://education.lego.com/page-data/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-matter/page-data.json>

Relevant fields:

- `result.pageContext.lesson.lessonInfo` — title, grade, duration, level.
- `result.pageContext.lesson.mainNavigation` — unit title, unit URL, lesson number/count.
- `result.pageContext.lesson.teacherSupport.additionalResources` — named resource list with direct asset URLs.
- `result.pageContext.lesson.lessonSteps` — step content, including `__dataType: "file"` nodes with `buttonText` and a direct PDF URL.
- `result.pageContext.lesson.studentMaterialUrl` — student worksheet page (worksheet content, not building instructions).

All 120 candidate lesson pages returned HTTP 200 on HEAD.

### 2.4 Building-instruction classification rules

A resource was counted as a **building-instruction PDF** only when one of these was true:

1. The resource name or file name says “Building instructions”, “Building instructions book”, “(Building Instructions)”, “principle-bi”, or `-bi`.
2. A lesson-step `file` node has button text `VIEW BUILDING INSTRUCTIONS` or `View Building Instruction` and the target is a PDF.
3. The official SPIKE Essential product-resource page lists the PDF under `buildingInstruction.buildingInstructions` (used for two lessons whose lesson pages do not link their model PDF).

Excluded as non-building-instruction: Introduction, Curriculum Grid, Glossary, Element Survey, Classroom Management Tips, Teacher Assessment, Student Self-Assessment, Student Worksheet, Assessment Rubric, Activity Brief, Lesson Presentation, Hybrid Learning resources, videos, and general design-process posters.

**Related-only** is a separate flag for four Early Simple Machines “Design Brief” lessons that link to *other* models’ building instructions as examples, not to the model the lesson asks students to design. They are not counted in the 68.

### 2.5 Verification

- Every lesson page (120) was checked with HTTP HEAD: all 200.
- Every lesson-specific building-instruction URL (68 lesson links; 56 distinct files) was checked with HTTP HEAD: all `200`, all `application/pdf`.
- Four representative PDFs were opened with `pdftotext` to confirm they are step-by-step building instructions rather than teacher guides: `U3L6.pdf`, `pulleys-principle-bi.pdf`, `car-launcher-building-instructions.pdf`, and `grabber.pdf`. Their first pages show part quantities/step numbering and, where present, the set number.
- The remaining PDFs were verified by HTTP headers plus the site’s own resource labelling. They were not content-reviewed page by page; the large BricQ books were not downloaded in full.

### 2.6 What was blocked or limited

Nothing was blocked. The site permits `User-agent: *` and all requests were anonymous. Limits are structural, not access-control:

- GraphQL introspection is disabled; field names had to be recovered from the JavaScript bundle.
- The 41 unit plans returned by search omit legacy units (Simple Machines, Early Simple Machines, WeDo 2.0, Maker, Mini Lessons), even though their lesson pages are live and were returned by lesson search. Their unit URLs were taken from `mainNavigation.unitPlanUrl`.
- Two Great Adventures lessons (*Animal Alarm*, *Treehouse Camp*) are returned by search under `All Grades` and the *FIRST LEGO League Explore* unit, with different URLs. Their Great Adventures unit pages resolve them to `Grades 1-2`; those are the URLs used here. Duplicate FLL pages exist.
- No non-`en-us` locale was tested; no logged-in session was used.

---

## 3. How to read the tables

- **Grade band** is the exact label returned by the site, not a normalised band. A lesson labelled `K-2`, `Grades 1-2`, `Grades 1-5`, or `Grades 3-5` is included because the band overlaps grades 2–5. A lesson labelled `Grade 2`…`Grade 5` is included exactly.
- **Product** is the kit named by the site. Set numbers are in §7.
- **BI PDF?** in Table A: `Yes — PDF (verified)` means a lesson-specific building-instruction PDF is linked and returned HTTP 200; `Related only` means the lesson links other models’ BIs as examples; `—` means none found.
- **Resource name** in Table B is the site’s label verbatim, including page ranges for the BricQ books.
- All URLs are direct asset URLs under `assets.education.lego.com`; no login, token, or cookie is needed for the asset itself in the `en-us` locale.

---

## 4. Table A — all grade 2–5 lessons found (120)

Source: lessons search API and lesson page-data, 2026-12-06. Each lesson title links to its public lesson page.

| Lesson | Unit | Grade band (exact) | Subject(s) | Product | BI PDF? |
|---|---|---|---|---|---|
| [Dog Obstacle Course](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/dog-obstacle-course) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Get Up and Dance](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/get-up-and-dance) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Hockey Practice](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/hockey-practice) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Push Car Derby](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/push-car-derby) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Relay Race](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/relay-race) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Sail Car](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/sail-car) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Tightrope Walker](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/tightrope-walker) | Train to Win | K-2 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Classic Carousel](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-classic-carousel) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Remix the Ride](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-remix-the-ride) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | — |
| [Snack Stand](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-snack-stand) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [The Fast Lane](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-fast-lane) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [The Most Amazing Amusement Park](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-most-amazing-amusement-park) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | — |
| [The Perfect Swing](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-perfect-swing) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [The Spinning Ferris Wheel](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-spinning-ferris-wheel) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Twirling Teacups](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-twirling-teacups) | Amazing Amusement Park | Grades 1-2 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Animal Alarm](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-animal-alarm) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [Arctic Ride](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-arctic-ride) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [Boat Trip](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-boat-trip) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [Cave Car](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-cave-car) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [The Great Desert Adventure](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-the-great-desert-adventure) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | — |
| [Treehouse Camp](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-treehouse-camp) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [Underwater Quest](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-underwater-quest) | Great Adventures | Grades 1-2 | STEAM, Computer Science, Storytelling | SPIKE™ Essential | Yes — PDF (verified) |
| [Car Launcher](https://education.lego.com/en-us/lessons/esm/car-launcher) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Crossing Crocodile River](https://education.lego.com/en-us/lessons/esm/crossing-crocodile-river) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Related only |
| [Hot Day](https://education.lego.com/en-us/lessons/esm/hot-day) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Related only |
| [Ice Hockey Player](https://education.lego.com/en-us/lessons/esm/ice-hockey-player) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Measuring Car](https://education.lego.com/en-us/lessons/esm/measuring-car) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Pinwheel](https://education.lego.com/en-us/lessons/esm/pinwheel) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Raft](https://education.lego.com/en-us/lessons/esm/raft) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Sam's New Dog](https://education.lego.com/en-us/lessons/esm/sams-new-dog) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Scarecrow](https://education.lego.com/en-us/lessons/esm/scarecrow) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Related only |
| [Seesaw](https://education.lego.com/en-us/lessons/esm/seesaw) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Spinning Tops](https://education.lego.com/en-us/lessons/esm/spinning-tops) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Yes — PDF (verified) |
| [Swing](https://education.lego.com/en-us/lessons/esm/swing) | Early Simple Machines | Grades 1-2 | STEAM, Science, Technology, Math | Early Simple Machines Set | Related only |
| [Cooling Fan](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/cooling-fan) | Mini Lessons | Grades 1-2 | Engineering, STEAM, Coding | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Glowing Snail](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/glowing-snail) | Mini Lessons | Grades 1-2 | Engineering, STEAM, Coding | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Moving Satellite](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/moving-satellite) | Mini Lessons | Grades 1-2 | Engineering, STEAM, Coding | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Spy Robot](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/spy-robot) | Mini Lessons | Grades 1-2 | Engineering, STEAM, Coding | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Classify and Choose Materials](https://education.lego.com/en-us/lessons/spikeessential-Science-in-Nature-and-Our-Daily-Life/spikeessential-Classify-and-Choose-Materials) | Science in Nature and Our Daily Life | Grade 2 | STEAM, Science | SPIKE™ Essential | — |
| [Habitats](https://education.lego.com/en-us/lessons/spikeessential-Science-in-Nature-and-Our-Daily-Life/spikeessential-habitats) | Science in Nature and Our Daily Life | Grade 2 | STEAM, Science | SPIKE™ Essential | — |
| [Pollination](https://education.lego.com/en-us/lessons/spikeessential-Science-in-Nature-and-Our-Daily-Life/spikeessential-Pollination) | Science in Nature and Our Daily Life | Grade 2 | STEAM, Science | SPIKE™ Essential | — |
| [Protection from Wind](https://education.lego.com/en-us/lessons/spikeessential-Science-in-Nature-and-Our-Daily-Life/spikeessential-Protection-from-Wind) | Science in Nature and Our Daily Life | Grade 2 | STEAM, Science | SPIKE™ Essential | — |
| [Redesigning to Make New Objects](https://education.lego.com/en-us/lessons/spikeessential-Science-in-Nature-and-Our-Daily-Life/spikeessential-Redesigning-to-Make-New-Objects) | Science in Nature and Our Daily Life | Grade 2 | STEAM, Science | SPIKE™ Essential | — |
| [Bobsled](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/bobsled) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Cheering Crowd](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/cheering-crowd) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Free Throw](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/free-throw) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Gravity Car Derby](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/gravity-car-derby) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Race Car](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/race-car) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Track and Field](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/track-and-field) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Weightlifter](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/weightlifter) | Winning with Science | Grades 3-5 | Science, STEAM | BricQ Motion Essential | Yes — PDF (verified) |
| [Big Bus](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-big-bus) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Cable Car](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-cable-car) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Get Around Town](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-get-around-town) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | — |
| [Hovering Helicopter](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-hovering-helicopter) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [River Ferry](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-river-ferry) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Swamp Boat](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-swamp-boat) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Taxi! Taxi!](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-taxi-taxi) | Happy Traveler | Grades 3-5 | STEAM, Computer Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Big Little Helper](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-big-little-helper) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Good Morning Machine](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-good-morning-machine) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [High-Tech Playground](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-high-tech-playground) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Literary Randomizer](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-literary-randomizer) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Loads of Laundry](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-loads-of-laundry) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | — |
| [Trash Monster Machine](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-trash-monster-machine) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Winning Goal](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-winning-goal) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | Yes — PDF (verified) |
| [Your School Creation](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-your-school-creation) | Quirky Creations | Grades 3-5 | STEAM, Engineering | SPIKE™ Essential | — |
| [A-Maze-Ing](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-a-maze-ing) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Avoid the Edge](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-avoid-the-edge) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Bowling Fun](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-bowling-fun) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Creative Carnival Games](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-creative-carnival-games) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | — |
| [High Stick Hockey](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-high-stick-hockey) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Junior Pinball](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikessential-junior-pinball) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Mini Mini-Golf](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-mini-mini-golf) | Crazy Carnival Games | Grades 3-5 | STEAM, Science | SPIKE™ Essential | Yes — PDF (verified) |
| [Create A Critter](https://education.lego.com/en-us/lessons/spike-and-bricq-motion-essential-combined/spike-essential-and-bricq-motion-essential-create-a-critter) | Essential Combined | Grades 3-5 | STEAM, Engineering, Science, Coding | BricQ Motion Essential | — |
| [Safe Crossing](https://education.lego.com/en-us/lessons/spike-and-bricq-motion-essential-combined/spike-essential-and-bricq-motion-essential-safe-crossing) | Essential Combined | Grades 3-5 | STEAM, Engineering, Science, Coding | BricQ Motion Essential | — |
| [Animal Behavior](https://education.lego.com/en-us/lessons/spike-essential-animals-and-their-environments/spike-essential-animal-behavior) | Animals and their Environments | Grade 3 | STEAM, Science | SPIKE™ Essential | — |
| [Animals in Their Habitats](https://education.lego.com/en-us/lessons/spike-essential-animals-and-their-environments/spike-essential-animals-in-their-habitats) | Animals and their Environments | Grade 3 | STEAM, Science | SPIKE™ Essential | — |
| [Life Cycles](https://education.lego.com/en-us/lessons/spike-essential-animals-and-their-environments/spike-essential-life-cycles) | Animals and their Environments | Grade 3 | STEAM, Science | SPIKE™ Essential | — |
| [Preparing for the Weather](https://education.lego.com/en-us/lessons/spike-essential-animals-and-their-environments/spike-essential-preparing-for-the-weather) | Animals and their Environments | Grade 3 | STEAM, Science | SPIKE™ Essential | — |
| [Solving Problems When Environments Change](https://education.lego.com/en-us/lessons/spike-essential-animals-and-their-environments/spike-essential-solving-problems-when-environments-change) | Animals and their Environments | Grade 3 | STEAM, Science | SPIKE™ Essential | — |
| [Animal Structures](https://education.lego.com/en-us/lessons/spikeessential-science-connections/spikeessential-animal-structures) | Science Connections | Grade 4 | STEAM, Science | SPIKE™ Essential | — |
| [Energy Resources](https://education.lego.com/en-us/lessons/spikeessential-science-connections/spikeessential-energy-resources) | Science Connections | Grade 4 | STEAM, Science | SPIKE™ Essential | — |
| [How Eyes See](https://education.lego.com/en-us/lessons/spikeessential-science-connections/spikeessential-how-eyes-see) | Science Connections | Grade 4 | STEAM, Science | SPIKE™ Essential | — |
| [Information Transfer](https://education.lego.com/en-us/lessons/spikeessential-science-connections/spikeessential-information-transfer) | Science Connections | Grade 4 | STEAM, Science | SPIKE™ Essential | — |
| [Prepare for Natural Hazards](https://education.lego.com/en-us/lessons/spikeessential-science-connections/spikeessential-prepare-for-natural-hazards) | Science Connections | Grade 4 | STEAM, Science | SPIKE™ Essential | — |
| [Daytime and Nighttime](https://education.lego.com/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-daytime-nighttime) | Science We Cannot See | Grade 5 | STEAM, Science | SPIKE™ Essential | — |
| [Energy Flow](https://education.lego.com/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-energy-flow) | Science We Cannot See | Grade 5 | STEAM, Science | SPIKE™ Essential | — |
| [Gravity](https://education.lego.com/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-gravity) | Science We Cannot See | Grade 5 | STEAM, Science | SPIKE™ Essential | — |
| [Matter](https://education.lego.com/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-matter) | Science We Cannot See | Grade 5 | STEAM, Science | SPIKE™ Essential | — |
| [Protect the Environment](https://education.lego.com/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-protect-environment) | Science We Cannot See | Grade 5 | STEAM, Science | SPIKE™ Essential | — |
| [Animal Senses](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/animal-senses) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | — |
| [City Safety](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/city-safety) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | — |
| [Emotional Design](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/emotional-design) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | — |
| [Grabbing Objects](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/grabbing-objects) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Inspection](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/inspection) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | — |
| [Moonbase](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/moonbase) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Send Messages](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/send-messages) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Volcano Alert](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/volcano-alert) | Computational Thinking | Grades 1-5 | Coding, STEAM, Science, Engineering | WeDo 2.0 Core Set | Yes — PDF (verified) |
| [Make a Cartoon](https://education.lego.com/en-us/lessons/maker-elementary/make-a-cartoon) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Castle Mechanism or Simple Machine](https://education.lego.com/en-us/lessons/maker-elementary/make-a-castle-mechanism-or-simple-machine) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Classroom Helper](https://education.lego.com/en-us/lessons/maker-elementary/make-a-classroom-helper) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Dancing Robot](https://education.lego.com/en-us/lessons/maker-elementary/make-a-dancing-robot) | Maker | Grades 1-5 | Maker, STEAM, Engineering | WeDo 2.0 Core Set | — |
| [Make a Digital Accessory](https://education.lego.com/en-us/lessons/maker-elementary/digital-accessory) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Game](https://education.lego.com/en-us/lessons/maker-elementary/make-a-game) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Life Hack](https://education.lego.com/en-us/lessons/maker-elementary/make-a-life-hack) | Maker | Grades 1-5 | Maker, STEAM, Engineering | WeDo 2.0 Core Set | — |
| [Make a Mascot](https://education.lego.com/en-us/lessons/maker-elementary/make-a-mascot) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Mechanical Friend](https://education.lego.com/en-us/lessons/maker-elementary/make-a-mechanical-friend) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Mechanical Toy](https://education.lego.com/en-us/lessons/maker-elementary/make-a-mechanical-toy) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Repeated Pattern](https://education.lego.com/en-us/lessons/maker-elementary/repeated-pattern) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Simple Machine to Move Something](https://education.lego.com/en-us/lessons/maker-elementary/make-a-simple-machine-to-move-something) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make a Sound Machine](https://education.lego.com/en-us/lessons/maker-elementary/make-a-sound-machine) | Maker | Grades 1-5 | Maker, STEAM, Engineering | WeDo 2.0 Core Set | — |
| [Make a Wearable](https://education.lego.com/en-us/lessons/maker-elementary/wearables) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Make an Amusement Park Ride](https://education.lego.com/en-us/lessons/maker-elementary/make-an-amusement-park-ride) | Maker | Grades 1-5 | Maker, STEAM, Engineering | Simple Machines Set | — |
| [Catapult](https://education.lego.com/en-us/lessons/sm/catapult) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Crazy Floors](https://education.lego.com/en-us/lessons/sm/crazy-floors) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Go-Cart](https://education.lego.com/en-us/lessons/sm/go-cart) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Merry-Go-Round](https://education.lego.com/en-us/lessons/sm/merry-go-round) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Simple Machines – Principle Models: Gears](https://education.lego.com/en-us/lessons/sm/gears) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Simple Machines – Principle Models: Levers](https://education.lego.com/en-us/lessons/sm/levers) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Simple Machines – Principle Models: Pulleys](https://education.lego.com/en-us/lessons/sm/pulleys) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |
| [Simple Machines – Principle Models: Wheels and Axles](https://education.lego.com/en-us/lessons/sm/wheels-and-axles) | Simple Machines | Grades 1-5 | Science, Technology, Engineering, Math | Simple Machines Set | Yes — PDF (verified) |

---

## 5. Table B — shortlist with a directly downloadable building-instruction PDF (68)

All links returned `HTTP 200`, `content-type: application/pdf`, on 2026-12-06. Sizes are from the HTTP `Content-Length` header. “Building instructions (product-page download)” marks the two SPIKE Essential lessons whose PDF is exposed on the product-resource page rather than the lesson page. The 68 rows resolve to 57 distinct asset URLs and 56 distinct files by filename+size; the one extra URL is the same BricQ book B served under two asset IDs.

**Confidence:** link validity is **high** for all 68 rows (HTTP 200, correct MIME type). Content confidence is **high** for the four sampled PDFs and for resources whose name explicitly says building instructions; it is **medium** for the remaining files because only HTTP headers and the site’s labels were checked.

| Lesson | Grade band | Product | Resource name | PDF | Size | Verification |
|---|---|---|---|---|---|---|
| [Dog Obstacle Course](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/dog-obstacle-course) | K-2 | BricQ Motion Essential | Building instructions book "A," pages 2-3 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Get Up and Dance](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/get-up-and-dance) | K-2 | BricQ Motion Essential | Building instructions book, "A," pages 4 - 10 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Hockey Practice](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/hockey-practice) | K-2 | BricQ Motion Essential | Building instructions book "A," pages 12 - 26 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Push Car Derby](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/push-car-derby) | K-2 | BricQ Motion Essential | Building instructions book "A," pages 28 - 46 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Relay Race](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/relay-race) | K-2 | BricQ Motion Essential | Building instructions, book "A" | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Sail Car](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/sail-car) | K-2 | BricQ Motion Essential | Building instructions book "A," pages 62 - 70 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Tightrope Walker](https://education.lego.com/en-us/lessons/bricq-motion-train-to-win/tightrope-walker) | K-2 | BricQ Motion Essential | Building instructions book "A," pages 48 - 60 | [45401_BI_BK1_V143_6324969.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt3223e595e588756f/5f2bc49f327a6201d7eb995f/45401_BI_BK1_V143_6324969.pdf?locale=en-us) | 57.7 MB | HTTP 200 · application/pdf |
| [Classic Carousel](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-classic-carousel) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L2.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt27cf3aba3ebccf38/5f572f6c4b239959f43aa72a/U2L2.pdf?locale=en-us) | 1.5 MB | HTTP 200 · application/pdf |
| [Snack Stand](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-snack-stand) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L4.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltb21369f10028e76e/5f572faf5d8b0c45f0dbd1b5/U2L4.pdf?locale=en-us) | 5.3 MB | HTTP 200 · application/pdf |
| [The Fast Lane](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-fast-lane) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L1.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt9115adc81f968063/5f572fa44b239959f43aa72e/U2L1.pdf?locale=en-us) | 4.0 MB | HTTP 200 · application/pdf |
| [The Perfect Swing](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-perfect-swing) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L3.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltff64b9fa4934e499/5f572f9cead1c447eca8fdd1/U2L3.pdf?locale=en-us) | 3.5 MB | HTTP 200 · application/pdf |
| [The Spinning Ferris Wheel](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-the-spinning-ferris-wheel) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L6.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt0d2abaf129110763/5f572fa927a6ca5b5b1a6e45/U2L6.pdf?locale=en-us) | 4.3 MB | HTTP 200 · application/pdf |
| [Twirling Teacups](https://education.lego.com/en-us/lessons/spikeessential-amazing-amusement-park/spikeessential-twirling-teacups) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U2L5.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt217a2902a76735c3/5f572f8c49a42f5b6273a9db/U2L5.pdf?locale=en-us) | 2.9 MB | HTTP 200 · application/pdf |
| [Animal Alarm](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-animal-alarm) | Grades 1-2 | SPIKE™ Essential | Building instructions (product-page download) | [U1L4.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt4cf80f79607f606f/5f572f0917893b49bb3294e2/U1L4.pdf?locale=en-us) | 4.4 MB | HTTP 200 · application/pdf |
| [Arctic Ride](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-arctic-ride) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U1L2.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt422ad72d05bae50b/5f572ef4d4365e467aa95f1d/U1L2.pdf?locale=en-us) | 1.9 MB | HTTP 200 · application/pdf |
| [Boat Trip](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-boat-trip) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U1L1.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltf0bac8739bf2d2ae/5f572f02aa9c5d49b5c93176/U1L1.pdf?locale=en-us) | 2.8 MB | HTTP 200 · application/pdf |
| [Cave Car](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-cave-car) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U1L3.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blta692fd478e841396/5f572ef029f439476a01c7d9/U1L3.pdf?locale=en-us) | 1.5 MB | HTTP 200 · application/pdf |
| [Treehouse Camp](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-treehouse-camp) | Grades 1-2 | SPIKE™ Essential | Building instructions (product-page download) | [U1L6.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt221069b23f443fee/5f572f05d4365e467aa95f21/U1L6.pdf?locale=en-us) | 3.3 MB | HTTP 200 · application/pdf |
| [Underwater Quest](https://education.lego.com/en-us/lessons/spikeessential-great-adventures/spikeessential-underwater-quest) | Grades 1-2 | SPIKE™ Essential | Building instructions | [U1L5.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt28ff2a567cf5cdc0/5f572f0417893b49bb3294de/U1L5.pdf?locale=en-us) | 3.1 MB | HTTP 200 · application/pdf |
| [Car Launcher](https://education.lego.com/en-us/lessons/esm/car-launcher) | Grades 1-2 | Early Simple Machines Set | Car Launcher (Building Instructions) | [car-launcher-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltff5c49d1aa9a7b03/5ebaef35a14ca36cf1533448/car-launcher-building-instructions.pdf?locale=en-us) | 0.4 MB | HTTP 200 · application/pdf |
| [Ice Hockey Player](https://education.lego.com/en-us/lessons/esm/ice-hockey-player) | Grades 1-2 | Early Simple Machines Set | Ice Hockey Player (Building Instructions) | [ice-hockey-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6e40a24720c7d46f/5ebaef2913d9ed370e3f0317/ice-hockey-building-instructions.pdf?locale=en-us) | 0.4 MB | HTTP 200 · application/pdf |
| [Measuring Car](https://education.lego.com/en-us/lessons/esm/measuring-car) | Grades 1-2 | Early Simple Machines Set | Measuring Car (Building Instructions) | [measuring-car-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt226ce97a8f44cda8/5ebaef242a79326d92da1e93/measuring-car-building-instructions.pdf?locale=en-us) | 0.4 MB | HTTP 200 · application/pdf |
| [Pinwheel](https://education.lego.com/en-us/lessons/esm/pinwheel) | Grades 1-2 | Early Simple Machines Set | Pinwheel (Building Instructions) | [pinwheel-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt460cecb72bf08097/5ebaef19d58a3b6f37554b05/pinwheel-building-instructions.pdf?locale=en-us) | 0.3 MB | HTTP 200 · application/pdf |
| [Raft](https://education.lego.com/en-us/lessons/esm/raft) | Grades 1-2 | Early Simple Machines Set | Raft (Building Instructions) | [raft-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt1f9449789aed2eba/5ebaef19d58a3b6f37554b01/raft-building-instructions.pdf?locale=en-us) | 0.4 MB | HTTP 200 · application/pdf |
| [Sam's New Dog](https://education.lego.com/en-us/lessons/esm/sams-new-dog) | Grades 1-2 | Early Simple Machines Set | Sam's New Dog (Building Instructions) | [sams-new-dog-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltc824bc5a1f354b4c/5ebaef23d58a3b6f37554b1d/sams-new-dog-building-instructions.pdf?locale=en-us) | 0.4 MB | HTTP 200 · application/pdf |
| [Seesaw](https://education.lego.com/en-us/lessons/esm/seesaw) | Grades 1-2 | Early Simple Machines Set | Seesaw (Building Instructions) | [seesaw-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt9c0161e63e9588ac/5ebaef23d2c9335212d36580/seesaw-building-instructions.pdf?locale=en-us) | 0.3 MB | HTTP 200 · application/pdf |
| [Spinning Tops](https://education.lego.com/en-us/lessons/esm/spinning-tops) | Grades 1-2 | Early Simple Machines Set | Building Instructions | [spinning-tops-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blta6c61cfe71c41640/5ebaef0c0720d214461d22b8/spinning-tops-building-instructions.pdf?locale=en-us) | 0.3 MB | HTTP 200 · application/pdf |
| [Cooling Fan](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/cooling-fan) | Grades 1-2 | WeDo 2.0 Core Set | VIEW BUILDING INSTRUCTIONS | [cooling-fan-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltcfcbcecb3741200d/5ebe9fe0daab7c7c2a544c85/cooling-fan-instructions.pdf?locale=en-us) | 2.3 MB | HTTP 200 · application/pdf |
| [Glowing Snail](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/glowing-snail) | Grades 1-2 | WeDo 2.0 Core Set | VIEW BUILDING INSTRUCTIONS | [flashing-snail-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt5e0c7cabeedb6580/5ebe9fad2faa6a2560619b8c/flashing-snail-instructions.pdf?locale=en-us) | 1.7 MB | HTTP 200 · application/pdf |
| [Moving Satellite](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/moving-satellite) | Grades 1-2 | WeDo 2.0 Core Set | VIEW BUILDING INSTRUCTIONS | [moving-satellite-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt7967b7fc191ba11e/5ebea0686676f37c355e7f63/moving-satellite-instructions.pdf?locale=en-us) | 13.4 MB | HTTP 200 · application/pdf |
| [Spy Robot](https://education.lego.com/en-us/lessons/wedo-2-mini-lessons/spy-robot) | Grades 1-2 | WeDo 2.0 Core Set | VIEW BUILDING INSTRUCTIONS | [detecting-motion-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blte4945faeb2e65d44/5ebea0e3e806087c31d65cb5/detecting-motion-instructions.pdf?locale=en-us) | 7.8 MB | HTTP 200 · application/pdf |
| [Bobsled](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/bobsled) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 40 - 66 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6894abc3c9fda5d7/62c28e88529c844d786ff999/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Cheering Crowd](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/cheering-crowd) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” reference pages 2 - 3 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltff5f4792c5a1168c/636cbd64ac099710cb5f5fac/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Free Throw](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/free-throw) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 20 - 38 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6894abc3c9fda5d7/62c28e88529c844d786ff999/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Gravity Car Derby](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/gravity-car-derby) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 88 - 102 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltff5f4792c5a1168c/636cbd64ac099710cb5f5fac/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Race Car](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/race-car) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 4 - 18 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6894abc3c9fda5d7/62c28e88529c844d786ff999/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Track and Field](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/track-and-field) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 2 – 3 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6894abc3c9fda5d7/62c28e88529c844d786ff999/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Weightlifter](https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science/weightlifter) | Grades 3-5 | BricQ Motion Essential | Building instructions book “B,” pages 68 - 86 | [45401_BI_BK2_V143_6324972.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6894abc3c9fda5d7/62c28e88529c844d786ff999/45401_BI_BK2_V143_6324972.pdf?locale=en-us) | 99.0 MB | HTTP 200 · application/pdf |
| [Big Bus](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-big-bus) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L6.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt78943cfe8fcad767/61bac26e191c5560467dc51e/U3L6.pdf?locale=en-us) | 5.1 MB | HTTP 200 · application/pdf |
| [Cable Car](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-cable-car) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L5.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blta3c8901c4931f79e/5f57302ad4365e467aa95f2b/U3L5.pdf?locale=en-us) | 4.6 MB | HTTP 200 · application/pdf |
| [Hovering Helicopter](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-hovering-helicopter) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L3.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt4a781db4f91fa814/5f57301927a6ca5b5b1a6e4b/U3L3.pdf?locale=en-us) | 2.2 MB | HTTP 200 · application/pdf |
| [River Ferry](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-river-ferry) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L1.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blte0961649ada62484/5f57301dd0db724679d620a1/U3L1.pdf?locale=en-us) | 2.5 MB | HTTP 200 · application/pdf |
| [Swamp Boat](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-swamp-boat) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L4.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltccaa3a1dd4179dde/5f573022d0db724679d620a5/U3L4.pdf?locale=en-us) | 3.1 MB | HTTP 200 · application/pdf |
| [Taxi! Taxi!](https://education.lego.com/en-us/lessons/spikeessential-happy-traveler/spikeessential-taxi-taxi) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U3L2.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltad482daa5492437d/612e28618f8f7644bdf4d50b/U3L2.pdf?locale=en-us) | 3.0 MB | HTTP 200 · application/pdf |
| [Big Little Helper](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-big-little-helper) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L2.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt93ea077df67017ea/612e2a484a33fd4461328509/U5L2.pdf?locale=en-us) | 3.4 MB | HTTP 200 · application/pdf |
| [Good Morning Machine](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-good-morning-machine) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L1.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt4d5db7166adf0cd6/5f573135ac662d484762ac0c/U5L1.pdf?locale=en-us) | 1.3 MB | HTTP 200 · application/pdf |
| [High-Tech Playground](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-high-tech-playground) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L3.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt35c3f42c715a44fc/612e2ab78faa7a6bbfbfdb60/U5L3.pdf?locale=en-us) | 3.0 MB | HTTP 200 · application/pdf |
| [Literary Randomizer](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-literary-randomizer) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L6.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltcbb258835f290fe4/5f57314e29374c4763433dbf/U5L6.pdf?locale=en-us) | 3.1 MB | HTTP 200 · application/pdf |
| [Trash Monster Machine](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-trash-monster-machine) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L4.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltb566ed322268f5e5/5f57315229f439476a01c7eb/U5L4.pdf?locale=en-us) | 4.4 MB | HTTP 200 · application/pdf |
| [Winning Goal](https://education.lego.com/en-us/lessons/spikeessential-quirky-creations/spikeessential-winning-goal) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U5L5.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltd118b3deb9d24732/5f573141aa9c5d49b5c93184/U5L5.pdf?locale=en-us) | 2.1 MB | HTTP 200 · application/pdf |
| [A-Maze-Ing](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-a-maze-ing) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L4.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt5550700b02f80b17/5f5730d527a6ca5b5b1a6e4f/U4L4.pdf?locale=en-us) | 5.5 MB | HTTP 200 · application/pdf |
| [Avoid the Edge](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-avoid-the-edge) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L5.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltf90610f375c83877/602241519a7bfd14d273272f/U4L5.pdf?locale=en-us) | 4.3 MB | HTTP 200 · application/pdf |
| [Bowling Fun](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-bowling-fun) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L2.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltf77eaedc69ab50d2/5f5730c458d02047f3edc503/U4L2.pdf?locale=en-us) | 3.2 MB | HTTP 200 · application/pdf |
| [High Stick Hockey](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-high-stick-hockey) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L3.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt6293ac41751f6874/5f5730cc029d6345f1b4ebbb/U4L3.pdf?locale=en-us) | 3.9 MB | HTTP 200 · application/pdf |
| [Junior Pinball](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikessential-junior-pinball) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L6.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltb5904cc6744e5ab9/602242dd37c7bc6afba5277a/U4L6.pdf?locale=en-us) | 6.7 MB | HTTP 200 · application/pdf |
| [Mini Mini-Golf](https://education.lego.com/en-us/lessons/spikeessential-crazy-carnival-games/spikeessential-mini-mini-golf) | Grades 3-5 | SPIKE™ Essential | Building instructions | [U4L1.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt40a95bf6408c91e2/5f5730c44b239959f43aa736/U4L1.pdf?locale=en-us) | 3.2 MB | HTTP 200 · application/pdf |
| [Grabbing Objects](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/grabbing-objects) | Grades 1-5 | WeDo 2.0 Core Set | View Building Instruction | [grabber.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt073de915fb31a39e/5ebe5b2ebe9b3840956d4f53/grabber.pdf?locale=en-us) | 46.0 MB | HTTP 200 · application/pdf |
| [Moonbase](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/moonbase) | Grades 1-5 | WeDo 2.0 Core Set | VIEW BUILDING INSTRUCTIONS | [lunar-bi.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt660c34cc94b3f5a4/5ebe5a9a2a79326d92da7457/lunar-bi.pdf?locale=en-us) | 24.7 MB | HTTP 200 · application/pdf |
| [Send Messages](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/send-messages) | Grades 1-5 | WeDo 2.0 Core Set | View Building Instruction | [joystick.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt35a3f4a968ee7772/5ebe5a9143f5c97b99f9fd14/joystick.pdf?locale=en-us) | 8.5 MB | HTTP 200 · application/pdf |
| [Volcano Alert](https://education.lego.com/en-us/lessons/wedo-2-computational-thinking/volcano-alert) | Grades 1-5 | WeDo 2.0 Core Set | View Building Instruction | [volcano-alarm.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltbaa6f447a3f16ce9/5ebe5b0152b30679e962f036/volcano-alarm.pdf?locale=en-us) | 39.7 MB | HTTP 200 · application/pdf |
| [Catapult](https://education.lego.com/en-us/lessons/sm/catapult) | Grades 1-5 | Simple Machines Set | Catapult (Building Instructions) | [catapult-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt5e45d728c50dac85/5ebab365bb5bfa3fc780c9f5/catapult-building-instructions.pdf?locale=en-us) | 1.7 MB | HTTP 200 · application/pdf |
| [Crazy Floors](https://education.lego.com/en-us/lessons/sm/crazy-floors) | Grades 1-5 | Simple Machines Set | Crazy Floors (Building Instructions) | [crazy-floors-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt0bb59e30322cd91f/5ebab3c7b112c256a78ed49a/crazy-floors-building-instructions.pdf?locale=en-us) | 10.1 MB | HTTP 200 · application/pdf |
| [Go-Cart](https://education.lego.com/en-us/lessons/sm/go-cart) | Grades 1-5 | Simple Machines Set | Go-Cart (Building Instructions) | [go-cart-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blte6c38a2151a592a7/5ebab36f86edce522626141a/go-cart-building-instructions.pdf?locale=en-us) | 3.6 MB | HTTP 200 · application/pdf |
| [Merry-Go-Round](https://education.lego.com/en-us/lessons/sm/merry-go-round) | Grades 1-5 | Simple Machines Set | Merry-Go-Round (Building Instructions) | [merry-go-round-building-instructions.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blt39d31bc20209df71/5ebab36ab112c256a78ed48d/merry-go-round-building-instructions.pdf?locale=en-us) | 2.4 MB | HTTP 200 · application/pdf |
| [Simple Machines – Principle Models: Gears](https://education.lego.com/en-us/lessons/sm/gears) | Grades 1-5 | Simple Machines Set | Gears (Building Instructions) | [gears-principle-bi.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/blta8eec64bff3b80af/5ebab35435907b55c17a947d/gears-principle-bi.pdf?locale=en-us) | 2.6 MB | HTTP 200 · application/pdf |
| [Simple Machines – Principle Models: Levers](https://education.lego.com/en-us/lessons/sm/levers) | Grades 1-5 | Simple Machines Set | Levers (Building Instructions) | [levers-principle-bi.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltd851cc2e9b1c08d2/5ebab331396dc179efd13ac1/levers-principle-bi.pdf?locale=en-us) | 1.1 MB | HTTP 200 · application/pdf |
| [Simple Machines – Principle Models: Pulleys](https://education.lego.com/en-us/lessons/sm/pulleys) | Grades 1-5 | Simple Machines Set | Pulleys (Building Instructions) | [pulleys-principle-bi.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltf1eaf76feea691fd/5ebab359a7d2441377f16d44/pulleys-principle-bi.pdf?locale=en-us) | 2.4 MB | HTTP 200 · application/pdf |
| [Simple Machines – Principle Models: Wheels and Axles](https://education.lego.com/en-us/lessons/sm/wheels-and-axles) | Grades 1-5 | Simple Machines Set | Wheels and Axles (Building Instructions) | [wheel-and-axles-principle-bi.pdf](https://assets.education.lego.com/v3/assets/blt293eea581807678a/bltc5378f7d20602e78/5ebab34fa14ca36cf153297d/wheel-and-axles-principle-bi.pdf?locale=en-us) | 1.8 MB | HTTP 200 · application/pdf |

Four additional Early Simple Machines lessons link only to other models’ BIs as design examples and are therefore **not** in Table B:

| Lesson | Grade band | Links to (examples only) |
|---|---|---|
| [Swing](https://education.lego.com/en-us/lessons/esm/swing) | Grades 1-2 | raft, seesaw |
| [Crossing Crocodile River](https://education.lego.com/en-us/lessons/esm/crossing-crocodile-river) | Grades 1-2 | seesaw, pinwheel |
| [Scarecrow](https://education.lego.com/en-us/lessons/esm/scarecrow) | Grades 1-2 | ice hockey, Sam’s New Dog |
| [Hot Day](https://education.lego.com/en-us/lessons/esm/hot-day) | Grades 1-2 | pinwheel, spinning tops |

---

## 6. Unit summary

| Unit | Grade band | Product | Lessons in scope | With BI PDF | Note |
|---|---|---|---|---|---|
| Train to Win | K-2 | BricQ Motion Essential | 7 | 7 | Single 58 MB book A; page ranges per lesson. |
| Amazing Amusement Park | Grades 1-2 | SPIKE Essential | 8 | 6 | Two capstone/design lessons have no model PDF. |
| Great Adventures | Grades 1-2 | SPIKE Essential | 7 | 6 | Two PDFs only on the product-resource page; one capstone has none. |
| Early Simple Machines | Grades 1-2 | Early Simple Machines Set | 12 | 8 | Four design-brief lessons link other models only. |
| Mini Lessons | Grades 1-2 | WeDo 2.0 Core Set | 4 | 4 | Small model PDFs. |
| Winning with Science | Grades 3-5 | BricQ Motion Essential | 7 | 7 | Single 99 MB book B; page ranges per lesson. |
| Happy Traveler | Grades 3-5 | SPIKE Essential | 7 | 6 | One capstone has no model PDF. |
| Quirky Creations | Grades 3-5 | SPIKE Essential | 8 | 6 | Two capstone/design lessons have no model PDF. |
| Crazy Carnival Games | Grades 3-5 | SPIKE Essential | 7 | 6 | One capstone has no model PDF. |
| Essential Combined | Grades 3-5 | BricQ Motion Essential | 2 | 0 | Activity Brief only; no BI. |
| Science in Nature and Our Daily Life | Grade 2 | SPIKE Essential | 5 | 0 | No BI PDF; app-only inferred. |
| Animals and their Environments | Grade 3 | SPIKE Essential | 5 | 0 | No BI PDF; app-only inferred. |
| Science Connections | Grade 4 | SPIKE Essential | 5 | 0 | No BI PDF; app-only inferred. |
| Science We Cannot See | Grade 5 | SPIKE Essential | 5 | 0 | No BI PDF; app-only inferred. |
| Computational Thinking | Grades 1-5 | WeDo 2.0 Core Set | 8 | 4 | Four lessons have model PDFs; four do not. |
| Maker | Grades 1-5 | Simple Machines Set / WeDo 2.0 | 15 | 0 | Open-ended design challenges; no BI PDF. |
| Simple Machines | Grades 1-5 | Simple Machines Set | 8 | 8 | Small principle-model PDFs. |

---

## 7. Products, kits, and set numbers

| Product label | Set | Official product page | Used by these lessons |
|---|---|---|---|
| SPIKE™ Essential | 45345 | <https://education.lego.com/en-us/products/lego-education-spike-essential-set/45345> | 57 lessons; 30 with BI |
| BricQ Motion Essential | 45401 | <https://education.lego.com/en-us/products/lego-education-bricq-motion-essential/45401/> | 16 lessons; 14 with BI |
| Early Simple Machines Set | 9656 | <https://education.lego.com/en-us/product-resources/machines-and-mechanisms/early-simple-machines/building-instructions/> (product-resource page; product URL 404) | 12 lessons; 8 with BI |
| Simple Machines Set | 9689 (some lessons also cite 9684) | <https://education.lego.com/en-us/product-resources/machines-and-mechanisms/simple-machines/building-instructions/> | 20 lessons; 8 with BI (the other 12 are Maker lessons) |
| WeDo 2.0 Core Set | 45300 | <https://education.lego.com/en-us/products/lego-education-wedo-2-0-core-set/45300> | 15 lessons; 8 with BI |

The BricQ set number is confirmed by the instruction-book filenames (`45401_BI_BK1/BK2`) and the lesson resource labels. No purchase is required to download a PDF; the physical set is required to build the model.

---

## 8. Access conditions

- **Login:** none observed. Lesson pages and asset PDFs returned 200 to anonymous `curl` requests with no cookies or tokens. This was not tested with a logged-in session.
- **Region:** all work used `en-us`. Asset URLs carry `?locale=en-us`. No geo-block was encountered, but no other locale or country was tested.
- **Purchase:** not required to download. Required to build.
- **Cookies/consent:** no consent wall blocked the HTML, page-data, GraphQL, or PDF assets.
- **JavaScript:** the index needs JavaScript or the GraphQL/page-data route; plain HTML is not sufficient.

---

## 9. Rights and licensing

The LEGO Education legal notice states, in relevant part:

> “You may download material displayed on the Site for non-commercial, home personal use only, provided you keep intact all copyright, trademark and other proprietary notices. You may not, however, copy, reproduce, republish, upload, post, transmit or distribute in any way the contents of this Site including the text, images, audio and video for public or commercial purposes, without written permission from LEGO A/S.”

Source: <https://education.lego.com/en-us/support/legal-notice> (accessed 2026-12-06).

Implications for the club:

- Linking to the PDFs is safe; committing them to this repository is not.
- Printing or handing out copies to a club is arguably not “home personal use”. Treat that as needing permission or a legal review, not as settled.
- The site does not offer a separate open licence for these lesson PDFs. The building-instruction PDFs are copyrighted LEGO materials.
- This report therefore records **links and metadata only**. No PDF was committed and no page content was reproduced.

---

## 10. Gaps and unverified items

1. **App-only building instructions (unverified).** The four grade-specific SPIKE Essential units have no BI PDF in lesson resources. The unit copy tells teachers to use the SPIKE App, and the lessons’ `thingsYouWillNeed` mention the app, but this report did not open the app to confirm that every model has in-app instructions.
2. **Facet mismatch.** Grade facets sum to 505 while search returns 464 lessons. The cause was not investigated; likely retired/hidden items in facets. Totals in this report use the 464 returned lessons, not the facet sum.
3. **Search may omit retired lessons.** The 41 unit plans omit five legacy units whose lesson pages are live. Other retired lessons may exist that neither search nor sitemap exposes.
4. **Duplicate lesson pages.** *Animal Alarm* and *Treehouse Camp* exist under both *Great Adventures* (`Grades 1-2`) and *FIRST LEGO League Explore* (`All Grades`). The report uses the *Great Adventures* pages and does not double-count the FLL duplicates.
5. **Content verification is sampled, not exhaustive.** Four PDFs were opened to confirm layout. The other 52 distinct files were verified by HTTP headers and official labelling only. The 99 MB and 58 MB BricQ books were not downloaded in full.
6. **No page-count or print-cost analysis.** Sizes are recorded; page counts were not extracted for every file.
7. **Rights are not resolved for club use.** See §9.
8. **`All Grades` lessons.** Two FLL Explore duplicates carry `All Grades`; they are represented via their `Grades 1-2` Great Adventures pages. No other `All Grades` lesson was found in the result set, despite the facet showing a count of 3.
9. **Grade 1 excluded.** Five returned lessons labelled `Grade 1` were excluded because the label does not overlap grades 2–5, even though they may be useful for a mixed club.

---

## 11. Recommended shortlist

### Best fit if the club wants building-first, low-coding lessons

1. **Simple Machines — 8 lessons, `Grades 1-5`, Simple Machines Set (9689).** Every lesson has a small (1.1–10.1 MB) principle-model PDF: levers, wheels and axles, gears, pulleys, catapult, go-cart, merry-go-round, crazy floors. No coding. Best ratio of preparation to building.
   - Unit: <https://education.lego.com/en-us/lessons/sm>
   - Product BI library: <https://education.lego.com/en-us/product-resources/machines-and-mechanisms/simple-machines/building-instructions/>
2. **Early Simple Machines — 8 of 12 lessons, `Grades 1-2`, set 9656.** Small PDFs (0.3–0.4 MB). The four design-brief lessons (Swing, Crossing Crocodile River, Scarecrow, Hot Day) have no model PDF of their own; they link other models as inspiration.
   - Unit: <https://education.lego.com/en-us/lessons/esm>
3. **BricQ Motion Essential — Train to Win (7/7, `K-2`) and Winning with Science (7/7, `Grades 3-5`).** Complete BI coverage, but each unit is one very large book (58 MB and 99 MB) with per-lesson page ranges. Good if the club can download once and print selected pages.
   - <https://education.lego.com/en-us/lessons/bricq-motion-train-to-win>
   - <https://education.lego.com/en-us/lessons/bricq-motion-winning-with-science>

### Best fit if the club has SPIKE Essential

4. **Quirky Creations (6/8), Happy Traveler (6/7), Crazy Carnival Games (6/7), Amazing Amusement Park (6/8), Great Adventures (6/7).** The missing lessons are capstone/design-your-own lessons with no model PDF. The official SPIKE Essential BI page exposes all 30 model PDFs for these five units in one place:
   - <https://education.lego.com/en-us/product-resources/45345-spike-essential-resource-page/downloads/building-instructions/>
   - This page is the cleanest single download surface for SPIKE Essential; it also supplies *Animal Alarm* and *Treehouse Camp*, which the lesson pages do not link directly.

### For grade 2 specifically

5. Use the `Grades 1-2` units (*Amazing Amusement Park*, *Great Adventures*) or the `K-2` BricQ unit *Train to Win*. The `Grade 2`-labelled SPIKE unit *Science in Nature and Our Daily Life* has no downloadable BI PDFs.

### Avoid if a downloadable BI PDF is mandatory

- The four grade-specific SPIKE Essential units (`Grade 2`–`Grade 5`, 20 lessons).
- *Essential Combined* (2 lessons), *Maker* (15 lessons), and the four WeDo 2.0 *Computational Thinking* lessons without model PDFs.
- The seven SPIKE capstone lessons: *Get Around Town*, *Your School Creation*, *Loads of Laundry*, *Creative Carnival Games*, *The Most Amazing Amusement Park*, *Remix the Ride*, *The Great Desert Adventure*.

---

## 12. Citations

All accessed 2026-12-06.

1. Lessons index — <https://education.lego.com/en-us/lessons/>
2. Robots/sitemap index — <https://education.lego.com/robots.txt>; <https://education.lego.com/sitemap/sitemap-index.xml>; <https://education.lego.com/sitemap/sitemap-0.xml>
3. GraphQL endpoint — <https://education.lego.com/api/v1/graphql> (POST; `lessonsLandingPage`; introspection disabled)
4. Example lesson page-data — <https://education.lego.com/page-data/en-us/lessons/spikeessential-science-we-cannot-see/spikeessential-matter/page-data.json>
5. SPIKE Essential building-instructions page — <https://education.lego.com/en-us/product-resources/45345-spike-essential-resource-page/downloads/building-instructions/>
6. SPIKE Essential page-data for the same page — <https://education.lego.com/page-data/en-us/product-resources/45345-spike-essential-resource-page/downloads/building-instructions/page-data.json>
7. Simple Machines building-instructions page — <https://education.lego.com/en-us/product-resources/machines-and-mechanisms/simple-machines/building-instructions/>
8. Early Simple Machines building-instructions page — <https://education.lego.com/en-us/product-resources/machines-and-mechanisms/early-simple-machines/building-instructions/>
9. WeDo 2.0 building-instructions page — <https://education.lego.com/en-us/product-resources/wedo-2/downloads/building-instructions/>
10. Legal notice — <https://education.lego.com/en-us/support/legal-notice>
11. SPIKE Essential product page — <https://education.lego.com/en-us/products/lego-education-spike-essential-set/45345>
12. WeDo 2.0 product page — <https://education.lego.com/en-us/products/lego-education-wedo-2-0-core-set/45300>
13. Example lesson pages are linked per row in Tables A and B; each returned HTTP 200 on 2026-12-06.

---

## Appendix — reproduction notes

- Enumeration query variables: `{"locale":"en-us","searchTerm":"","lessonsSkip":0,"lessonsLimit":500,"unitPlansSkip":0,"unitPlansLimit":200}`.
- Lesson page-data path pattern: `https://education.lego.com/page-data<lesson-path>/page-data.json`.
- Building-instruction detection: `teacherSupport.additionalResources[*]` where `resource_name` or `resource.title`/`url` matches `building`, `principle-bi`, `-bi.`, or `bi_`; plus `lessonSteps[*].content[*]` with `__dataType == "file"` and `buttonText` matching `VIEW BUILDING INSTRUCTIONS` / `View Building Instruction`.
- The two product-page-only BI links were matched to lessons by the `<h2>` model title adjacent to each PDF on the SPIKE Essential BI page: *Animal Alarm* → `U1L4.pdf`, *Treehouse Camp* → `U1L6.pdf`.
- No PDFs were saved to the repository. Temporary downloads used for `pdftotext` verification were kept outside the repo.
