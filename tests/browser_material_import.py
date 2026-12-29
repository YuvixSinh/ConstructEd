"""Optional real-browser smoke test. Requires Playwright and Chromium or BROWSER_EXECUTABLE."""
import base64
import functools
import io
import os
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from zipfile import ZipFile

from playwright.sync_api import sync_playwright


def docx_bytes():
    output = io.BytesIO()
    with ZipFile(output, "w") as archive:
        archive.writestr("[Content_Types].xml", '''<?xml version="1.0"?>
        <Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
        <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
        <Default Extension="xml" ContentType="application/xml"/>
        <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
        </Types>''')
        archive.writestr("_rels/.rels", '''<?xml version="1.0"?>
        <Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
        <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
        </Relationships>''')
        archive.writestr("word/document.xml", '''<?xml version="1.0"?>
        <w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
        <w:body><w:p><w:r><w:t>Cell division</w:t></w:r></w:p>
        <w:p><w:r><w:t>Second paragraph</w:t></w:r></w:p></w:body></w:document>''')
    return output.getvalue()


def pdf_bytes():
    stream = "BT /F1 12 Tf 72 720 Td (Course reference) Tj ET"
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
               "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
               "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
               f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream"]
    pdf, offsets = "%PDF-1.4\n", [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(len(pdf))
        pdf += f"{i} 0 obj\n{obj}\nendobj\n"
    xref = len(pdf)
    pdf += f"xref\n0 {len(offsets)}\n0000000000 65535 f \n"
    pdf += "".join(f"{offset:010d} 00000 n \n" for offset in offsets[1:])
    pdf += f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF"
    return pdf.encode()


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main():
    static = Path(__file__).resolve().parents[1] / "static"
    handler = functools.partial(QuietHandler, directory=str(static))
    with ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with sync_playwright() as playwright:
                options = {"headless": True}
                if os.getenv("BROWSER_EXECUTABLE"):
                    options["executable_path"] = os.environ["BROWSER_EXECUTABLE"]
                browser = playwright.chromium.launch(**options)
                page = browser.new_page()
                page.goto(f"http://127.0.0.1:{server.server_port}/material-import.js")
                for name, raw, expected in [("notes.txt", b"Text notes", "Text notes"),
                                            ("notes.docx", docx_bytes(), "Cell division"),
                                            ("notes.pdf", pdf_bytes(), "Course reference")]:
                    result = page.evaluate('''async ({name, data}) => {
                      const { extractMaterial } = await import('/material-import.js');
                      const bytes = Uint8Array.from(atob(data), c => c.charCodeAt(0));
                      return extractMaterial(new File([bytes], name));
                    }''', {"name": name, "data": base64.b64encode(raw).decode()})
                    assert expected in result["text"] and not result["truncated"], (name, result)
                    print(f"{name} passed")
                browser.close()
        finally:
            server.shutdown()
            thread.join()


if __name__ == "__main__":
    main()
