# Glossary — BIOGLOW Companion

Shared vocabulary for the club learning companion. Terms describe this product, not official FIRST definitions unless stated.

## Season and curriculum

**BIOGLOW**: The FIRST LEGO League Explore season the club is running. Source filenames misspell it as "biglow". The theme is rainforest biodiversity.

**Session**: One of ten guided meetings in the Team Session Guide, numbered 1–10 and titled: Canopy Connections, Creature Creators, Animal Alarm, Treehouse Camp, Science Helpers, Research Tools, Dream Treehouse, Team Model, Team Poster, Prepare for Your Event.

**Team Model**: The built LEGO model the team presents at the reviewing event.

**Team Poster**: The poster showing the team's journey, research, and model.

**Core Values**: Discovery, inclusion, innovation, impact, and fun, as described in the reviewing flowchart.

**Reviewing event**: The open closing event. Format: 2 minutes of introductions, 5 minutes of team presentation, up to 10 minutes of poster/model/Core Values questions, 3 minutes of positive feedback, and 5 minutes of reviewer paperwork.

**Guide**: Shorthand for `bioglow-Team-Session-Guide.pdf`, the authoritative session source.

## Product surfaces

**Mission Board**: The compact Board view of the current session plan, with timed step cards.

**Deck view**: The default one-slide-at-a-time presentation of the session plan, rendered from fixed templates.

**Slide type**: One of the fixed deck layouts: title, objective, vocabulary, activity, challenge, share, clean-up, coach note.

**Ask**: The voice-and-text question surface with grounded answers.

**Build Lab**: The single surface where a child chooses or describes a game or experiment and shapes its build plan. It merges the former Idea Lab and Make it mine.

**Make it mine**: The shaping step inside the Build Lab where a child changes a suggested plan into their own.

**Our Projects**: The team's uploaded project clips and their searchable memory.

**Build Mode**: The screen that shows an original building-instruction page beside its extracted step text.

**Coach view**: The PIN-protected admin surface for sources, approvals, profiles, moderation, and logs.

## Modes and identity

**Sprout**: The 5–7 mode: short text, audio on by default, one action at a time, picture cards, no links.

**Builder**: The 8–12 mode: step detail, vocabulary, explanations.

**Innovator**: The 13–15 mode: full step detail, design rationale, and supervised simple tools.

**Team code**: The shared entry code for the club. Not a per-child account.

**Avatar**: A coach-managed profile with nickname, age band, mode, three interests, and an icon. Four by default, up to twelve.

## Build planning

**BuildPlan**: The immutable, versioned plan for one activity. It holds the activity pattern, material requirements and candidates, ordered steps, placement, verification, diagnostics, safety, and provenance.

**Activity pattern**: The bounded shape of a game or experiment, such as path/maze, target/aim, relay/race, matching/sorting, balance/tower, build-and-guess, story/role-play, or signal/alarm. It defines the goal, players, rules, end condition, build role, and turn arc.

**Game seed**: An authored concrete game that instantiates one activity pattern, such as Rainforest Rescue Maze on A-Maze-Ing. The seed fixes the theme, kit, twist, and bounded parameters, so the engine fills it instead of inventing a new game shape.

**Plan version**: A monotonic revision of a BuildPlan with the same inputs. A plan is immutable; a changed choice creates a new plan.

**Build session**: The frozen turn state for one Build Lab attempt: the request, state, current question, choice path, draft, and current plan. The engine returns a new session for every action.

**Build draft**: The time-free record of a session's choices and plan reference. T-024 stores and owns it; the engine reads it and returns a new value.

**Save payload**: The pure handoff from the engine to T-024: the plan, the draft, a derived summary, and the optional text-generation sidecar.

**Save summary**: A derived, list-friendly summary of a saved plan. It is not the source of truth.

**Saved item**: A T-024 record holding a plan snapshot, its draft, and T-024 metadata. The WIP limit counts these.

**WIP limit**: T-024's rule that blocks a third saved item. It is not an engine field.

**Acceptance fixture**: A checked-in, coach-approved input or expected output used to prove a T-041 criterion.

**Golden plan**: A canonical expected BuildPlan snapshot with a stored hash. A change requires a snapshot update and a fixture version bump.

**Fixture manifest**: The coach-signed list of fixture files, hashes, version, and manual gates.

**Manual gate**: A coach or owner sign-off that a test cannot make, such as child tone or household safety.

**Release threshold**: The set of automated passes and signed gates required before T-041 ships.

**Preview plan**: A plan composed before the final turn so the child can see and change materials. The final plan replaces it at the end.

**Revision**: A change to an earlier choice that drops the later choices and asks them again. A material swap is not a revision.

**Open slot**: Innovator's extra, non-authored choice where the child writes their own change. It becomes an `Extra` and does not count as an authored choice.

**Free-text mapping**: The bounded keyword match from a child's description to an activity pattern. It makes no model call; an unclear or novel idea goes to the coach or becomes an `Extra`.

**Child view**: The band-rendered view of a plan. It carries no coach-only locator, badge, resolution, or suppressed claim.

**Coach view**: The read-only view of a plan with locators, badges, blocked candidates, and review notes. The coach cannot confirm or override a material swap.

**Material requirement**: What a build needs, independent of what the club has. It carries a role, an optional part identity, quantity, a color-critical flag, and footprint.

**Material candidate**: A resolved option for one material requirement: a main-inventory part, a set part, a supplement substitute, or a household recipe.

**Material tier**: The source order for a material candidate: main inventory, set 45345, set 45401, then supplement substitutes and household recipes shown together. The tier is a discovery source, not always a physical bin.

**Stock basis**: How a candidate's availability is known: counted from an inventory snapshot, unverified because the child must check spare parts, or household-supplied with only a quantity hint.

**Confidence band**: How certain a source row is about a part identity: answer, candidate high, candidate, or below threshold. It is not a review state and does not by itself block a claim.

**Inventory snapshot**: The per-tier quantities of design IDs the resolver reads. The default is the reviewed curriculum baseline; a club stock snapshot can replace it without changing the algorithm.

**Allocation**: The ordered list of stock-tier contributions that satisfies one material requirement, such as two pieces from the club and one from set 45345.

**Default candidate**: The candidate a requirement shows first: its direct part when eligible, otherwise the strongest eligible alternative. A shortage never changes it automatically.

**Colour-critical requirement**: A requirement whose activity depends on an exact colour. Only a candidate recorded in that colour may satisfy it; a near-miss colour is never offered.

**Alternative group**: The single set of supplement substitutes and household recipes offered beside a requirement, ordered by how well each preserves the part's function.

**Unverified candidate**: A substitute with no recorded count. The child checks their own spare parts, and no availability number is shown.

**Ask your coach**: The neutral path when no eligible material exists or every option is blocked. The child sees no reason code.

**Placement**: The stud-grid description of where a part goes, including footprint, layer, orientation, connection type, and overlap.

**Diagnostic**: A symptom-to-cause-to-check entry that helps a child or coach recover from a failed step.

**Household material**: An everyday item that stands in for or supports a part without clicking into LEGO. Recipes are text only; a material may carry one photo of the item itself, never a build diagram.

**Provenance class**: The evidence label on a claim: source step, substitution, household recipe, or child extra.

**Source step**: A build or primitive step taken from an authored source. It carries a source kind of `build_guide` or `content_pack`.

**Source kind**: Whether a source step comes from a human-verify build guide (`build_guide`) or from the authored content pack (`content_pack`).

**Substitution**: A reviewed material stand-in recorded as an edge between a required part and another part. It resolves a material requirement and never becomes a build step.

**Piece count**: The number of target parts one substitution set uses, stored on the edge as `to_quantity`. A label-only edge has none.

**Parts per set**: The unit of a substitution piece count. Availability is measured in whole sets, not raw pieces.

**Set availability**: The number of whole substitutions available, computed as the target part's stock divided by its piece count.

**Household recipe**: A coach-authored, cleared everyday stand-in for a part. Its build guidance is text only; a household material may carry one photo of the item itself.

**Child extra**: A child-authored variation, preference, or idea. It is labelled “Extra” and is never presented as a source fact.

**Surfaceable claim**: A claim whose review, approval, and rights state allow it to appear in child-facing copy.

**Suppressed claim**: A non-surfaceable claim that the plan omits or routes to “Ask your coach”, recorded for the coach with a stable reason code.

**Source tension**: A disagreement between two source records about the same plan input. The plan pins the build-backed value for the child and keeps both locators in a coach-only note.

**Source-stated rationale**: A source's own stated reason for choosing a part, quoted rather than derived. It is never an availability claim.

**No-rationale occurrence**: A source-listed part whose record gives no selection reason. The plan says the guide does not say why; it never invents one.

**Rationale coverage**: A coach-only note that a rationale set covers only part of a sub-build. It is not a complete bill of materials.

**Bill of materials**: The complete part list for a build. The Bag 7 rationale pilot is not one.

**Source-stated**: A claim quoted directly from an approved source. It surfaces as a quote, not a derived fact.

**Evidence tier**: The strength of a plan's session support: build-backed, lesson-backed, slide-backed, or coach-only.

**Build-backed**: A plan or claim supported by source build-text and visual records.

**Lesson-backed**: A plan or claim supported by a SPIKE App lesson's reviewed slides and notebook pages, with no build-text.

**Slide-backed**: A plan or claim supported by the Guide, session slides, or notebook page units, with no build-text or lesson text.

**Coach-only**: Not surfaceable to the child because the source is needs-review, a candidate, or absent.

**Degraded plan**: A child-facing plan whose session claims are lesson- or slide-backed. It may use a build-backed kit, but it cannot claim build facts from the slide or lesson.

**Build support**: Whether a session has source build-text, only a kit, or no build.

**Sourced text**: A child-facing string paired with its provenance, such as a goal, rule, or prompt.

**Discussion prompt**: A session-grounded question or discussion cue. It is not a build step and has no material, placement, verification, or safety.

**Page unit unindexed**: A page that exists in the source workbook but has no extracted page unit in the pack.

**Page unit mislabeled**: A page unit whose label or content role is wrong. A slide that describes a page as something it is not is a source note, not a page-unit state.

**Page span**: The range of source pages a chunk or page unit covers. A merged chunk cites its first page; a page unit cites its own page within the span.

**Merged page chunk**: A chunk whose heading section spans several workbook pages and is labelled with the first page.

**Text-generation adapter**: An optional post-composition wording service. It may rewrite allowlisted fields and never changes a plan fact.

**Text overlay**: Adapted text for allowlisted fields, applied after render. The authored copy is always retained.

**Authored copy**: The deterministic child-facing text produced by the engine.

**Wording field**: A title, summary, turn prompt, choice label, transition, or encouragement that the adapter may rewrite. It is not a build fact.

**Model usage**: The per-call and per-plan token and cost record for optional text generation. It is not the plan's cost.

**Budget cap**: The monthly or per-plan limit that stops generation and falls back to authored copy.

## Work and state

**Open item**: A project or task/game that a child has started and not completed. A child may have at most two open items.

**Parked item**: An open item deliberately set aside so the child can start something else. Parked items do not count toward the two-open-item limit.

**Project memory**: The transcript, keyframes, and captions generated from an uploaded project clip, stored so the assistant can recall earlier work.

**Session pack**: A pre-generated, cached plan and supporting answers for one session, usable offline.

## Assistance evaluation

**Assistance harness**: A user-facing assistance surface with a stable identity and one or more phases, such as the slide helper, build helper, Ask, project recall, or Game Lab. It is the unit that traces and feedback are attributed to.

**Harness phase**: A distinct behavior within an assistance harness, such as a starter message versus a chat reply, or a Game Lab describe, plan, or intent step. A phase versions independently.

**Harness registry**: The checked-in list of assistance harnesses, their phases, routes, component definitions, and lifecycle status. It is the authority for harness identity.

**Harness manifest**: The named component versions that define one harness phase's behavior: prompt, deterministic rules, provider policy, safety policy, and response shaping.

**Harness version**: The content hash of a harness phase's manifest. It identifies behavior, not the application build or the curriculum content.

**Content version**: The identity of the curriculum or retrieval content a run used. It is kept separate from the harness version so behavior and data can be compared independently.

**Code revision**: The application revision a run executed. It is kept separate from the harness version so unrelated code changes do not change harness identity.

**Policy override**: A runtime setting that changes a harness's declared defaults, such as a provider or model override. It is recorded with the run rather than folded into the harness version.

**Assistance run**: One request through one assistance harness phase, from input to final response. It is the unit a trace and a thumbs response attach to.

**Run trace**: The local record of one assistance run: identity, outcome, evidence, and timing, with optional redacted content. It is not a chat log.

**Run ID**: The opaque identifier for one assistance run, used to attach feedback and find its trace.

**Conversation ID**: An opaque client-generated identifier that links successive runs in one assistant panel. It is not a person or provider identifier.

**Content mode**: Whether a trace stores no text (`none`) or coach-approved redacted text (`redacted`). Raw child text is never a mode.

**Redacted text**: Text passed through the local PII redactor before storage. It is lower risk, not guaranteed safe.

**Trace schema version**: The integer version of the run-trace record contract.

**Trace sink**: The local background writer that persists run traces and feedback without blocking the child-facing path.

**Capture overhead**: The added route time needed to prepare and enqueue a trace. It excludes the asynchronous database write.

**Dropped trace**: A run trace that was not persisted because capture was inactive, the queue was full, preparation failed, or shutdown timed out.

**Capture health**: The enabled, healthy, and counter state the health surface reports for the trace sink.

**Capture switch**: The coach-controlled, installation-wide on/off state for trace capture and feedback.

**Coach override**: A coach-set value that replaces an environment default for an installation-wide setting.

**Assistance feedback**: A child's binary “Did this help?” vote on one assistance run. It is a usefulness signal, not an accuracy verdict.

**Feedback source**: Who cast a feedback vote. V1 records only `child`; `coach` is reserved for the coach inspector.

**Feedback control**: The shared accessible thumbs control shown on an assistance response that has a run ID. Absent run ID means absent control.

**Run review**: A coach or judge label of one run's accuracy and relevancy against evidence. It is separate from thumbs.

**Review rubric**: The versioned 0–2 accuracy and 0–2 relevancy scale, plus one reason tag, used to label runs.

**Review queue**: The derived, severity-ordered list of runs awaiting coach review. It is not a stored table.

**Response fingerprint**: The identity of one reviewed behavior: harness, phase, version, input hash, and output hash. Accuracy denominators count fingerprints, not runs.

**Down-vote precision and recall**: Triage-quality measures of how often thumbs-down marks low-accuracy fingerprints, and how many low-accuracy fingerprints received a down vote.

**Advisory judge label**: An offline LLM label marked as advisory. It never counts as coach truth or a release gate.

**Regression case**: A version-agnostic expected outcome in the replay set, with expected evidence or refusal and a minimum rubric score.

**Coach workspace**: The PIN-gated, operational view where a coach reviews the queue, inspects runs, deletes traces, and triggers export. It is not a dashboard.

**Trace inspector**: The list-and-detail part of the coach workspace that shows one run's identity, outcome, performance, feedback, review, and redacted content.

**Filtered delete**: A hard delete of exactly the runs matching the current inspector filters, after showing the count.

**Retention window**: The `chat_retention_days` period enforced both by the sweep and by inspector queries, so old traces cannot be shown even if the sweep lags.

**Assistance dataset**: A versioned, hashed JSONL snapshot of deduplicated run fingerprints, their feedback, and their labels, plus a manifest.

**Dataset manifest**: The self-describing header of an export: versions, filters, window, counts, partitions, content flag, and hashes.

**Record hash root**: The SHA-256 of the ordered per-record hashes. It detects reordering as well as edits.

**Replay**: An offline, deterministic re-run of checked-in or exported inputs against the tested harness version, producing a structural report. It never calls a provider.

**Version drift**: The state where the dataset's source harness version differs from the version under test during replay. It is reported, not hidden.

**Release acceptance**: The hard, testable gate that must pass before capture runs on the club laptop, covering function, privacy, performance, and offline behavior.

**Pilot success**: The soft, two-week assessment of review workload, export/replay use, and coach usability. It extends the pilot rather than failing release.

**Stop condition**: A condition that requires capture to be switched off immediately, such as a PII finding or an assistance regression.

**Acceptance record**: The checked-in record mapping each acceptance criterion to a named test or manual step, with commands, commit, artifacts, and sign-off.

## Knowledge base

**Chunk**: A retrievable unit of content. Its unit depends on the source: heading section, slide, spreadsheet row, transcript window, or build step.

**Layout-aware chunking**: Chunking by the structural unit that carries meaning, using page and bounding-box layout where it matters.

**Content unit**: A source-located, meaning-bearing unit in the curriculum ontology, such as a slide, page, build step, transcript window, link section, or child visual region.

**Learning outcome**: A Guide-sourced description of what learners should learn or be able to do in a session; mappings to delivery content retain their evidence and review state.

**Pedagogical intent**: The educator's purpose for a content unit, structured as what it teaches, how it teaches, its role in the sequence, and the learner action; distinct from assistant request intent.

**Assistant request intent**: A controlled description of a kind of learner request that a content unit can support, such as explaining, locating, or guiding a procedure; it does not describe the educator's teaching purpose.

**Visual region**: A stable, source-located panel, diagram, or image area within a slide, optionally represented with normalized geometry for a separate UI overlay.

**Source record**: A document or URL with rights status, visibility, hash, and approval state.

**Rights status**: Whether a source may be fully extracted, stored as metadata only, or skipped.

**Golden set**: The ten fixed evaluation questions used to judge retrieval and answer quality before release.

**System of record**: The authoritative store for a piece of data. SQLite is the system of record for avatars and application state.

**Derived index**: A rebuildable copy of data used for retrieval. `member_profiles_v1` and `bioglow_v1` are derived indexes.

**Profile embedding**: The vector representation of an avatar's short, non-evaluative profile, used to match content and ideas to that child. It does not replace the avatar record.

**Build step**: A source-located unit of LEGO building instructions, identified by its document or book and any available bag, page, step, and substep markers.

**Part concept**: A normalized type of LEGO part supported by source wording. Source labels and aliases are retained; an official part identifier is used only when the source establishes it.

**Part occurrence**: One or more instances of a part concept used in a particular build step. It is distinct from the reusable part concept.

**Part capability (affordance)**: A supported possibility of what a part can do because of its reviewed shape, interfaces, or attributes. A capability describes what the part can do generally, not what it does in a particular build.

**Function-in-build**: The source-grounded role or purpose of a particular part occurrence in a step or sub-build. It is distinct from the part's general capability.

**Part selection rationale**: A source- or coach-reviewed reason an occurrence is selected for a specific build step, linked to the supported feature or claim that makes it suitable. It is distinct from function-in-build and general capability.

**Idea use**: An inventory-bounded suggestion for using a part outside the documented instructions. It is labelled “Extra idea” and is not a build fact.

**Semantic claim**: A statement about a part, occurrence, capability, function, or idea whose source or derivation state is explicit, so the assistant can distinguish evidence from inference and suggestion.

**Step relation**: A source-grounded typed connection between a build step, action, part occurrence, or prior assembly, such as `uses`, `placed_on`, `attached_to`, or `precedes`. Spatial descriptions retain the source's frame.

**Fact provenance**: The source locator and extraction/review information attached to a retrieved or extracted fact, so the fact can be checked against its source.
