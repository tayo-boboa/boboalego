# PROTOTYPE — build step from an image

> **Throwaway prototype.** Not production. It answers one question: can an image-only instruction become a reviewed, cited build step?

## Sample

- Source: `car-launcher-building-instructions.pdf`, page 2, step 4.
- Crop: `step-04.png`.
- Record: `step-04.json`.

The page shows four steps. Step 4 shows the car body with the right wheels attached and the left wheel assembly exploded: wheel, yellow hub, axle, and a red arrow into the body.

## What the prototype does

1. Renders the PDF page.
2. Crops step 4.
3. Infers a build-step record:
   - **placement** — where the parts sit and how they connect;
   - **action** — what the step does;
   - **intended outcome** — the finished sub-assembly and what it enables;
   - **parts** — the visible parts;
   - **confidence** — how sure the interpreter is;
   - **evidence** — source, page, step, bbox, crop;
   - **review state** — `needs_review`;
   - **limitations** — what is uncertain.
4. Marks the record `derived`, not source-stated.

## Surrounding description and source references

The image is never shown alone. Each place the image is used has its own entry in `uses[]`:

| Use | Source | Surrounding description | Explanation |
|---|---|---|---|
| use-01 | `teacher-lessons-md/car-launcher-lesson.md`, Construct | “Build the car and launcher using building instructions no. 5. Make sure the wheels spin smoothly and do not rub on the sides of the car.” | The wheels must spin freely so the car can roll when the launcher pushes it. |
| use-02 | `car-launcher-building-instructions.pdf`, page 2, step 4 | Step 4 shows the car body with the right wheels attached and the left wheel assembly exploded. | The exploded view shows the assembly order: axle, hub, wheel. |
| use-03 | `car-launcher-lesson.pdf`, page 1 | “Exploring energy and friction, push and pull, and wheels.” | The lesson introduces the science behind the model. |

If the same image appears in another slide or document, add another `use` entry. Do not merge contexts.

## Honest limits

- The part labels are descriptive, not canonical part IDs.
- The axle length and hub type are not measured.
- The left side is exploded; the order is inferred from the arrow.
- Confidence is 0.82, not 1.0.
- A human must review placement, action, and outcome.

## React to this

1. Are **placement**, **action**, and **intended outcome** the right fields?
2. Is the inference correct for step 4?
3. Is the confidence and limitation format useful?
4. Should the record cite the crop or the full page?
5. Should the part labels link to canonical part IDs now, or later?
6. Should the prototype also produce a text step for the build map?
7. Is the crop granularity right, or do you want the full page?
8. Is the surrounding description the right one, and are the source references complete?
9. Is the per-use `uses[]` structure right, or do you want one context per image?
