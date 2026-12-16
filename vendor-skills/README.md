# Vendored skills for print catalogue work (InDesign-focused)

Pre-downloaded from public GitHub repositories for later use. Nothing here has been run or executed.
Each folder keeps the upstream SKILL.md and its supporting files. Check each licence before redistributing.

| Folder | Source (GitHub) | Licence | What it gives us |
|---|---|---|---|
| `indesign-mcp/` | nutriandrea/adobe-indesign-mcp (skills/indesign) | MIT | Typed InDesign tools via MCP: layout, text flow, styles, tables, master pages, TOC, data merge, PDF/print-preset export. Needs InDesign and a UXP plugin on the user's machine. |
| `indesign-jsx/` | mindboard/indesign-extendscript-plugins (skills/indd) | MIT | Runs ExtendScript (.jsx) in InDesign on macOS via osascript: create documents, place images, build tables. |
| `indesign-idml/` | mindboard/indesign-extendscript-plugins (skills/idml) | MIT | Unpacks and repacks .idml as XML. Edits text, styles, colours and links without InDesign, so it works in this container. |
| `indesign-html-cli/` | zhanglongxiao111/indesign-cli (skills/indesign-cli) | MIT | Fixed-page HTML to InDesign and back, editing existing INDD files, filling InDesign templates. |
| `pdf2indd/` | cogco1/pdf-ppt-to-indesign (.claude/skills/pdf2indd) | MIT | Rebuilds a PDF or PPTX as an editable .indd with visual QA. |
| `folio/` | Folio-Claude-Design-Skill (skills/folio), v0.12.0 | Apache-2.0 | Print-grade catalogues and brochures as paged HTML to PDF. Includes `reference/register-catalog.md`, `library/patterns/product-cell-grid.md`, flatplan and preflight tools. Scripts need Playwright, pypdfium2 and Pillow, and `fonts.py` fetches from Google Fonts. |
| `ux-guidelines/ux-guidelines.csv` | nextlevelbuilder/ui-ux-pro-max-skill | MIT | 142 UX rules for reference, mainly for screens. Use it as a checklist for the digital side only. |
| `pdf/` | anthropics/skills (pdf) | See LICENSE.txt | Official PDF handling: merge, split, extract, OCR, forms. |

## Not included, and why
- `cathrynlavery/diagram-design`: diagrams, not catalogue layout.
- `zarazhangrui/frontend-slides`: web slides, not print.
- `nexu-io/open-design`, `taste-skill`: web and motion. Good for a digital companion page, not for print.

## Limits to know about
- InDesign is a desktop Adobe app. This cloud container cannot run it. The IDML route and the Adobe cloud tools (`convert_pdf_to_indd`, `export_idml`, `document_merge_data_layout`) are the ones that work here.
- Final print output depends on a PDF/X or CMYK preset, bleed and fonts embedded. Check these before sending to a printer.
