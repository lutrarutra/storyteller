"""TeX math as MathML, which browsers draw without scripts: in the interactive and static views,
in print and in the PDF. Temml (vendored) typesets it in a Node.js process that lives as long as
this one, as text is added, so the report stores MathML. A page with math carries Temml's
stylesheet and the Noto Sans Math font (render.py)."""

from __future__ import annotations

import atexit
import json
import os
import re
import shutil
import subprocess
import threading
from html import escape
from importlib import resources

# Marks math that could not be typeset; `check` reports it, with the message as its value.
ERROR_ATTR = "data-cf-math-error"
# Node.js to run Temml with, when `node` on PATH is not the one.
NODE_ENV = "STORYTELLER_NODE"


class _Temml:
    """The Node.js process that typesets, started on first use (and again in a forked child)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._process: subprocess.Popen[str] | None = None
        self._pid = 0
        self._cache: dict[tuple[str, bool], tuple[str, str | None]] = {}

    def typeset(self, tex: str, display: bool) -> tuple[str, str | None]:
        """(MathML, None), or ("", what is wrong with the TeX, or why it could not be typeset)."""
        with self._lock:
            if (tex, display) in self._cache:
                return self._cache[tex, display]
            node = os.environ.get(NODE_ENV) or shutil.which("node")
            if not node:
                return "", f"math needs Node.js: put `node` on PATH, or set {NODE_ENV} to it"
            try:
                process = self._started(node)
                assert process.stdin is not None and process.stdout is not None
                process.stdin.write(json.dumps({"tex": tex, "display": display}) + "\n")
                process.stdin.flush()
                line = process.stdout.readline()
            except OSError as error:
                self._process = None
                return "", f"could not run Node.js ({node}) to typeset math: {error}"
            if not line:
                self._process = None
                return "", f"Node.js ({node}) stopped while typesetting math"
            answer = json.loads(line)
            result = (answer["html"], None) if "html" in answer else ("", str(answer.get("error")))
            self._cache[tex, display] = result
            return result

    def _started(self, node: str) -> subprocess.Popen[str]:
        if self._process is None or self._process.poll() is not None or self._pid != os.getpid():
            worker = resources.files("storyteller").joinpath("assets", "tex.cjs")
            self._process = subprocess.Popen(
                [node, str(worker)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                text=True,
                encoding="utf-8",
            )
            self._pid = os.getpid()
        return self._process

    def close(self) -> None:
        process, self._process = self._process, None
        if process is not None and self._pid == os.getpid() and process.stdin is not None:
            process.stdin.close()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()

    def forget(self) -> None:
        """Stops the process and drops what it typeset (for tests)."""
        with self._lock:
            self.close()
            self._cache.clear()


_temml = _Temml()
atexit.register(_temml.close)
forget = _temml.forget


def to_html(tex: str, *, display: bool) -> tuple[str, str | None]:
    """The MathML for `tex` (without its `$` delimiters), and an error message when it cannot be
    typeset, in which case the HTML shows the TeX as code."""
    tex = tex.strip()
    mathml, error = _temml.typeset(tex, display) if tex else ("", "empty")
    if error is not None:
        marker = "$$" if display else "$"
        message = f"cannot typeset {marker}{tex}{marker}: {error}"
        kind = "cf-math-error cf-math-display" if display else "cf-math-error"
        return (
            f'<code class="{kind}" {ERROR_ATTR}="{escape(message)}" title="{escape(error)}">{escape(tex)}</code>',
            message,
        )
    # The source in `alttext`, for screen readers and anyone reading the HTML.
    return mathml.replace("<math", f'<math alttext="{escape(tex)}"', 1), None


def plain(markdown: str) -> str:
    """A caption as alt text: without Markdown's `*`, `_` and backticks, and math as its TeX."""
    parts = INLINE.split(markdown)  # text, then the marker and the TeX of each formula, …
    return "".join(re.sub(r"[*_`]", "", part) if i % 3 == 0 else part for i, part in enumerate(parts) if i % 3 != 1)


# A rough match of inline math, for plain text (the Markdown parser has the exact rules).
INLINE = re.compile(r"(?<!\\)(\${1,2})(?=\S)(.+?)(?<=\S)\1(?!\d)")
