---
name: storyteller
description: Build the analysis report as one standalone HTML file with storyteller (Python), live, section by section while the analysis runs. Use for every final report, anything the user will share, archive or print (PDF), and whenever the user should judge thresholds or filters themselves (interactive explorer). Also builds PowerPoint slide decks (.pptx) the same way, for any request for slides, a presentation or a talk, in the user's template if they have one. Not for showing a single quick figure: show the PNG with codeflower-show instead.
---

# Reports with storyteller

`storyteller` writes a single HTML file with everything inside (images, charts,
data, fonts, styles), in code flower's look. It works offline, prints to PDF, and keeps
working as a plain page where scripts are blocked. You build it **while you analyse**:
each script fills its own section, and the user watches the report grow in VS Code.

It is installed in the project venv (editable, see "The library itself").

## The workflow

```python
# scripts/00_report.py: run once at the start; lay out the report
import storyteller as sty

r = sty.Report.open("reports/pbmc", title="PBMC cell types", subtitle="2 donors, 10x 3'")
r.pending("qc", "Quality control", note="Filtering damaged cells and doublets")
r.pending("clusters", "Clustering and annotation")
r.pending("limits", "Limitations")
```

```sh
python scripts/00_report.py
codeflower-show reports/pbmc.html --message "The report fills in as the analysis runs"
```

```python
# scripts/01_qc.py: each analysis script fills its own section
import storyteller as sty
sty.theme.use()                         # matplotlib + plotly in the report's colours

r = sty.Report.open("reports/pbmc")     # the same report; no title needed
with r.section("qc", "Quality control", description="Are the cells intact?"):
    r.text("We removed cells with fewer than 500 genes or more than 15 % mitochondrial reads.")
    r.figure(fig, caption="Genes per cell; the dashed line is the cut-off.")
    r.table(per_sample, caption="Cells kept per sample.", format={"kept": "{:.1%}"})
```

At the end, in a short last script:

```python
r = sty.Report.open("reports/pbmc")
r.summary("**Eight cell types** ... (plain language, what the data supports, how sure you are)")
r.metrics({"Cells after QC": 9871, "Clusters": 12})
r.finalize()                            # drops draft marks, adds provenance, fits the size budget, checks
```

How it behaves:

- **Saved as you go.** Every block is written to `reports/pbmc.html` within half a second;
  the VS Code tab reloads by itself. The store `reports/pbmc.report/` holds the parts. Keep it.
- **Re-running replaces.** A `with r.section("qc", ...)` block replaces that section's
  whole content each time it runs, in place. Re-run a script after a fix; never delete
  sections by hand to "start over".
- **Failures show.** If the code inside a section raises, the section shows the error
  (and your script still fails). Fix and re-run.
- **Several scripts, one report.** Each script opens the report and writes its own
  sections; they can even run at the same time.
- `storyteller outline reports/pbmc` prints the sections, their keys, status and
  the script that wrote them. Check it before adding a section, to reuse its key.
- `storyteller remove reports/pbmc <key>` removes a section.

## Blocks

| Call | Use for |
|---|---|
| `r.summary(md)` | The findings, always at the top of the report wherever you call it. One per report; not a section of your own. |
| `r.metrics({...})` or `[sty.Metric(label, value, note=, status="good"/"warning"/"critical")]` | 2–6 headline numbers. |
| `r.scores([sty.ScoreBar(label, value, max=1, steps=[...], status=, note=), sty.StackedBar(label, [(name, count, tone)])], title=, subtitle=, badges=, footnote=, top=)` | A scorecard: one bar per row on a fixed scale, in the order given; `value=None` greys the row out as n/a (say why in `note`); `steps` are an ordinal scale from worst to best and `value` is the index reached. `top=True` puts it above the summary. For reports in a series that must look alike (audits, benchmarks), build it in code from data, never by hand. |
| `r.ideas(json.loads(subprocess.run(["codeflower-roots", "tree", "--json"], capture_output=True, text=True).stdout), title=)` | The project's map of ideas (Roots) as a tree: status, todos, conclusions, files, comments. Only when the user asks for it (or a skill such as codeflower-audit does); `comments=False` leaves the comments out. |
| `r.text(md)` | Markdown prose. `![alt](figures/x.png)` images are embedded. `$…$` and `$$…$$` are math (see "Math"). |
| `r.equation(tex, key=)` | A numbered displayed equation, in TeX without the `$$`. `[](#key)` reads "Equation 2". |
| `r.figure(obj, caption)` | matplotlib figure or axes, seaborn grid, PIL image, array, image path. Plotly figures go interactive. |
| `r.plotly(fig, caption, static=mpl_fig)` | A chart the reader should hover or zoom (embeddings, dense scatter). |
| `r.table(df, caption, format=, flags=)` | Results tables. Shows `max_rows=50`. `flags` highlights cells (booleans per row, a boolean frame, or `f(row, col)`). |
| `r.explorer(df, controls, views)` | Choices the user should judge: thresholds, filters (see below). |
| `r.callout(kind, md)` | `note`, `tip`, `success`, `warning`, `critical`: caveats, decisions, problems. |
| `r.code(path_or_text, collapsed=True)` | Key commands or a script in Methods. |
| `with r.grid(2):` | Two (or more) blocks side by side. |
| `with r.tabs(): with r.tab("A"):` | Alternative views of one thing (per sample, per method). |
| `r.provenance()` | Software versions and scripts; `finalize()` adds it. |

Every block takes `key=`: it names the block so text can link to it (see "Cross-references").

Figures: make them with `sty.theme.use()` active, at their final size (`figsize` about
7 × 4 in for full width, 3.5 × 3 in a grid). Small figures are embedded as SVG and large ones as
PNG at 2× density. Big photos and micrographs are resized to 2000 px and compressed.
`r.figure` closes matplotlib figures for you.

Schematics (the study design, a workflow, a graphical abstract) are drawn, not plotted. In
code flower, draw them with the codeflower-sketch skill and embed the SVG file with
`r.figure("figures/design.svg", caption="… Icons: <credit line>", key="design")`: put the credit
line `codeflower-sketch credits` prints in the caption. A report that explains a study opens best
with one, in its first section. The SVG keeps its element ids in the report, so the user can click
its parts and comment on them; their feedback names the figure ("figure 1 … in reports/x.html").
Change the SVG file, then embed it again under the same key.

## Interactive explorer

Use it when a number in the report depends on a cut-off the user may want to set
differently, such as QC thresholds, a p-value or fold-change cut-off, or a score threshold:

```python
r.explorer(
    adata.obs,                                     # a DataFrame (or dict of columns)
    controls=[
        sty.Threshold("n_genes_by_counts", min=500, label="genes per cell"),
        sty.Threshold("pct_counts_mt", max=15, label="% mitochondrial"),
        sty.Select("sample"),                      # restrict to one sample, or all
    ],
    views=[
        sty.Stat("{n_pass:,} of {n:,} cells pass ({pct_pass:.1%})"),
        sty.Histogram("n_genes_by_counts", log_x=True),
        sty.Histogram("pct_counts_mt"),
        sty.Scatter("total_counts", "n_genes_by_counts", log_x=True, log_y=True),
        sty.Bar("sample"),                         # passing / failing per sample
    ],
    title="QC thresholds",
)
```

- `Threshold` sets pass/fail (rows pass when within all thresholds). `Select` and `Toggle`
  restrict which rows are shown. With the default `mode="highlight"`, charts show failing rows in grey.
  `mode="filter"` hides them instead.
- Other views: `Box(column, by=)` and `Table(columns, n=20)`. `Stat` fields are
  `n, n_pass, n_fail, pct_pass, pct_fail`, with format specs `,`, `.Nf`, `.N%`.
- Pass only the columns you need. Up to 200 000 rows are embedded; beyond that, a sample.
- Readers can drag threshold lines, type values, and press **Copy settings**. In VS Code's
  interactive view, **Send to chat** puts the settings in the chat box. If the user sends
  you settings, re-run the section's script with those values.
- Where scripts cannot run, the explorer shows a matplotlib snapshot at your initial
  settings. Choose initial values you can defend.

## Writing the report

- Open with the summary: what you found, in plain words, and how confident you are. Then
  data, methods (tools, versions, parameters), results, and limitations or open questions.
- The summary goes at the top, never at the end. Write it with `r.summary(...)`, which puts
  it there even when called last; do not write a "Summary", "Conclusions" or "Key findings"
  section of your own at the end. If you have one, move its content into `r.summary` and
  remove it.
- Report what the data supports. Say when a result is weak or exploratory (`callout("warning", ...)`).
- Every figure and table gets a caption that says what to look at.
- Refer to figures, tables and sections with links, not by hand-written numbers (see below).

### Cross-references

Give a block that the text talks about a `key=`, then link to it with a Markdown link to
`#key`. An empty link gets the block's number; a link with text keeps the text:

```python
with r.section("qc", "Quality control"):
    r.text("Damaged cells form the low tail in [](#qc-genes); [](#qc-per-sample) has the counts.")
    r.figure(fig, caption="Genes per cell.", key="qc-genes")             # → "Figure 2"
    r.table(per_sample, caption="Cells kept per sample.", key="qc-per-sample")  # → "Table 1"
# elsewhere: "as shown in [](#qc)" → "Section 1"; "[the QC plot](#qc-genes)" keeps its text
```

- Numbers are set when the report is built, so they stay right when sections are added,
  moved or written by other scripts, and a link may point at a block a later script writes.
- Links work in summaries, callouts and captions too, and in the PDF.
- Keys share one namespace with section keys: use specific ones (`qc-genes`, not `genes`
  or the section's own key). `storyteller outline reports/pbmc` lists them (`#qc-genes`).
- Callouts, code and explorers have no number: link to them with text (`[the warning](#mt-note)`),
  or give them a `title`.
- A broken link shows as `key?` in the draft; `finalize()` and `storyteller check` report it.
- Colours: keep `sty.theme.use()` and the defaults. Categories get colours in a fixed order
  (at most 8; fold the rest into "Other" or split into panels). For continuous values
  use `cmap="cf_teal"`, and for signed values `cmap="cf_div"`. The colours are colour-blind
  checked, so do not pass your own palettes.
- Look at what you made before you show it: open the figure PNGs/SVGs you embed (your
  file tool shows images), and check the HTML with `storyteller check reports/pbmc.html`.

### Math

Write math in TeX: `$…$` inline, `$$…$$` displayed. Both work in text, the summary, callouts and
captions. An equation that the text refers to is a block of its own, numbered:

```python
r.text("Counts follow a negative binomial, [](#nb), with intercept $b_g$ for gene $g$.")
r.equation(r"y_{gi} \sim \operatorname{NB}(\mu_{gi}, \phi_g)", key="nb")   # → "(1)", "Equation 1"
r.text("The size factors are\n\n$$\ns_i = \\operatorname{median}_g \\frac{y_{gi}}{\\bar y_g}\n$$")
r.figure(fig, caption="Density of $\\hat\\beta_g$ under $H_0$.")
```

- Use raw strings (`r"..."`) or double the backslashes: `"\\beta"`, as `"\b"` is a backspace.
- Use math for symbols, variables and formulas (`$b_g$`, `$\alpha = 0.05$`, `$\log_2$ fold change`);
  plain numbers and units stay text.
- Prices usually stay text (`$5 and $10`), but in a paragraph with math write them as `\$5`.
- Math is typeset to MathML when the text is added (Temml, run by Node.js): no script runs in the
  report, so it shows in the static view, in print and in the PDF. TeX it cannot typeset shows as
  red code; the script prints why, and `finalize()` and `storyteller check` report it.
- Slides (`sty.Deck`) have no math: write it as text there.

## Size, sharing and PDF

- The report must stay under ~9.5 MB, the most VS Code previews. `finalize()` shrinks images to fit
  and prints what is large. If it is still too big, use fewer or smaller rasters, fewer
  explorer rows, or split the report.
- A Plotly chart or an explorer adds the 1.5 MB chart library once. Exotic plotly traces
  (3-D, maps, sankey) add a 5 MB library instead, so prefer matplotlib for those.
- PDF: the reader presses **Print / PDF** in the report (A4, margins, page numbers).
  You can make one with `storyteller pdf reports/pbmc.html` if playwright and Chromium are installed.
- Deliverables: copy `reports/pbmc.html` (it is the whole report) to `/data/output/<name>/`.
  Copy the PDF too if you made one. The `.report/` store stays in the workspace.

## Showing it

- `codeflower-show reports/pbmc.html --message "..."` once. The tab follows every change.
- The user's tab shows a report **Interactive**, with live charts; its **Static** view runs
  no scripts and shows the snapshots.
- `storyteller serve reports/pbmc` serves it with live updates at
  http://127.0.0.1:8765 for browsers outside VS Code.

## Comments from the user

The user can select text in the report, right-click and comment. A **note** is for other
readers; a **request** is for you: a change ("say kept, not pass") or a question. When the
user says they left comments, or sends them from the report:

```sh
storyteller comments list reports/pbmc        # open ones: id, section, the words, the comment
```

- Each comment names its section (`section:qc`), the nearest block (`near #...`) and the
  exact words it is on: find them in the script that writes that section, change it, and
  re-run the script. Do not edit the HTML.
- Then answer it: `storyteller comments resolve reports/pbmc c-k3x9p2aa "Changed to kept."`
  (or `reply` to ask back, leaving it open). The user sees the answer in the report.
- Leave notes alone, and never delete comments; they are the user's.
- A comment whose words you rewrote shows as unanchored to the user: resolve it to say so.
- If the user sends you a copy they saved with comments in it,
  `storyteller comments import reports/pbmc copy.html` adds them to the report.

## Slide decks

When the user asks for slides or a presentation, build a PowerPoint deck with `sty.Deck`.
It works like a report (keyed parts, saved live, re-running replaces), and the user
watches the slides appear: `decks/pbmc.html` shows each slide as LibreOffice draws it.
The deliverable is `decks/pbmc.pptx`, editable in PowerPoint, Keynote, LibreOffice
and Google Slides.

```python
import storyteller as sty
sty.theme.use()

d = sty.Deck.open("decks/pbmc", title="PBMC cell types")         # once with a title
with d.slide("intro", "PBMC cell types", subtitle="Eight cell types in 9,871 cells"):
    d.notes("Open with the question.")                           # speaker notes
with d.section("qc", "Quality control", description="Are the cells intact?"):  # a header slide, then its slides
    with d.slide("qc-cut", "Damaged cells form the low tail"):   # the title says the finding
        d.figure(fig, caption="Genes per cell; dashed: the cut-off.")
    with d.slide("qc-rules", "Two thresholds remove 8% of cells"):
        d.text("- **500 genes**: empty or broken droplets\n- **15% mitochondrial**: damaged cells")
        d.figure(fig2)                                           # two blocks: side by side
```

```sh
codeflower-show decks/pbmc.html --message "The slides appear as I make them"
```

- **Layouts follow the blocks**: none → a title slide (first, or with a subtitle) or a
  statement; one block (`text`, `figure`, `table`, `chart`, `metrics`, `flow`, `cards`,
  `callout`) → full width; two → side by side. Force one with `layout=`: `title`, `section`, `content`, `two`, `statement` (the
  title alone, large: one sentence to remember), `blank`.
- **Look at every slide you make.** When a script ends it waits for LibreOffice and prints
  the PNG of each slide it wrote; open them and fix text that overflows, overlaps or is too
  small. `storyteller outline decks/pbmc` lists every slide with its key and picture.
- **Write slides, not a report**: a title that states the finding, at most 5 short bullets,
  one figure per slide (made at about 9 × 4.5 in for full width, 5 × 4 beside text),
  tables of at most 12 rows (`d.table` refuses more: show the rows that matter), 2–4
  `d.metrics`. What you would say goes in `d.notes`.
- **Make it editable**: the user will change the deck in PowerPoint, so prefer blocks that
  stay native there over pictures:
  - `d.chart(df, "bar", x="type", y=["ctrl", "ifn"])`: a real PowerPoint chart (the user can
    Edit Data), in the template's colours. Kinds `bar`, `barh`, `line`, `area`, `pie`,
    `scatter`; `by="condition"` splits long data into series; `labels=True`,
    `number_format="0.0%"`, `x_label=`, `y_label=`, `stacked=True`. Use it for simple plots
    (up to 6 series, 40 categories, 2000 points); anything else (UMAPs, violins, heatmaps,
    facets) is a figure.
  - `d.flow(["Raw counts", ("QC", "8% removed"), "Cluster"])`: a process as boxes and arrows
    (2–6 steps, a few words each; `direction="down"`). `d.cards([("Monocytes", "Up 22%"),
    ...])`: a grid of headed boxes (2–8). `d.callout("...", title="Take-home")`: the one
    message, in a tinted box. All native shapes, in the theme's colours.
  - `d.figure(fig)` puts matplotlib figures (and SVG files) on the slide as SVG, which
    PowerPoint can Convert to Shape, axis labels as text. For thousands of points, draw them
    with `rasterized=True` (`ax.scatter(..., rasterized=True)`): the points become a picture
    and the rest stays editable; otherwise the whole figure is a picture.
- Plotly figures cannot go on slides; draw them with matplotlib or use `d.chart`.
- A deck has no summary or provenance: put the take-home message on a `statement` slide.
- **The user's template**: if they give a PowerPoint template (`.potx` or `.pptx`), open the
  deck with `template="path/to/brand.potx"`; slides then use its masters, layouts, colours
  and fonts. Layouts are found by their standard names (Title Slide, Title and Content,
  Two Content, Section Header, Title Only, Blank); if the template names them otherwise,
  map them: `layouts={"content": "Text and picture"}`.
- **Light or dark**: `Deck.open(..., mode="dark")` for dark slides (code flower's template has
  them; most others do not, and stay light), and `sty.theme.use("dark")` so the figures match.
  One slide can differ: `with d.slide(..., mode="light")`. Without a template the deck is in
  code flower's look; `template="codeflower"` returns a deck to it.
- **The template's fonts must be installed**, or LibreOffice draws the slides in other fonts:
  your pictures then lie about how the deck looks in PowerPoint (titles wrap or overflow
  differently). `Deck.open` warns, and `storyteller outline` lists them under "fonts not
  installed". When it does:
  1. Look for the font files the user has: next to the template, in its `fonts/` folder, in
     the inputs. A `fonts/` folder next to the template is used automatically (open the deck
     again with `template=`).
  2. Else, if the font is freely licensed (Google Fonts, Adobe's open source fonts, other
     OFL fonts) and you have network access, download its .ttf/.otf files into
     `~/.local/share/fonts/` (no root needed; check with `fc-list | grep -i "<family>"`).
  3. Else (a commercial font, or no network), tell the user which fonts are missing and ask
     for the files; meanwhile say that the drawn slides use substitutes. Never claim a slide
     fits when its font was substituted.
- `d.finalize()` (or `storyteller finalize decks/pbmc`) drops planned sections and draft
  marks and writes `decks/pbmc.pdf` too. Copy the `.pptx` (and the PDF) to `/data/output/<name>/`.

## The library itself

The source is editable at `/codeflower-state/env/src/storyteller` (installed with
`pip install -e`). If you hit a bug or a missing feature that blocks the report, you may
fix it there:

- Keep the change small.
- Run its tests: `cd /codeflower-state/env/src/storyteller && python -m pytest -q`.
- Tell the user what you changed.

Your copy is kept when the sandbox image is updated, until the user resets it.
