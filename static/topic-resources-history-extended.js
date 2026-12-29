// Curated 29 December 2026. Oak lessons include explanations, worksheets and
// quizzes. The level hints identify the scope when used for older learners.
const oak = (title, url, keyStage) => ({
  title, url, provider: "Oak National Academy", board: keyStage,
  type: "Lesson and practice", access: "Free",
});
const guide = (title, url, board, type = "Coursework guidance") => ({
  title, url, board, type, provider: board.startsWith("OCR") ? "OCR" : "AQA",
  access: "Free",
});
const rome = [
  oak("The Roman Republic", "https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/the-romans-what-did-it-mean-to-be-a-roman/lessons/the-roman-republic", "England KS2"),
  oak("The rise of the Emperors", "https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/the-romans-what-did-it-mean-to-be-a-roman/lessons/the-rise-of-the-emperors", "England KS2"),
];
const greece = [
  oak("The city-states of Ancient Greece", "https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/ancient-greek-civilisation-what-do-we-know-about-ancient-greece/lessons/the-city-states-of-ancient-greece", "England KS2"),
  oak("Athenian democracy and modern Britain", "https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/ancient-greek-civilisation-how-has-it-influenced-the-western-world/lessons/athenian-democracy-and-modern-britain", "England KS2"),
];
const comparative = [
  { ...oak("Comparing decolonisation across the former British Empire", "https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/decolonisation-how-similar-was-decolonisation-throughout-the-british-empire/lessons/comparing-decolonisation-across-the-former-british-empire", "England KS3"), levelHint: "KS3 comparison example" },
];
const coursework = [
  guide("Historical investigation: question examples and guidance", "https://filestore.aqa.org.uk/resources/history/AQA-70423-NEA-MARKING.PDF#page=4", "AQA A level"),
  guide("Independent study guide and annotated coursework example", "https://www.ocr.org.uk/Images/297815-unit-y100-guide.pdf#page=19", "OCR A level"),
];

export const HISTORY_EXTENDED_TOPIC_RESOURCES = [
  ...[["Ancient Rome", rome], ["Ancient Greece", greece]].flatMap(([topic, resources]) =>
    ["foundation", "standard"].map((level) => ({
      subject: "history", level, topic,
      resources: resources.map((resource) => ({ ...resource, levelHint: level === "foundation" ? "KS2 recap" : "KS2 introduction" })),
    }))
  ),
  { subject: "history", level: "challenge", topic: "Comparative history", resources: comparative },
  { subject: "history", level: "challenge", topic: "Historical coursework", resources: coursework },
];
