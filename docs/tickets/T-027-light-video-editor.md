# T-027 - Light video editor

- **Milestone:** M5
- **Status:** Todo
- **GitHub issue:** [#27](https://github.com/tayo-boboa/boboalego/issues/27)
- **Depends on:** T-025
- **Spec:** 0007 §8; MED-09..MED-10
- **Estimate:** 2 days

## Goal

Trim, caption, and title-card a clip and export it.

## Scope

- Trim handles.
- Editable auto-captions.
- Title card: text, colour, icon.
- ffmpeg render job with progress and failure.

## Deliverables

- `web/src/screens/Editor.tsx`
- `src/bioglow/media/render.py`
- `tests/test_render.py`

## Acceptance

- [ ] Exported MP4 plays correctly.
- [ ] Captions align with speech.
- [ ] Render progress and failure are visible.
- [ ] Source is preserved on failure.

## Notes

Transitions are v1.1.
