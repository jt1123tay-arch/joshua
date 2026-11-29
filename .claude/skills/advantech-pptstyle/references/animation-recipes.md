# Animation recipes (PowerPoint XML that is known to work)

All effects sit in one click group under `mainSeq` and run `withEffect`/`afterEffect`, so the whole slide plays
on one click. Timing language from the October deck: frame first, then number, then text; 0.5–1.5 s each,
staggered by delays, no flashy effects.

## Doughnut ring (Wheel) + value fade
- Ring: `presetID="21" presetClass="entr" presetSubtype="1"`, `animEffect filter="wheel(1)"`, dur 1400 ms;
  second ring delayed 200 ms. bldLst: `<p:bldGraphic spid=".." grpId="0"><p:bldAsOne/></p:bldGraphic>`.
- Centre value: `presetID="10"` fade, dur 700 ms, delay 700/900 ms.

## Bar chart, one bar at a time (Wipe from left by category)
- Per category: `presetID="22" presetSubtype="8"`, `animEffect filter="wipe(left)"` dur 1000 ms, target
  `<p:spTgt spid=".."><p:graphicEl><a:chart seriesIdx="-4" categoryIdx="k" bldStep="category"/></p:graphicEl></p:spTgt>`.
- Stagger 110 ms per category (top bar first); second chart +150 ms.
- bldLst: `<p:bldGraphic spid=".." grpId="0"><p:bldSub><a:bldChart bld="category" animBg="0"/></p:bldSub></p:bldGraphic>`.
- When the category count changes, clone the per-category `<p:par>` and renumber every `cTn id`.
- Column chart rising: same with `presetSubtype="1"`, `wipe(up)`, 500 ms, 45 ms stagger.

## Count-up number (followers by country)
- Clone the value text box K = 20 times (ease-out cubic values: `v * (1 - (1 - (j+1)/(K+1))**3)`), z-order rising,
  final value on top. Each frame: Appear at `d0 + j*70 ms`, Disappear at `+70 ms`. Bars wipe 1500 ms in parallel,
  rows staggered 120 ms.
- **Entrance (Appear) `grpId="0"`, exit (Disappear, presetID 1, presetClass exit) `grpId="1"`**, and add
  `<p:bldP spid=".." grpId="1" animBg="1"/>` for every exited shape. Same grpId for both = PowerPoint ignores
  the exit and numbers pile up.
- Give frames an opaque fill so a missed exit still shows only the top number; put a white rounded value panel
  (aqua 1 pt border) behind the column when the background is a picture.
- Verify with a timeline simulation: at every 5 ms, each row must show exactly one number.

## Highlight page (top posts)
- Big numbers `wipe(up)` 1500/1250 ms, small labels delayed 750/1000 ms, divider `wipe(down)` 500 ms, then a fade.

## Funnel
- Each stage bar `wipe(left)` 600 ms, stagger 160 ms; its row texts fade 500 ms, +250 ms.

## Transitions
- Fade 0.7 s on highlight pages; Morph (`p159:morph option="byObject"`, 2 s) between appendix post pages.

## Integrity checks
- Every `spTgt spid` exists on the slide; `cTn id` values unique; every animated shape has `bldP`/`bldGraphic`
  with the matching grpId; `p:sld` children in order `cSld, clrMapOvr, transition, timing, extLst`
  (AlternateContent wrapping a transition is fine).
