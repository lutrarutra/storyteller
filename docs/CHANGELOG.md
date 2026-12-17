# Changelog

## 0.9.1

- The skill's description is valid YAML again, so agents that read its front matter strictly load it.

## 0.9.0

- A report written in an Antigravity chat names the agent and model in its footer, as Claude Code's
  and Codex's do.

## 0.8.0

- Math: TeX in text, summaries, callouts and captions, `$…$` inline and `$$…$$` displayed, and
  `r.equation(tex, key=)` for numbered equations that `[](#key)` refers to as "Equation 1". Temml
  typesets it to MathML in Node.js as the text is added, so it shows without scripts, in the static
  view, in print and in the PDF; a page with math embeds Noto Sans Math and Temml's stylesheet. TeX
  that cannot be typeset shows as code, and the script, `finalize()` and `storyteller check` say why.

## 0.7.1

- `storyteller pdf` prints with code flower's own Chromium in the sandbox (`CODEFLOWER_BROWSER_BIN`), so
  an audit can seal its report as a PDF.

## 0.7.0

- `r.scores()` draws a scorecard: one bar per row on a fixed scale, ordinal steps, stacked counts, n/a
  rows, badges and a footnote, in the order given, so reports in a series line up.
- `r.ideas()` draws a map of ideas (code flower's Roots, as `codeflower-roots tree --json` prints it):
  lines of work as a tree with their status, todos, needs, files, conclusion and comments, without
  scripts.

## 0.6.5

- Report text and captions take the column's full width, like the figures and tables beside them.
- A section moved with `move()` also moves in a report that is open, without reloading it.

## 0.6.4

- Long paths in inline code and long lines in a failed section's error message wrap inside
  their column instead of stretching it.
- Report prose is justified and hyphenated in wide columns, and no word is left alone on the
  last line of a paragraph, caption or heading.

## 0.6.3

- The skill describes the report tab's Interactive and Static views in VS Code and the app.

## 0.6.2

- Parts moved with `move()` keep their new order when saved, also when another script
  rewrites a part afterwards, and the move no longer writes back stale copies of parts other
  scripts changed.

## 0.6.1

- SVG figures sized in millimetres, centimetres or inches keep their size in reports and slides,
  and a figure with icons nested in it takes the size of the whole figure, not of an icon.

## 0.6.0

- In code flower's page, a figure the user clicks opens over the whole window, full size, to
  comment on its parts; elsewhere it opens in the report's own lightbox as before.
- A report's buttons go below its title whenever its header is narrow, not only in a narrow
  window, and table cells keep a minimum width in a narrow pane, the table scrolling sideways.

## 0.5.0

- Slides the user can edit in PowerPoint: `d.chart(...)` makes native charts (bar, horizontal
  bar, line, area, pie, scatter) whose data PowerPoint edits; `d.flow(...)`, `d.cards(...)` and
  `d.callout(...)` draw processes, grids of findings and take-home messages as native shapes.
  All use the template's theme colours, so a user's template and dark slides restyle them.
- Matplotlib figures and SVG files go on slides as SVG (with a picture for PowerPoint before
  2016), which PowerPoint can Convert to Shape, their text included. Figures with thousands of
  points stay pictures; drawn `rasterized=True`, only their points are.
- In a narrow pane (beside the chat), a report's or deck's buttons go below its title, which no
  longer breaks mid-word.

## 0.4.0

- Slide decks: `sty.Deck.open("decks/x", title=...)` builds a PowerPoint file (`decks/x.pptx`)
  the way reports are built, with sections and slides that scripts fill and re-run. LibreOffice
  draws each slide as it changes, and `decks/x.html` shows them, updating only the slides that
  changed. Slides lay themselves out from their text, figures, tables and metrics.
- Decks use code flower's template, in light or dark (`mode="dark"`), or the user's own `.potx` or
  `.pptx`, with its fonts from a `fonts/` folder beside it. Fonts that are not installed are
  reported, and titles too long for their template or tables too wide for their space are named.
- A deck's page has a button to download the slides, and Print / PDF prints one slide per page.
- In code flower's page, Print / PDF works for reports too: the page prints a copy for the report.
- `storyteller outline`, `build`, `finalize`, `remove` and `comments` work on decks as on reports.
- Install the deck extra with `pip install "storyteller[deck]"`; drawing needs LibreOffice.

## 0.3.0

- The header names the agent and model that wrote the report ("Claude Code · Opus 5.5"), as code
  flower's bridge records them for the chat running the script (`$CODEFLOWER_SESSION_INFO_DIR`).
  `Report` and `Report.open` take `agent=` and `model=` to set them by hand.

## 0.2.5

- The README links the code flower tunnel with the other components.

## 0.2.4

- The skill tells the agent to keep the summary at the top of the report, with `r.summary`,
  instead of ending it with a summary or conclusions section of its own.

## 0.2.3

- The skill tells the agent to draw schematics (a study design, a workflow) with the
  codeflower-sketch skill and embed them as SVG figures, whose parts the user can comment on.

## 0.2.2

- The README explains how code flower fits together, and calls the launcher the code flower app.

## 0.2.1

- The README opens with storyteller's icon and links to the other code flower components.

## 0.2.0

- Comments: readers select text, right-click and leave a note, or a request for the agent;
  hovering a highlight shows it with Edit, Resolve and Delete, and a list shows them all.
  Comments are anchored by their words, so they follow the text through rebuilds and live
  updates (and are listed as unanchored when the words go). A stored report keeps them in
  `<name>.report/comments.json` and embeds them in every build. They are saved from VS
  Code's interactive tab, from `storyteller serve`, or, for a file, into a copy the reader
  saves (in this browser until then). `storyteller comments list | reply | resolve |
  import` is how the agent reads and answers them.
- Cross-references: a Markdown link to a block's key, `[](#key)`, becomes a link labelled
  "Figure 3", "Table 1" or "Section 2"; `[text](#key)` keeps its text. Works in text,
  summaries, callouts and captions, across scripts, and as links in the PDF. Figure, table
  and section numbers are now set by Python (they were CSS counters, which skipped hidden
  tabs). `outline` lists linkable keys; `check` and `finalize()` report broken links and
  keys used twice.
- Fixed: Markdown links and headings in text raised a TypeError with markdown-it-py 4, and
  shifted headings closed with the wrong tag.

## 0.1.0

First release.

- Standalone, offline HTML reports: images, charts, data, fonts and styles embedded.
- Live building: `Report.open()` stores the report next to its HTML and saves as it
  changes; keyed sections are replaced when their script re-runs; several scripts can
  fill one report; planned and failed sections show as such.
- Blocks: summary, metrics, text (Markdown), figure, plotly, table, callout, code, grid,
  tabs, provenance, raw HTML; an interactive explorer (thresholds, filters, linked
  histograms, scatter, bars, boxes, tables and live counts) with a static snapshot.
- Image pipeline: SVG for simple matplotlib figures, otherwise 2× rasters; resizing;
  lossless or lossy encoding by content; a size budget that shrinks images to fit.
- code flower's look, with colour-blind-checked categorical, sequential and diverging
  palettes for matplotlib, plotly and the page; light and dark themes.
- Print and PDF: A4 or Letter pages with margins, page numbers and charts sized to the page.
- CLI: outline, build, finalize, remove, check, pdf, serve (live in a browser), palette, demo.
- An agent skill (skill/SKILL.md).
