# bge-small-en-v1.5 tokenizer

`tokenizer.json` is the WordPiece tokenizer for
[BAAI/bge-small-en-v1.5](https://huggingface.co/BAAI/bge-small-en-v1.5),
vendored so chunk boundaries are reproducible offline and independent of a
model download.

- Upstream license: MIT
- Source file: `https://huggingface.co/BAAI/bge-small-en-v1.5/resolve/main/tokenizer.json`
- Retrieved: 2026-12-02
- SHA-256: `d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66`

The embedding model itself is downloaded by `fastembed` when T-006 first runs.
Only the tokenizer is vendored, and only for token counting.
