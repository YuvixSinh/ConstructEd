# Document extraction libraries

The browser imports these pinned distributions locally. Document contents are processed in the browser before the learner chooses what to save.

- PDF.js 6.5.438, from `pdfjs-dist`, Apache-2.0. The minified `legacy/build/pdf.min.mjs` and `legacy/build/pdf.worker.min.mjs` distributions are named `pdf.mjs` and `pdf.worker.mjs`. They include compatibility polyfills for Node 22 and older browsers. The packed CMaps are under `pdf-cmaps/` and standard fonts are under `pdf-standard-fonts/`. See `pdfjs-LICENSE.txt` and the licenses included with the data files.
- Mammoth 1.13.1, from `mammoth`, BSD-2-Clause. The browser bundle is `mammoth.browser.min.js`. See `mammoth-LICENSE.txt`.

The files were taken from the corresponding npm package distributions. Update the bundles and run the document import browser tests together when upgrading.
