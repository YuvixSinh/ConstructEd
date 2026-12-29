// Direct practice pages and Oak lesson quizzes, checked 29 December 2026.
// Case studies illustrate the skill named in the catalogue. The linked titles
// identify the period and board used in each example.
const sources = {
  industrial: {"title":"Industrial Revolution and change in Britain","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-industrial-revolution-did-industrialisation-revolutionise-peoples-lives/lessons/the-industrial-revolution-and-change-in-britain","provider":"Oak National Academy","board":"England KS3"},
  ww1: {"title":"The British sector of the Western Front","url":"https://www.savemyexams.com/gcse/history/edexcel/24/the-thematic-historic-environment-paper-1/topic-questions/medicine-in-britain-c1250-present/the-british-sector-of-the-western-front-context/quiz-questions/","provider":"Save My Exams","board":"Edexcel GCSE"},
  civil: {"title":"The causes of the English Civil War","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-english-civil-war-what-can-pamphlets-tell-us-about-17th-century-politics/lessons/the-causes-of-the-english-civil-war","provider":"Oak National Academy","board":"England KS3"},
  holocaust: {"title":"The Holocaust in context","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-holocaust-what-was-the-holocaust/lessons/the-holocaust-in-context","provider":"Oak National Academy","board":"England KS3"},
  rights: {"title":"Development of the US civil rights movement, 1954–60","url":"https://www.savemyexams.com/gcse/history/edexcel/24/modern-depth-study-paper-3/topic-questions/the-usa-1954-75-conflict-at-home-abroad/the-development-of-the-civil-rights-movement-1954-60/exam-questions/","provider":"Save My Exams","board":"Edexcel GCSE"},
  empire: {"title":"Transformation in the British Empire","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-british-empire-how-far-was-it-transformed-in-the-mid-nineteenth-century/lessons/transformation-in-the-british-empire","provider":"Oak National Academy","board":"England KS3"},
  ww2: {"title":"Appeasement and the declaration of war","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-second-world-war-which-event-turned-the-tide-of-the-second-world-war/lessons/appeasement-and-the-declaration-of-war","provider":"Oak National Academy","board":"England KS3"},
  factors: {"title":"How far do you agree? The inter-war years","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-wider-world-depth-study/topic-questions/conflict-tension-the-inter-war-years-1918-1939/exam-skills-the-inter-war-years-1918-1939/exam-questions-how-far-do-you-agree-q4/","provider":"Save My Exams","board":"AQA GCSE"},
  significance: {"title":"Explain the significance: Britain, health and the people","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/topic-questions/britain-health-the-people-c1000-present/exams-skills-britain-health-the-people/exam-questions-explain-the-significance-q2/","provider":"Save My Exams","board":"AQA GCSE"},
  sources: {"title":"How useful is the source? Britain, health and the people","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/topic-questions/britain-health-the-people-c1000-present/exams-skills-britain-health-the-people/exam-questions-how-useful-q1/","provider":"Save My Exams","board":"AQA GCSE"},
  similar: {"title":"Explain two ways X and Y are similar","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/topic-questions/britain-health-the-people-c1000-present/exams-skills-britain-health-the-people/exam-questions-explain-the-two-ways-x-and-y-are-similar-q3/","provider":"Save My Exams","board":"AQA GCSE"},
  revolution: {"title":"The Bolsheviks","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-russian-revolution-did-communism-completely-transform-russian-society/lessons/the-bolsheviks","provider":"Oak National Academy","board":"England KS3"},
  religion: {"title":"How did Elizabeth solve the issue of religion?","url":"https://www.savemyexams.com/gcse/history/edexcel/24/british-depth-study-paper-2-booklet-b/topic-questions/early-elizabethan-england-1558-88/how-did-elizabeth-solve-the-issue-of-religion/quiz-questions/","provider":"Save My Exams","board":"Edexcel GCSE"},
  greece: {"title":"Ancient Greece's location and history","url":"https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/ancient-greek-civilisation-what-do-we-know-about-ancient-greece/lessons/ancient-greeces-location-and-history","provider":"Oak National Academy","board":"England KS2"},
  medieval: {"title":"Henry II and the Angevin Empire","url":"https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/england-under-henry-ii-how-successfully-did-henry-reassert-royal-authority/lessons/henry-ii-and-the-angevin-empire","provider":"Oak National Academy","board":"England KS3"},
  rome: {"title":"What it meant to be a Roman","url":"https://www.thenational.academy/teachers/programmes/history-primary-ks2/units/the-romans-what-did-it-mean-to-be-a-roman/lessons/what-it-meant-to-be-a-roman","provider":"Oak National Academy","board":"England KS2"},
  social: {"title":"Social Developments in the USSR","url":"https://www.savemyexams.com/a-level/history/edexcel/15/route-e-communist-states-in-the-twentieth-century/topic-questions/paper-1-option-1e-russia-1917-91-from-lenin-to-yeltsin/social-developments-in-the-ussr-1917-1985/exam-questions/","provider":"Save My Exams","board":"Edexcel A level"},
  economic: {"title":"Industrial and agricultural change in the USSR","url":"https://www.savemyexams.com/a-level/history/edexcel/15/route-e-communist-states-in-the-twentieth-century/topic-questions/paper-1-option-1e-russia-1917-91-from-lenin-to-yeltsin/industrial-and-agricultural-change-in-the-ussr-1917-1985/exam-questions/","provider":"Save My Exams","board":"Edexcel A level"},
  government: {"title":"Communist Government in the USSR","url":"https://www.savemyexams.com/a-level/history/edexcel/15/route-e-communist-states-in-the-twentieth-century/topic-questions/paper-1-option-1e-russia-1917-91-from-lenin-to-yeltsin/communist-government-in-the-ussr-1917-1985/exam-questions/","provider":"Save My Exams","board":"Edexcel A level"},
  interpretation: {"title":"What Explains the Fall of the USSR","url":"https://www.savemyexams.com/a-level/history/edexcel/15/route-e-communist-states-in-the-twentieth-century/topic-questions/paper-1-option-1e-russia-1917-91-from-lenin-to-yeltsin/what-explains-the-fall-of-the-ussr-c1985-1991---historical-interpretations/exam-questions/","provider":"Save My Exams","board":"Edexcel A level"},
};

const selections = [
  ["foundation","Industrial Revolution",["industrial"]],
  ["standard","Industrial Revolution",["industrial"]],
  ["foundation","First World War",["ww1"]],
  ["standard","First World War",["ww1"]],
  ["foundation","English Civil Wars",["civil"]],
  ["standard","English Civil Wars",["civil"]],
  ["foundation","Holocaust",["holocaust"]],
  ["standard","Holocaust",["holocaust"]],
  ["foundation","Civil rights movements",["rights"]],
  ["standard","Civil rights movements",["rights"]],
  ["foundation","Medieval England",["medieval"]],
  ["standard","Medieval England",["medieval"]],
  ["foundation","British Empire",["empire"]],
  ["standard","British Empire",["empire"]],
  ["foundation","Second World War",["ww2"]],
  ["standard","Second World War",["ww2"]],
  ["foundation","Ancient Rome",["rome"]],
  ["standard","Ancient Rome",["rome"]],
  ["foundation","Ancient Greece",["greece"]],
  ["standard","Ancient Greece",["greece"]],
  ["standard","Historical causation",["factors"]],
  ["challenge","Historical causation",["interpretation"]],
  ["standard","Change and continuity",["similar"]],
  ["challenge","Change and continuity",["economic"]],
  ["standard","Historical significance",["significance"]],
  ["challenge","Historical significance",["significance"]],
  ["standard","Historical enquiry",["sources"]],
  ["challenge","Historical enquiry",["sources"]],
  ["standard","Political and social history",["rights"]],
  ["challenge","Political and social history",["social"]],
  ["challenge","Historical arguments",["interpretation","factors"]],
  ["challenge","Historical evidence evaluation",["sources"]],
  ["challenge","Economic history",["economic"]],
  ["challenge","Revolutions",["revolution"]],
  ["challenge","Government and authority",["government"]],
  ["challenge","Religion and society",["religion"]],
  ["challenge","Historical causation and consequence",["interpretation"]],
  ["challenge","Historical sources",["sources"]],
  ["challenge","Historiography",["interpretation"]],
  ["challenge","Comparative history",["similar"]],
];

export const HISTORY_PRACTICE_TOPIC_RESOURCES = selections.map(([level, topic, ids]) => ({
  subject: "history", level, topic,
  resources: ids.map((id) => {
    const source = sources[id];
    const hint = source.board.includes("KS2") ? "KS2 introduction"
      : source.board.includes("KS3") && level !== "foundation" ? "KS3 recap"
      : source.board.includes("GCSE") && level === "challenge" ? "GCSE recap"
      : source.board.includes("A level") && level !== "challenge" ? "A level extension" : "";
    return { ...source, type: "Practice questions", access: source.provider === "Oak National Academy" ? "Free" : "Access may be limited",
      ...(hint ? { levelHint: hint } : {}) };
  }),
}));
