// Direct topic pages checked 29 December 2026. Board and scope are shown to learners.
const entry = (subject, level, topic, ...resources) => ({ subject, level, topic, resources });
const oak = (title, url, board, type, scopeHint) => ({
  title, url, board, type, scopeHint, provider: "Oak National Academy", access: "Free",
});
const guide = (title, url, provider, board, type, scopeHint) => ({
  title, url, provider, board, type, scopeHint,
  access: provider === "Save My Exams" ? "Subscription may be required" : "Free",
});

const crusadeLesson = "https://www.thenational.academy/teachers/programmes/history-secondary-ks3/units/the-crusades-did-europeans-go-on-crusade-to-capture-the-holy-land/lessons/the-causes-of-the-first-crusade";

export const EXTRA_HISTORY_GEOGRAPHY_RESOURCES = [
  entry("history", "foundation", "The Crusades",
    oak("The causes of the First Crusade", crusadeLesson, "England KS3", "Lesson", "First Crusade")),
  entry("history", "standard", "The Crusades",
    guide("The First Crusade, c.1070–1100: teacher guide",
      "https://www.ocr.org.uk/Images/403140-the-first-crusade-c.1070-1100-teachers-guide.pdf",
      "OCR", "GCSE History B", "Study guide", "First Crusade"),
    { ...oak("The causes of the First Crusade", crusadeLesson, "England KS3", "Lesson", "First Crusade"),
      levelHint: "KS3 recap" }),
  entry("history", "challenge", "Historical coursework",
    guide("Historical investigation: example question titles and moderator comments",
      "https://filestore.aqa.org.uk/resources/history/AQA-70423-NEA-MARKING.PDF#page=4",
      "AQA", "A level", "Practice questions (investigation titles)", "Plan and evaluate example NEA titles")),
  entry("geography", "foundation", "Map skills",
    oak("Four and six figure grid references: exit quiz",
      "https://www.thenational.academy/teachers/programmes/geography-secondary-ks3/units/geography-what-makes-a-geographer/lessons/four-and-six-figure-grid-references",
      "England KS3", "Practice questions (quiz)", "OS grid references"),
    oak("Scale and distance on OS maps: exit quiz",
      "https://www.thenational.academy/teachers/programmes/geography-secondary-ks3/units/geography-what-makes-a-geographer/lessons/scale-and-distance-on-os-maps",
      "England KS3", "Practice questions (quiz)", "Map scale and distance")),
  entry("geography", "standard", "Map skills",
    oak("Using OS maps to locate places: exit quiz",
      "https://www.thenational.academy/teachers/programmes/geography-secondary-ks4-aqa/units/geographical-skills/lessons/using-os-maps-to-locate-places",
      "AQA GCSE", "Practice questions (quiz)", "OS maps and grid references")),
  entry("geography", "challenge", "Carbon cycle",
    guide("Carbon Cycle Stores",
      "https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/1-water-and-carbon-cycles/1-2-the-carbon-cycle/1-2-1-carbon-cycle-stores/",
      "Save My Exams", "AQA A level", "Revision notes", "Carbon stores and transfers"),
    guide("Carbon Cycle",
      "https://www.savemyexams.com/a-level/geography/edexcel/18/revision-notes/8-the-carbon-cycle-and-energy-insecurity/8-1-carbon-cycle/8-1-1-carbon-cycle/",
      "Save My Exams", "Edexcel A level", "Revision notes", "Carbon stores and fluxes")),
  entry("geography", "challenge", "Global systems",
    guide("Interdependence",
      "https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/7-global-systems-and-governance/7-2-global-systems/7-2-1-interdependence/",
      "Save My Exams", "AQA A level", "Revision notes", "Forms of global interdependence"),
    guide("Unequal Flows",
      "https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/7-global-systems-and-governance/7-2-global-systems/7-2-2-unequal-flows/",
      "Save My Exams", "AQA A level", "Revision notes", "Unequal flows within global systems")),
];
