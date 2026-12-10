"""Markdown for text blocks: CommonMark with tables, raw HTML disabled, local images embedded, and TeX
math: `$…$` inline, `$$…$$` displayed (on lines of its own, or within a paragraph)."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from urllib.parse import unquote

from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml
from markdown_it.rules_block import StateBlock
from markdown_it.rules_inline import StateInline

from . import tex

# An image source that names an asset; render.py swaps it for the asset's data URI.
ASSET_SCHEME = "cfasset:"
# The attribute that marks a `[](#key)` link as a cross-reference to the block with that key.
REF_ATTR = "data-cf-ref"


def _escaped(src: str, pos: int) -> bool:
    """Whether the character at `pos` follows an odd number of backslashes."""
    count = 0
    while pos - count - 1 >= 0 and src[pos - count - 1] == "\\":
        count += 1
    return count % 2 == 1


def _math_inline(state: StateInline, silent: bool) -> bool:
    """`$x$`, with Pandoc's rules so that prices stay text (no space just inside the dollars, no
    digit right after the closing one), and `$$x$$`, displayed."""
    src, start, end = state.src, state.pos, state.posMax
    if src[start] != "$":
        return False
    display = src.startswith("$$", start)
    marker = "$$" if display else "$"
    begin = start + len(marker)
    if begin >= end or (not display and src[begin].isspace()):
        return False
    close = begin
    while True:
        close = src.find(marker, close, end)
        if close < 0:
            return False
        if not _escaped(src, close):
            break
        close += 1
    if close == begin:
        return False
    if not display and (src[close - 1].isspace() or (close + 1 < end and src[close + 1].isdigit())):
        return False
    if not silent:
        token = state.push("math_display" if display else "math_inline", "math", 0)
        token.content = src[begin:close]
        token.markup = marker
    state.pos = close + len(marker)
    return True


def _math_block(state: StateBlock, start_line: int, end_line: int, silent: bool) -> bool:
    """A displayed equation: the lines from one that starts with `$$` to one that ends with it."""
    if state.sCount[start_line] - state.blkIndent >= 4:
        return False
    first = state.src[state.bMarks[start_line] + state.tShift[start_line] : state.eMarks[start_line]].rstrip()
    if not first.startswith("$$"):
        return False
    lines, line = [first[2:]], start_line
    # `$$x$$` closes on its own line; a bare `$$` opens. `$$` anywhere else (`$$a$$ and $$b$$`)
    # makes the line text, for the inline rule.
    while not (lines[-1].endswith("$$") and (line > start_line or len(first) >= 4)):
        if "$$" in lines[-1]:
            return False
        line += 1
        if line >= end_line or state.isEmpty(line):
            return False  # no blank lines in an equation, as in TeX: it stays text
        lines.append(state.src[state.bMarks[line] + state.tShift[line] : state.eMarks[line]].rstrip())
    lines[-1] = lines[-1][:-2]
    if "$$" in lines[-1]:
        return False
    content = "\n".join(lines)
    if not content.strip():
        return False
    if silent:
        return True
    token = state.push("math_block", "math", 0)
    token.block = True
    token.content = content
    token.markup = "$$"
    token.map = [start_line, line + 1]
    state.line = line + 1
    return True


def _math(display: bool, block: bool = False):
    def rule(self, tokens, idx, options, env):
        html, error = tex.to_html(tokens[idx].content, display=display)
        if error is not None:
            env.setdefault("math_errors", []).append(error)
        if block:
            return f'<div class="cf-math-display">{html}</div>\n'
        return f'<span class="cf-math-display">{html}</span>' if display else html

    return rule


def _parser(allow_html: bool) -> MarkdownIt:
    md = MarkdownIt("commonmark", {"html": allow_html, "typographer": True}).enable(["table", "strikethrough"])
    md.inline.ruler.before("escape", "math_inline", _math_inline)
    md.block.ruler.before("fence", "math_block", _math_block, {"alt": ["paragraph", "reference", "blockquote", "list"]})
    default_heading = md.renderer.rules.get("heading_open")

    def heading_open(self, tokens, idx, options, env):
        # Text sits inside a section (h2/h3), so its own headings start at h4.
        token = tokens[idx]
        level = min(6, int(token.tag[1]) + env.get("heading_shift", 3))
        token.tag = tokens[idx + 2].tag = f"h{level}"  # open, inline, close
        if default_heading:
            return default_heading(tokens, idx, options, env)
        return md.renderer.renderToken(tokens, idx, options, env)

    def link_open(self, tokens, idx, options, env):
        token = tokens[idx]
        href = token.attrGet("href") or ""
        if href.startswith(("http://", "https://")):
            token.attrSet("target", "_blank")
            token.attrSet("rel", "noopener noreferrer")
        elif href.startswith("#") and len(href) > 1:
            # A cross-reference to a block's key; render.py points it at the block and,
            # when the link has no text, fills in the block's label ("Figure 3").
            token.attrSet("class", "cf-ref")
            token.attrSet(REF_ATTR, unquote(href[1:]))
        return md.renderer.renderToken(tokens, idx, options, env)

    def code_inline(self, tokens, idx, options, env):
        # A path may break after each "/", so a long one wraps instead of stretching its line.
        token = tokens[idx]
        content = escapeHtml(token.content).replace("/", "/<wbr>")
        return f"<code{self.renderAttrs(token)}>{content}</code>"

    md.add_render_rule("heading_open", heading_open)
    md.add_render_rule("code_inline", code_inline)
    md.add_render_rule("link_open", link_open)
    md.add_render_rule("math_inline", _math(display=False))
    md.add_render_rule("math_display", _math(display=True))
    md.add_render_rule("math_block", _math(display=True, block=True))
    return md


_PARSERS = {flag: _parser(flag) for flag in (False, True)}


def render(
    text: str,
    *,
    base_dir: Path | None = None,
    embed: Callable[[Path], str] | None = None,
    allow_html: bool = False,
    heading_shift: int = 3,
    math_errors: list[str] | None = None,
) -> str:
    """HTML for `text`. Local image paths (relative to `base_dir`) are passed to `embed`, which
    returns the asset reference to put in their place; missing images are left as their alt text.
    Math that cannot be typeset shows as its TeX, and its message is added to `math_errors`."""
    md = _PARSERS[allow_html]
    env = {"heading_shift": heading_shift, "math_errors": [] if math_errors is None else math_errors}
    tokens = md.parse(text, env)
    for token in tokens:
        for child in token.children or ():
            if child.type != "image":
                continue
            source = child.attrGet("src") or ""
            if source.startswith(("data:", ASSET_SCHEME, "http://", "https://", "//")) or embed is None:
                continue
            path = Path(source)
            if not path.is_absolute() and base_dir is not None:
                path = base_dir / path
            if path.is_file():
                child.attrSet("src", embed(path))
            else:
                child.attrSet("src", "")
                child.attrSet("data-missing", source)
    return md.renderer.render(tokens, md.options, env)


def render_inline(text: str, *, math_errors: list[str] | None = None) -> str:
    """Inline Markdown (emphasis, code, links, math) for captions and labels, without a paragraph."""
    return _PARSERS[False].renderInline(text, {"math_errors": [] if math_errors is None else math_errors})
