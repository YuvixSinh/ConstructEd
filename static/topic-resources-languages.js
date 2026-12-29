const gcseScope = "https://www.gov.uk/government/publications/gcse-french-german-and-spanish-subject-content";
const oak = "https://www.thenational.academy/teachers/programmes/";
const languages = [
  { subject: "french", title: "French", alevel: "7652", gcse: "8658WF",
    ks3: "french-secondary-ks3/units/everyday-life-er-verbs-in-the-present-and-past/lessons",
    ks4: "french-secondary-ks4-aqa/units/popular-culture-des-personnalites-francophones/lessons/qui-a-ecrit-perfect-tense-with-predictable-and-irregular-past-participles" },
  { subject: "spanish", title: "Spanish", alevel: "7692", gcse: "8698WF",
    ks3: "spanish-secondary-ks3/units/asking-questions-ar-er-ir-verbs/lessons/what-people-do-at-school-regular-verbs-3rd-person-present",
    ks4: "spanish-secondary-ks4-aqa/units/travel-and-tourism-nuevas-experiencias/lessons/una-autora-inmigrante-singular-er-ir-preterite" },
  { subject: "german", title: "German", alevel: "7662", gcse: "8668WF",
    ks3: "german-secondary-ks3/units/friends-and-family-weak-and-strong-verbs-singular-and-3rd-person-plural/lessons/what-i-do-and-what-we-do-present-tense-1st-person-plural-weak-verbs",
    ks4: "german-secondary-ks4-aqa/units/communication-and-the-world-around-us-reiseziele/lessons/die-wuppertaler-schwebebahn-past-tense-past-participles-time-manner-place" },
];

export const languageResources = languages.flatMap(({ subject, title, alevel, gcse, ks3, ks4 }) => {
  const grammar = `https://www.aqa.org.uk/subjects/${subject}/a-level/${subject}-${alevel}/specification/subject-content/grammar`;
  const paper = (code) => `https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-${code}-QP-JUN23.PDF`;
  const resource = (provider, type, name, board, url, scopeHint) => ({ provider, type, title: name, board, url, scopeHint });
  return [
    { subject, level: "foundation", topic: "Present tense of regular verbs", resources: [
      resource("Oak National Academy", "Lesson and practice", `${title} KS3 present-tense lesson`, "KS3", oak + ks3,
        "Present-tense verb forms"),
    ] },
    { subject, level: "standard", topic: "Past tense narration", resources: [
      resource("Oak National Academy", "Lesson and practice", `${title} GCSE past-tense lesson`, "AQA GCSE", oak + ks4,
        subject === "spanish" ? "Regular -er and -ir preterite, singular" : "Past-tense formation and use"),
      resource("Department for Education", "Curriculum scope", `${title} GCSE subject content`, "GCSE", gcseScope, "Specification scope"),
      resource("AQA", "Practice questions", `${title} legacy GCSE writing paper (June 2023)`, "AQA legacy GCSE", paper(gcse),
        "General writing practice, not a dedicated past-tense worksheet"),
    ] },
    { subject, level: "challenge", topic: subject === "german" ? "Subordinate clause word order" : "Subjunctive triggers", resources: [
      resource("AQA", "Grammar specification", `${title} A-level grammar`, "AQA A-level", grammar, "Grammar scope"),
      resource("AQA", "Practice questions", `${title} A-level paper 1 (June 2023)`, "AQA A-level", paper(alevel + "1"),
        "General listening, reading and translation practice"),
    ] },
  ];
});
