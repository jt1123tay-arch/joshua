// Build an editable 16:9 PPTX from the layers exported by compose.py:
// clean background + one picture per product (shadow and reflection included)
// + editable text boxes for the model names.
const fs = require("fs");
const path = require("path");
const pptxgen = require("pptxgenjs");

const DIR = __dirname;
const A = path.join(DIR, "pptx_assets");
const L = JSON.parse(fs.readFileSync(path.join(A, "layers.json"), "utf8"));
const [PW, PH] = L.size;
const SW = 13.333, SH = 7.5;            // LAYOUT_WIDE
const sx = SW / PW, sy = SH / PH;        // px -> inch

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = "The New Horizon of Edge AI";

const slide = pres.addSlide();
slide.background = { path: path.join(A, "background.png") };

// products, back row first so the front row sits on top
for (const p of L.products) {
  const [x0, y0, x1, y1] = p.box;
  slide.addImage({
    path: path.join(A, `${p.name}.png`),
    x: x0 * sx, y: y0 * sy, w: (x1 - x0) * sx, h: (y1 - y0) * sy,
    objectName: p.name,
    altText: `Advantech ${p.name}`,
  });
}

// model labels: "/ " in light blue + model name in navy, bold italic
for (const lab of L.labels) {
  const [x0, y0, x1, y1] = lab.box;
  const h = (y1 - y0) * sy;
  slide.addText(
    [
      { text: "/ ", options: { color: "1E90E0" } },
      { text: lab.name, options: { color: "0B2766" } },
    ],
    {
      x: x0 * sx - 0.02, y: y0 * sy + h / 2 - 0.2, w: (x1 - x0) * sx + 0.6, h: 0.4,
      fontFace: "Arial", fontSize: 16, bold: true, italic: true,
      margin: 0, valign: "middle", align: "left",
      isTextBox: true, objectName: `Label ${lab.name}`,
    }
  );
}

pres.writeFile({ fileName: path.join(DIR, "Edge-AI-banner.pptx") })
  .then((f) => console.log("wrote", f));
