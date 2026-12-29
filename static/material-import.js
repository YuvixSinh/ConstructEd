// Extract course documents in the browser. The original file is never uploaded.
export const MAX_FILE_BYTES = 5 * 1024 * 1024;
export const MAX_REFERENCE_CHARS = 40000;

export function documentKind(file) {
  const kind = (file.name.match(/\.([^.]+)$/)?.[1] || "").toLowerCase();
  if (!["pdf", "docx", "txt"].includes(kind)) throw new Error("Choose a PDF, DOCX or TXT file.");
  if (!file.size || file.size > MAX_FILE_BYTES) throw new Error("Choose a non-empty file up to 5 MB.");
  return kind;
}

export function pdfText(items) {
  return items.map((item) => typeof item.str === "string" ? item.str + (item.hasEOL ? "\n" : " ") : "")
    .join("").replace(/[ \t]+\n/g, "\n").trim();
}

export function appendReference(existing, imported) {
  const separator = !existing || existing.endsWith("\n\n") ? "" : existing.endsWith("\n") ? "\n" : "\n\n";
  const result = existing + separator + imported;
  if (result.length > MAX_REFERENCE_CHARS) {
    throw new Error("The combined reference exceeds 40,000 characters. Save this reference first or import a smaller file.");
  }
  return result;
}

let mammothLoad;
function loadMammoth() {
  if (globalThis.mammoth) return Promise.resolve(globalThis.mammoth);
  if (!mammothLoad) {
    mammothLoad = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = new URL("./vendor/mammoth.browser.min.js", import.meta.url).href;
      script.onload = () => globalThis.mammoth ? resolve(globalThis.mammoth) : reject(new Error("DOCX reader could not be loaded."));
      script.onerror = () => reject(new Error("DOCX reader could not be loaded. Try again."));
      document.head.append(script);
    }).catch((error) => { mammothLoad = null; throw error; });
  }
  return mammothLoad;
}

export async function extractMaterial(file) {
  const kind = documentKind(file);
  const buffer = await file.arrayBuffer();
  let text = "", truncated = false;
  if (kind === "txt") {
    try { text = new TextDecoder("utf-8", { fatal: true }).decode(buffer); }
    catch { throw new Error("Save the text file as UTF-8 and try again."); }
  } else if (kind === "docx") {
    const mammoth = await loadMammoth();
    const result = await mammoth.extractRawText({ arrayBuffer: buffer });
    text = result.value;
  } else {
    const pdf = await import("./vendor/pdf.mjs");
    pdf.GlobalWorkerOptions.workerSrc = new URL("./vendor/pdf.worker.mjs", import.meta.url).href;
    const task = pdf.getDocument({ data: new Uint8Array(buffer),
      cMapUrl: new URL("./vendor/pdf-cmaps/", import.meta.url).href, cMapPacked: true,
      ...(typeof window !== "undefined" ? { standardFontDataUrl: new URL("./vendor/pdf-standard-fonts/", import.meta.url).href } : {}) });
    try {
      const document = await task.promise;
      const pages = [];
      let length = 0;
      for (let pageNumber = 1; pageNumber <= document.numPages; pageNumber++) {
        const page = await document.getPage(pageNumber);
        const content = await page.getTextContent();
        const part = pdfText(content.items);
        pages.push(part); length += part.length + 2;
        page.cleanup();
        if (length > MAX_REFERENCE_CHARS && pageNumber < document.numPages) { truncated = true; break; }
      }
      text = pages.join("\n\n");
    } catch (error) {
      if (error?.name === "PasswordException") throw new Error("This PDF is password protected. Export an unlocked copy first.");
      throw error;
    } finally { await task.destroy(); }
  }
  text = text.trim();
  if (!text) throw new Error("No text was found. Scanned PDFs need text recognition first, or paste the text.");
  return { text: text.slice(0, MAX_REFERENCE_CHARS), truncated: truncated || text.length > MAX_REFERENCE_CHARS };
}
