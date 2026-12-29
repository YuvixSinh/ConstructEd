// Direct Save My Exams pages for programming, data and English. Some GCSE
// resources are useful extensions for KS3. Text-specific examples are labelled.
const entry = (subject, level, topic, ...resources) => ({ subject, level, topic, resources });
const note = (title, board, path, levelHint) => ({
  provider: "Save My Exams", type: "Revision notes", title, board,
  url: `https://www.savemyexams.com/${path}`, access: "Subscription may be required",
  ...(levelHint ? { levelHint } : {}),
});
const questions = (title, board, path, levelHint) => ({
  ...note(title, board, path, levelHint), type: "Practice questions",
});
const gc = "gcse/computer-science/aqa/20";
const ocr = "a-level/computer-science/ocr/17";
const en = "gcse/english-language/aqa/17";
const lit = "gcse/english-literature/aqa/17";
const al = "a-level/english-literature/ocr/17";
const ks = "GCSE extension";
const algorithms = note("Algorithms, decomposition and abstraction", "AQA GCSE",
  `${gc}/revision-notes/1-fundamentals-of-algorithms/representing-algorithms/algorithms-decomposition-and-abstraction/`, ks);
const algorithmQs = questions("Representing algorithms", "AQA GCSE",
  `${gc}/topic-questions/1-fundamentals-of-algorithms/representing-algorithms/exam-questions/`, ks);
const pseudocode = note("Pseudocode and flowcharts", "OCR GCSE",
  "gcse/computer-science/ocr/22/revision-notes/7-algorithms/designing-creating-and-refining-algorithms/pseudocode-and-flowcharts/", ks);
const programming = note("Basic programming concepts", "AQA GCSE",
  `${gc}/revision-notes/2-programming/programming-concepts/basic-programming-concepts/`);
const programmingQs = questions("Programming concepts", "AQA GCSE",
  `${gc}/topic-questions/2-programming/programming-concepts/exam-questions/`);
const truth = note("Truth tables", "AQA GCSE", `${gc}/revision-notes/5-boolean-logic/boolean-logic/truth-tables/`);
const gates = note("Boolean logic diagrams", "AQA GCSE", `${gc}/revision-notes/5-boolean-logic/boolean-logic/boolean-logic-diagrams/`);
const logicQs = questions("Boolean logic", "AQA GCSE", `${gc}/topic-questions/5-boolean-logic/boolean-logic/exam-questions/`);
const arrays = note("Arrays", "AQA GCSE", `${gc}/revision-notes/2-programming/data-structures/arrays/`);
const arrayQs = questions("Data structures", "AQA GCSE", `${gc}/topic-questions/2-programming/data-structures/exam-questions/`);
const cpu = note("Fetch–decode–execute cycle", "AQA GCSE",
  `${gc}/revision-notes/7-systems-architecture/cpu-architecture-performance-and-embedded-systems/fetch-execute-cycle/`);
const cpuQs = questions("CPU architecture and performance", "AQA GCSE",
  `${gc}/topic-questions/7-systems-architecture/cpu-architecture-performance-and-embedded-systems/exam-questions/`);
const units = note("Units of data", "AQA GCSE",
  `${gc}/revision-notes/3-fundamentals-of-data-representation/units-of-information/units-of-data/`);
const bases = note("Number bases", "AQA GCSE",
  `${gc}/revision-notes/3-fundamentals-of-data-representation/number-bases/number-bases/`);
const structuresQs = questions("Algorithms for the main data structures", "OCR A level",
  `${ocr}/topic-questions/8-algorithms/8-2-algorithms-for-the-main-data-structures/exam-questions/`);
const trees = note("Trees", "OCR A level",
  `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-2-data-structures/trees/`);
const graphs = note("Graphs: traversing, adding and removing data", "OCR A level",
  `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-2-data-structures/graphs-traversing-adding-and-removing-data-/`);
const compare = note("How to compare texts and poems", "AQA GCSE",
  `${lit}/revision-notes/exam-skills/exam-skills-essay-writing/how-to-compare-texts/`);
const poem = note("Poetry anthology: writer’s methods", "AQA GCSE",
  `${lit}/revision-notes/4-the-poetry-anthology/how-to-answer-the-poetry-anthology-question/writers-methods-and-techniques/`);
const structure = note("Structure analysis", "AQA GCSE",
  `${en}/revision-notes/paper-1/question-3/paper-1-question-3-skills-structure-analysis/`);
const drama = note("An Inspector Calls: dramatic techniques", "AQA GCSE",
  `${lit}/revision-notes/3-modern-texts/an-inspector-calls/an-inspector-calls-writers-methods-and-techniques/`);
const languageTechniques = note("Language techniques: imagery and personification", "AQA GCSE",
  `${en}/revision-notes/paper-1/question-5/paper-1-question-5-language-techniques/`, ks);

export const LANGUAGE_GAP_RESOURCES = [
  entry("computing", "foundation", "Computational thinking", algorithms, algorithmQs),
  entry("computing", "foundation", "Pseudocode", pseudocode),
  entry("computing", "foundation", "Flowcharts", pseudocode),
  entry("computing", "foundation", "Variables and constants",
    note("Variables, constants and assignments", "AQA GCSE",
      `${gc}/revision-notes/2-programming/programming-concepts/variables-constants-and-assignments/`, ks)),
  entry("computing", "foundation", "Selection",
    note("Sequence and selection", "Edexcel GCSE",
      "gcse/computer-science/edexcel/20/revision-notes/6-problem-solving-with-programming/constructs/sequence-and-selection/", ks)),
  entry("computing", "foundation", "Iteration",
    note("Iteration", "AQA GCSE", `${gc}/revision-notes/2-programming/programming-concepts/iteration/`, ks)),
  entry("computing", "foundation", "Binary numbers", { ...bases, levelHint: ks }),
  entry("computing", "foundation", "Logic gates", { ...gates, levelHint: ks }, { ...truth, levelHint: ks }),
  entry("computing", "foundation", "Data storage", { ...units, levelHint: ks }),
  entry("computing", "foundation", "Computer hardware", { ...cpu, levelHint: ks }),
  entry("computing", "standard", "Boolean algebra", truth, gates, logicQs),
  entry("computing", "standard", "Computer architecture", cpu, cpuQs),
  entry("computing", "standard", "Programming constructs", programming, programmingQs),
  entry("computing", "standard", "Arrays and lists", arrays, arrayQs),
  entry("computing", "challenge", "Algorithm complexity",
    note("Big O notation", "OCR A level", `${ocr}/revision-notes/8-algorithms/8-1-algorithms/big-o-notation/`),
    note("Suitability of algorithms", "OCR A level", `${ocr}/revision-notes/8-algorithms/8-1-algorithms/suitability-of-algorithms/`),
    questions("Algorithms", "OCR A level", `${ocr}/topic-questions/8-algorithms/8-1-algorithms/exam-questions/`)),
  entry("computing", "challenge", "Abstract data types",
    note("Stacks", "OCR A level", `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-2-data-structures/stacks/`),
    note("Queues", "OCR A level", `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-2-data-structures/queues/`), structuresQs),
  entry("computing", "challenge", "Trees and graphs", trees, graphs, structuresQs),
  entry("computing", "challenge", "Floating-point representation",
    note("Floating-point binary numbers", "OCR A level", `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-1-data-types/floating-point-binary-numbers/`),
    questions("Data types", "OCR A level", `${ocr}/topic-questions/4-data-types-data-structures-and-algorithms/4-1-data-types/exam-questions/`)),
  entry("computing", "challenge", "Boolean logic circuits",
    note("Boolean logic", "OCR A level", `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-3-boolean-algebra/boolean-logic/`),
    note("Adder circuits", "OCR A level", `${ocr}/revision-notes/4-data-types-data-structures-and-algorithms/4-3-boolean-algebra/adder-circuits/`)),
  entry("computing", "challenge", "Graph algorithms", graphs, structuresQs),
  entry("computing", "challenge", "Finite state machines",
    note("State-transition diagrams", "Cambridge A level",
      "a-level/computer-science/cie/19/revision-notes/12-software-development-/program-design-/state-transition-diagrams/")),
  entry("english", "foundation", "Narrative viewpoint",
    note("Narrative perspective and point of view", "GCSE / IGCSE",
      "learning-hub/exam-guides/narrative-perspective-and-point-of-view/", ks)),
  entry("english", "foundation", "Characterisation",
    note("Macbeth: character analysis", "AQA GCSE",
      `${lit}/revision-notes/1-shakespeare/macbeth/macbeth-character-analysis/`, ks)),
  entry("english", "foundation", "Setting and atmosphere", languageTechniques),
  entry("english", "foundation", "Metaphor and simile", languageTechniques),
  entry("english", "foundation", "Personification", languageTechniques),
  entry("english", "foundation", "Sentence structure",
    note("Mastering sentence forms and types", "AQA GCSE",
      `${en}/revision-notes/exam-skills/exam-skills-grammar/mastering-sentences/`, ks)),
  entry("english", "foundation", "Poetic form", { ...poem, levelHint: ks }),
  entry("english", "foundation", "Non-fiction reading",
    note("How to answer Question 2", "AQA GCSE", `${en}/revision-notes/paper-2/question-2/paper-2-how-to-answer-question-2/`, ks)),
  entry("english", "foundation", "Creative writing skills",
    note("Creative writing", "AQA GCSE", `${en}/revision-notes/paper-1/question-5/paper-1-question-5-creative-writing/`, ks)),
  entry("english", "standard", "Structural analysis", structure,
    questions("Question 3: structure", "AQA GCSE", `${en}/topic-questions/paper-1/question-3/q3-structure-exam-questions/`)),
  entry("english", "standard", "Comparative reading", compare,
    note("Comparing texts", "AQA GCSE", `${en}/revision-notes/paper-2/question-4/paper-2-question-4-skills-comparing-texts/`)),
  entry("english", "standard", "Literary themes",
    note("Great Expectations: themes", "AQA GCSE",
      `${lit}/revision-notes/2-the-19th-century-novel/great-expectations/great-expectations-themes/`)),
  entry("english", "standard", "Poetry analysis", poem, compare,
    questions("Unseen poetry", "AQA GCSE", `${lit}/topic-questions/5-unseen-poetry/how-to-answer-the-unseen-poetry-question/exam-questions/`)),
  entry("english", "standard", "Drama analysis", drama),
  entry("english", "standard", "Argument and rhetoric",
    note("Persuasive language techniques", "AQA GCSE", `${en}/revision-notes/paper-2/question-5/paper-2-question-5-persuasive-language-techniques/`)),
  entry("english", "standard", "Spoken language",
    note("Speaking and listening skills", "AQA GCSE",
      `${en}/revision-notes/exam-skills/exam-tips-speaking-and-listening/speaking-and-listening-skills/`)),
  entry("english", "challenge", "Literary criticism",
    note("Othello: interpretations", "OCR A level", `${al}/revision-notes/1-shakespeare/othello/othello-interpretations/`),
    note("The Great Gatsby: interpretations", "OCR A level", `${al}/revision-notes/3-comparative-and-contextual-study/the-great-gatsby/the-great-gatsby-interpretations/`)),
  entry("english", "challenge", "Literary contexts",
    note("The Duchess of Malfi: context", "OCR A level", `${al}/revision-notes/2-drama-and-poetry-pre-1900/the-duchess-of-malfi/the-duchess-of-malfi-context/`),
    note("The Great Gatsby: context", "OCR A level", `${al}/revision-notes/3-comparative-and-contextual-study/the-great-gatsby/the-great-gatsby-context/`)),
  entry("english", "challenge", "Tragedy",
    note("Hamlet: writer’s methods", "OCR A level", `${al}/revision-notes/1-shakespeare/hamlet/hamlet-writers-methods-and-techniques/`),
    note("The Duchess of Malfi: interpretations", "OCR A level", `${al}/revision-notes/2-drama-and-poetry-pre-1900/the-duchess-of-malfi/the-duchess-of-malfi-interpretations/`)),
  entry("english", "challenge", "Gothic literature",
    note("Dracula: context", "OCR A level", `${al}/revision-notes/3-comparative-and-contextual-study/dracula/dracula-context/`)),
  entry("english", "challenge", "Literary movements",
    note("The Great Gatsby: Modernism and Realism in context", "OCR A level",
      `${al}/revision-notes/3-comparative-and-contextual-study/the-great-gatsby/the-great-gatsby-context/`)),
  entry("english", "challenge", "Narrative theory",
    note("Narrative perspective and point of view", "GCSE / IGCSE",
      "learning-hub/exam-guides/narrative-perspective-and-point-of-view/", "GCSE recap")),
];
