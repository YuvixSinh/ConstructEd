import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { appendReference, documentKind, extractMaterial, MAX_FILE_BYTES, pdfText } from "../static/material-import.js";

test("document types and size are checked before reading", () => {
  assert.equal(documentKind({ name: "Chapter.PDF", size: 10 }), "pdf");
  assert.equal(documentKind({ name: "notes.docx", size: MAX_FILE_BYTES }), "docx");
  assert.throws(() => documentKind({ name: "notes.doc", size: 4 }), /PDF, DOCX or TXT/);
  assert.throws(() => documentKind({ name: "empty.txt", size: 0 }), /non-empty/);
  assert.throws(() => documentKind({ name: "large.txt", size: MAX_FILE_BYTES + 1 }), /5 MB/);
});

test("TXT imports preserve text and report truncation", async () => {
  assert.deepEqual(await extractMaterial(new File(["\ufeffFirst line\nSecond line"], "notes.txt")),
    { text: "First line\nSecond line", truncated: false });
  const long = await extractMaterial(new File(["a".repeat(40001)], "notes.txt"));
  assert.equal(long.text.length, 40000);
  assert.equal(long.truncated, true);
  await assert.rejects(extractMaterial(new File([new Uint8Array([0xff])], "notes.txt")), /UTF-8/);
  await assert.rejects(extractMaterial(new File(["   "], "notes.txt")), /No text/);
});

test("import appends without overwriting pasted text and respects the reference limit", () => {
  assert.equal(appendReference("Existing notes", "New notes"), "Existing notes\n\nNew notes");
  assert.equal(appendReference("", "New notes"), "New notes");
  assert.throws(() => appendReference("a", "b".repeat(40000)), /40,000/);
});

test("PDF text preserves line breaks from text content", () => {
  assert.equal(pdfText([{ str: "First" }, { str: "line", hasEOL: true }, { str: "Next" }]), "First line\nNext");
});

// Construct a tiny PDF with one text page, without a fixture dependency.
function textPdf() {
  const stream = "BT /F1 12 Tf 72 720 Td (Course reference) Tj ET";
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  for (let i = 0; i < objects.length; i++) {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${objects[i]}\nendobj\n`;
  }
  const xref = pdf.length;
  pdf += `xref\n0 ${offsets.length}\n0000000000 65535 f \n`;
  for (const offset of offsets.slice(1)) pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
  pdf += `trailer\n<< /Size ${offsets.length} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return pdf;
}

test("PDF.js extracts text from a real PDF", async () => {
  const result = await extractMaterial(new File([textPdf()], "lesson.pdf"));
  assert.match(result.text, /Course reference/);
  assert.equal(result.truncated, false);
});

test("Mammoth extracts text from a real DOCX", async () => {
  const require = createRequire(import.meta.url);
  globalThis.mammoth = require("../static/vendor/mammoth.browser.min.js");
  try {
    const bytes = await readFile(new URL("./fixtures/material-example.docx", import.meta.url));
    const result = await extractMaterial(new File([bytes], "lesson.docx"));
    assert.match(result.text, /Cell division/);
    assert.match(result.text, /Second paragraph/);
    assert.equal(result.truncated, false);
  } finally { delete globalThis.mammoth; }
});
