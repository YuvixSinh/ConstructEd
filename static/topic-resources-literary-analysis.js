// A-level examples for criticism and literary movements. Questions require the
// named texts or the prescribed anthology and are labelled accordingly.
const entry = (topic, ...resources) => ({ subject: "english", level: "challenge", topic, resources });
const note = (title, url) => ({ provider: "Save My Exams", type: "Revision notes", title,
  board: "OCR A level", url, access: "Subscription may be required" });
const question = (provider, title, board, url, access) => ({
  provider, type: "Practice questions", title, board, url, access,
});
const edexcel = "https://pmt.physicsandmathstutor.com/download/English-Literature/A-level/Past-Papers/Edexcel/Paper-3/June%202023%20QP%20-%20Paper%203%20Edexcel%20English%20Literature%20A-level.pdf";

export const LITERARY_ANALYSIS_RESOURCES = [
  entry("Literary criticism",
    note("Hamlet: critical interpretations and schools of reading",
      "https://www.savemyexams.com/a-level/english-literature/ocr/17/revision-notes/1-shakespeare/hamlet/hamlet-interpretations/"),
    question("Save My Exams", "OCR June 2018 H472/01 Q2(b): interpretations of Hamlet", "OCR A level",
      "https://cdn.savemyexams.com/uploads/2022/02/h472-june-2018-paper-1-qp-ocr-a-level-english-literature.pdf#page=5", "Free")),
  entry("Literary movements",
    note("The Great Gatsby: Modernism and Realism in context",
      "https://www.savemyexams.com/a-level/english-literature/ocr/17/revision-notes/3-comparative-and-contextual-study/the-great-gatsby/the-great-gatsby-context/"),
    question("Physics & Maths Tutor", "Edexcel June 2023 Paper 3 Q11: Romantic verse (requires prescribed anthology)", "Edexcel A level",
      `${edexcel}#page=17`, "Free"),
    question("Physics & Maths Tutor", "Edexcel June 2023 Paper 3 Q22: modernist style in T. S. Eliot (requires selected poems)", "Edexcel A level",
      `${edexcel}#page=22`, "Free")),
];
