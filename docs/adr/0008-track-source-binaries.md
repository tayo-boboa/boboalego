# ADR-0008: Track source binaries in git

- **Status:** Accepted
- **Date:** 2026-11-28

## Context

The source set is 284.7 MB across 32 files, including 110 MB of scanned PDFs and 115 MB of video. The repository is local-only, has no remote or CI yet, and the initial commit already contains the binaries. The owner decided to keep them rather than purge history or introduce Git LFS.

## Decision

- Keep the source materials tracked in git as-is.
- Do not migrate to Git LFS at this stage.
- Continue to commit `data/manifest.json` with SHA-256 hashes, sizes, kinds, and duplicate groups.
- Treat the manifest as the ingestion contract; a file whose hash changes is a new source version.

## Consequences

- Clones and backups carry the full 285 MB; this is acceptable for a single-club local repository.
- No LFS client requirement and no pointer-file failure modes.
- History will grow if future seasons add more video; revisit LFS or object storage before a second season or a remote/CI workflow.
- The manifest remains necessary: it detects drift and lets ingestion skip unchanged files.
