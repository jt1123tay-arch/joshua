# Style rules (measured from the October 2026 deck and the reviewer's feedback)

## Canvas and grid
- 16:9, 13.333 × 7.5 in. Left content edge **1.11 in**, content width ≈ 11.1 in (right edge ≈ 12.2 in).
- Vertical rhythm: orange page tag y≈0.72 → title y≈1.23 (28 pt bold) → grey subtitle (16 pt) →
  content band y 2.5–6.2 → source line y≈6.62 (10 pt, ≤ 2 lines) → page number bottom-left (0.5, 7.02),
  Advantech logo bottom-right (0.21 in from right/bottom edges).
- Columns: left 3.6 in (rings / hero number), middle and right 3.43 in each, gutters ≈ 0.3 in. Reads column on
  the right ≈ 3.4 in wide at x≈8.85.
- Separate groups with white space and light tints, not with divider lines.

## Typography
- Font **Noto Sans TC** everywhere. Typographic punctuation (× · ’ ‘ “ ” … ÷ ≥ ≤ → – —) in separate runs set to Arial.
- Sizes (≈1 : 2 : 5): small 9–12 pt (notes, sources, tables), titles 24–28 pt bold, hero numbers 28 pt+.
- Text colours: titles #000000/#1A1A1A, body #4D4D4D, muted #666666, header labels #9A9A9A (11 pt bold),
  key numbers #004280 or #F39800.
- Funnel/stage labels: uppercase, bold 10 pt, letter-spacing `spc="120"`.

## Palette
| Token | Hex | Use |
|---|---|---|
| Brand blue | #004280 | titles of sections, bars above baseline, header rows, one dark anchor per page |
| Orange | #F39800 | page tag, ISG2 series, the single highlight number, "Next steps" |
| Website aqua | **#E1EEFA** | all light-blue tints: cards, panels, ring track, bands, funnel "Interest" |
| Light orange | #FEF3E0 | funnel lead stages (only for positive emphasis) |
| Light grey | #F2F2F2 | later funnel stages |
| Grey | #9A9A9A / #9AA0A6 | baseline (Advantech page), neutral negatives (e.g. hard bounce) |
| Hairline | #CBCBCB 0.75 pt | table rules, axis lines; header rule #004280 1.5 pt |
| Indonesia red | #E70011 | flag chip and 8 % flag watermark only |
Large areas always use the light tints; dark blue only small. Don't add colours beyond these.

## Charts (match the October chart XML)
- Data labels and category labels 10.5 pt #1A1A1A, labels bold; axis line #CBCBCB, no gridlines, value axis hidden.
- Bar colour by meaning: blue = above baseline, light grey = below, orange = ISG2 total, grey = baseline.
- Doughnut rings: hole ~74 %, value in the centre (fades in after the ring).
- Fix plot areas with `c:manualLayout` (inner) when shapes must line up with chart categories (bands).

## advantech.com elements
- **Hero (cover, appendix divider):** hide master graphics (`showMasterSp="0"`), 16 stepped 45° bands from
  #0B2545 (top-left) to #0F4A86 (bottom-right), motif on the right, white title 44–48 pt in two lines, orange
  tag above, short orange rule (1.6 × 0.045 in), pale-blue (#CADCFC) subtitle, logo top-left on cover.
- **Motif:** gradient tile (#02427A → #278EE1) at ~20–22 % + two interlocked gradient frames (#044A89 → #288DDE)
  at 64–80 %, all rotated 23°, rounded 16 % (tile) / 10/70.5 (frames). Frames hook at one corner only.
  Generate with `scripts/make_motif.py`; in PowerPoint draw native rounded rectangles (see example build,
  `motif()` / `motif_shape()`).
- **Corner brand mark:** the two frames only, light style, 34 % alpha, 0.5 in, top-right of content pages.
- **Website card (grey appendix pages):** keep #F3F3F3 page, white rounded card (radius 0.18 in), top band
  gradient #B3D5F3 → #8DC1EE (0.6 in) with white frames (60 % alpha) at the right, half cut by the band edge.
- **Rounded corners** on panels/KPI cards/funnel bars (same language as the motif).
- **Country pages:** small flag chip next to the tag (with #CBCBCB frame) + faint flag in the rounded-square
  shape at the bottom-right (fill 8 %, outline 12 %), never behind text-heavy areas at full strength.

## Page patterns
- **KPI / insight page:** two rings (share of impressions, share of posts) + hero multiplier + two bar charts
  (impressions per post, CTR) + legend chips.
- **Driver page:** left = grouped bars by window (ISG2 vs page) + hero; middle = posts per day columns; right =
  3 reads + orange "Next steps"; shared aqua band for the window.
- **Top-post page:** aqua panel with two screenshots, big impressions, multiple of page average, right column
  "What the top 2 share" ending in an orange line that points to an action number.
- **IMC funnel:** 7 stages narrowing (Attention, Interest, Lead capture, Marketing leads, Nurturing, MQL, Sales
  follow-up) + columns When / What happens / KPI; only the first stage dark blue, others light tints.
- **eDM page:** six KPI cards with arrows, key visual, delivery-breakdown doughnut, three reads; positive framing.
- **Actions page:** 01/02/03 rows with Action / How / KPI / Owner-Due; KPIs verifiable; owners Marcom unless agreed.
- **Appendix:** divider hero; A = channel detail tables; B = overview + benchmark tables (index page = 100);
  C = followers by country with count-up; D = post-by-post grid, 7 posts per page, screenshots in the top row,
  best impressions orange, most reactions red.
