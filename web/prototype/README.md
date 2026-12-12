# Assistance feedback + coach inspector prototype

**Throwaway.** Not production. Lives on `prototype/assistance-feedback` only.

Question: where should the thumbs control sit on each assistance surface, and what should the coach review workspace feel like?

## Run it

Double-click `assistance-feedback.html`, or serve the repo:

```bash
python -m http.server 8090 --directory web
```

Then open:

```
http://localhost:8090/prototype/assistance-feedback.html
```

Variants: `?variant=A`, `?variant=B`, `?variant=C` (or use the bottom bar / arrow keys).
Scenarios: `?scenario=slide|ask|build|game|coach`. Capture can start off with `&capture=off`.

## Stills

| | |
|---|---|
| ![A slide](screens/A-slide.png) | ![A inspector](screens/A-inspector.png) |
| ![B inspector](screens/B-inspector.png) | ![C inspector](screens/C-inspector.png) |
| ![Capture off](screens/A-capture-off.png) | |

## What to try

1. Flip **Slide helper → Ask → Build helper → Game Lab** and compare where the thumbs sit.
2. Open **Coach inspector** and flip A/B/C.
3. Toggle **Capture** off and check the child surfaces and the inspector.
4. Click a thumb twice to clear it; click the other thumb to change it.
5. In the inspector, select a run, choose a rubric, save, skip, delete.

## Variants

- **A · Inline review** — labelled thumbs under each response; inspector is a table + detail drawer.
- **B · Split workbench** — compact thumb pair; inspector is queue cards + persistent detail pane.
- **C · One at a time** — large yes/not-really pair that collapses after voting; inspector is a single-card wizard.

See the prototype's **“What am I comparing?”** dialog for the evaluation questions.
