// Specific resource pages and PDFs. Oak lessons include an assessment exit quiz.
const oakQuiz = (title, url, scopeHint) => ({
  provider: "Oak National Academy", type: "Practice questions (lesson quiz)", title, url,
  board: "KS3", access: "Free lesson resources", ...(scopeHint ? { scopeHint } : {}),
});

export const EXTRA_CHEMISTRY_PHYSICS_RESOURCES = [
  {
    subject: "chemistry", level: "foundation", topic: "Neutralisation reactions",
    resources: [oakQuiz("Chemical reactions: neutralisation",
      "https://www.thenational.academy/teachers/programmes/science-secondary-ks3/units/acids-and-bases/lessons/chemical-reactions-neutralisation")],
  },
  {
    subject: "chemistry", level: "foundation", topic: "Physical and chemical changes",
    resources: [oakQuiz("Characteristics of chemical reactions",
      "https://www.thenational.academy/teachers/programmes/science-secondary-ks3/units/understanding-chemical-reactions/lessons/characteristics-of-chemical-reactions",
      "Includes physical and chemical changes")],
  },
  {
    subject: "chemistry", level: "foundation", topic: "Air and combustion",
    resources: [
      oakQuiz("Chemical reactions: combustion",
        "https://www.thenational.academy/teachers/programmes/science-secondary-ks3/units/understanding-chemical-reactions/lessons/chemical-reactions-combustion",
        "Combustion subtopic"),
      oakQuiz("Gases in the atmosphere",
        "https://www.thenational.academy/teachers/programmes/science-secondary-ks3/units/carbon-cycle-and-climate-change/lessons/gases-in-the-atmosphere",
        "Air composition subtopic"),
    ],
  },
  {
    subject: "physics", level: "foundation", topic: "Gravity",
    resources: [oakQuiz("Gravity",
      "https://www.thenational.academy/teachers/programmes/science-secondary-ks3/units/solar-system-and-beyond/lessons/gravity")],
  },
  {
    subject: "physics", level: "standard", topic: "Electromagnetism",
    resources: [{
      provider: "Physics & Maths Tutor", type: "Revision notes (PDF)",
      title: "Magnetism and Electromagnetism: Summary Notes",
      url: "https://pmt.physicsandmathstutor.com/download/Physics/GCSE/Notes/AQA/7-Magnetism-and-Electromagnetism/Summary%20Notes.pdf",
      board: "AQA GCSE Physics", access: "Check provider access",
    }],
  },
  {
    subject: "physics", level: "challenge", topic: "Electromagnetism",
    resources: [{
      provider: "Physics & Maths Tutor", type: "Revision notes (PDF)",
      title: "Fields and Their Consequences: Magnetic Fields",
      url: "https://pmt.physicsandmathstutor.com/download/Physics/A-level/Notes/AQA/07-Fields/Detailed%20Notes%20-%20Section%2007%20Fields%20and%20their%20Consequences%20-%20AQA%20Physics%20A-level.pdf#page=17",
      board: "AQA A level Physics", access: "Check provider access", scopeHint: "Magnetic fields subtopic",
    }],
  },
];
