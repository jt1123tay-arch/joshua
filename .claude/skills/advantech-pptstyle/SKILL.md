---
name: advantech-pptstyle
display_name: Advantech_PPTstyle
description: >-
  Build or revise Advantech (研華) Embedded Marcom monthly-report decks (ISG2 marketing report, .pptx) in the
  house style: one-line conclusion titles, five main pages plus appendix, Advantech VI (logo bottom-right),
  advantech.com motif (interlocked rounded squares), muted blue palette with #E1EEFA aqua, native PowerPoint
  doughnut/bar/count-up animations, LinkedIn (Hootsuite) and MailBee eDM analysis, and post screenshots.
  Use when the user asks for a monthly report / 月報 / MKT report, ISG2 LinkedIn or eDM performance slides,
  or to make a deck "look like Advantech / 研華風格 / 官網風格".
---

# Advantech_PPTstyle — ISG2 monthly report in the Advantech house style

This skill captures how the November 2026 ISG2 report was built and every correction the reviewer asked for.
Follow it in order; the "Pitfalls" section lists mistakes that already happened once — do not repeat them.

Files in this skill:
- `references/style-rules.md` — writing, layout grid, typography, palette, website elements (read first).
- `references/animation-recipes.md` — doughnut, bar, count-up and transition XML that works in PowerPoint.
- `references/data-rules.md` — ISG2 classification, baselines, driver analysis, eDM tone.
- `references/example_build_nov.py` — the full November build script (edits the October deck in place).
- `scripts/` — `check_order.py`, `ppt_sim.py`, `make_motif.py`, `linkedin_media_shots.js`, `example_data_classify.py`.
- `assets/` — motif SVG/PNG (dark, light, and the two source parts).

## Workflow

1. **Start from last month's deck, never from a blank file.** Copy it, then change data, text and charts with
   python-pptx/lxml so layouts, chart styles and animations survive. Read every slide first (text, shape ids,
   chart data, `<p:timing>`), render it to PNG and look at it.
2. **Get the data.** Hootsuite LinkedIn export (zip of CSVs: `*posts_table.csv`, `*account_metrics.csv`, …),
   MailBee eDM screenshots/report, the IMC plan deck and campaign roadmap. Never invent numbers; if a value is
   missing (scope of work, RBU owner, targets) leave it out and ask.
3. **Classify and compute** (see `references/data-rules.md`): ISG2 = posts naming an ARK, EPC, MIC, UNO, AIR or DS
   model. Compare against the **whole Advantech page** (all posts), not "non-ISG2".
4. **Write the story** — main body max 5 pages, each title one conclusion (rules below), detail to the appendix.
5. **Build** the deck (pattern: `references/example_build_nov.py`), add website elements and animations.
6. **Screenshots** of LinkedIn posts: post media only (image / PDF first page / video cover) via
   `scripts/linkedin_media_shots.js` (needs network access to www.linkedin.com, static.licdn.com, media.licdn.com).
7. **QA every time** (all must pass before sending):
   - `python3 -I scripts/check_order.py deck.pptx` → `problems: 0` (PowerPoint ignores out-of-order XML).
   - Animation integrity: every `spTgt` id exists, no duplicate `cTn` ids, every effect has a matching `bldP`
     with the same `grpId` (entrance grp 0, exit grp 1).
   - `python3 -I scripts/ppt_sim.py deck.pptx sim.pptx` then render `sim.pptx` with LibreOffice → PNG and look at
     every page. This disables autofit so text renders at the size PowerPoint will use.
   - Install the real font first: `apt-get install -y fonts-noto-cjk` and alias `Noto Sans TC` → `Noto Sans CJK TC`
     in `~/.config/fontconfig/fonts.conf`; otherwise widths are wrong and overflow is missed.
   - Read titles back and check word/character limits; check page numbers and cross-references.
8. **Deliver** the .pptx plus a preview PDF; commit and push; tell the user what to verify in real PowerPoint
   (gradients and animations cannot be played in the container).

## The rules that matter most

- **Titles:** one line, a conclusion with a number or verb, **≤ 8 English words and ≤ 40 characters**
  (October max was 39). Grey subtitle (16 pt) carries the why, ≤ ~100 characters, one line.
- **Main body ≤ 5 pages:** e.g. LinkedIn driver → what worked → IMC funnel → eDM → next-month actions.
  Overviews/tables that duplicate the appendix move to the appendix.
- **Every page answers "so what"** and the right-hand column must be about the same topic as the left
  (a LinkedIn page cannot end with an unrelated IMC column). Tie lessons to a numbered action.
- **Baseline = Advantech page average** (all posts). Always show last month in brackets, e.g. `(Oct: 1.31×)`.
- **Source line on every page** (≤ 2 lines, 10 pt): tool, export date, period, definitions, small-sample caveat.
- **Never amplify RBU mistakes** — CEO and RBUs read this deck. Lead with what was achieved, phrase problems as
  a Marcom-owned process fix ("clean CRM contact data"), no "loss/failed/stopped", no orange on bad numbers.
  Zeros stay in the data cards, not in titles.
- **Colour meaning is fixed per deck:** orange = ISG2 (or the one highlight), grey = Advantech page/baseline,
  blue = above baseline, light grey = below. Never let one colour mean two things on the same page.
- **Shaded band (#E1EEFA) marks a period/segment shared by two charts** (e.g. "Under 7 days live"), never as a
  decorative card behind every chart.
- **Luxury feel = restraint:** white space, 1.11" left margin, one dark anchor per page, light tints for large
  areas, website motif only on cover/divider and as a faint corner mark.
- **VI:** content pages have the Advantech logo bottom-right (move it on the "Title and body" layout), page
  number bottom-left; cover and closing slide keep their own layouts; keep the corporate closing slide.

## Pitfalls already hit (do not repeat)

| Symptom in PowerPoint | Cause | Fix |
|---|---|---|
| Motif squares solid, no gradient | `<a:gradFill>`/`<a:ln>` appended after `<a:effectLst>` in `spPr` | insert fill right after `prstGeom`, `ln` right after fill; run `check_order.py` |
| Title wraps onto table | 29.7 pt + `normAutofit`; LibreOffice shrinks, PowerPoint does not | set explicit size, replace with `noAutofit`, check with `ppt_sim.py` |
| "0.97 ×", "month’ s", "with···" gaps | Noto Sans TC draws × · ’ … ÷ → – — full-width | put those characters in their own run with `latin/ea/cs = Arial` |
| Count-up numbers stack/overlap | entrance and exit on the same shape both `grpId="0"` | exit effects use `grpId="1"` + `<p:bldP grpId="1">`; also make frames opaque |
| Opaque frames cut the world map | white box on a picture background | put a white rounded value panel (aqua border) behind the column |
| Background "lines" too strong | thin light streaks | use 16 stepped 45° colour bands from #0B2545 to #0F4A86 instead |
| Logo disappears on divider | opaque background bands cover the layout logo | add the logo picture on the slide itself, on top |
| Two frames stacked, not interlocked | wrong offset | use the measured geometry in `make_motif.py` (23°, frame 70.5 px, centres (182.5,93.1)/(240.2,61.5)) |
| Preview looks right, PowerPoint wrong | preview font substituted / autofit applied | always QA with the real font and `ppt_sim.py` |
| LinkedIn unreachable | container network policy | ask to allow the three LinkedIn hosts (environment network settings); use the public `/embed/feed/update/<urn>` page, no login |

When unsure about a visual detail, ask the user for a screenshot of advantech.com and measure it
(pixel sampling with PIL) rather than guessing.
