# T-013 - Hybrid retrieval with RRF

- **Milestone:** M3
- **Status:** Todo
- **GitHub issue:** [#13](https://github.com/tayo-boboa/boboalego/issues/13)
- **Depends on:** T-006, T-048 (#53 schema), T-050 (#55 cross-source pilot), T-051 (#56 visual-region metadata), T-054 (#59 rationale retrieval projection)
- **Spec:** 0003 §4; RET-01..RET-03
- **Estimate:** 0.75 day

## Goal

Retrieve with vector and BM25, fuse, filter, and diversify.

## Scope

- Vector top-20 and FTS5 top-20.
- RRF k=60; final 6-8 chunks.
- Filters: approved, visibility, age band, session.
- Max 3 chunks per doc unless named.
- Latency instrumentation.

## Deliverables

- `src/bioglow/retrieval.py`
- `tests/test_retrieval.py`

## Acceptance

- [ ] Golden set hit@5 >= 9/10.
- [ ] Unapproved and other-age chunks are excluded.
- [ ] Retrieval p95 < 300 ms.
- [ ] Diversity rule is enforced.
