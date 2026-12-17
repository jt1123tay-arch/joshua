# ARK-1252 Success Stories — draft v0.5

A4 portrait, 6 pages (spreads 1|2, 3|4, 5|6). Every page is a story page: two stories per page, 12 stories, 6 application themes.

| Page | Theme | Stories |
|---|---|---|
| 1 | Machine vision | 01 Checking every part at line speed · 02 Confirming the carrier before the tool opens |
| 2 | Smart retail | 03 Two screens from one player · 04 One computer for the whole kiosk |
| 3 | Transportation | 05 Departures and announcements at each bay · 06 Vehicle counts without streaming every camera |
| 4 | Energy | 07 Three networks in one cabinet · 08 Watching an unattended fuel station |
| 5 | Safety & security | 09 Warnings at the machine, not after the shift · 10 Visitor sign-in at the lobby kiosk |
| 6 | Robotics | 11 Vision and motion on separate networks · 12 A small computer that rides on the robot |

## Design basis
- **Style** follows `Advantech_Success_Stories_A4.pdf`: Arial (Arimo, metrically identical), "Success Stories" title with the page theme and angled rule, navy chamfered story cards with the photo fading into the card, blue section headings, Advantech logo and page number in the footer.
- **Story layout** follows the success-story pages of `Edge_AI_Solutions_eBook.pdf`: photo band, SOLUTIONS / BENEFITS label bars, and a system diagram with the product in the middle, the upstream system on the right and each peripheral on its own port label.
- The Notes area is replaced by **Learn more**, with one QR per story.
- Scene photos sit on the outer edge of each spread (left on pages 1, 3, 5; right on 2, 4, 6).

## Content rules
- Stories are application scenarios, not named customer cases. No customer names, results or performance figures are claimed.
- ARK-1252 features used are only those visible on the front panel photo: 3× LAN, 7× USB, Type-C, HDMI, DP, DIO, line-out, mic. Each diagram uses no more than three LAN ports. "Fanless" comes from the product design.
- Stories 06, 09 and 11 involve vision software (vehicle counting, missing-gear detection, item locating). Confirm the ARK-1252 CPU and performance before printing these.

## Files
- `build.py` — all copy, icons and diagrams; writes `index.html`.
- `css/app.css` — layout and colours (sampled from the A4 sample).
- `img/ark1252.png` — product photo with its own transparent background, cropped.
- `img/scenes/*.jpg` — scene photos taken from the user's reference files, for layout only. `fpo.jpg` is a placeholder background for stories 04, 10 and 12 (marked `[[TK: scene photo]]`).
- `img/qr/story-NN.png` — sample QR codes encoding `SAMPLE-STORY-NN` text, not URLs.
- `out/index.pdf`, `out/contact.png` — current PDF and spread preview.
- `make_pptx.py` — builds the editable PowerPoint from the same copy in `build.py`.
- `out/ARK-1252_Success_Stories_A4.pptx` — A4 portrait PowerPoint, 6 slides.
- `img/icons/*.png` — diagram icons for the PowerPoint (rendered from the SVG icons in `build.py`).
- `img/scenes/ppt/story-NN.jpg` — scene photos pre-cropped to the card frame for the PowerPoint.

## PowerPoint version
- Slide size A4 portrait (210 × 297 mm); every element is a native shape, text box or picture.
- Theme colours and fonts (Arial) are set in the theme. The repeated frame (Success Stories title, angled rule, logo, image credit) is on the **Success Stories page** layout: edit it once in Slide Master view.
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
- **Product photo**: `img/ark1252.png` is the supplied front view; swap in the master product image.
- **QR codes**: samples only. Replace with codes for the real story pages.
- **Keep**: page grid, card shape, header rule, SOLUTIONS / BENEFITS bars, diagram structure and port labels, Learn more strip, footer.

## Still needed
- Real QR links.
- Final review of the English copy.
