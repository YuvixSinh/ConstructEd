// Topic-specific notes and question sets where available. Whole papers are clearly labelled.
const papers = {
  "business": [
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-81322-QP-JUN23.PDF",
    "https://filestore.aqa.org.uk/resources/business/AQA-71321-SQP.PDF"
  ],
  "economics": [
    "https://pmt.physicsandmathstutor.com/download/Economics/GCSE/Past-Papers/Edexcel-IGCSE/Paper-1/QP/Specimen%20QP.pdf",
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-71362-QP-JUN23.PDF"
  ],
  "psychology": [
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2020/november/AQA-81822-QP-NOV20.PDF",
    "https://store.aqa.org.uk/resources/psychology/AQA-71821-SQP.PDF"
  ],
  "sociology": [
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-81921-QP-JUN23.PDF",
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-71922-QP-JUN23.PDF"
  ],
  "religious-studies": [
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2023/june/AQA-80622A-QP-JUN23.PDF",
    "https://filestore.aqa.org.uk/sample-papers-and-mark-schemes/2022/june/AQA-70621-QP-JUN22.PDF"
  ]
};
const rows = [
  ["business","foundation","Needs and wants","https://www.savemyexams.com/gcse/business/aqa/17/revision-notes/marketing/identifying-and-understanding-customers/customer-needs-and-wants/",null],
  ["business","foundation","Enterprise ideas","https://www.savemyexams.com/gcse/business/ocr/17/revision-notes/business-activity/business-enterprise-and-entrepreneurship/the-nature-of-enterprise/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/business-activity/business-enterprise-and-entrepreneurship/exam-questions/"],
  ["business","foundation","Household budgeting","https://www.savemyexams.com/gcse/business/ocr/17/revision-notes/finance/cash-and-cash-flow/cash-flow-forecasting/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/business-activity/business-planning/exam-questions/"],
  ["business","foundation","Advertising basics","https://www.savemyexams.com/gcse/business/ocr/17/revision-notes/marketing/the-marketing-mix/promotion-advertising/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/marketing/the-role-of-marketing/exam-questions/"],
  ["economics","foundation","Scarcity and choices","https://www.savemyexams.com/igcse/economics/edexcel/17/revision-notes/the-market-system/the-economic-problem/the-nature-of-the-economic-problem/",null],
  ["economics","foundation","Money and spending","https://www.savemyexams.com/igcse/economics/cie/20/revision-notes/3-microeconomic-decision-makers/3-1-money-and-banking/3-1-1-understanding-money/",null],
  ["economics","foundation","Prices and markets","https://www.savemyexams.com/igcse/economics/cie/20/revision-notes/2-the-allocation-of-resources/2-6-price-changes/2-6-1-changing-market-conditions/",null],
  ["economics","foundation","Public spending basics","https://www.savemyexams.com/igcse/economics/cie/20/revision-notes/4-government-and-the-macroeconomy/4-3-fiscal-policy/4-3-1-the-government-budget/","https://www.savemyexams.com/igcse/economics/edexcel/17/topic-questions/government-and-the-economy/government-policies/exam-questions/"],
  ["psychology","foundation","Memory basics","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/memory/theories-of-memory/the-multi-store-model-of-memory/","https://www.savemyexams.com/gcse/psychology/aqa/19/topic-questions/memory/structures-of-memory/exam-questions/"],
  ["psychology","foundation","Attention and perception","https://www.savemyexams.com/gcse/psychology/aqa/19/revision-notes/perception/factors-affecting-perception/the-effect-of-expectation-on-perception/","https://www.savemyexams.com/gcse/psychology/aqa/19/topic-questions/perception/factors-affecting-perception/exam-questions/"],
  ["psychology","foundation","Observing behaviour","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/research-methods/designing-research-methods/observations/",null],
  ["psychology","foundation","Research ethics basics","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/research-methods/sampling-ethics-reliability-and-validity/ethical-considerations/","https://www.savemyexams.com/gcse/psychology/ocr/17/topic-questions/research-methods/sampling-ethics-reliability-and-validity/exam-questions/"],
  ["sociology","foundation","Social groups","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/revision-notes/key-concepts-and-processes-of-cultural-transmission/key-sociological-concepts/key-sociological-concepts/",null],
  ["sociology","foundation","Social rules and norms","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/revision-notes/key-concepts-and-processes-of-cultural-transmission/social-control/socialisation-and-social-control/","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/topic-questions/key-concepts-and-processes-of-cultural-transmission/social-control/exam-questions/"],
  ["sociology","foundation","Identity and society","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/revision-notes/key-concepts-and-processes-of-cultural-transmission/key-sociological-concepts/key-sociological-concepts/","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/topic-questions/key-concepts-and-processes-of-cultural-transmission/key-sociological-concepts/exam-questions/"],
  ["sociology","foundation","Public institutions","https://www.savemyexams.com/gcse/sociology/aqa/17/revision-notes/the-sociological-approaches-and-research-methods/introduction-to-sociology/what-are-social-structures-processes-and-issues/","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/topic-questions/education/the-structure-of-britains-education-system/exam-questions/"],
  ["religious-studies","foundation","Religious beliefs and practices","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/1-christianity/1-4-christianity-key-practices-worship-and-festivals/1-4-2-the-sacraments/","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/topic-questions/2-islam/2-3-islam-key-beliefs-authority/exam-questions/"],
  ["religious-studies","foundation","Moral reasoning","https://www.savemyexams.com/gcse/religious-studies/wjec-eduqas/16/revision-notes/issues-of-good-and-evil/beliefs-about-good-and-evil/the-nature-of-good-and-evil/",null],
  ["religious-studies","foundation","Sacred texts and interpretation","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/4-judaism/4-5-judaism-key-practices-worship/4-5-4-the-tenakh-and-the-talmud/",null],
  ["religious-studies","foundation","Worldviews","https://www.savemyexams.com/gcse/religious-studies/edexcel/b/16/revision-notes/islam-philosophy-and-social-justice/islam-philosophy-of-religion/islam-and-visions/",null],
  ["business","standard","Business ownership","https://www.savemyexams.com/gcse/business/aqa/17/revision-notes/business-in-the-real-world/business-ownership/choosing-an-appropriate-legal-structure/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/business-activity/business-ownership/exam-questions/"],
  ["business","standard","Revenue and costs","https://www.savemyexams.com/gcse/business/edexcel/19/revision-notes/1-investigating-small-business/1-3-putting-a-business-idea-into-practice/1-3-2-sales-revenue-and-costs/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/finance/revenue-costs-profit-and-loss/exam-questions/"],
  ["business","standard","Market research","https://www.savemyexams.com/gcse/business/edexcel/19/revision-notes/1-investigating-small-business/1-2-spotting-a-business-opportunity/1-2-2-market-research/","https://www.savemyexams.com/gcse/business/ocr/17/topic-questions/marketing/market-research/exam-questions/"],
  ["business","standard","Marketing mix","https://www.savemyexams.com/gcse/business/aqa/17/revision-notes/marketing/the-elements-of-the-marketing-mix/an-introduction-to-the-marketing-mix/",null],
  ["business","challenge","Investment appraisal","https://www.savemyexams.com/a-level/business/aqa/23/revision-notes/7-analysing-the-strategic-position-of-a-business/7-5-investment-appraisal/investment-appraisal-methods/","https://www.savemyexams.com/a-level/business/cie/23/topic-questions/finance-and-accounting/investment-appraisal/exam-questions/"],
  ["business","challenge","Strategic analysis","https://www.savemyexams.com/a-level/business/aqa/26/revision-notes/strategy/influences-on-strategy/swot-analysis/","https://www.savemyexams.com/a-level/business/aqa/23/topic-questions/7-analysing-the-strategic-position-of-a-business/7-1-mission-objectives-and-strategy/exam-questions/"],
  ["business","challenge","Financial ratios","https://www.savemyexams.com/a-level/business/aqa/23/revision-notes/7-analysing-the-strategic-position-of-a-business/7-2-assessing-the-internal-position-of-a-business/financial-ratios/",null],
  ["business","challenge","Operations strategy","https://www.savemyexams.com/a-level/business/aqa/26/revision-notes/managing-operations/operations-objectives/operations-and-competitiveness/","https://www.savemyexams.com/a-level/business/cie/23/topic-questions/operations-management/operations-strategy/exam-questions/"],
  ["economics","standard","Supply and demand","https://www.savemyexams.com/igcse/economics/edexcel/17/revision-notes/the-market-system/demand-supply-and-market-equilibrium/supply/","https://www.savemyexams.com/igcse/economics/edexcel/17/topic-questions/the-market-system/demand-supply-and-market-equilibrium/exam-questions/"],
  ["economics","standard","Opportunity cost","https://www.savemyexams.com/igcse/economics/edexcel/17/revision-notes/the-market-system/the-economic-problem/opportunity-cost/",null],
  ["economics","standard","Inflation","https://www.savemyexams.com/igcse/economics/cie/25/revision-notes/4-government-and-the-macroeconomy/4-7-inflation/measuring-inflation/",null],
  ["economics","standard","Market failure","https://www.savemyexams.com/igcse/economics/edexcel/17/revision-notes/the-market-system/the-mixed-economy/inefficient-resource-allocation-and-market-failure/",null],
  ["economics","challenge","Price elasticity of demand","https://www.savemyexams.com/a-level/economics/aqa/17/revision-notes/individuals-firms-markets-and-market-failure/3-price-determination-in-competitive-markets/price-elasticity-of-demand-ped/",null],
  ["economics","challenge","Aggregate demand","https://www.savemyexams.com/a-level/economics/aqa/17/revision-notes/the-national-and-international-economy/10-how-the-macroeconomy-works/aggregate-demand-ad/",null],
  ["economics","challenge","Market structures","https://www.savemyexams.com/a-level/economics/aqa/17/revision-notes/individuals-firms-markets-and-market-failure/5-perfect-and-imperfectly-competitive-markets-and-monopolies/market-structures/","https://www.savemyexams.com/a-level/economics/edexcel/a/17/topic-questions/3-business-behaviour-and-the-labour-market/3-4-market-structures/exam-questions/"],
  ["economics","challenge","Government intervention","https://www.savemyexams.com/a-level/economics/aqa/17/revision-notes/individuals-firms-markets-and-market-failure/8-the-market-mechanism-market-failure-and-government-intervention/government-intervention-an-introduction/","https://www.savemyexams.com/a-level/economics/edexcel/a/17/topic-questions/1-introduction-to-markets-market-failure/1-4-government-intervention/exam-questions/"],
  ["psychology","standard","Memory models","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/memory/theories-of-memory/the-multi-store-model-of-memory/",null],
  ["psychology","standard","Development and cognition","https://www.savemyexams.com/gcse/psychology/aqa/19/revision-notes/development/piagets-stage-theory-and-the-development-of-intelligence/piagets-four-stages-of-development/","https://www.savemyexams.com/gcse/psychology/ocr/17/topic-questions/development/theories-of-cognitive-development/exam-questions/"],
  ["psychology","standard","Psychological research methods","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/research-methods/hypotheses-variables-and-research-procedures/research-procedures/",null],
  ["psychology","standard","Social influence","https://www.savemyexams.com/gcse/psychology/ocr/17/revision-notes/social-influence/theories-of-social-influence-situational-factors/the-effect-of-situational-factors-on-conformity/","https://www.savemyexams.com/gcse/psychology/ocr/17/topic-questions/social-influence/key-concepts-of-social-influence/exam-questions/"],
  ["psychology","challenge","Memory in psychology","https://www.savemyexams.com/a-level/psychology/aqa/25/revision-notes/memory/multi-store-model-of-memory/multi-store-model-of-memory-msm/","https://www.savemyexams.com/a-level/psychology/aqa/25/topic-questions/memory/multi-store-model-of-memory/exam-questions/"],
  ["psychology","challenge","Approaches in psychology","https://www.savemyexams.com/a-level/psychology/aqa/25/revision-notes/approaches-in-psychology/comparison-of-approaches/comparison-of-approaches/","https://www.savemyexams.com/a-level/psychology/aqa/25/topic-questions/approaches-in-psychology/the-cognitive-approach-/exam-questions/"],
  ["psychology","challenge","Research methods in psychology","https://cdn.savemyexams.com/pdfs/ZMWGrX6kQ2DrPdZp.pdf#page=2","https://www.savemyexams.com/a-level/psychology/aqa/25/topic-questions/research-methods/experiments-types-and-design-/exam-questions/"],
  ["psychology","challenge","Attachment","https://www.savemyexams.com/a-level/psychology/aqa/25/revision-notes/attachment/explanations-of-attachment-/bowlbys-monotropic-theory/","https://www.savemyexams.com/a-level/psychology/aqa/25/topic-questions/attachment/explanations-of-attachment-/exam-questions/"],
  ["sociology","standard","Socialisation","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/revision-notes/key-concepts-and-processes-of-cultural-transmission/acquisition-of-identity/the-process-of-socialisation/",null],
  ["sociology","standard","Families and households","https://www.savemyexams.com/gcse/sociology/aqa/17/revision-notes/families/changing-relationships-within-families/changes-in-family-structures/","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/topic-questions/families/theories-on-the-role-of-the-family/exam-questions/"],
  ["sociology","standard","Education and society","https://www.savemyexams.com/gcse/sociology/aqa/17/revision-notes/education/factors-affecting-educational-achievement-social-class/social-class-and-education-school-factors/",null],
  ["sociology","standard","Crime and deviance","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/revision-notes/crime-and-deviance/social-construction-of-crime-and-deviance/social-construction-of-crime-and-deviance/","https://www.savemyexams.com/gcse/sociology/wjec-eduqas/17/topic-questions/crime-and-deviance/explanations-of-crime-and-deviance/exam-questions/"],
  ["sociology","challenge","Sociological perspectives","https://www.savemyexams.com/a-level/sociology/aqa/15/revision-notes/core-themes-and-perspectives-in-sociology/core-perspectives-in-sociology/functionalism/",null],
  ["sociology","challenge","Research methods in sociology","https://www.savemyexams.com/a-level/sociology/aqa/15/revision-notes/theory-and-methods/sociological-methods-and-research-design/research-design/","https://www.savemyexams.com/a-level/sociology/aqa/15/topic-questions/theory-and-methods/sociological-methods-and-research-design/exam-questions/"],
  ["sociology","challenge","Social stratification","https://www.savemyexams.com/a-level/sociology/aqa/15/revision-notes/core-themes-and-perspectives-in-sociology/core-themes-in-sociology/stratification/","https://www.savemyexams.com/a-level/sociology/aqa/15/topic-questions/education/factors-affecting-educational-achievement-social-class/exam-questions/"],
  ["sociology","challenge","Education and inequality","https://www.savemyexams.com/a-level/sociology/aqa/15/revision-notes/education/educational-policies-and-the-structure-of-britains-education-system/policies-on-class-gender-and-ethnicity/","https://www.savemyexams.com/a-level/sociology/aqa/15/topic-questions/education/educational-policies-and-the-structure-of-britains-education-system/exam-questions/"],
  ["religious-studies","standard","Arguments about existence","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/10-the-existence-of-god-and-revelation/arguments-for-the-existence-of-god/the-first-cause-argument/","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/topic-questions/10-the-existence-of-god-and-revelation/arguments-for-the-existence-of-god/exam-questions/"],
  ["religious-studies","standard","Religious responses to suffering","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/12-crime-and-punishment/12-3-religion-and-suffering/12-3-1-religious-attitudes-to-suffering-and-causing-suffering-to-others/",null],
  ["religious-studies","standard","Ethical perspectives","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/3-buddhism/3-4-buddhism-key-practices-ethics/3-4-2-buddhism-the-five-moral-precepts-and-six-perfections/",null],
  ["religious-studies","standard","Worship and community","https://www.savemyexams.com/gcse/religious-studies/aqa/a/18/revision-notes/1-christianity/1-4-christianity-key-practices-worship-and-festivals/1-4-1-christian-worship-and-prayer/",null],
  ["religious-studies","challenge","Philosophy of religion","https://philosophyalevel.com/ocr-religious-studies-revision-notes/philosophy-of-religion/",null],
  ["religious-studies","challenge","Ethical theories","https://philosophyalevel.com/aqa-philosophy-revision-notes/ethical-theories/",null],
  ["religious-studies","challenge","Religious language","https://philosophyalevel.com/aqa-philosophy-revision-notes/religious-language/",null],
  ["religious-studies","challenge","Religion and society","https://simplestudy.com/gb/a-level/ocr/religious-studies/revision-notes/developments-in-christian-thought/the-challenge-of-secularism/the-rise-of-secularism-and-secularisation",null],
];
function board(url) {
  if (url.includes("aqa.org.uk") || url.includes("/aqa/") || url.includes("/aqa-philosophy")
      || url.includes("cdn.savemyexams.com")) return "AQA";
  if (url.includes("/ocr/")) return "OCR";
  if (url.includes("/edexcel/") || url.includes("physicsandmathstutor.com")) return "Edexcel";
  if (url.includes("/cie/")) return "Cambridge";
  if (url.includes("/wjec-eduqas/")) return "WJEC Eduqas";
  return "OCR";
}
function resource(url, type, title, levelHint, scopeHint) {
  const provider = url.includes("savemyexams.com") ? "Save My Exams" : url.includes("aqa.org.uk") ? "AQA"
    : url.includes("physicsandmathstutor.com") ? "Physics & Maths Tutor"
    : url.includes("philosophyalevel.com") ? "Philosophy A Level" : "SimpleStudy";
  const access = ["Save My Exams", "Philosophy A Level", "SimpleStudy"].includes(provider) ? "Access may be limited" : "Free";
  return { url, type, title, provider, board: board(url), access, ...(levelHint ? { levelHint } : {}), ...(scopeHint ? { scopeHint } : {}) };
}
function noteTitle(url, topic) {
  if (url.endsWith("/") && url.includes("/revision-notes/")) {
    const slug = url.split("/").at(-2).replace(/^\d+(?:-\d+)*-/, "").replace(/-/g, " ");
    return `Revision notes · ${slug[0].toUpperCase()}${slug.slice(1)}`;
  }
  return `Revision notes · ${topic}`;
}
function questionTitle(url) {
  const slug = url.split("/").at(-3).replace(/^\d+(?:-\d+)*-/, "").replace(/-/g, " ");
  return `Topic questions · ${slug}`;
}
export const SOCIAL_SUBJECT_RESOURCES = rows.map(([subject, level, topic, notes, questions]) => {
  const foundation = level === "foundation";
  const hint = foundation ? "GCSE extension" : undefined;
  const paper = papers[subject][level === "challenge" ? 1 : 0];
  const resources = [];
  if (notes) resources.push(resource(notes, "Revision notes", noteTitle(notes, topic), hint, "Related topic"));
  if (questions) resources.push(resource(questions, "Practice questions", questionTitle(questions), hint, "Related topic"));
  else resources.push(resource(paper, "Practice questions", "Full question paper", hint, "Whole paper · check the questions for this topic"));
  return { subject: subject.replace("-", "_"), level, topic, resources };
});
