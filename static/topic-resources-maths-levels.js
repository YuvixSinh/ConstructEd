// Individual provider lessons and PDFs. Scope labels identify partial coverage.
const oakBase = "https://www.thenational.academy/teachers/programmes/maths-secondary-ks3/units/";
const lesson = (topic, title, path, scopeHint) => ({
  subject: "maths", level: "foundation", topic,
  resources: [{ provider: "Oak National Academy", type: "Lesson and practice", title, board: "KS3",
    access: "Free lesson and exit quiz", url: oakBase + path, ...(scopeHint ? { scopeHint } : {}) }],
});
const pmt = (type, title, path) => ({ provider: "Physics & Maths Tutor", type, title,
  board: "Edexcel A level", access: "Free PDF", url: "https://pmt.physicsandmathstutor.com/download/Maths/A-level/" + path });

export const MATHS_LEVEL_RESOURCES = [
  lesson("Fractions", "Simplifying fractions", "comparing-and-ordering-fractions-and-decimals-positive-and-negative/lessons/simplifying-fractions", "Related subtopic · Simplifying fractions"),
  lesson("Integers", "Checking understanding of negative numbers in context", "arithmetic-procedures-with-integers-and-decimals/lessons/checking-and-securing-understanding-of-negative-numbers-in-context", "Related subtopic · Negative numbers"),
  lesson("Decimals", "Place value in decimals", "place-value/lessons/place-value-in-decimals", "Related subtopic · Decimal place value"),
  lesson("Percentages", "Securing understanding of percentages", "understanding-multiplicative-relationships-percentages-and-proportionality/lessons/securing-understanding-of-percentages"),
  lesson("Ratio and proportion", "Dividing a quantity into a given ratio", "understanding-multiplicative-relationships-fractions-and-ratio/lessons/dividing-a-quantity-into-a-given-ratio", "Related subtopic · Sharing in a ratio"),
  lesson("Powers and roots", "Powers and roots using a calculator", "properties-of-number-factors-multiples-squares-and-cubes/lessons/powers-and-roots-using-a-calculator"),
  lesson("Algebra", "Simplifying by collecting like terms", "expressions-and-equations/lessons/simplifying-by-collecting-like-terms", "Related subtopic · Collecting like terms"),
  lesson("Trigonometry", "Using the cosine ratio", "trigonometry/lessons/using-the-cosine-ratio", "Related subtopic · Cosine ratio"),
  lesson("Probability", "The probability scale", "probability-theoretical-probabilities/lessons/the-probability-scale", "Related subtopic · Probability scale"),
  lesson("Geometry", "Checking understanding of similar triangles", "trigonometry/lessons/checking-and-securing-understanding-of-similar-triangles", "Related subtopic · Similar triangles"),
  lesson("Transformations", "Introduction to reflections", "transformations/lessons/introduction-to-reflections", "Related subtopic · Reflections"),
  lesson("Area and perimeter", "Area of a triangle", "perimeter-and-area/lessons/area-of-a-triangle", "Related subtopic · Triangle area"),
  lesson("Volume and surface area", "Surface area of cuboids", "perimeter-area-and-volume/lessons/surface-area-of-cuboids", "Related subtopic · Cuboid surface area"),
  lesson("Coordinates", "Checking understanding of plotting coordinates", "plotting-coordinates/lessons/checking-understanding-of-plotting-coordinates"),
  { subject: "maths", level: "challenge", topic: "Vectors", resources: [
    pmt("Revision notes", "Vectors cheat sheet", "Pure/Vectors-1/Cheat-Sheets-Edexcel/Ch.11%20Vectors.pdf"),
    pmt("Practice questions", "Vectors Year 1 question paper", "Pure/Vectors-1/Edexcel-Set-C/QP/Vectors%20QP.pdf"),
  ] },
  { subject: "maths", level: "challenge", topic: "Probability", resources: [
    pmt("Revision notes", "Probability cheat sheet", "Statistics/Probability-1/Cheat-Sheets-Edexcel/Ch.5%20Probability.pdf"),
    pmt("Practice questions", "Probability Year 1 question paper", "Statistics/Probability-1/Edexcel-Set-C/QP/Probability%20QP.pdf"),
  ] },
];
