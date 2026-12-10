import re

import numpy as np
import pytest

import storyteller as sty
from storyteller import check, markdown, tex


def _render(text: str) -> tuple[str, list[str]]:
    errors: list[str] = []
    return markdown.render(text, math_errors=errors), errors


def test_inline_math_becomes_mathml_with_its_source():
    html, errors = _render("The intercept $b_g$ per gene.")
    assert errors == []
    assert '<math alttext="b_g"><msub><mi>b</mi><mi>g</mi></msub></math>' in html
    assert "$" not in html


@pytest.mark.parametrize(
    "text",
    [
        "Costs $5 and $10 each.",
        "From $5 to $6.",
        "$ x $ has spaces inside.",
        "Escaped \\$x$ is text.",
        "Code `$x$` stays code.",
        "$$\nno closing line\n\nnext paragraph",
    ],
)
def test_dollars_that_are_not_math_stay_text(text):
    html, errors = _render(text)
    assert "<math" not in html and errors == []


def test_displayed_math_on_lines_of_its_own_or_within_a_paragraph():
    html, _ = _render("Before\n$$\n\\hat\\beta = (X^\\top X)^{-1} X^\\top y\n$$\nafter.")
    assert re.fullmatch(
        r'<p>Before</p>\n<div class="cf-math-display"><math [^>]*display="block"[^>]*>.*</math></div>\n<p>after.</p>\n',
        html,
        re.DOTALL,
    )
    single, _ = _render("$$E = mc^2$$")
    assert single.startswith('<div class="cf-math-display"><math')
    inline, _ = _render("so $$\\sum_i x_i$$ and $$y$$ here")
    assert inline.count('<span class="cf-math-display"><math') == 2


def test_math_that_cannot_be_typeset_shows_its_tex_and_is_reported():
    html, errors = _render("Bad $\\foo{x}$ and $x^$.")
    assert "<math" not in html
    assert '<code class="cf-math-error"' in html and ">\\foo{x}</code>" in html
    assert errors == [
        "cannot typeset $\\foo{x}$: Unsupported function name: \\foo",
        "cannot typeset $x^$: Expected group after '^'",
    ]
    assert check.check_html(f"<p>{html}</p>") == errors


def test_captions_have_math_and_alt_text_keeps_the_tex(tmp_path):
    report = sty.Report("Math", tmp_path / "r.html")
    with report.section("a", "A"):
        report.figure(np.zeros((8, 8, 3), dtype=np.uint8), "Fitted $b_g$ for *each* gene_set.")
    html = report.render()
    assert re.search(
        r'<figcaption class="cf-caption"><span class="cf-caption-label">Figure 1.</span> Fitted <math [^>]*alttext="b_g">',
        html,
    )
    assert 'alt="Fitted b_g for each geneset."' in html
    assert tex.plain("Fit **$x_1$** per gene_set, at $5") == "Fit x_1 per geneset, at $5"


def test_equations_are_numbered_and_referenced(tmp_path):
    report = sty.Report("Equations", tmp_path / "r.html")
    with report.section("model", "Model"):
        report.text("Counts follow [](#nb), with the mean from [](#mean).")
        report.equation("y_{gi} \\sim \\mathrm{NB}(\\mu_{gi}, \\phi_g)", key="nb")
        report.equation(r"\log \mu_{gi} = b_g + x_i^\top \beta_g", key="mean")
        report.figure(np.zeros((8, 8, 3), dtype=np.uint8), "Not counted with equations.", key="fig")
    html = report.render()
    refs = re.findall(r'<a href="#([^"]+)" class="cf-ref" data-cf-ref="[^"]*">(.*?)</a>', html)
    assert refs == [("b-nb", "Equation 1"), ("b-mean", "Equation 2")]
    assert re.search(r'<div class="cf-block cf-equation"[^>]* id="b-nb"><div class="cf-math-display"><math', html)
    assert '<span class="cf-equation-number">(2)</span>' in html
    assert "Figure 1." in html
    assert check.check_html(html) == []


def test_equation_with_bad_tex_is_reported(tmp_path, capsys):
    report = sty.Report("Bad", tmp_path / "r.html")
    report.equation("x^")
    message = "cannot typeset $$x^$$: Expected group after '^'"
    assert f"storyteller: {message}" in capsys.readouterr().err
    assert check.check_html(report.render()) == [message]


def test_math_font_is_embedded_only_with_math():
    plain = sty.Report("No math")
    plain.text("Costs $5.")
    assert 'data-cf-lib="math"' not in plain.render()
    with_math = sty.Report("Math")
    with_math.text("Costs $x$.")
    html = with_math.render()
    assert html.count("<style data-cf-lib=\"math\">@font-face{font-family:'Noto Sans Math'") == 1
    assert "mo.tml-prime" in html and "NotoSansMath-Regular.ttf" not in html  # Temml's stylesheet, not its font
    # DOMPurify (the static view) drops a <style> whose text has "<" before a letter or "/".
    style = re.search(r'<style data-cf-lib="math">(.*?)</style>', html, re.DOTALL).group(1)
    assert not re.search(r"<[/\w]", style)
    no_fonts = sty.Report("Math", fonts=False)
    no_fonts.text("Costs $x$.")
    assert '<style data-cf-lib="math">' in no_fonts.render() and "@font-face" not in no_fonts.render()


def test_without_node_math_shows_as_tex_and_says_why(monkeypatch):
    tex.forget()
    monkeypatch.setenv(tex.NODE_ENV, "/nonexistent/node")
    try:
        html, errors = _render("A $b_g$.")
    finally:
        tex.forget()
    assert "<math" not in html and ">b_g</code>" in html
    assert errors[0].startswith("cannot typeset $b_g$: could not run Node.js (/nonexistent/node)")


def test_typesetting_follows_a_fork():
    import os

    _render("$a$")
    read, write = os.pipe()
    pid = os.fork()
    if pid == 0:  # the child typesets with a process of its own, not its parent's pipes
        html, _ = _render("$c_{child}$")
        os.write(write, b"1" if "<msub>" in html else b"0")
        os._exit(0)
    os.waitpid(pid, 0)
    assert os.read(read, 1) == b"1"
    assert "<msub>" in _render("$d_{parent}$")[0]
