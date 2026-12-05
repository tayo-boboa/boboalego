# Session 5 visual-region schematic

The diagram shows selected visual regions in the Session 5 pilot. It is an
annotation map, not a reconstruction of the source slides. Only the decorative
character region has no message; all visual interpretations are coach-reviewed.
Source PPTX and embedded images are unchanged.

```mermaid
flowchart LR
    S3[Slide 3: Session vocabulary]
    S4[Slide 4: Innovation prompt]
    S5[Slide 5: Guiding questions]
    S6[Slide 6: Build the lift]
    S7[Slide 7: Try the program and record ideas]
    S9[Slide 9: Adapt lift to the tree]

    S3 --> R3A[region: scissor-lift example]
    S3 --> R3B[region: rainforest globe]
    S4 --> R4[region: innovation callout panel]
    R4 --> D4[diagram: Innovation lightbulb]
    S5 --> R5[decorative character: no message]
    S6 --> R6[region: finished LEGO lift model]
    S7 --> R7[region: notebook response area]
    S9 --> R9A[region: tree model]
    S9 --> R9B[region: scientist figures]

    R3A --> O1[Guide outcome 5-1: build and code the lift]
    R6 --> O1
    R9A --> O1
    R9B --> O2[Guide outcome 5-2: discuss collaboration]

    R3B -. explicit no-direct-outcome rationale .-> N1[No outcome link]
    R4 -. explicit no-direct-outcome rationale .-> N1
    D4 -. explicit no-direct-outcome rationale .-> N1
    R7 -. explicit no-direct-outcome rationale .-> N1

    R3A --> G[Normalized source bounds]
    R4 --> G
    R6 --> G
    G --> UI[UI overlay layer: borders/styles]
    PPTX[Original Session 5 PPTX] -. immutable source .-> R3A
    PPTX -. immutable source .-> R4
    PPTX -. immutable source .-> R6
```

## Region records

| Unit ID | Source shape | Role | Outcome / rationale |
|---|---|---|---|
| `slides-5#s03#r-lift-photo` | Slide 3, Picture 13 | `example` | `outcome-5-1` |
| `slides-5#s03#r-rainforest-globe` | Slide 3, Picture 9 | `example` | Explicit no-direct-outcome: supports the word “protect”, not a stated Session 5 outcome |
| `slides-5#s04#r-innovation-panel` | Slide 4, Picture 6 | `callout` | Explicit no-direct-outcome: Core Values prompt is not a Guide p18 Session 5 outcome |
| `slides-5#s04#d-innovation-icon` | Slide 4, Picture 7 | `callout` | Child diagram of the panel; same explicit no-direct-outcome rationale |
| `slides-5#s05#r-decorative-character` | Slide 5, Picture 3 | `decorative` | No message or outcome asserted |
| `slides-5#s06#r-lift-model` | Slide 6, Picture 5 | `finished_result` | `outcome-5-1` |
| `slides-5#s07#r-notebook-response` | Slide 7, Picture 6 | `callout` | Explicit no-direct-outcome rationale; the writing scaffold itself is not a Guide p18 outcome |
| `slides-5#s09#r-tree-model` | Slide 9, Picture 2 | `finished_result` | `outcome-5-1` |
| `slides-5#s09#r-scientists` | Slide 9, Picture 4 | `example` | `outcome-5-2` |

Bounds are normalized to the slide canvas, with origin at the top-left. The
overlay is a UI projection from these bounds; no border or style is written to
the source image.
