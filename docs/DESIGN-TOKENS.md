# Hongchan design tokens — design exploration

inspected with Playwright on 2026-12-12. This is a design proposal, not an approved product or implementation contract. The artifact presents six editable alternatives; A is the initial selection, not evidence of a final decision. Values below are taken from the rendered presets. Verify font licensing, loading, fallback and visual accessibility before implementation. The frontend implements preset A as an initial working baseline in [tokens.css](../product_frontend/src/app/tokens.css); the other presets remain options, not active themes.

The artifact uses **hongchan / ห้องชั้น** and a warm, personal voice. Brand name and final theme remain design choices to confirm. Illustrative product names, prices, measurements and journeys in the artifact are mock content, not product requirements.

## Semantic color tokens

Hex values are the artifact's CSS variables. Use semantic roles rather than binding components to a specific palette. A and B share colors.

| Token | Role | A / B | C | D | E | F |
| --- | --- | --- | --- | --- | --- | --- |
| `--color-background` | Page background | `#F6EFE6` | `#F3EADF` | `#24170F` | `#FBF8F4` | `#7C2E2F` |
| `--color-surface` | Surface | `#FFFFFF` | `#FBF6EF` | `#33231A` | `#FFFFFF` | `#F2D3BC` |
| `--color-text` | Main text | `#3A2416` | `#2B1B14` | `#F6EFE6` | `#2A1D16` | `#F6EFE6` |
| `--color-text-muted` | Supporting text | `#6B4A35` | `#6B4A35` | `#CDB9A6` | `#6B4A35` | `#F2D3BC` |
| `--color-primary` | Primary action | `#B4532A` | `#7C2E2F` | `#E07B45` | `#B4532A` | `#F2D3BC` |
| `--color-on-primary` | Text on primary | `#FFFFFF` | `#FFFFFF` | `#24170F` | `#FFFFFF` | `#7C2E2F` |
| `--color-accent` | Secondary accent | `#7C2E2F` | `#A34A24` | `#E8956A` | `#7C2E2F` | `#F6EFE6` |
| `--color-soft` | Soft emphasis | `#F2D3BC` | `#E9D6C4` | `#4A3222` | `#F2E6DA` | `#8E3A3A` |
| `--color-border` | Dividers and borders | `#D9C9B7` | `#D9C9B7` | `#5A4030` | `#E6DCD0` | `#A35251` |
| `--color-error` | Error | `#B91C1C` | `#B91C1C` | `#F28B82` | `#B91C1C` | `#FFD3CC` |
| `--color-success` | Success | `#2F6B5E` | `#2F6B5E` | `#8FD1BC` | `#2F6B5E` | `#CFEBDD` |

The artifact displays contrast examples, including A's primary button at 4.99:1 and main text on background at 12.75:1. These are examples, not a blanket accessibility certification. Check every actual foreground/background combination, including focus, errors and surfaces; in particular F's surface requires its own appropriate text color rather than assuming `--color-text` is suitable.

## Typography presets

Columns show font family and weight. The artifact uses Thai body weight 400 and medium 600, English body 400, and tabular figures for numbers. It recommends using the Thai font for `฿` if the numeric font lacks that glyph.

| Preset | Thai display | Thai heading | Thai body | English display / logo | English body | Numbers |
| --- | --- | --- | --- | --- | --- | --- |
| A — ทำมือข้างกองไฟ | Playpen Sans Thai 800 | Playpen Sans Thai 700 | Anuphan | Caprasimo 400 | Figtree | Recursive Casual 600 (`CASL` 1) |
| B — มนหนา เป็นกันเอง | Mitr 600 | Mitr 500 | IBM Plex Sans Thai Looped | Fredoka 600 | Nunito | Nunito 700 |
| C — บ้านไม้สัก | Trirong 700 | Trirong 600 | Anuphan | Fraunces 600 | Newsreader | Literata 600 |
| D — ค่ำคืนอบอุ่น | Prompt 600 | Prompt 600 | IBM Plex Sans Thai | Bricolage Grotesque 700 | DM Sans | Onest 600 |
| E — เทคอบอุ่น | Bai Jamjuree 700 | Bai Jamjuree 600 | IBM Plex Sans Thai | Space Grotesk 700 | Instrument Sans | IBM Plex Mono 500 |
| F — โปสเตอร์สองสี | Noto Sans Thai Condensed 900 | Noto Sans Thai Condensed 700 | Anuphan | Big Shoulders Display 900 | Archivo | Barlow Condensed 600 |

A's display font is intended for large expressive headings; use a readable body font in dense editor controls. Test Thai glyph coverage, line height and numerical distinction (1/7 and 3/8) at actual sizes. The artifact references Google Fonts via Fontsource and Phosphor icons via Iconify; this reference does not add dependencies or establish license approval.

### Example sizing and controls observed in the artifact

These are observed values from the experiment, not a complete approved spacing scale:

| Role | Value |
| --- | --- |
| Body | `16px`, line-height `1.6` (approximately 26px) |
| Display heading | `clamp(40px, 6.4vw, 76px)`, line-height `1.1` |
| Section heading | `clamp(26px, 3.4vw, 36px)`, line-height `1.2` |
| Layout max width / horizontal padding | `1240px` / `20px` |
| Primary button | Minimum height `48px`, horizontal padding `22px`, radius `6px` |
| Secondary button | Minimum height `44px`, horizontal padding `14px`, radius `6px`, border `1.5px` |
| Focus indicator | `3px` primary outline with `2px` offset |
| Main illustration | `4 / 3` aspect ratio; `6px` radius |

## Motion and voice proposals

The artifact suggests one prominent motion per screen; other motion should respond to user input. Ordinary UI motion is suggested at 150–300ms, with reduced-motion preferences disabling animation and transitions. The lab also demonstrates an elevator metaphor for a job, placement feedback and 15-degree rotation. These are exploratory interactions, not implemented or approved features. Status and errors must remain understandable without motion, and error and money messages should use direct language.

The proposed wordplay draws on ห้อง, ฉัน and ชั้น. Use sparingly in low-stakes brand moments; keep error, payment and accessibility labels clear. Product copy must reflect the actual service: the current PoC uses an approved synthetic Mock Photo fixture, not arbitrary photo reconstruction, and checkout is simulated. Collision detection, budget tracking, automatic placement, claims about free room quotas, real payments or delivery dates are not established by this artifact. Follow [SPEC.md](../SPEC.md), feature specifications and the [backend handoff](BACKEND-HANDOFF.md) for the actual scope.

## Next decisions

- Select a preset or explicitly define a custom combination before treating it as the product standard.
- Review color contrast on all actual surfaces, focus states and error states, and verify fonts and licenses.
- Define editor-specific type, spacing and component tokens against real screens and accessibility needs; update implementation and related documentation together when approved.
