# ISG2 Success Stories — draft v0.6

A4 portrait, 6 pages (spreads 1|2, 3|4, 5|6). Every page is a story page: two stories per page, 12 stories, 6 application themes.
The 12 stories cover the six ISG2 product lines, two stories each.

| Page | Theme | Stories (product) |
|---|---|---|
| 1 | Machine vision | 01 Checking every part at line speed (MIC-770) · 02 Confirming the carrier before the tool opens (MIC-730AI) |
| 2 | Smart retail | 03 Two screens from one player (DS-082) · 04 One computer for the whole kiosk (EPC-T4286) |
| 3 | Transportation | 05 Departures and boarding notices at each bay (DS-570) · 06 Vehicle counts without streaming every camera (AIR-420) |
| 4 | Energy | 07 Keeping solar readings when the link drops (UNO-2484G) · 08 Watching an unattended fuel station (AIR-030) |
| 5 | Safety & security | 09 Every safety alarm on one line screen (EPC-T4286) · 10 Visitor sign-in at the lobby kiosk (ARK-1252) |
| 6 | Robotics | 11 One record for every robot cell (UNO-2484G) · 12 A small computer that rides on the robot (ARK-1252) |

| Product line | Stories |
|---|---|
| MIC | 01, 02 |
| DS | 03, 05 |
| EPC | 04, 09 |
| AIR | 06, 08 |
| UNO | 07, 11 |
| ARK | 10, 12 |

## Design basis
- **Style** follows `Advantech_Success_Stories_A4.pdf`: Arial (Arimo, metrically identical), "Success Stories" title with the page theme and angled rule, navy chamfered story cards with the photo fading into the card, blue section headings, Advantech logo and page number in the footer.
- **Story layout** follows the success-story pages of `Edge_AI_Solutions_eBook.pdf`: photo band, SOLUTIONS / BENEFITS label bars, and a system diagram with the product in the middle, the upstream system on the right and each peripheral on its own port label.
- The Notes area is replaced by **Learn more**, with one QR per story.
- Scene photos sit on the outer edge of each spread (left on pages 1, 3, 5; right on 2, 4, 6).

## Content rules
- Stories are application scenarios, not named customer cases. No customer names, results or performance figures are claimed.
- Product statements come only from the reference files: MIC-770 with a GPU in the MIC-75G20, MIC-730AI for AI inspection, DS-082 driving several screens, DS-570 scheduled playback, EPC-T4286 as an IoT data server, AIR-420 with two GPUs, AIR-030 watching refuelling with DIO and COM links, UNO-2484 storing readings locally. ARK-1252 ports come from its front-panel photo.
- Where a product's ports are not documented in the references, diagram links use generic labels: LAN, USB, Display, I/O.
- Product line names (MIC, DS, EPC, AIR, UNO, ARK) were confirmed from the product-line column of the ISG2 case sheet; no other content from that sheet is used.

## Files
- `build.py` — all copy, icons and diagrams; writes `index.html`.
- `css/app.css` — layout and colours (sampled from the A4 sample).
- `img/products/*.png` — product photos cut out from the reference files (AIR-030 is a small image enlarged 3×) and the supplied ARK-1252 photo.
- `img/scenes/*.jpg` — scene photos taken from the user's reference files, for layout only. `fpo.jpg` is a placeholder background for stories 04, 10 and 12 (marked `[[TK: scene photo]]`).
- `img/qr/story-NN.png` — sample QR codes encoding `SAMPLE-STORY-NN` text, not URLs.
- `out/index.pdf`, `out/contact.png` — current PDF and spread preview.
- `make_pptx.py` — builds the editable PowerPoint from the same copy in `build.py`.
- `out/ISG2_Success_Stories_A4.pptx` — A4 portrait PowerPoint, 6 slides.
- `img/icons/*.png` — diagram icons for the PowerPoint (rendered from the SVG icons in `build.py`).
- `img/scenes/ppt/story-NN.jpg` — scene photos pre-cropped to the card frame for the PowerPoint.

## PowerPoint version
- Slide size A4 portrait (210 × 297 mm); every element is a native shape, text box or picture.
- Theme colours and fonts (Arial) are set in the theme. The header (Success Stories title and angled rule) is on the **Success Stories page** layout: edit it once in Slide Master view. The footer is on each slide because even pages mirror it.
- Scene photos are picture fills inside the chamfered photo shape. To replace one: select the photo shape > Format Shape > Fill > Picture > Insert. Crop the new photo to about 111 × 50 mm first.
- Shapes are named by story (for example `Story 05 scene photo`, `Story 05 port HDMI`) in the Selection Pane.

## Rebuild
```bash
cd catalogue/application-stories
python3 build.py
python3 ../../vendor-skills/folio/scripts/render.py index.html --out out --no-editable
python3 make_pptx.py
```

## Handoff to the designer
This is a layout framework. The designer replaces the photos and finishes the artwork.
- **Scene photos**: all 12 are placeholders. Replace each with a high-resolution image of the same scene. Stories 04, 10 and 12 have no scene yet (blue background, `[[TK: scene photo]]`).
- **Product photos**: `img/products/` holds layout copies; swap in the master product images.
- **QR codes**: samples only. Replace with codes for the real story pages.
- **Keep**: page grid, card shape, header rule, SOLUTIONS / BENEFITS bars, diagram structure and port labels, Learn more strip, footer.

## Still needed
- Real QR links.
- Final review of the English copy.
