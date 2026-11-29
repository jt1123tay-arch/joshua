# Data rules

## Sources
- **LinkedIn:** Hootsuite overview export (zip). `*posts_table.csv` columns: Date (GMT), LinkedIn Post ID/URL,
  Post Type, Post Message, Reactions, Comments, Shares, Clicks, Impressions, Reach, Post engagement.
  `*account_metrics.csv`: daily followers by country, net new followers, page totals.
- **eDM:** MailBee report (recipients, delivered, hard bounce, other undelivered, opens, clicks, unsubscribes,
  MKT/Sales leads, opportunities, subject-test groups). Rates use **delivered** as the denominator.
- **IMC:** the campaign plan deck (funnel, KPIs) and the campaign roadmap (dates per week).

## ISG2 classification
- ISG2 post = message contains a model of **ARK, EPC, MIC, UNO, AIR or DS**:
  regex `\b(ARK|EPC|MIC|UNO|AIR|DS)-\d{2,4}[A-Z]?` (see `scripts/example_data_classify.py`).
  Everything else (other BUs, IndustrialClaw, courses, events) is not ISG2.
- A post naming two lines counts in both lines but once in the ISG2 total; say so in the source line.
- Report period = 1st of the month to the export date − 1; state the export date.

## Comparisons
- Baseline = **all Advantech page posts** (ISG2 included). Index = line value ÷ page value × 100.
- Show last month's figure in brackets. Lines with 0–1 posts: show "–" or flag the sample size.
- Post format: PDF document posts are `Link` type in the CSV but render as a document viewer (iframe); detect
  them from the embed page. PDFs trade reach for clicks (high CTR, lower impressions).

## Driver analysis (when a headline metric moves)
- Split by age at export: posts with **7+ days live** vs **under 7 days** (7 days is an industry rule of thumb;
  the export has only cumulative values — say so).
- Compare ISG2 vs page within each window; mix-adjust (weight ISG2 window means by the page's window mix).
- Check posting distribution per day (bunching), format mix (image/PDF/video), first-line hook
  (credential-led: award/certified in line 1), single vs multi-model, language, hour.
- Note outliers (e.g. a 10k-impression corporate post inflating the page average) and small samples.
- Turn each finding into an action with a verifiable KPI.

## eDM tone (RBU-safe)
- Title leads with the recoverable opportunity or achievement, e.g. "Cleaner Data Could Add 487 Inboxes".
- Subtitle: inboxes reached, opens (rate), leads so far.
- Reads: "Mostly invalid addresses", "Product clicks come next", "Next steps: Marcom cleans CRM contact data…".
- Avoid: "list" (implies RBU's list), "loss", "failed", "stopped", percentages of bad addresses in titles,
  orange on negative values. Keep zeros factual in cards and the appendix.
- Owners stay **Marcom** unless the RBU has agreed in advance.

## Screenshots
- Public embed page `https://www.linkedin.com/embed/feed/update/<urn>`; screenshot the largest `img`/`video`/
  `iframe` element (media only, not the whole post). PDF posts = document viewer first page; videos = cover.
- Screenshots are taken later than the export: say "figures follow the export".
- Each screenshot hyperlinks to the post.
