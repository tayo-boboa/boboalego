# Extended-Learning-Resources: T-041/spec-input research dossier

**Research date:** 2026-12-05  
**Status:** Research input for user review/spec assistance only; not an approved spec, ontology import, source manifest update, source approval, or implementation authorization.  
**Evidence register:** [`2026-12-05-extended-learning-resources-evidence-register.json`](2026-12-05-extended-learning-resources-evidence-register.json)

## 1. Executive synthesis

### Recommendation

Use this dossier to assist a later, bounded review of how the added Extended-Learning-Resources materials might improve BIOGLOW learner experience and course content. Prioritize **facilitator/mentor practice first**, consider **specific optional learner activities second**, and preserve **family engagement as a first-class but voluntary lane**. Begin review with the mentor interaction guide, then a small set of short Six Bricks activities and possible Session 1/Session 10 pilots. Do not recommend source ingestion, ontology import, child-facing use, or T-041 implementation from this research alone.

The strongest coach-practice candidate is `tips-for-interacting-with-teams-v2.pdf`: its two pages contain direct advice about respectful listening, flexible communication, avoiding assumptions and positive micro-affirmations. The strongest bounded learner set is `Six-Bricks-Workshop-Cards_final.pdf` (six pages, one activity per page). Its source “What did you practice?” claims remain source-attributed, not BIOGLOW outcomes. The family deck and Discover More game support a voluntary family-engagement lane, but family/caregiver is absent from the controlled `coach`/`learner`/`mixed` audience values. Keep those resources audience `unknown`; do not mislabel.

Archived FIRST season guidebooks/notebooks/rulebooks are **comparative only**. Related puzzle, spreadsheet and template files are reference/candidate material, not approved activity inputs. No BIOGLOW outcomes are crosswalked here. Rights, provenance and approval are unknown. Six Bricks development/skill claims remain source-attributed design lenses, not BIOGLOW outcomes or promised effects without Guide/owner review.

Session 1 (`Canopy Connections`) and Session 10 (`Prepare for Your Event`) are pilot candidates only. Pilot success evidence should be coach usability and observable learner participation/reflection—not scores or assessment. Family participation remains optional. Mentor/family materials are not direct child game inputs by default. A specific item may only be proposed for #41 after learner appropriateness, source approval, inventory/material, age/time/safety/accessibility and existing `Extra idea`/no-scoring/co-creation constraints are separately reviewed.

## 2. Scope, method, and limitations

Scope: `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/` — **57 files (48 PDF, 7 XLSX, 2 PPTX)**. Every file appears in the inventory/register with exact relative path, SHA-256, structural counts, audience inference/confidence, role, disposition, visual-review status and meaningful-unit coverage.

Method: enumerated originals; hashed source bytes; extracted native PDF text/page counts, spreadsheet sheet/cell metadata and PPTX text shapes/slide counts. No OCR-only visual claims were used. Visual previews were inspected for mentor pp.1–2, Workshop Cards pp.1–6, all 12 activity-card PDF pages, spatial-work-memory PDF pp.1–19, What-about pp.1–2 and the Discover More family-game PDF pp.1–2. Family PPTX and other PowerPoints were text-extracted but could not be rendered here; they are explicitly not visually reviewed. Other non-reviewed visual sources are marked likewise. Image-only/low-text sources remain unknown. No source files were modified.

**Manifest/duplicates:** the current `data/manifest.json` has no matching hash for these 57 files; it was not changed. Exact hash duplicates within this corpus: **none**. This does not mean no overlap. Related materials include: activity cards vs workshop cards; B-Line PDF/XLSX/PPTX/index/daily record; Six Brick Index vs skill-area PDFs; Sudoku mats/grids/layouts/solutions; family deck vs Discover More game; and season/division archive guidebook families. These overlaps are detailed by path in the register.

**Limitations:** audience is inferred; rights/approval, age fit, exact BIOGLOW inventory match, duration, safety and accessibility remain unknown unless source-stated. Repeated variants are grouped only with enumerated locators and integer counts; spreadsheet cells are not individually annotated. `0014` intent mappings are candidates, not ontology records. The local ticket index lists T-041 as “Use build-step facts in game co-creation”; there is no separate T-041 Markdown body under `docs/tickets/`, so this uses the local ticket index, specs 0011/0013/0015 and confirmed user boundaries.

## 3. File-by-file corpus inventory

Audience is controlled value plus descriptive inference/confidence. Caregiver/family remains `unknown` pending schema decision. “Not visually reviewed” means no visual claim is made. Dispositions are research recommendations, not approvals.

| ID | Exact repo-relative path | Format/count | SHA-256 | Audience / confidence | Source role | Disposition | Visual review | Semantic-unit coverage / residuals |
|---|---|---|---|---|---|---|---|---|
| ELR-001 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Bar graph 5 x 7 template - transport theme.pdf` | pdf / 1 pp | `956948fc1cd9a47798e21542dcfa5acffc063d219a2a90dca8702ce696e1ec67` | `unknown` — unknown (low) | Supplemental visual/template/reference | `visual_review_required` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-001-unit-group` |
| ELR-002 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/family-engagement-acitivities-slides.pptx` | pptx / 9 slides | `219d61442823ff61ccd5ff76dfac6790447997cc72afb4e580d417936617ca5e` | `unknown` — caregiver/family intended; controlled value unknown (high) | Caregiver/family engagement; controlled audience gap | `optional_family_review` | `not_visually_reviewed_text_extraction_only` | 16 member units; 0 grouped variants; residual `none`; group `ELR-002-unit-group` |
| ELR-003 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-en.pdf` | pdf / 32 pp | `84b144f2aecf0fc576b27d759f76019776b820b118a72a72ad7af971333b85e3` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 13 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2`; group `ELR-003-unit-group` |
| ELR-004 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-rgr.pdf` | pdf / 20 pp | `3cb3d6dc0e746d93e07edf1231e2e40ba08e21da2cde6b48b25a71cc0d7f194e` | `mixed` — mixed (medium) | Archived FIRST game rulebook; comparative only | `comparative_only` | `not_visually_reviewed` | 16 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2`; group `ELR-004-unit-group` |
| ELR-005 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-tmg.pdf` | pdf / 32 pp | `58bdc5b7c40b464b9dcea53f680aa522d58184b377c5e4b7e9302702a92b3022` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 22 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:32`; group `ELR-005-unit-group` |
| ELR-006 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-submerged-discover-guidebooks/submerged-discover-guidebooks/fll-discover-submerged-en-eng.pdf` | pdf / 8 pp | `6544243a4fe133019c8968b7ce8acd414ffbe335bed0d806c8a80162df5e741b` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 6 member units; 0 grouped variants; residual `none`; group `ELR-006-unit-group` |
| ELR-007 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-submerged-discover-guidebooks/submerged-discover-guidebooks/fll-discover-submerged-tmg-eng.pdf` | pdf / 32 pp | `10760245d2306a5242e33597b35db0258cf466098a5707da1444095372ebbecb` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 18 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:32`; group `ELR-007-unit-group` |
| ELR-008 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-unearthed-guidebooks/fll-discover-unearthed-guidebooks/fll-discover-unearthed-en.pdf` | pdf / 12 pp | `88368e0683fb65af139ee38afffecfb485c0d6bd51cbc7ab82d42e08ce7d38cc` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 11 member units; 0 grouped variants; residual `none`; group `ELR-008-unit-group` |
| ELR-009 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-unearthed-guidebooks/fll-discover-unearthed-guidebooks/fll-discover-unearthed-tmg.pdf` | pdf / 28 pp | `bf7b2b55cb1cd4c955520ac288315c4bb6f37d27c82aa30fbb91a0ce1e034067` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 17 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:28`; group `ELR-009-unit-group` |
| ELR-010 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-submerged-explore-guidebooks/submerged-explore-guidebooks/fll-explore-submerged-en-eng.pdf` | pdf / 32 pp | `344494fddff7be31539538edce9ef723e3cb69d747d604eb1b89621e26b805a5` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 13 member units; 0 grouped variants; residual `none`; group `ELR-010-unit-group` |
| ELR-011 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-submerged-explore-guidebooks/submerged-explore-guidebooks/fll-explore-submerged-tmg-eng.pdf` | pdf / 32 pp | `d0b4f91faddf1fedcc01db9d0885a19b270da8b978564a3c9336405760b93493` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 23 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:32`; group `ELR-011-unit-group` |
| ELR-012 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-unearthed-guidebooks/fll-explore-unearthed-guidebooks/fll-explore-unearthed-en.pdf` | pdf / 32 pp | `96822ac12868da962ea4d2e53879c3690f6e890639029f9b455fa59a0398b577` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 11 member units; 0 grouped variants; residual `none`; group `ELR-012-unit-group` |
| ELR-013 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-unearthed-guidebooks/fll-explore-unearthed-guidebooks/fll-explore-unearthed-tmg.pdf` | pdf / 32 pp | `2fcf247e1d831abd2d55857ae11a7b9bf8d8d29915a7ce408bff91deed0a3a19` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 18 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:32`; group `ELR-013-unit-group` |
| ELR-014 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge EN_SUBMERGED Digital.pdf` | pdf / 36 pp | `81ddcd140c000b31b3fad3fdff6163d58af9cd5df51e028c50fc97ff6f16d93d` | `learner` — learner (high) | Archived FIRST Engineering Notebook; comparative only | `comparative_only` | `not_visually_reviewed` | 13 member units; 0 grouped variants; residual `none`; group `ELR-014-unit-group` |
| ELR-015 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge RGR_SUBMERGED Digital.pdf` | pdf / 20 pp | `ddcd17063baec827804a4aefe61dc7bd456636766bf30f9149075bb4d1e980ac` | `mixed` — mixed (medium) | Archived FIRST game rulebook; comparative only | `comparative_only` | `not_visually_reviewed` | 16 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2`; group `ELR-015-unit-group` |
| ELR-016 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge TMG_SUBMERGED Digital.pdf` | pdf / 32 pp | `3e8d0023218db2f6d9408173d23d66e53974db00bc1b32f99dc6f684f92ebb60` | `coach` — coach (high) | Archived FIRST Team Meeting Guide; comparative only | `comparative_only` | `not_visually_reviewed` | 23 member units; 0 grouped variants; residual `pdf_pages_not_in_current_unit_locators:1, pdf_pages_not_in_current_unit_locators:2, pdf_pages_not_in_current_unit_locators:32`; group `ELR-016-unit-group` |
| ELR-017 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/FIRST-Team-Volunteer-Roles-All.pdf` | pdf / 2 pp | `2d7e696215b91b94f940ae6013d8fe1ee4a4baf8e223a853fbe10a1b818337f3` | `coach` — coach (high) | Volunteer role reference | `reference_only` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-017-unit-group` |
| ELR-018 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/firstlnspire-discover-more-game-v2.pdf` | pdf / 2 pp | `2c2dacac0e529cf7cafd46b49daaeea67652ef502ccd187aa17c28a4908e087f` | `unknown` — caregiver/family intended; controlled value unknown (high) | Caregiver/family engagement; controlled audience gap | `optional_family_review` | `visually_reviewed_both_pages` | 12 member units; 0 grouped variants; residual `none`; group `ELR-018-unit-group` |
| ELR-019 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Grids-5Easy.xlsx` | xlsx / 63 sheets | `4cd78b99bb6f14d2794a1375a9eaef317a465f7e46d89312da4504b32553c3da` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 4 member units; 60 grouped variants; residual `none`; group `ELR-019-unit-group` |
| ELR-020 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Grids-Easy.xlsx` | xlsx / 61 sheets | `852e6d40c027363c86bc007ee4e35c8293a74c08cd92e08bee6a85a2e953f9bd` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 2 member units; 60 grouped variants; residual `none`; group `ELR-020-unit-group` |
| ELR-021 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts -5Difficult.pdf` | pdf / 3 pp | `319a9c4074d94baf8abafa6472827797c1886920235f42534d6b362037723579` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 1 member units; 12 grouped variants; residual `none`; group `ELR-021-unit-group` |
| ELR-022 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts-5Difficult.xlsx` | xlsx / 1 sheets | `f0fee732b87d81a62b29fa318508df1ead5b8feea32a31e2a07e443ceb2ba639` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-022-unit-group` |
| ELR-023 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts-5Easy.xlsx` | xlsx / 1 sheets | `656b57d97a50258897f8b37e09012e0de2c42de78c32181c87cbbce73717795d` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-023-unit-group` |
| ELR-024 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Mats-Easy.pdf` | pdf / 60 pp | `f39b7ada1813ea4625d27a667acf3a0b07d70f571ab335e7ad71f2598f2a776a` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 1 member units; 60 grouped variants; residual `none`; group `ELR-024-unit-group` |
| ELR-025 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Soduko Grids-Dificult.xlsx` | xlsx / 61 sheets | `4b1137c44e72d3afa20de24ab54e4da3611f3c0b80496ffe692572b61f0c1a19` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 2 member units; 60 grouped variants; residual `none`; group `ELR-025-unit-group` |
| ELR-026 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Solutions-5Difficult.pdf` | pdf / 3 pp | `50b004f20e3aa45742756585147e54da2cf82cd592e531ed634b44808c15d3cb` | `coach` — coach (high) | Puzzle solution reference | `reference_only` | `not_visually_reviewed` | 1 member units; 12 grouped variants; residual `none`; group `ELR-026-unit-group` |
| ELR-027 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Solutions-5Easy.pdf` | pdf / 3 pp | `2171e4d3bc4a9210f52a9e6d2bb50d5c168b37333a7a986da3bfb57c4caa125e` | `coach` — coach (high) | Puzzle solution reference | `reference_only` | `not_visually_reviewed` | 1 member units; 12 grouped variants; residual `none`; group `ELR-027-unit-group` |
| ELR-028 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Template4-A4.xlsx` | xlsx / 1 sheets | `adfe031db84c484a018c7920c457fac9166005a1b84b91774bf832fe443ad962` | `unknown` — unknown (low) | Puzzle/layout/template series | `puzzle_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-028-unit-group` |
| ELR-029 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick--Literacy-Skills.pdf` | pdf / 26 pp | `da86c5cd5261cfc24a46df456c51177dd9e57d2bc103bfd83cba08dee070ca13` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 26 member units; 0 grouped variants; residual `none`; group `ELR-029-unit-group` |
| ELR-030 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Board-Game.pdf` | pdf / 1 pp | `36c5a6f7ad1769efc16dd54b392da2a041ad52d4ee2253c3b0f3af41181204e4` | `learner` — Player-facing game directions (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-030-unit-group` |
| ELR-031 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Crossing-the-BLine.pptx` | pptx / 23 slides | `252397410e3dfef10d312aba551a7c2b3bbaa24c24a697daaf4ec321d3a7dee4` | `mixed` — mixed (medium) | B-Line slide variant deck | `visual_review_required` | `not_visually_reviewed_text_extraction_only` | 10 member units; 18 grouped variants; residual `none`; group `ELR-031-unit-group` |
| ELR-032 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Seega-Game.pdf` | pdf / 2 pp | `cbeddc7ca2cca8ce4c1bd2c4c8d5c078b7af0c0982a7ee96d7e2656178e89782` | `learner` — Player-facing game directions (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-032-unit-group` |
| ELR-033 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Uthini-Game.pdf` | pdf / 2 pp | `9862d5a5af654696d13d9aeb7f215753e343207f8f60ef23610b4e883e9dabcb` | `learner` — Player-facing game directions (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-033-unit-group` |
| ELR-034 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-activity-cards.pdf` | pdf / 12 pp | `c4a27f7e73d2565299d97c93b0fbc7ba5a075fffa00bd8fc0482a6d04c493514` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `visually_reviewed_all_12_pages` | 7 member units; 0 grouped variants; residual `none`; group `ELR-034-unit-group` |
| ELR-035 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-All-templates-for-3D-build.pdf` | pdf / 7 pp | `5c67d9407f0ced83532ace03a247b7dc8e7d8441b0b423e3fe4ac0b411d53926` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 7 grouped variants; residual `none`; group `ELR-035-unit-group` |
| ELR-036 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Mathematics-HV.pdf` | pdf / 19 pp | `edc471c5cd4ca99e71148cd0c9ab568ffa78d7dcb7990773591d9a88ed639d30` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 2 member units; 18 grouped variants; residual `none`; group `ELR-036-unit-group` |
| ELR-037 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Movements-HV.pdf` | pdf / 35 pp | `51db2a95e2bdac6209fb98a4abba204de29eeeb43655ce70636d993f5241aca1` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 2 member units; 28 grouped variants; residual `none`; group `ELR-037-unit-group` |
| ELR-038 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Movements-Partners-Opposite-Sides-of-Mat-HV.pdf` | pdf / 23 pp | `97dc126751042181a8b875e433259f0ac14efd3936f55ab53b3d1579bf2854d7` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 2 member units; 20 grouped variants; residual `none`; group `ELR-038-unit-group` |
| ELR-039 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-booklet.pdf` | pdf / 34 pp | `2b06cbfe2e152e1293cb82ed2863600788fd7ef5c2dae85b27a57fb2ad2494ba` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 31 member units; 0 grouped variants; residual `none`; group `ELR-039-unit-group` |
| ELR-040 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Cartesian-Plane.pdf` | pdf / 1 pp | `b771440c446af0cb58a11dd58ae0b2a0613784f08f577b59fc17fd9afed725f7` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-040-unit-group` |
| ELR-041 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Field-of-Vision-Poster.pdf` | pdf / 1 pp | `6b45fff5c536267f9e00cfba0bb236a6d4bbc5fc999c8515029cbf0c35a793e8` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-041-unit-group` |
| ELR-042 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Groups-Games.pdf` | pdf / 18 pp | `de8f805c5eaeceb75429950a5feb632ff234cbb269564e667a9932c66d785984` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 18 member units; 0 grouped variants; residual `none`; group `ELR-042-unit-group` |
| ELR-043 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Index.pdf` | pdf / 9 pp | `31384fcbd58a48b022ef57f51215959cdf93a77f4bee8b31495ecbdd7d0688ea` | `coach` — Adult index to activity/resource categories (high) | Six Bricks index/record/reference only | `reference_only` | `not_visually_reviewed` | 15 member units; 0 grouped variants; residual `none`; group `ELR-043-unit-group` |
| ELR-044 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Move-Learn-Colours-Shapes-Numbers.pdf` | pdf / 13 pp | `bc66f8b81574eb10adb9a85934d5e223d797f28cf9f567be3aebbeed2c2a235c` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 13 member units; 0 grouped variants; residual `none`; group `ELR-044-unit-group` |
| ELR-045 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Numeracy-Skills.pdf` | pdf / 34 pp | `a731f17b741c0ec72b0b444786c7ade950a56039703f05cfbd606f30a5115866` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 33 member units; 2 grouped variants; residual `none`; group `ELR-045-unit-group` |
| ELR-046 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Perceptual-Skills.pdf` | pdf / 38 pp | `03901ee2a99262a769e8b1f81178fedb1b129adc101383d4431d06a46d5aba1f` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 38 member units; 0 grouped variants; residual `none`; group `ELR-046-unit-group` |
| ELR-047 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Physical-Skills.pdf` | pdf / 14 pp | `d21b82b3ac509173eb4b20edde2b1b43893b08e9a225e2c6f7aa84b1536a9a0a` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 14 member units; 0 grouped variants; residual `none`; group `ELR-047-unit-group` |
| ELR-048 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Quick-Info.pdf` | pdf / 1 pp | `cc4a0e279e6a567dcb2a9f4006032dc00dd0f8f8d58aee1ccafc9cf25620617e` | `coach` — Adult quick-reference infographic (low) | Six Bricks index/record/reference only | `reference_only` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-048-unit-group` |
| ELR-049 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Social-Emotional-Skills.pdf` | pdf / 12 pp | `397eb30d3f747a6c4cf57e90c924b3b024fc55a6056b09e362bc84e4f4fbf89e` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 12 member units; 0 grouped variants; residual `none`; group `ELR-049-unit-group` |
| ELR-050 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Spatial-Working-Mem-HV.pdf` | pdf / 19 pp | `a8877707accb24f14ecba0728a0483fe666bc76294dceef545c927da398cdf0a` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `visually_reviewed_all_19_pages` | 9 member units; 63 grouped variants; residual `none`; group `ELR-050-unit-group` |
| ELR-051 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Spatial-Working-Mem-HV.xlsx` | xlsx / 18 sheets | `2c74987799e3a9a1cafd3f432ce83fdb92095d961fbe69ce6d6be756a55b6598` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 5 member units; 16 grouped variants; residual `none`; group `ELR-051-unit-group` |
| ELR-052 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Template-for-communication-activities.pdf` | pdf / 1 pp | `baf076ca06478eb1b1b9a3ac8adc9a42221931f88019376f66ffad850d0a1abf` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-052-unit-group` |
| ELR-053 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-What-about.pdf` | pdf / 4 pp | `1c5d6bb5285e8a53b706b6e58692b595e800b473d71a317f7ba75640ef9f0726` | `coach` — coach (high) | Adult overview and claims reference | `reference_only` | `visually_reviewed_pages_1_2_only` | 9 member units; 0 grouped variants; residual `none`; group `ELR-053-unit-group` |
| ELR-054 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-XB-line-Index.pdf` | pdf / 3 pp | `d5cf7635a43965646fb8d6f7d3a960722c5a410631f12af5e8a9c0f3a3584805` | `coach` — Adult index to exercise families (medium) | Six Bricks index/record/reference only | `reference_only` | `not_visually_reviewed` | 6 member units; 0 grouped variants; residual `none`; group `ELR-054-unit-group` |
| ELR-055 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-XBL-Daily-Record.pdf` | pdf / 3 pp | `c91f82bbd24d0f79005f4cde82875c041abea8b70c6f85c15459e1b439980fd4` | `coach` — Facilitator record/template (medium) | Six Bricks index/record/reference only | `reference_only` | `not_visually_reviewed` | 1 member units; 0 grouped variants; residual `none`; group `ELR-055-unit-group` |
| ELR-056 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Bricks-Workshop-Cards_final.pdf` | pdf / 6 pp | `efab8a9978be6f89a372bf487cc7cef17daeb9aa1967486b2f7998e23d162ab0` | `mixed` — mixed (medium) | Six Bricks activity/template/reference | `activity_or_reference_review` | `visually_reviewed_all_six_pages` | 6 member units; 0 grouped variants; residual `none`; group `ELR-056-unit-group` |
| ELR-057 | `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/tips-for-interacting-with-teams-v2.pdf` | pdf / 2 pp | `f2fd77d627c5a4b1de24460f48965d3c096cbd7a76ba60384e66570110fa7927` | `coach` — coach (high) | Mentor/event volunteer practice guide | `priority_coach_review` | `visually_reviewed_both_pages` | 16 member units; 0 grouped variants; residual `none`; group `ELR-057-unit-group` |

## 4. Source-grounded semantic intent evidence

Reuse 0014 controlled values only when the source task supports them: `orient_recall`, `define_explain`, `prompt_discussion`, `demonstrate`, `build_code`, `practice_apply`, `design_create`, `reflect_share`, `logistics_safety_cleanup`. Retain what/how/sequence role/learner or coach action/audience/evidence/review state. Assistant request intent is omitted unless support is evidenced. For reference/templates/non-instructional material, mark not applicable/reference-only rather than inventing intent. The register has a source-located unit/series for all 57 files plus detailed candidate units below.

### Structured intent model and coverage audit

The register now represents semantic intent at source-located **activity, prompt, session-topic, mission, named-section, and grouped-variant** granularity—not as a generic per-file label. Every unit has structured `what`, `how`, `sequence_role`, and `learner_or_coach_action`; `source_intent_vs_inference` separates source wording/claims from candidate annotation. Units also retain audience/confidence, exact locator fields, controlled mapping/review state, concise evidence, BIOGLOW alignment, proposed application, visual-review state, and source-stated materials/time/age/safety only where stated. `assistant_intents` remain empty unless supported (none are asserted here).

0014 controlled values are used only where source tasks support them; mappings remain candidates (`needs_review`), not approved ontology annotations. Template, solution, index, cover, copyright and reference-only units have empty mappings and explicit `not_applicable_reference_only`. Caregiver/family resources remain audience `unknown`; no `mixed` relabeling.

**Actual coverage:** 548 meaningful unit/series records plus 57 per-file unit-group indexes (**605 semantic-unit records total**) across 57 resources. The meaningful count includes reference/section units, not only learner activities. Repeated variants retain integer `unit_count` plus exact page/sheet locators.

| Resource family | Files | Meaningful unit/series records | Grouped variants | Visual review incomplete |
|---|---:|---:|---:|---:|
| Other visual/template reference | 1 | 1 | 0 | 1 |
| Family/caregiver resources | 2 | 28 | 0 | 1 |
| Archived FIRST guides/notebooks/rulebooks | 14 | 220 | 0 | 14 |
| Mentor/volunteer guidance | 2 | 17 | 0 | 1 |
| Sudoku puzzle/layout/answer series | 10 | 15 | 276 | 10 |
| Six Bricks activity/game/template/reference corpus | 28 | 267 | 172 | 25 |

**Residual source scope:** 24 pages remain outside semantic unit locators. The resource records list each exact page; these are archived title/sponsor/copyright/end-matter pages, not instructional units. **Visual review remains incomplete for 52 resources**; image meaning is never inferred from text extraction. The family PowerPoint and Crossing the B-Line PowerPoint are text-extracted but not visually rendered. Visual gaps remain explicit per resource.

The full source-located unit index below lists all member units by file, including activity/session/mission names and exact locators. The JSON is authoritative for structured intent/evidence details and grouped variant counts.
### Priority facilitator/mentor evidence

- **Mentor interaction (source fact):** `tips-for-interacting-with-teams-v2.pdf`, p.1, advises mentors/volunteers to listen respectfully when a learner does not make eye contact, offer alternatives to handshakes/high-fives, and remain flexible about repeated questions and translation barriers. Page 2 offers positive micro-affirmations. Candidate 0014 mapping: `prompt_discussion` only if used as coach practice/reflection. Audience `coach`; pp.1–2 text and visuals reviewed. **Possible use:** coach-facing facilitator practice after rights/owner review, not child-facing curriculum.
- **Adult role (source fact):** `Six-Brick-booklet.pdf`, pp.4–5, describes adult facilitation; pp.31–33 contain tips/templates. Map prompts only at exact unit level and after review. Coach-facing opportunity, no outcome link established.
- **Six Bricks overview (source claim):** `Six-Brick-What-about.pdf`, pp.1–2, describes six coloured 2x4 DUPLO bricks, configurations and variable activity durations, while making broader developmental claims. pp.1–2 visually inspected; pp.3–4 not reviewed. These remain source-attributed claims, not BIOGLOW effects.

### Optional learner activity evidence

| Candidate | Locator and paraphrase | Source task / candidate intent | BIOGLOW boundary |
|---|---|---|---|
| Memory Game | `Six-Bricks-Workshop-Cards_final.pdf` p.1: study a pictured model briefly, hide it, rebuild from memory. | Learner observes/recalls/reconstructs; candidate `practice_apply`, `reflect_share`. | Not established; optional after rights, inventory, age/accessibility review. |
| Back to Back | Same p.2: partners build out of view and give verbal instructions so partner can reproduce model. | Describe/listen/build; `practice_apply`, `reflect_share`. | Review language, translation, sensory/accessibility and alternate participation. |
| Brick Sequence | Same p.3: map brick orientations to sound, stomp or clap; invite variation. | Pattern-to-sound/movement; `practice_apply`. | Check movement/sound access and physical space. |
| Tricky Tower | Same p.4: stack bricks short-end-to-short-end using one hand; optionally switch hands. | Build/try variation; `practice_apply`. | Check dexterity adaptations and setup. |
| Creative Creatures | Same p.5: build moving creature, add represented body parts and explain movement to partner. | Create/share; `design_create`, `reflect_share`. | Optional; no BIOGLOW outcome claim. |
| Hanging Around | Same p.6: counterbalance near table edge; team version states 12 or 18 bricks. | Test overhang; `practice_apply`. | Hold for table-edge/supervision/safety/inventory review. |
| Working Memory | `Six-Brick-Spatial-Working-Mem-HV.pdf` p.17: partner memorizes layout, another swaps bricks, learner identifies change. | Compare pattern; `practice_apply`, `reflect_share`. | Review accessibility, materials and timing. |
| Symmetry | Same p.18: players alternate matching-colour placements to make mirror pattern. | Shared pattern; `practice_apply`, `reflect_share`. | Optional only; not an approved game mechanic. |
| Sorting | Same p.19: drop bricks over a line and discuss positions; optional text mentions point-awarding throws. | Sort/locate/discuss; `practice_apply`, `prompt_discussion`. | Exclude any points variant: T-041 remains no-scoring. |

**Developmental-claim boundary:** Statements about working memory, perceptual, literacy, numeracy, physical, social-emotional, executive-function or lifelong effects in Six Bricks sources are design lenses/source claims only—not BIOGLOW outcomes or promised effects without Guide/owner review.

### Family engagement (first-class, optional)

- `family-engagement-acitivities-slides.pptx`, slides 2–6: slide 3 names a take-home family set/sheet, die or number generator and player pieces; slide 4 invites adaptations to rules/materials/players/settings; slide 5 gives adult open-ended prompts; slide 6 attributes habits to home play. Text-only extraction; **not visually reviewed**. Claimed benefits remain source-attributed.
- `firstlnspire-discover-more-game-v2.pdf`, p.1, frames the game as family play. This is optional and not a default T-041 input.
- The visually inspected `firstlnspire-discover-more-game-v2.pdf` gives a family warm-up (six bricks each; balance a short-end tower; optional hand/eyes-closed or 12-brick variation and reflection), then a board-game setup using a die and token. Page 2 names eight task types (Tricky Tower, Creature Story, Memory Game, Back to Back, Whisper Picture, What Is It?, Memory Model, Pattern Play). The source game awards points and has a 12-point goal: **that source scoring is not compatible with T-041 and must not be copied into BIOGLOW**. The ages printed on p.1 describe FIRST divisions, not a validated age recommendation for BIOGLOW.
- Caregiver/family stays audience `unknown` pending schema decision; do not silently label `mixed`. Family participation is never required.

### Archived FIRST guide comparisons

The 14 nested archive PDFs include Explore/Discover/Challenge Team Meeting Guides, Engineering Notebooks and Robot Game Rulebooks from Submerged/Unearthed seasons. They have season/division-specific sequence, materials and event assumptions. Preserve original FIRST intent as comparative material only. **No BIOGLOW outcomes, age fit or session links are inferred.** Exact paths, hashes, page counts and source-unit scopes are in the inventory/register.

### Spreadsheet, game and template references

- Sudoku resources form related easy/difficult puzzle series: `game_Soduko-Mats-Easy.pdf` pp.1–60 has 60 E-labeled mats; solution PDFs provide numbered answer groups; workbooks enumerate E60–E1/D60–D1 grids and layout/solution sheets. Related files are not hash duplicates. Answer keys are reference-only; correctness, age fit, material compatibility and no-scoring use remain unvalidated.
- Crossing the B-Line spans PDF, XLSX, PPTX, index and daily record. They are related variants, not independent outcome evidence. The 23-slide PPTX was text-extracted, not visually rendered.
- Blank activity/communication/3-D templates, Cartesian-plane/field-of-vision graphics, bar graph, daily record and indexes are reference/template units. Where instruction is absent, intent is not applicable/reference-only.
- Uthini, Seega and Board Game PDFs contain game mechanics. They are source references only; no mechanics are authorized for T-041.

## 5. Opportunity lanes

1. **Facilitator practice — first priority.** Review mentor interaction guidance and exact adult-role sections of Six Bricks resources for usable prompts on listening, turn-taking, inclusion and asking rather than telling. Keep coach audience/source attribution visible; owner approval required.
2. **Optional learner activities — second priority.** Review a bounded subset of Workshop Cards/B-Line activities. Check inventory, access, age, duration and safety per exact unit.
3. **Family engagement — first-class but optional.** Review family slide deck and Discover More game together; resolve caregiver audience and rights first. Home participation is not required.
4. **Archived-guide comparisons.** Comparative only; don't borrow outcomes or claim BIOGLOW alignment based on similar language.
5. **Spreadsheet/game/template references.** Reference or candidate task review, not approved course content. Keep page/sheet locators and puzzle-variant counts; answer keys remain reference-only.

## 6. BIOGLOW session application matrix (candidate crosswalks only)

| BIOGLOW area | Candidate question | Status/boundary |
|---|---|---|
| Session 1 — Canopy Connections | Could a coach practice open-ended inclusive prompts before the Guide's biodiversity/canopy/habitat and tree-model work? Might one optional memory/communication activity help participation? | Candidate only. 0010 §2 lists anchors; no extended-source outcome link reviewed. Do not displace Guide sequence or state Six Bricks effects as BIOGLOW outcomes. |
| Session 10 — Prepare for Your Event | Could coach guidance or optional partner sharing help learners rehearse describing/reflecting on work? | Candidate only. 0010 §2 identifies reflection/presentation planning/Notebook p.27. No crosswalk approved; don't import archive event rubrics. |
| Other sessions | Could any reviewed task provide supplemental practice? | No claim. Proximity, matching words or shared skill labels are insufficient. |
| Family/home | Could families voluntarily play or adapt at home? | Optional; caregiver audience and rights review needed, no mandatory participation. |

Assess Session 1 and Session 10 as **pilot candidates**, not approved pilots. Success evidence: coach usability and observable learner participation/reflection, not scoring or progress judgement. Family participation remains optional. Any pilot requires approved sources, reviewed Guide crosswalk for claimed alignment, and safety/accessibility review.

## 7. Candidate activity checks (source-stated values only)

| Candidate | Source-stated materials | Age/time/safety | Adaptability/facilitator checks | Disposition |
|---|---|---|---|---|
| Memory Game (Workshop Cards p.1) | Six bricks; pictured model; brief study. | No age/time/safety duration stated. | Check visual access, memory demands, option to study longer/use tactile or verbal description; adult can demonstrate/offer choices. | Optional candidate; rights/owner/inventory review needed. |
| Back to Back (p.2) | Six bricks per partner implied; pair. | No age/time/safety stated. | Out-of-sight setup/verbal instruction may exclude some learners; review alternatives (shared view, tactile description, AAC, interpreter) without assuming. | Optional candidate; accessibility review. |
| Brick Sequence (p.3) | Six bricks; sounds/stomps/claps are source options. | No age/time/safety stated. | Review sound, hearing, movement and sensory alternatives; maintain non-scoring participation. | Optional candidate. |
| Tricky Tower (p.4) | Six bricks and table. | No age/time/safety stated. | One-hand task; consider alternate participation only after learner/coach review. | Optional candidate; accessibility/setup review. |
| Creative Creatures (p.5) | Six bricks; partner share. | No age/time/safety stated. | Open-ended output and explanation; don't invent required output. | Optional candidate; no outcome claim. |
| Hanging Around (p.6) | Table edge; team version explicitly uses 12 or 18 bricks. | No age/time/safety stated. | Table-edge setup has unreviewed physical risks; check supervision, parts and access. | Hold; not proposed for T-041 absent explicit safety approval. |
| B-Line working memory/symmetry/sorting (PDF pp.17–19) | Six bricks and mat/line layout shown/stated. | No age/time/safety stated; p.19 optional point-earning version exists. | Review visibility, movement, fine-motor demands and alternatives. Exclude points/scoring variant. | Optional after review; no mechanics authorization. |
| Literacy/numeracy/physical/social-emotional collections | Varies by page: e.g., pegs, dice, string/wool, craft items, balls, ropes, hoops, boxes and open floor. | Varies; don't transfer one page's values to another. | Per-unit review. Some tasks involve throwing, running, crawling, eyes-closed play, tied legs or table edges; elevated safety/access review. | Do not select from a broad collection without per-activity review. |
| Discover More family game (`firstlnspire-discover-more-game-v2.pdf`, pp.1–2) | Six bricks per adult/child, die, player token and Discover More set/board are source-stated. | Task steps state 30 seconds for Tricky Tower and 10 seconds to view Memory Model; no age/safety recommendation for BIOGLOW. | Caregiver/family participation is optional; consider alternate sensory/dexterity modes only after review. Source game awards points and targets 12 points. | Family reference only; scoring conflicts with T-041 no-scoring and must not be carried over. |
| Sudoku series | Labeled grids/mats; one PDF states “4 Bricks (4 Sets)”. | No age/time/safety stated. | Verify correctness/difficulty and noncompetitive presentation; do not use answer keys for scoring. | Reference/puzzle candidate after rights/content review. |

Unknown values are not estimates. The actual BIOGLOW inventory match is **not established** for Six Bricks/DUPLO materials. The register populates materials/time/age/safety only where source-stated.

## 8. T-041 implications and explicit non-changes

Local `docs/tickets/README.md` indexes T-041 as “Use build-step facts in game co-creation”. Local 0013 §14 maps idea-use consumption into #41 without new mechanics; 0013 §§9/15 and 0015 consumer rules require approved, source-stated/reviewed claims. 0010 §6–7 and 0003 §5.5 bound ideas/co-creation.

Extended resources may assist future coach/course-design review; they are **not direct child game inputs by default**. A specific item may only be proposed for #41 after separate review for learner appropriateness, approved audience/source/claim, actual inventory/material compatibility, age/time/safety/accessibility, and fit with a Guide objective/Core Value. A non-Guide addition remains labelled `extra` / `Extra idea` as applicable. Preserve existing child-choice/co-creation flow, one-question-at-a-time approach, ≤20-minute idea constraint, no purchases/external kits or dangerous tools, no scoring/progress judgement and open-item limits.

**No changes proposed:** no game mechanics, UI, inventory, age/time/safety boundary, scoring, progress judgement or co-creation rule changes; no source files, existing manifest, ontology data, code, issue #41, specs or tickets are modified; no manifest addition, source approval or ontology import; no archive reinterpretation as BIOGLOW curriculum; no T-013 ranking/retrieval change; no implementation authorization.

## 9. Decisions and owner-review questions

1. **Rights/provenance:** Confirm original provider, license/permission, attribution and permitted display/adaptation/child-facing use for each selected item.
2. **Audience gap:** Should schema add caregiver/family? Until then keep caregiver-intended resources `unknown`, not `mixed`.
3. **Source approval:** Which exact units are approved as coach reference, optional learner activity, family engagement, comparison-only or reference-only?
4. **Visual verification:** Can a renderer be made available for the family and B-Line PPTX and remaining candidate visual sources?
5. **Activity checks:** Which exact activities fit actual inventory, age/time, accessibility, room and safety requirements? What adaptations are needed?
6. **Skill claims:** Review Six Bricks claims before any course-design use; retain attribution and avoid promised BIOGLOW effects.
7. **Session crosswalk:** Which candidate units, if any, map to Session 1 or 10 Guide outcomes? Require explicit evidence/coach review, not keyword similarity.
8. **Pilot approval:** Approve/reject Session 1 and Session 10 pilots using coach usability and observable participation/reflection; no scoring, family optional.
9. **Archive relevance:** Which archived season files are useful only for comparison, and what is outdated/division-specific/incompatible?
10. **T-041 eligibility:** Confirm existing material/inventory, age/time/safety, `Extra idea`, no-scoring and co-creation constraints for any selected unit.

## 10. Review-state warning

**No source, audience, intent, source claim, unit grouping, visual interpretation or Guide alignment becomes approved merely because this dossier records it.** Audience/intent mappings are inferences or candidates; rights and source approval remain unknown; BIOGLOW alignment is not established unless a separate Guide/content-owner review records supporting evidence. This is spec assistance for user review—not an approved spec, ontology import, source manifest change or implementation authorization.

## Source references

- `docs/spec/0013-part-vocabulary-and-semantic-ontology.md` §§4–5, 9, 14–15 (semantic distinctions and T-041 constraints).
- `docs/spec/0014-curriculum-content-intent-ontology.md` §§2–5, 7–9, 15–16 (controlled intents, source locator, authority and review).
- `docs/spec/0015-corpus-wide-content-and-part-ontology-rollout.md` §§4.1–4.5, consumer contract, CORP-05/06/18/21/23 (audience, source approval and non-inference).
- `docs/spec/0010-curriculum-content-spec.md` §§2, 5–7, 10 (BIOGLOW sessions and extension boundaries).
- `docs/spec/0003-retrieval-generation-spec.md` §§5.5–6; `docs/spec/0011-build-step-knowledge-schema.md` further notes.
- `docs/tickets/README.md` T-041 row; no standalone local T-041 Markdown body exists under `docs/tickets/`.
- Primary source files: exact paths, hashes and locators in the inventory and JSON register.


## Source-located unit index

This index contains all **548 member unit/series records** (57 parent group nodes excluded). It lists short unit names and locators, not long copyrighted excerpts. Each ID in the JSON record includes the structured `what/how/sequence_role/learner_or_coach_action`, source-vs-inference distinction, audience/confidence, 0014 mapping/N/A state, evidence, alignment, proposed application, review and visual state.

### ELR-001 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Bar graph 5 x 7 template - transport theme.pdf`
- `ELR-001-reference` **Transport bar-graph template** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-002 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/family-engagement-acitivities-slides.pptx`
- `ELR-002-frame` **Family engagement framing** — PPTX slide 2; 0014 intent: `orient_recall`; alignment: `not_established`.
- `ELR-002-takehome` **Discover More take-home play** — PPTX slide 3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-002-adapt` **Make it your own** — PPTX slide 4; 0014 intent: `design_create`; alignment: `not_established`.
- `ELR-002-questions` **Open-ended guiding prompts** — PPTX slide 5; 0014 intent: `prompt_discussion`; alignment: `not_established`.
- `ELR-002-model` **Model persistence/collaboration** — PPTX slide 5; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-002-habits-claim` **Home-play habit claims** — PPTX slide 6; 0014 intent: `reflect_share`; alignment: `not_established`.
- `ELR-002-rules` **Add family rules** — PPTX slide 4; 0014 intent: `design_create`; alignment: `not_established`.
- `ELR-002-materials` **Other materials** — PPTX slide 4; 0014 intent: `design_create`; alignment: `not_established`.
- `ELR-002-players` **Other players** — PPTX slide 4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-002-settings` **Other settings** — PPTX slide 4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-002-conversation` **Spark conversation** — PPTX slide 5; 0014 intent: `prompt_discussion`; alignment: `not_established`.
- `ELR-002-interests` **Match child interests** — PPTX slide 5; 0014 intent: `prompt_discussion`; alignment: `not_established`.
- `ELR-002-keep-playing` **Keep playing** — PPTX slide 5; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-002-tricky-tower` **Try Tricky Tower** — PPTX slide 3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-002-learning-through-play` **Learning through play** — PPTX slide 8; 0014 intent: `orient_recall`; alignment: `not_established`.
- `ELR-002-title-close` **Title/blank/question slides** — PPTX slides 1,7,9; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-003 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-en.pdf`
- `ELR-003-S01` **Session 1: UNEARTHED theme/innovation project and mission models** — Engineering Notebook Notebook p.10; related TMG p.9 Session 1 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S02` **Session 2: Training Camp 1: Driving Around / Project Sparks** — Engineering Notebook Notebook p.11; related TMG p.9 Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S03` **Session 3: Training Camp 2: Playing with Objects / identify project problem** — Engineering Notebook Notebook p.12; related TMG p.9 Session 3 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S04` **Session 4: Training Camp 3: Reacting to Lines / research solutions** — Engineering Notebook Notebook p.13; related TMG p.9 Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S05` **Session 5: Guided Mission / research solutions** — Engineering Notebook PDF pp.14–15; Session 5; matching TMG locator PDF p.9, Session 5 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S06` **Session 6: Pseudocode and mission strategy / develop project solution** — Engineering Notebook PDF pp.16–17; Session 6; matching TMG locator PDF p.9, Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S07` **Session 7: Develop robot design / develop project solution** — Engineering Notebook PDF pp.18–19; Session 7; matching TMG locator PDF p.9, Session 7 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S08` **Session 8: Practice robot missions / collect solution feedback** — Engineering Notebook PDF pp.20–21; Session 8; matching TMG locator PDF p.9, Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S09` **Session 9: Iterate and improve robot/project solutions** — Engineering Notebook Notebook p.22; related TMG p.9 Session 9 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S10` **Session 10: Iterate robot solution / plan project presentation** — Engineering Notebook Notebook p.23; related TMG p.9 Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S11` **Session 11: Plan robot explanation / practice presentation** — Engineering Notebook Notebook p.24; related TMG p.9 Session 11 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-S12` **Session 12: Practice matches / full presentations** — Engineering Notebook Notebook p.25; related TMG p.9 Session 12 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-003-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.3–9, 26–32; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-004 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-rgr.pdf`
- `ELR-004-M01` **Mission 01: Surface Brushing** — PDF p.9; Robot Game mission 01 “Surface Brushing”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M02` **Mission 02: Mineshaft Explorer** — PDF p.9; Robot Game mission 02 “Mineshaft Explorer”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M03` **Mission 03: Careful Recovery** — PDF p.9; Robot Game mission 03 “Careful Recovery”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M04` **Mission 04: Map Reveal** — PDF p.9; Robot Game mission 04 “Map Reveal”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M05` **Mission 05: Who Lived Here?** — PDF p.10; Robot Game mission 05 “Who Lived Here?”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M06` **Mission 06: Forge** — PDF p.10; Robot Game mission 06 “Forge”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M07` **Mission 07: Heavy Lifting** — PDF p.10; Robot Game mission 07 “Heavy Lifting”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M08` **Mission 08: Silo** — PDF p.10; Robot Game mission 08 “Silo”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M09` **Mission 09: What’s on Sale?** — PDF p.11; Robot Game mission 09 “What’s on Sale?”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M10` **Mission 10: Tip the Scales** — PDF p.11; Robot Game mission 10 “Tip the Scales”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M11` **Mission 11: Angler Artifacts** — PDF p.11; Robot Game mission 11 “Angler Artifacts”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M12` **Mission 12: Salvage Operation** — PDF p.11; Robot Game mission 12 “Salvage Operation”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M13` **Mission 13: Site Marking** — PDF p.12; Robot Game mission 13 “Site Marking”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M14` **Mission 14: Statue Rebuild** — PDF p.12; Robot Game mission 14 “Statue Rebuild”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-M15` **Mission 15: Artifacts** — PDF p.12; Robot Game mission 15 “Artifacts”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-004-rules-reference` **Archived game setup and rules** — PDF pp.3–8, 13–20; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-005 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-challenge-unearthed-guidebooks/fll-challenge-unearthed-guidebooks/fll-challenge-unearthed-tmg.pdf`
- `ELR-005-S01` **Session 1: UNEARTHED theme/innovation project and mission models** — Team Meeting Guide p.9 at-a-glance; session 1 section pages 6,9,10; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S02` **Session 2: Training Camp 1: Driving Around / Project Sparks** — Team Meeting Guide p.9 at-a-glance; session 2 section pages 9,11; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S03` **Session 3: Training Camp 2: Playing with Objects / identify project problem** — Team Meeting Guide p.9 at-a-glance; session 3 section pages 9,11,12; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S04` **Session 4: Training Camp 3: Reacting to Lines / research solutions** — Team Meeting Guide p.9 at-a-glance; session 4 section pages 9,13; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S05` **Session 5: Guided Mission / research solutions** — Team Meeting Guide p.9 at-a-glance; session 5 section pages 9,16; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S06` **Session 6: Pseudocode and mission strategy / develop project solution** — Team Meeting Guide p.9 at-a-glance; session 6 section pages 9,18; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S07` **Session 7: Develop robot design / develop project solution** — Team Meeting Guide p.9 at-a-glance; session 7 section pages 9,20; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S08` **Session 8: Practice robot missions / collect solution feedback** — Team Meeting Guide p.9 at-a-glance; session 8 section pages 9,22; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S09` **Session 9: Iterate and improve robot/project solutions** — Team Meeting Guide p.9 at-a-glance; session 9 section pages 9,24,26; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S10` **Session 10: Iterate robot solution / plan project presentation** — Team Meeting Guide p.9 at-a-glance; session 10 section pages 9,27; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S11` **Session 11: Plan robot explanation / practice presentation** — Team Meeting Guide p.9 at-a-glance; session 11 section pages 9,28; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-S12` **Session 12: Practice matches / full presentations** — Team Meeting Guide p.9 at-a-glance; session 12 section pages 9,29; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-guide-intro` **Archived guide orientation/coach reference** — PDF pp.3–8; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-005-support-P14` **Archived checkpoint guidance p.14** — PDF p.14; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-support-P17` **Archived facilitator/support section p.17** — PDF p.17; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-005-support-P19` **Archived facilitator/support section p.19** — PDF p.19; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-support-P21` **Archived facilitator/support section p.21** — PDF p.21; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-005-support-P23` **Archived facilitator/support section p.23** — PDF p.23; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-support-P25` **Archived facilitator/support section p.25** — PDF p.25; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-support-P30` **Archived facilitator/support section p.30** — PDF p.30; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-support-P31` **Archived checkpoint guidance p.31** — PDF p.31; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-005-wireframe-visual` **Wireframe visual section** — PDF p.15; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-006 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-submerged-discover-guidebooks/submerged-discover-guidebooks/fll-discover-submerged-en-eng.pdf`
- `ELR-006-S02` **Session 2: Ocean Journey** — Engineering Notebook Notebook p.3; related TMG p.11 Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-006-S04` **Session 4: Artificial Reef** — Engineering Notebook Notebook p.4; related TMG p.11 Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-006-S06` **Session 6: Ocean Research** — Engineering Notebook Notebook p.5; related TMG p.11 Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-006-S08` **Session 8: Ocean Facts** — Engineering Notebook Notebook p.6; related TMG p.11 Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-006-S10` **Session 10: Let’s Celebrate** — Engineering Notebook Notebook p.7; related TMG p.11 Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-006-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.1–2, 8–9, 30–32; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-007 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-submerged-discover-guidebooks/submerged-discover-guidebooks/fll-discover-submerged-tmg-eng.pdf`
- `ELR-007-S01` **Session 1: Let’s Discover** — Team Meeting Guide p.11 at-a-glance; session 1 section pages 5,11,16,17; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S02` **Session 2: Ocean Journey** — Team Meeting Guide p.11 at-a-glance; session 2 section pages 11,17; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S03` **Session 3: Sunlight Zone** — Team Meeting Guide p.11 at-a-glance; session 3 section pages 11,18; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S04` **Session 4: Artificial Reef** — Team Meeting Guide p.11 at-a-glance; session 4 section pages 11,19; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S05` **Session 5: Deep Ocean** — Team Meeting Guide p.11 at-a-glance; session 5 section pages 11,20; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S06` **Session 6: Ocean Research** — Team Meeting Guide p.11 at-a-glance; session 6 section pages 11,21; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S07` **Session 7: Ocean Rescue** — Team Meeting Guide p.11 at-a-glance; session 7 section pages 11,22; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S08` **Session 8: Ocean Facts** — Team Meeting Guide p.11 at-a-glance; session 8 section pages 11,23; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S09` **Session 9: Future Ocean** — Team Meeting Guide p.11 at-a-glance; session 9 section pages 11,24,25; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-S10` **Session 10: Let’s Celebrate** — Team Meeting Guide p.11 at-a-glance; session 10 section pages 5,10,11,25; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-guide-intro` **Archived guide orientation/coach reference** — PDF pp.3–10; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-007-review-prompts` **Celebration reviewer prompts** — PDF p.26; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-appendix-overview` **More Six Bricks activities** — PDF p.27; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-007-reef-build` **Reef word build** — PDF p.28; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-007-back-to-back` **Back to Back** — PDF p.29; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-007-future-vehicle` **Future ocean vehicle** — PDF p.30; 0014 intent: `design_create, reflect_share`; alignment: `comparative_only`.
- `ELR-007-support-P31` **Archived career/reference section p.31** — PDF p.31; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-007-discover-story-visual` **Discover Story illustrated pages** — PDF pp.12–15; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-008 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-unearthed-guidebooks/fll-discover-unearthed-guidebooks/fll-discover-unearthed-en.pdf`
- `ELR-008-S01` **Session 1: Archaeology Adventure** — Engineering Notebook Notebook p.5; related TMG p.7 Session 1 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S03` **Session 3: Map Makers** — Engineering Notebook Notebook p.6; related TMG p.7 Session 3 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S04` **Session 4: Scale Sorting** — Engineering Notebook Notebook p.6; related TMG p.7 Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S05` **Session 5: Ancient Homes** — Engineering Notebook Notebook p.7; related TMG p.7 Session 5 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S06` **Session 6: Archaeology Tools** — Engineering Notebook Notebook p.7; related TMG p.7 Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S07` **Session 7: Archaeology Adventure story** — Engineering Notebook Notebook p.8; related TMG p.7 Session 7 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S08` **Session 8: Time Capsule** — Engineering Notebook Notebook p.8; related TMG p.7 Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S09` **Session 9: Ancient City** — Engineering Notebook Notebook p.9; related TMG p.7 Session 9 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S10` **Session 10: Celebration Event** — Engineering Notebook Notebook p.10; related TMG p.7 Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-S02-topic` **Session 2: Relic Rescue** — Engineering Notebook Notebook p.5; related TMG p.7 Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-008-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.1–4, 11–12; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-009 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-discover-unearthed-guidebooks/fll-discover-unearthed-guidebooks/fll-discover-unearthed-tmg.pdf`
- `ELR-009-S01` **Session 1: Archaeology Adventure** — Team Meeting Guide p.7 at-a-glance; session 1 section pages 6,7,11,11; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S02` **Session 2: Relic Rescue** — Team Meeting Guide p.7 at-a-glance; session 2 section pages 7,12; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S03` **Session 3: Map Makers** — Team Meeting Guide p.7 at-a-glance; session 3 section pages 7,13; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S04` **Session 4: Scale Sorting** — Team Meeting Guide p.7 at-a-glance; session 4 section pages 7,14; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S05` **Session 5: Ancient Homes** — Team Meeting Guide p.7 at-a-glance; session 5 section pages 7,15; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S06` **Session 6: Archaeology Tools** — Team Meeting Guide p.7 at-a-glance; session 6 section pages 7,16; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S07` **Session 7: Archaeology Adventure story** — Team Meeting Guide p.7 at-a-glance; session 7 section pages 7,17; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S08` **Session 8: Time Capsule** — Team Meeting Guide p.7 at-a-glance; session 8 section pages 7,18; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S09` **Session 9: Ancient City** — Team Meeting Guide p.7 at-a-glance; session 9 section pages 7,19; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-S10` **Session 10: Celebration Event** — Team Meeting Guide p.7 at-a-glance; session 10 section pages 6,7,20,20,21; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-guide-intro` **Archived guide orientation/coach reference** — PDF pp.3–10; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-009-review-prompts` **Reviewing Prompts** — PDF p.22; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-009-fingers` **Can Your Fingers See?** — PDF p.23; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-009-archaeology-build` **Archaeology word build** — PDF p.24; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-009-back-to-back` **Back to Back** — PDF p.25; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-009-cube` **Build a Cube** — PDF p.26; 0014 intent: `practice_apply, prompt_discussion`; alignment: `comparative_only`.
- `ELR-009-bridge` **Build a Bridge** — PDF p.27; 0014 intent: `design_create, reflect_share`; alignment: `comparative_only`.

### ELR-010 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-submerged-explore-guidebooks/submerged-explore-guidebooks/fll-explore-submerged-en-eng.pdf`
- `ELR-010-S01` **Session 1: Dive In** — Engineering Notebook PDF pp.10–11; Session 1; matching TMG locator PDF p.8, Session 1 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S02` **Session 2: Ocean Layers** — Engineering Notebook PDF pp.12–13; Session 2; matching TMG locator PDF p.8, Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S03` **Session 3: Sunlight Zone** — Engineering Notebook PDF pp.14–15; Session 3; matching TMG locator PDF p.8, Session 3 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S04` **Session 4: Twilight Zone** — Engineering Notebook PDF pp.16–17; Session 4; matching TMG locator PDF p.8, Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S05` **Session 5: Abyssal Zone** — Engineering Notebook PDF pp.18–19; Session 5; matching TMG locator PDF p.8, Session 5 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S06` **Session 6: Deep Sea Discovery** — Engineering Notebook PDF pp.20–21; Session 6; matching TMG locator PDF p.8, Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S07` **Session 7: Exploration Station** — Engineering Notebook PDF pp.22–23; Session 7; matching TMG locator PDF p.8, Session 7 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S12` **Session 12: Prepare for Event** — Engineering Notebook PDF pp.28–29; Session 12; matching TMG locator PDF p.8, Session 12 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S08-topic` **Session 8: Team Model design** — Engineering Notebook PDF pp.24–25; Session 8; matching TMG locator PDF p.8, Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S09-topic` **Session 9: Team Model build** — Engineering Notebook PDF pp.24–25; Session 9; matching TMG locator PDF p.8, Session 9 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S10-topic` **Session 10: Team Poster design** — Engineering Notebook PDF pp.26–27; Session 10; matching TMG locator PDF p.8, Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-S11-topic` **Session 11: Team Poster creation** — Engineering Notebook PDF pp.26–27; Session 11; matching TMG locator PDF p.8, Session 11 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-010-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.1–9, 30–32; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-011 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-submerged-explore-guidebooks/submerged-explore-guidebooks/fll-explore-submerged-tmg-eng.pdf`
- `ELR-011-S01` **Session 1: Dive In** — Team Meeting Guide p.8 at-a-glance; session 1 section pages 8,9,10,10,17; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S02` **Session 2: Ocean Layers** — Team Meeting Guide p.8 at-a-glance; session 2 section pages 8,12,12; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S03` **Session 3: Sunlight Zone** — Team Meeting Guide p.8 at-a-glance; session 3 section pages 8,14,14; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S04` **Session 4: Twilight Zone** — Team Meeting Guide p.8 at-a-glance; session 4 section pages 8,16,16; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S05` **Session 5: Abyssal Zone** — Team Meeting Guide PDF pp.18–19; Session 5 Abyssal Zone; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S06` **Session 6: Deep Sea Discovery** — Team Meeting Guide p.8 at-a-glance; session 6 section pages 8,20,20; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S07` **Session 7: Exploration Station** — Team Meeting Guide p.8 at-a-glance; session 7 section pages 8,22,22; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S08` **Session 8: Team Model design** — Team Meeting Guide p.8 at-a-glance; session 8 section pages 24; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S09` **Session 9: Team Model build** — Team Meeting Guide p.8 at-a-glance; session 9 section pages 24; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S10` **Session 10: Team Poster design** — Team Meeting Guide p.8 at-a-glance; session 10 section pages 26; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S11` **Session 11: Team Poster creation** — Team Meeting Guide p.8 at-a-glance; session 11 section pages 26; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-S12` **Session 12: Prepare for Event** — Team Meeting Guide p.8 at-a-glance; session 12 section pages 8,28,28; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-guide-intro` **Archived guide orientation/coach reference** — PDF pp.3–9; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-011-support-P11` **Archived facilitator tips p.11** — PDF p.11; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P13` **Archived facilitator tips p.13** — PDF p.13; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P15` **Archived career/reference section p.15** — PDF p.15; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P21` **Archived facilitator tips p.21** — PDF p.21; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P23` **Archived career/reference section p.23** — PDF p.23; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P25` **Archived facilitator tips p.25** — PDF p.25; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P27` **Archived facilitator tips p.27** — PDF p.27; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P29` **Archived facilitator tips p.29** — PDF p.29; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-support-P30` **Archived facilitator tips p.30** — PDF p.30; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-011-season-resources` **Season resources reference** — PDF p.31; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-012 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-unearthed-guidebooks/fll-explore-unearthed-guidebooks/fll-explore-unearthed-en.pdf`
- `ELR-012-S01` **Session 1: Archaeology Adventure** — Engineering Notebook PDF pp.8–9; Session 1; matching TMG locator PDF p.7, Session 1 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S02` **Session 2: Relic Rescue** — Engineering Notebook PDF pp.10–11; Session 2; matching TMG locator PDF p.7, Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S03` **Session 3: Site Surveyors** — Engineering Notebook PDF pp.12–13; Session 3; matching TMG locator PDF p.7, Session 3 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S04` **Session 4: Dirt Detectives** — Engineering Notebook PDF pp.14–15; Session 4; matching TMG locator PDF p.7, Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S05` **Session 5: Excellent Excavators** — Engineering Notebook PDF pp.16–17; Session 5; matching TMG locator PDF p.7, Session 5 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S06` **Session 6: Signal Seekers** — Engineering Notebook PDF pp.18–19; Session 6; matching TMG locator PDF p.7, Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S07` **Session 7: History Helpers** — Engineering Notebook PDF pp.20–21; Session 7; matching TMG locator PDF p.7, Session 7 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S08` **Session 8: Team Model** — Engineering Notebook PDF pp.22–23; Session 8; matching TMG locator PDF p.7, Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S09` **Session 9: Team Poster** — Engineering Notebook PDF pp.24–25; Session 9; matching TMG locator PDF p.7, Session 9 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-S10` **Session 10: Prepare for Your Event** — Engineering Notebook PDF pp.26–27; Session 10; matching TMG locator PDF p.7, Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-012-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.1–7, 28–32; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-013 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-explore-unearthed-guidebooks/fll-explore-unearthed-guidebooks/fll-explore-unearthed-tmg.pdf`
- `ELR-013-S01` **Session 1: Archaeology Adventure** — Team Meeting Guide p.7 at-a-glance; session 1 section pages 6,7,10,10; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S02` **Session 2: Relic Rescue** — Team Meeting Guide p.7 at-a-glance; session 2 section pages 7,10,12,12,21,23; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S03` **Session 3: Site Surveyors** — Team Meeting Guide p.7 at-a-glance; session 3 section pages 7,14,14; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S04` **Session 4: Dirt Detectives** — Team Meeting Guide p.7 at-a-glance; session 4 section pages 7,16,16,21; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S05` **Session 5: Excellent Excavators** — Team Meeting Guide PDF pp.18–19; Session 5 Excellent Excavators; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S06` **Session 6: Signal Seekers** — Team Meeting Guide p.7 at-a-glance; session 6 section pages 7,17,20,20; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S07` **Session 7: History Helpers** — Team Meeting Guide p.7 at-a-glance; session 7 section pages 7,22,22; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S08` **Session 8: Team Model** — Team Meeting Guide p.7 at-a-glance; session 8 section pages 7,24,24; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S09` **Session 9: Team Poster** — Team Meeting Guide p.7 at-a-glance; session 9 section pages 7,26,26; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-S10` **Session 10: Prepare for Your Event** — Team Meeting Guide p.7 at-a-glance; session 10 section pages 7,27,28,28; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-guide-intro` **Archived guide orientation/coach reference** — PDF pp.3–9; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-013-support-P11` **Archived facilitator tips p.11** — PDF p.11; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P13` **Archived facilitator tips p.13** — PDF p.13; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P15` **Archived career/reference section p.15** — PDF p.15; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P25` **Archived facilitator tips p.25** — PDF p.25; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P29` **Archived facilitator tips p.29** — PDF p.29; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P30` **Archived facilitator/support section p.30** — PDF p.30; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-013-support-P31` **Archived facilitator tips p.31** — PDF p.31; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.

### ELR-014 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge EN_SUBMERGED Digital.pdf`
- `ELR-014-S01` **Session 1: Get Started** — Engineering Notebook Notebook p.14; related TMG p.8 Session 1 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S02` **Session 2: Training Camp 1** — Engineering Notebook Notebook p.15; related TMG p.8 Session 2 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S03` **Session 3: Training Camp 2** — Engineering Notebook Notebook p.16; related TMG p.8 Session 3 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S04` **Session 4: Training Camp 3** — Engineering Notebook Notebook p.17; Notebook p.34; related TMG p.8 Session 4 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S05` **Session 5: Investigate Ideas** — Engineering Notebook PDF pp.18–19; Session 5; matching TMG locator PDF p.8, Session 5 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S06` **Session 6: Identify Solutions** — Engineering Notebook PDF pp.20–23; Session 6; matching TMG locator PDF p.8, Session 6 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S07` **Session 7: Create Solutions** — Engineering Notebook PDF pp.24–25; Session 7; matching TMG locator PDF p.8, Session 7 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S08` **Session 8: Continue Creating** — Engineering Notebook PDF pp.26–27; Session 8; matching TMG locator PDF p.8, Session 8 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S09` **Session 9: Solution Planning** — Engineering Notebook Notebook p.28; related TMG p.8 Session 9 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S10` **Session 10: Iterate Solutions** — Engineering Notebook Notebook p.29; related TMG p.8 Session 10 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S11` **Session 11: Presentation Planning** — Engineering Notebook Notebook p.30; related TMG p.8 Session 11 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-S12` **Session 12: Communicate Solutions** — Engineering Notebook Notebook p.31; Notebook p.35; related TMG p.8 Session 12 at-a-glance; 0014 intent: `practice_apply, reflect_share`; alignment: `comparative_only`.
- `ELR-014-notebook-reference` **Archived notebook framing/worksheet/reference sections** — PDF pp.1–13, 32–36; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-015 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge RGR_SUBMERGED Digital.pdf`
- `ELR-015-M01` **Mission 01: Coral Nursery** — PDF p.10; Robot Game mission 01 “Coral Nursery”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M02` **Mission 02: Shark** — PDF p.10; Robot Game mission 02 “Shark”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M03` **Mission 03: Coral Reef** — PDF p.10; Robot Game mission 03 “Coral Reef”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M04` **Mission 04: Scuba Diver** — PDF p.10; Robot Game mission 04 “Scuba Diver”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M05` **Mission 05: Angler Fish** — PDF p.11; Robot Game mission 05 “Angler Fish”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M06` **Mission 06: Raise the Mast** — PDF p.11; Robot Game mission 06 “Raise the Mast”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M07` **Mission 07: Kraken’s Treasure** — PDF p.11; Robot Game mission 07 “Kraken’s Treasure”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M08` **Mission 08: Artificial Habitat** — PDF p.11; Robot Game mission 08 “Artificial Habitat”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M09` **Mission 09: Unexpected Encounter** — PDF p.12; Robot Game mission 09 “Unexpected Encounter”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M10` **Mission 10: Send over the Submersible** — PDF p.12; Robot Game mission 10 “Send over the Submersible”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M11` **Mission 11: Sonar Discovery** — PDF p.12; Robot Game mission 11 “Sonar Discovery”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M12` **Mission 12: Feed the Whale** — PDF p.12; Robot Game mission 12 “Feed the Whale”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M13` **Mission 13: Change Shipping Lanes** — PDF p.13; Robot Game mission 13 “Change Shipping Lanes”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M14` **Mission 14: Sample Collection** — PDF p.13; Robot Game mission 14 “Sample Collection”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-M15` **Mission 15: Research Vessel** — PDF p.13; Robot Game mission 15 “Research Vessel”; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-015-rules-reference` **Archived game setup and rules** — PDF pp.3–8, 14–20; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-016 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/first-Inspire-archive-submerged-challenge-guidebooks/submerged-challenge-guidebooks/FLL_Challenge TMG_SUBMERGED Digital.pdf`
- `ELR-016-S01` **Session 1: Get Started** — Team Meeting Guide p.8 at-a-glance; session 1 section pages 6,8,10,10; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S02` **Session 2: Training Camp 1** — Team Meeting Guide p.8 at-a-glance; session 2 section pages 8,11,11; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S03` **Session 3: Training Camp 2** — Team Meeting Guide p.8 at-a-glance; session 3 section pages 8,12,12; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S04` **Session 4: Training Camp 3** — Team Meeting Guide p.8 at-a-glance; session 4 section pages 8,13,13,14; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S05` **Session 5: Investigate Ideas** — Team Meeting Guide p.8 at-a-glance; session 5 section pages 8,16,16; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S06` **Session 6: Identify Solutions** — Team Meeting Guide p.8 at-a-glance; session 6 section pages 8,18,18,18,19; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S07` **Session 7: Create Solutions** — Team Meeting Guide p.8 at-a-glance; session 7 section pages 8,20,20; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S08` **Session 8: Continue Creating** — Team Meeting Guide p.8 at-a-glance; session 8 section pages 8,22,22; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S09` **Session 9: Solution Planning** — Team Meeting Guide p.8 at-a-glance; session 9 section pages 8,24,24,26,26; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S10` **Session 10: Iterate Solutions** — Team Meeting Guide p.8 at-a-glance; session 10 section pages 8,27,27; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S11` **Session 11: Presentation Planning** — Team Meeting Guide p.8 at-a-glance; session 11 section pages 8,28,28; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-S12` **Session 12: Communicate Solutions** — Team Meeting Guide p.8 at-a-glance; session 12 section pages 8,24,29,29; 0014 intent: `practice_apply, prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-guide-intro` **Archived guide orientation/coach reference** — PDF pp.5–9; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.
- `ELR-016-support-P04` **Archived facilitator/support section p.4** — PDF p.4; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-016-support-P15` **Archived facilitator/support section p.15** — PDF p.15; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-support-P17` **Archived facilitator tips p.17** — PDF p.17; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-support-P21` **Archived facilitator tips p.21** — PDF p.21; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-support-P23` **Archived facilitator tips p.23** — PDF p.23; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-support-P30` **Archived checkpoint guidance p.30** — PDF p.30; 0014 intent: `prompt_discussion, reflect_share`; alignment: `comparative_only`.
- `ELR-016-support-P31` **Archived facilitator/support section p.31** — PDF p.31; 0014 intent: `practice_apply`; alignment: `comparative_only`.
- `ELR-016-cover` **Archived guide cover/sponsor page** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-016-intro` **Introduction to FIRST LEGO League Challenge** — PDF p.4; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-016-page25-visual` **Low-text session page** — PDF p.25; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-017 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/FIRST-Team-Volunteer-Roles-All.pdf`
- `ELR-017-reference` **Volunteer role matrix** — PDF pp.1–2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-018 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/firstlnspire-discover-more-game-v2.pdf`
- `ELR-018-game` **Discover More family game** — PDF p.1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-018-starter` **Build a short-end tower together** — PDF p.1; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-018-setup` **Discover More board-game setup** — PDF p.1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-018-play-rules` **Discover More turn/point rules** — PDF p.1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-018-tricky-tower` **Tricky tower** — PDF p.2, task panel: Tricky tower; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-018-creature-story` **Creature story** — PDF p.2, task panel: Creature story; 0014 intent: `design_create, reflect_share`; alignment: `not_established`.
- `ELR-018-memory-game` **Memory game** — PDF p.2, task panel: Memory game; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-018-back-to-back` **Back to back** — PDF p.2, task panel: Back to back; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-018-whisper-picture` **Whisper picture** — PDF p.2, task panel: Whisper picture; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-018-what-is-it` **What is it?** — PDF p.2, task panel: What is it?; 0014 intent: `design_create, reflect_share`; alignment: `not_established`.
- `ELR-018-memory-model` **Memory model** — PDF p.2, task panel: Memory model; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-018-pattern-play` **Pattern play** — PDF p.2, task panel: Pattern play; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-019 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Grids-5Easy.xlsx`
- `ELR-019-grids` **E numbered grid series** — XLSX sheets E60, E59, E58…E1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-019-sheet-temp` **TEMP worksheet** — XLSX sheet `TEMP`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-019-sheet-layout-5e` **Layout 5E worksheet** — XLSX sheet `Layout 5E`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-019-sheet-solutions` **Solutions worksheet** — XLSX sheet `Solutions`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-020 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Grids-Easy.xlsx`
- `ELR-020-grids` **E numbered grid series** — XLSX sheets E60, E59, E58…E1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-020-sheet-temp` **Temp worksheet** — XLSX sheet `Temp`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-021 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts -5Difficult.pdf`
- `ELR-021-difficult-layouts` **Difficult layout series** — PDF pp.1–3; D1–D4, D21–D24, D41–D44; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-022 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts-5Difficult.xlsx`
- `ELR-022-template` **Puzzle layout/template worksheet** — XLSX sheet `Layout 5D`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-023 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Layouts-5Easy.xlsx`
- `ELR-023-template` **Puzzle layout/template worksheet** — XLSX sheet `Layout 5E`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-024 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Mats-Easy.pdf`
- `ELR-024-easy-mats` **Easy Sudoku mat series** — PDF pp.1–60; labels E60–E1; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-025 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Soduko Grids-Dificult.xlsx`
- `ELR-025-grids` **D numbered grid series** — XLSX sheets D60, D59, D58…D1; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-025-sheet-temp` **Temp worksheet** — XLSX sheet `Temp`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-026 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Solutions-5Difficult.pdf`
- `ELR-026-solutions` **5 difficult solution key** — PDF pp.1–3; 12 numbered solutions; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-027 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Solutions-5Easy.pdf`
- `ELR-027-solutions` **5 easy solution key** — PDF pp.1–3; 12 numbered solutions; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-028 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/game_Soduko-Template4-A4.xlsx`
- `ELR-028-template` **Puzzle layout/template worksheet** — XLSX sheet `Temp`; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-029 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick--Literacy-Skills.pdf`
- `ELR-029-P02` **PICK-A-WORD** — PDF p.2; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P03` **PEG IT!** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P04` **LISTEN, WATCH AND DO** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P05` **CARRYING OUT INSTRUCTIONS** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P06` **BRICK IT** — PDF p.6; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-029-P07` **NIFTY NAMES** — PDF p.7; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P08` **EAT IT!** — PDF p.8; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-029-P09` **FUN WITH RHYME** — PDF p.9; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-029-P10` **COLOURFUL SENTENCES** — PDF p.10; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P11` **SYLLABIFICATION** — PDF p.11; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P12` **SEQUENCE THE STORY** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P13` **READING COMPREHENSION** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P14` **MIDDLE MATCH** — PDF p.14; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P15` **FOLLOW THE LEADER** — PDF p.15; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P16` **PATTERNED PATHWAY** — PDF p.16; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-029-P17` **MODEL DESIGN** — PDF p.17; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-029-P18` **STORY CHAIN** — PDF p.18; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-029-P19` **BRIDGE THE GAP** — PDF p.19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P20` **BACK TO BACK** — PDF p.20; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-029-P21` **PASS ON** — PDF p.21; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-029-P22` **COMMUNICATION TALE 2** — PDF p.22; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P23` **COMMUNICATION TALE 4** — PDF p.23; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P24` **SPELLBOUND** — PDF p.24; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-P25` **HANGMAN** — PDF p.25; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-029-P26` **SUPER STORIES** — PDF p.26; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-029-section-intro` **Literacy Skills Development** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-030 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Board-Game.pdf`
- `ELR-030-board` **Six-Brick Board Game** — PDF p.1; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-031 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Crossing-the-BLine.pptx`
- `ELR-031-horizontal` **Horizontal mat tasks** — PPTX slides 2–5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-vertical` **Vertical mat tasks** — PPTX slides 6–8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-partners` **Partner configurations** — PPTX slides 9–10; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-math` **Position/value and arithmetic** — PPTX slides 11–14; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-twists` **Twist/flip orientation** — PPTX slides 15–17; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-base10` **Base-ten operations** — PPTX slides 18–19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-memory` **Working Memory** — PPTX slide 20; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-sorting` **Sorting** — PPTX slide 21; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-symmetry` **Symmetry** — PPTX slide 22; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-031-title-close` **Title and closing slides** — PPTX slides 1,23; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-032 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Seega-Game.pdf`
- `ELR-032-seega` **Seega** — PDF pp.1–2; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-033 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-6B-Uthini-Game.pdf`
- `ELR-033-uthini` **Uthini** — PDF pp.1–2; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-034 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-activity-cards.pdf`
- `ELR-034-P02` **Memory Game** — PDF p.2 (card face 1); 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-034-P04` **Back to Back** — PDF p.4 (card face 2); 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-034-P06` **Brick Sequence** — PDF p.6 (card face 3); 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-034-P08` **Tricky Tower** — PDF p.8 (card face 4); 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-034-P10` **Creative Creatures** — PDF p.10 (card face 5); 0014 intent: `design_create, reflect_share`; alignment: `not_established`.
- `ELR-034-P12` **Hanging Around** — PDF p.12 (card face 6); 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-034-card-backs` **Six Bricks Activity Card cover/back pages** — PDF pp.1,3,5,7,9,11; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-035 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-All-templates-for-3D-build.pdf`
- `ELR-035-reference` **3-D build template series** — PDF pp.1–7; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-036 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Mathematics-HV.pdf`
- `ELR-036-variant-series` **Horizontal/vertical number, equation and movement mathematics templates** — PDF pp.2–19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-036-overview` **Mathematics template overview** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-037 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Movements-HV.pdf`
- `ELR-037-variant-series` **Direction, orientation and spatial-relation movement variants** — PDF pp.6–23 and 26–35; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-037-guide` **Movement task legend/instructions** — PDF pp.1–5; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-038 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Basic-Movements-Partners-Opposite-Sides-of-Mat-HV.pdf`
- `ELR-038-variant-series` **Partner movement/position variants on opposite sides of a mat** — PDF pp.3–12 and 14–23; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-038-guide` **Partner setup/legend** — PDF pp.1–2,13; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-039 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-booklet.pdf`
- `ELR-039-P06` **Booklet activity page 6** — PDF p.6; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-039-P07` **Booklet activity page 7** — PDF p.7; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P08` **Booklet activity page 8** — PDF p.8; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-039-P09` **Booklet activity page 9** — PDF p.9; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P10` **Booklet activity page 10** — PDF p.10; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P11` **Booklet activity page 11** — PDF p.11; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-039-P12` **Booklet activity page 12** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P13` **Booklet activity page 13** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P14` **Booklet activity page 14** — PDF p.14; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-039-P15` **Booklet activity page 15** — PDF p.15; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-039-P16` **Booklet activity page 16** — PDF p.16; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P17` **Booklet activity page 17** — PDF p.17; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-039-P18` **Booklet activity page 18** — PDF p.18; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-039-P19` **Booklet activity page 19** — PDF p.19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P20` **Games** — PDF p.20; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P21` **Booklet activity page 21** — PDF p.21; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-039-P22` **Booklet activity page 22** — PDF p.22; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P23` **Booklet activity page 23** — PDF p.23; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P24` **Booklet activity page 24** — PDF p.24; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P25` **Booklet activity page 25** — PDF p.25; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P26` **Booklet activity page 26** — PDF p.26; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P27` **Booklet activity page 27** — PDF p.27; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P28` **Booklet activity page 28** — PDF p.28; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P29` **Booklet activity page 29** — PDF p.29; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-039-P30` **Team Challenges** — PDF p.30; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-039-duration` **Activity duration legend** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-039-adult-role` **Adult role** — PDF pp.4–5; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-039-tips` **Tips and Tricks** — PDF p.31; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-039-templates` **Activity templates** — PDF pp.32–33; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-039-index` **Activity index** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-039-booklet-front-back` **Booklet cover and closing page** — PDF pp.1,34; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-040 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Cartesian-Plane.pdf`
- `ELR-040-reference` **Cartesian plane template** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-041 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Field-of-Vision-Poster.pdf`
- `ELR-041-reference` **Field-of-vision poster** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-042 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Groups-Games.pdf`
- `ELR-042-P02` **BRICK SLIDE** — PDF p.2; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P03` **BRICK FUN** — PDF p.3; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-042-P04` **TOWNSHIP GAME** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P05` **DICE AND STACK** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P06` **UP AND DOWN** — PDF p.6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P07` **30 SECONDS** — PDF p.7; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P08` **I WROTE A LETTER TO MY LOVE** — PDF p.8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P09` **DOMINO RATTLE** — PDF p.9; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-042-P10` **SKITTLES** — PDF p.10; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-042-P11` **CLEAR THE DESKS!** — PDF p.11; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-042-P12` **KNOCK ’EM DOWN!** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P13` **BATTLESHIPS** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P14` **MASTER MIND** — PDF p.14; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P15` **PATTERN BUILD** — PDF p.15; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P16` **SNAP!** — PDF p.16; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-042-P17` **PYRAMID OF BRICKS** — PDF p.17; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-P18` **PLAY NOW** — PDF p.18; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-042-intro` **Groups and Games framing** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-043 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Index.pdf`
- `ELR-043-category-1` **Perceptual Skills** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-category-2` **Literacy Skills** — PDF p.4; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-category-3` **Numeracy Skills** — PDF p.5; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-category-4` **Physical Skills** — PDF p.6; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-category-5` **Social-Emotional Skills** — PDF p.7; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-category-6` **Groups and Games** — PDF p.8; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-1` **Introduction** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-2` **Perceptual Skills** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-3` **Literacy Skills** — PDF p.4; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-4` **Numeracy Skills** — PDF p.5; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-5` **Physical Skills** — PDF p.6; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-6` **Social-Emotional Skills** — PDF p.7; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-index-7` **Groups and Games** — PDF p.8; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-front-back` **Index link/end matter** — PDF pp.1,9; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-043-overview` **Back to Basics overview** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-044 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Move-Learn-Colours-Shapes-Numbers.pdf`
- `ELR-044-P02` **place finger** — PDF p.2; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P03` **place red** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P04` **place dark blue** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P05` **place red** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P06` **place yellow** — PDF p.6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P07` **place dark blue** — PDF p.7; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P08` **place dark blue** — PDF p.8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P09` **place green** — PDF p.9; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P10` **place red** — PDF p.10; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P11` **place green** — PDF p.11; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P12` **place light blue** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-P13` **place orange** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-044-overview` **Move/Learn overview** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-045 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Numeracy-Skills.pdf`
- `ELR-045-P02` **TRUE OR FALSE** — PDF p.2; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P03` **CLASS PATTERN** — PDF p.3; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P04` **SORTER** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P05` **GUESTIMATE** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P06` **CREATE A CUBE** — PDF p.6; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P07` **HANGING AROUND** — PDF p.7; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P08` **NUMBER FUN** — PDF p.8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P09` **VERTICAL PATTERNING** — PDF p.9; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P10` **BUILD THE SHAPE** — PDF p.10; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P11` **SPACE AND SHAPE** — PDF p.11; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P12` **HOW HIGH & HOW LONG?** — PDF p.12; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P13` **PERIMETER AND AREA** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P14` **BRICK MANIA** — PDF p.14; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P15` **HOW MANY BRICKS IN THE BOX?** — PDF p.15; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P16` **ADDITION & SUBTRACTION WITH DICE** — PDF p.16; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P17` **BAR GRAPH** — PDF p.17; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P18` **COUNT IN TWOS** — PDF p.18; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-045-P19` **DOUBLING AND HALVING** — PDF p.19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P20` **COVER UP (two source variants)** — PDF pp.20–21; activity COVER UP and repeat/cover-five-studs variant; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P22` **STUD NUMBER** — PDF p.22; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P23` **MULTIPLES** — PDF p.23; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-045-P24` **MULTIPLE OPERATIONS** — PDF p.24; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P25` **GUESS THE NUMBER 2** — PDF p.25; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P26` **GROOVY GRID** — PDF p.26; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P27` **SHOWING TIME** — PDF p.27; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-P28` **SNAKES ALIVE!** — PDF p.28; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-045-P29` **TRANSLATION, ROTATION AND REFLECTION** — PDF p.29; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-045-P30` **REFLECTION** — PDF p.30; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-045-P31` **PATTERNING 1** — PDF p.31; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P32` **INTRODUCING VOLUME** — PDF p.32; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P33` **GRID REFERENCING** — PDF p.33; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-045-P34` **FREAKY FRACTIONS** — PDF p.34; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-045-section-intro` **Numeracy Skills Development** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-046 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Perceptual-Skills.pdf`
- `ELR-046-P02` **CAN YOUR FINGERS SEE?** — PDF p.2; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-046-P03` **DISCOVER 6 BRICKS 2** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P04` **TOPPLE TOWER** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P05` **TIPSY TOWER** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P06` **TIPSY TOWER GAME FOR 2** — PDF p.6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P07` **ODD ONE OUT** — PDF p.7; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P08` **SPOT THE MISTAKE** — PDF p.8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P09` **WHAT’S MISSING?** — PDF p.9; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P10` **SPOT THE CHANGE** — PDF p.10; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P11` **MODEL BUILD** — PDF p.11; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-046-P12` **BUILDING A TOWER** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P13` **TRICKY TOWER** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P14` **COPY MY PATTERN** — PDF p.14; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-046-P15` **PATTERN CARDS** — PDF p.15; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P16` **PLACE THAT BRICK** — PDF p.16; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-046-P17` **COLOUR SNAP** — PDF p.17; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P18` **MEMORY GAME** — PDF p.18; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P19` **BRICK COLOURS** — PDF p.19; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P20` **FLASH ONE** — PDF p.20; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P21` **BUILDING CHALLENGE** — PDF p.21; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P22` **MARVELLOUS MEMORY** — PDF p.22; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P23` **BRAIN BREAK** — PDF p.23; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P24` **BUILD YOUR MEMORY** — PDF p.24; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P25` **REVERSE ORDER** — PDF p.25; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P26` **PATTERNING** — PDF p.26; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P27` **RHYTHM MANIA** — PDF p.27; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P28` **LISTEN AND DO** — PDF p.28; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P29` **COLOUR ACTION** — PDF p.29; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P30` **COLOUR CIRCLE** — PDF p.30; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-046-P31` **COLOUR MATCH** — PDF p.31; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P32` **TORSO TWISTS** — PDF p.32; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P33` **BRAIN BOOST** — PDF p.33; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P34` **CREEPY CRAWL** — PDF p.34; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P35` **PERFECT PUZZLE** — PDF p.35; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P36` **COLOUR SORT** — PDF p.36; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P37` **MEMORY CHALLENGE** — PDF p.37; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-046-P38` **BUILD THE SOUND PATTERN** — PDF p.38; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-046-section-intro` **Perceptual Skills Development** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-047 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Physical-Skills.pdf`
- `ELR-047-P02` **STUCK ON RED** — PDF p.2; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-047-P03` **UNDER AND OVER** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P04` **CUBE CATCHES** — PDF p.4; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-047-P05` **PASS THE CUBE** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P06` **JUGGLE MASTER** — PDF p.6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P07` **TWISTER** — PDF p.7; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-047-P08` **CUBE COPY** — PDF p.8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P09` **WALK THE ROPE** — PDF p.9; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P10` **CUBE OBSTACLE HUNT** — PDF p.10; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-047-P11` **WHEELBARROW RACE** — PDF p.11; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-047-P12` **INNIES & OUTIES** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P13` **BRICK-IN-A-BIN** — PDF p.13; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-P14` **CHINNY CHIN CHIN** — PDF p.14; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-047-section-intro` **Physical Skills Development** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-048 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Quick-Info.pdf`
- `ELR-048-reference` **Six Bricks quick-reference infographic** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-049 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Social-Emotional-Skills.pdf`
- `ELR-049-P02` **EXPRESS YOUR FEELINGS** — PDF p.2; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-049-P03` **CROSS THE RIVER** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-049-P04` **BUILD THE PICTURE** — PDF p.4; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-049-P05` **TOWERS OF STRENGTH** — PDF p.5; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-049-P06` **A GOOD FRIEND** — PDF p.6; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-049-P07` **COLOURFUL CREATURES** — PDF p.7; 0014 intent: `practice_apply, reflect_share, design_create`; alignment: `not_established`.
- `ELR-049-P08` **BARTER THAT BRICK** — PDF p.8; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-049-P09` **WHAT CAN IT BE?** — PDF p.9; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-049-P10` **SAVE THE EGG!** — PDF p.10; 0014 intent: `practice_apply, design_create`; alignment: `not_established`.
- `ELR-049-P11` **LET’S GO FISHING!** — PDF p.11; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-049-P12` **SEVEN-LEGGED CHALLENGE** — PDF p.12; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-049-section-intro` **Social-Emotional Skills Development** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-050 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Spatial-Working-Mem-HV.pdf`
- `ELR-050-awareness-h` **Spatial Awareness: horizontal options** — PDF pp.2–8; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-050-awareness-v` **Spatial Awareness: vertical options** — PDF pp.11–16; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-050-memory` **Working Memory** — PDF p.17; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-050-symmetry` **Symmetry** — PDF p.18; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-050-sorting` **Sorting** — PDF p.19; 0014 intent: `practice_apply, prompt_discussion`; alignment: `not_established`.
- `ELR-050-key-1` **Spatial-awareness key** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-050-key-2` **Orientation key** — PDF p.9; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-050-cover` **Title/concept cover** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-050-copyright` **Copyright/end matter** — PDF p.10; 0014 intent: `N/A/reference-only`; alignment: `comparative_only`.

### ELR-051 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Spatial-Working-Mem-HV.xlsx`
- `ELR-051-horiz` **Horizontal spatial awareness** — XLSX sheets LOPH, PH, PH2, PH3, PH4, PH5, PH6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-051-vert` **Vertical spatial awareness** — XLSX sheets LOPV, PV, PV2, PV3, PV4, PV5, PV6; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-051-memory` **Working memory** — XLSX sheets LOWM; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-051-sym-sort` **Symmetry and sorting** — XLSX sheets LOS, S; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-051-front` **Front/reference sheet** — XLSX sheets FS; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-052 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-Template-for-communication-activities.pdf`
- `ELR-052-reference` **Communication activity blank template** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-053 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-What-about.pdf`
- `ELR-053-section-1` **What is Six Bricks?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-2` **Why do activities?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-3` **When to use activities?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-4` **Advantages and claims** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-what` **What is Six Bricks?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-why` **Why do activities?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-when` **When to use activities?** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-section-advantages` **Advantages and claims** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-053-pages3-4-visual` **Image-heavy overview pages** — PDF pp.3–4; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-054 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-XB-line-Index.pdf`
- `ELR-054-section-1` **B-Line overview** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-054-section-2` **Exercise index** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-054-section-3` **Partner options** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-054-index-1` **B-Line concept overview** — PDF p.1; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-054-index-2` **Exercise index** — PDF p.2; 0014 intent: `N/A/reference-only`; alignment: `not_established`.
- `ELR-054-index-3` **Partner options** — PDF p.3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-055 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Brick-XBL-Daily-Record.pdf`
- `ELR-055-reference` **Daily record form** — PDF pp.1–3; 0014 intent: `N/A/reference-only`; alignment: `not_established`.

### ELR-056 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/Six-Bricks-Workshop-Cards_final.pdf`
- `ELR-056-P01` **Memory Game** — PDF p.1; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-056-P02` **Back to Back** — PDF p.2; 0014 intent: `practice_apply, reflect_share`; alignment: `not_established`.
- `ELR-056-P03` **Brick Sequence** — PDF p.3; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-056-P04` **Tricky Tower** — PDF p.4; 0014 intent: `practice_apply`; alignment: `not_established`.
- `ELR-056-P05` **Creative Creatures** — PDF p.5; 0014 intent: `design_create, reflect_share`; alignment: `not_established`.
- `ELR-056-P06` **Hanging Around** — PDF p.6; 0014 intent: `practice_apply`; alignment: `not_established`.

### ELR-057 — `docs/source/First-Inspires/First-Inspires/Extended-Learning-Resources/tips-for-interacting-with-teams-v2.pdf`
- `ELR-057-eye-contact` **Attentive listening** — p.1; 0014 intent: `prompt_discussion`; alignment: `not_established`.
- `ELR-057-greeting` **Greeting alternatives** — p.1; 0014 intent: `logistics_safety_cleanup`; alignment: `not_established`.
- `ELR-057-event-load` **Long event-day awareness** — p.1; 0014 intent: `logistics_safety_cleanup`; alignment: `not_established`.
- `ELR-057-questions` **Repeated questions/translation** — p.1; 0014 intent: `prompt_discussion`; alignment: `not_established`.
- `ELR-057-inspire` **Volunteer reflection: inspire** — p.1; 0014 intent: `reflect_share`; alignment: `not_established`.
- `ELR-057-recognize` **Volunteer reflection: recognize** — p.1; 0014 intent: `reflect_share`; alignment: `not_established`.
- `ELR-057-role` **Volunteer reflection: role** — p.1; 0014 intent: `reflect_share`; alignment: `not_established`.
- `ELR-057-bias` **Notice personal bias** — p.1; 0014 intent: `reflect_share`; alignment: `not_established`.
- `ELR-057-pronouns` **Pronoun assumptions** — pp.1–2; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-affirmations` **Micro-affirmations framework** — p.2; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-1` **Verbal affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-2` **Para-verbal affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-3` **Non-verbal affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-4` **Contextual affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-5` **Omission affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
- `ELR-057-micro-6` **Praise and feedback affirmation** — p.2 micro-affirmations table; 0014 intent: `demonstrate`; alignment: `not_established`.
