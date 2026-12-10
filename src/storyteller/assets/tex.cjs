// Typesets TeX as MathML with Temml for storyteller (tex.py), while a report is written: one JSON
// request per line on stdin, {tex, display}, and one JSON answer per line on stdout, {html} or
// {error}. Nothing of this runs in the report itself.
'use strict';
const { readFileSync } = require('node:fs');
const { join } = require('node:path');
const readline = require('node:readline');
const vm = require('node:vm');

vm.runInThisContext(readFileSync(join(__dirname, 'vendor', 'temml.min.js'), 'utf8'));
const temml = globalThis.temml;

function typeset(tex, display) {
  try {
    // trust: false keeps out \href and \class; throwOnError makes a mistake an error, not red text.
    return { html: temml.renderToString(tex, { displayMode: display, throwOnError: true, trust: false }) };
  } catch (error) {
    // "Unsupported function name: \foo at position 1: …" without where (the TeX is shown).
    const message = String(error && error.message ? error.message : error).trim();
    return { error: message.replace(/\s+at (?:position \d+|end of input):[^]*$/, '') || 'cannot typeset' };
  }
}

readline.createInterface({ input: process.stdin }).on('line', (line) => {
  let answer;
  try {
    const { tex, display } = JSON.parse(line);
    answer = typeset(String(tex), Boolean(display));
  } catch (error) {
    answer = { error: `bad request: ${error.message}` };
  }
  process.stdout.write(`${JSON.stringify(answer)}\n`);
});
