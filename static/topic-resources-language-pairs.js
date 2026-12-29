// Complement existing topic notes with direct practice pages. Named texts and
// qualification differences are kept visible so learners can judge relevance.
const entry = (subject, level, topic, resource) => ({ subject, level, topic, resources: [resource] });
const resource = (type, title, board, path, levelHint) => ({
  provider: "Save My Exams", type, title, board,
  url: `https://www.savemyexams.com/${path}`, access: "Subscription may be required",
  ...(levelHint ? { levelHint } : {}),
});
const questions = (title, board, path, hint) => resource("Practice questions", title, board, path, hint);
const gc = "gcse/computer-science/aqa/20";
const ocr = "a-level/computer-science/ocr/17";
const cie = "a-level/computer-science/cie/19";
const en = "gcse/english-language/aqa/17";
const lit = "gcse/english-literature/aqa/17";
const ks = "GCSE extension";
const recap = "GCSE recap";
const both = (subject, topic, item) => [
  entry(subject, "foundation", topic, { ...item, levelHint: ks }),
  entry(subject, "standard", topic, item),
];
const algorithmQs = questions("Representing algorithms: pseudocode and flowcharts", "AQA GCSE",
  `${gc}/topic-questions/1-fundamentals-of-algorithms/representing-algorithms/exam-questions/`);
const programmingQs = questions("Programming concepts: variables, selection and iteration", "AQA GCSE",
  `${gc}/topic-questions/2-programming/programming-concepts/exam-questions/`);
const languageQs = questions("Language techniques: imagery and personification", "AQA GCSE",
  `${en}/topic-questions/paper-1/question-5/language-techniques-quiz-questions/`);
const viewpointQs = questions("Dr Jekyll & Mr Hyde: writer's methods and narrative style", "AQA GCSE",
  `${lit}/topic-questions/2-the-19th-century-novel/dr-jekyll-and-mr-hyde/writers-methods-and-techniques-quiz-questions/`);
const compareQs = questions("Question 4: comparing non-fiction texts", "AQA GCSE",
  `${en}/topic-questions/paper-2/question-4/q4-compare-exam-questions/`);
const argumentQs = questions("Question 5: arguing a point of view", "AQA GCSE",
  `${en}/topic-questions/paper-2/question-5/q5-argue-exam-questions/`);

export const LANGUAGE_PAIR_RESOURCES = [
  ...both("computing", "Pseudocode", algorithmQs),
  ...both("computing", "Flowcharts", algorithmQs),
  ...both("computing", "Variables and constants", programmingQs),
  ...both("computing", "Selection", programmingQs),
  ...both("computing", "Iteration", programmingQs),
  ...both("computing", "Binary numbers", questions("Number bases", "AQA GCSE",
    `${gc}/topic-questions/3-fundamentals-of-data-representation/number-bases/exam-questions/`)),
  ...both("computing", "Logic gates", questions("Boolean logic", "AQA GCSE",
    `${gc}/topic-questions/5-boolean-logic/boolean-logic/exam-questions/`)),
  ...both("computing", "Data storage", questions("Units of information", "AQA GCSE",
    `${gc}/topic-questions/3-fundamentals-of-data-representation/units-of-information/exam-questions/`)),
  ...both("computing", "Computer hardware", questions("CPU architecture and performance", "AQA GCSE",
    `${gc}/topic-questions/7-systems-architecture/cpu-architecture-performance-and-embedded-systems/exam-questions/`)),
  entry("computing", "standard", "Data representation", questions("Data representation", "Edexcel GCSE",
    "gcse/computer-science/edexcel/20/topic-questions/2-data/data-representation/exam-questions/")),
  entry("computing", "challenge", "Data representation", questions("Data types and floating-point representation", "OCR A level",
    `${ocr}/topic-questions/4-data-types-data-structures-and-algorithms/4-1-data-types/exam-questions/`)),
  entry("computing", "challenge", "Programming paradigms", resource("Revision notes", "Programming paradigms", "OCR A level",
    `${ocr}/revision-notes/2-software-and-software-development/2-4-types-of-programming-language/programming-paradigms/`)),
  entry("computing", "challenge", "Finite state machines", questions("Program design: state-transition diagrams", "Cambridge A level",
    `${cie}/topic-questions/12-software-development-/program-design-/exam-questions/`)),
  entry("computing", "challenge", "Boolean logic circuits", questions("Boolean algebra and logic circuits", "Cambridge A level",
    `${cie}/topic-questions/15-hardware-and-virtual-machines-/boolean-algebra-and-logic-circuits/exam-questions/`)),
  ...both("english", "Narrative viewpoint", viewpointQs),
  ...both("english", "Characterisation", questions("Macbeth: character and text questions", "AQA GCSE",
    `${lit}/topic-questions/1-shakespeare/macbeth/exam-questions/`)),
  ...both("english", "Setting and atmosphere", languageQs),
  ...both("english", "Metaphor and simile", languageQs),
  ...both("english", "Personification", languageQs),
  ...both("english", "Poetic form", questions("Worlds and Lives: poetry anthology questions", "AQA GCSE",
    `${lit}/topic-questions/4-the-poetry-anthology/worlds-and-lives/exam-questions/`)),
  ...both("english", "Sentence structure", questions("Sentence forms and types quiz", "AQA GCSE",
    `${en}/topic-questions/paper-1/question-5/mastering-sentences-spag-quiz-questions/`)),
  ...both("english", "Non-fiction reading", questions("Question 2: summarising non-fiction", "AQA GCSE",
    `${en}/topic-questions/paper-2/question-2/q2-summary-exam-questions/`)),
  entry("english", "standard", "Comparative reading", compareQs),
  entry("english", "challenge", "Comparative reading", { ...compareQs, levelHint: recap }),
  entry("english", "standard", "Literary themes", questions("Great Expectations: text and theme questions", "AQA GCSE",
    `${lit}/topic-questions/2-the-19th-century-novel/great-expectations/exam-questions/`)),
  entry("english", "standard", "Drama analysis", questions("An Inspector Calls: writer's methods quiz", "AQA GCSE",
    `${lit}/topic-questions/3-modern-texts/an-inspector-calls/writers-methods-and-techniques-quiz-questions/`)),
  entry("english", "standard", "Argument and rhetoric", argumentQs),
  entry("english", "challenge", "Argument and rhetoric", { ...argumentQs, levelHint: recap }),
  entry("english", "challenge", "Literary contexts", questions("Dr Jekyll & Mr Hyde: context quiz", "AQA GCSE",
    `${lit}/topic-questions/2-the-19th-century-novel/dr-jekyll-and-mr-hyde/context-quiz-questions/`, recap)),
  entry("english", "challenge", "Gothic literature", questions("Dr Jekyll & Mr Hyde: Gothic atmosphere quiz", "AQA GCSE",
    `${lit}/topic-questions/2-the-19th-century-novel/dr-jekyll-and-mr-hyde/context-quiz-questions/`, recap)),
  entry("english", "challenge", "Tragedy", questions("Macbeth: tragedy text questions", "AQA GCSE",
    `${lit}/topic-questions/1-shakespeare/macbeth/exam-questions/`, recap)),
  entry("english", "challenge", "Narrative theory", { ...viewpointQs, levelHint: recap }),
];
