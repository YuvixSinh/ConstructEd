// Direct resources for remaining programming, transmission and language gaps.
// A-level question papers are labelled with the relevant question and any insert.
const entry = (subject, level, topic, ...resources) => ({ subject, level, topic, resources });
const item = (provider, type, title, board, url, access = "Free", levelHint) => ({
  provider, type, title, board, url, access, ...(levelHint ? { levelHint } : {}),
});
const sme = (type, title, board, path, hint) => item("Save My Exams", type, title, board,
  `https://www.savemyexams.com/${path}`, "Subscription may be required", hint);
const ocr = "a-level/computer-science/ocr/17";
const cie = "a-level/computer-science/cie/19";
const ig = "igcse/computer-science/cie/23";
const en = "gcse/english-language/aqa/17";
const rocket = "https://studyrocket.co.uk/revision/a-level-english-language-aqa";
const lesson = (title, path) => item("Study Rocket", "Revision notes", title, "AQA A level", `${rocket}/${path}`);
const paper = (year, number, kind, page) =>
  `https://pmt.physicsandmathstutor.com/download/English-Language/A-level/Past-Papers/AQA/Paper-${number}/June%20${year}%20${kind}%20-%20Paper%20${number}%20AQA%20English%20Language%20A-level.pdf#page=${page}`;
const exam = (title, year, number, page) => item("Physics & Maths Tutor", "Practice questions", title,
  "AQA A level", paper(year, number, "QP", page));
const change = exam("June 2017 Paper 2 Q2: language change", 2017, 2, 2);
const identity = exam("June 2017 Paper 2 Q1: social groups and language", 2017, 2, 2);
const child = exam("June 2022 Paper 1 Q4: spoken child language and interaction", 2022, 1, 4);
const representation = exam("June 2022 Paper 1 Q1–3: textual representation (use insert)", 2022, 1, 3);
const insert = item("Physics & Maths Tutor", "Practice questions", "June 2022 Paper 1: text insert for Q1–3",
  "AQA A level", paper(2022, 1, "IN", 1));
const oakSpeech = item("Oak National Academy", "Worksheet and quiz", "Analysing a persuasive speech: lesson and quizzes",
  "AQA GCSE", "https://www.thenational.academy/teachers/programmes/english-secondary-ks4-aqa/units/spoken-language-the-language-of-change/lessons/analysing-a-persuasive-speech");

export const LANGUAGE_COVERAGE_RESOURCES = [
  entry("computing", "standard", "Programming constructs",
    sme("Revision notes", "Programming concepts", "AQA GCSE", "gcse/computer-science/aqa/20/revision-notes/2-programming/programming-concepts/basic-programming-concepts/"),
    sme("Practice questions", "Programming concepts", "AQA GCSE", "gcse/computer-science/aqa/20/topic-questions/2-programming/programming-concepts/exam-questions/")),
  entry("computing", "challenge", "Programming constructs",
    sme("Revision notes", "Programming constructs", "OCR A level", `${ocr}/revision-notes/7-problem-solving-and-programming/7-1-programming-techniques/programming-constructs/`),
    sme("Practice questions", "Programming techniques", "OCR A level", `${ocr}/topic-questions/7-problem-solving-and-programming/7-1-programming-techniques/exam-questions/`)),
  entry("computing", "challenge", "Relational databases",
    sme("Revision notes", "Relational databases", "OCR A level", `${ocr}/revision-notes/3-exchanging-data/3-2-databases/relational-databases/`),
    sme("Practice questions", "Databases", "OCR A level", `${ocr}/topic-questions/3-exchanging-data/3-2-databases/exam-questions/`)),
  entry("computing", "standard", "Data transmission",
    sme("Revision notes", "Data transmission: serial, parallel and duplex", "Cambridge IGCSE", `${ig}/revision-notes/2-data-transmission/types-and-methods-of-data-transmission/data-transmission/`),
    sme("Practice questions", "Types and methods of data transmission", "Cambridge IGCSE", `${ig}/topic-questions/2-data-transmission/types-and-methods-of-data-transmission/exam-questions/`)),
  entry("computing", "challenge", "Data transmission",
    sme("Revision notes", "Transmission media", "Cambridge A level", `${cie}/revision-notes/2-communication-/networks-and-the-internet/transmission-media/`),
    sme("Revision notes", "Circuit and packet switching", "Cambridge A level", `${cie}/revision-notes/14-communication-and-internet-technologies-/circuit-switching-packet-switching/switching-methods/`),
    sme("Practice questions", "Circuit and packet switching", "Cambridge A level", `${cie}/topic-questions/14-communication-and-internet-technologies-/circuit-switching-packet-switching/exam-questions/`)),
  entry("english", "foundation", "Reading comprehension",
    sme("Revision notes", "Reading comprehension: finding information", "AQA GCSE", `${en}/revision-notes/paper-1/question-1/paper-1-how-to-answer-question-1/`, "GCSE extension"),
    sme("Practice questions", "Question 1: search and find", "AQA GCSE", `${en}/topic-questions/paper-1/question-1/q1-search-and-find-exam-questions/`, "GCSE extension")),
  entry("english", "standard", "Spoken language", oakSpeech),
  entry("english", "challenge", "Spoken language",
    lesson("Phonetics, phonology and prosodics", "basics/language-level-3-phonetics-phonology-and-prosodics"), child),
  entry("english", "challenge", "Discourse analysis",
    lesson("Language level 6: discourse", "basics/language-level-6-discourse"), child),
  entry("english", "challenge", "Language acquisition",
    lesson("The process of spoken acquisition", "child-language-development/learning-to-talk-the-process-of-spoken-acquisition"), child),
  entry("english", "challenge", "Language change",
    lesson("Why language change happens", "language-change/why-does-change-happen"), change),
  entry("english", "challenge", "Language and identity",
    lesson("Language use and language users", "basics/language-use-and-language-users"), identity),
  entry("english", "challenge", "Language variation",
    lesson("Personal and social varieties of English", "language-diversity/personal-and-social-varieties-of-english"), identity),
  entry("english", "challenge", "Language representation",
    lesson("Language representations: events, places and issues", "textual-variations-and-representations/language-representations-events-places-and-issues"),
    representation, insert),
];
