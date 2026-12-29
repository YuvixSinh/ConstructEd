import { extraReferenceNotes } from "./reference-notes-extra.js";
import { socialReferenceNotes } from "./reference-notes-social.js";
import { languageReferenceNotes } from "./reference-notes-languages.js";

// Original reference notes. These are separate from a learner's taught ideas.
const notes = [
  {
    topic: "Fractions", subject: "maths", level: "standard",
    source: "https://www.gov.uk/government/publications/gcse-mathematics-subject-content-and-assessment-objectives",
    sections: [
      { title: "Parts and equivalent fractions", points: [
        "The denominator is the number of equal parts in one whole. The numerator counts how many of those parts are taken.",
        "Multiply or divide the numerator and denominator by the same non-zero number to make an equivalent fraction."
      ] },
      { title: "Calculating with fractions", points: [
        "To add or subtract fractions, first write them with a common denominator. Then add or subtract the numerators and simplify.",
        "To multiply fractions, multiply the numerators and multiply the denominators. To divide by a non-zero fraction, multiply by its reciprocal."
      ] }
    ],
    example: { question: "Calculate 2/3 + 1/4.", steps: [
      "Use 12 as the common denominator. Write 2/3 as 8/12 and 1/4 as 3/12.",
      "Add the numerators to get 11/12. The fraction is already in simplest form."
    ] },
    mistake: "Adding the denominators changes the size of the parts. Use a common denominator first."
  },
  {
    topic: "Linear equations", subject: "maths", level: "standard",
    source: "https://www.gov.uk/government/publications/gcse-mathematics-subject-content-and-assessment-objectives",
    sections: [
      { title: "Keep both sides equal", points: [
        "A solution makes the two sides of an equation equal. Apply the same operation to both sides to keep the equation balanced.",
        "Collect like terms and use inverse operations to isolate the unknown. If you divide, the divisor must be non-zero."
      ] },
      { title: "Check the solution", points: [
        "Substitute the value into the original equation and evaluate both sides.",
        "For brackets, distribute the factor to every term inside before collecting like terms."
      ] }
    ],
    example: { question: "Solve 3(x + 2) = 2x + 11.", steps: [
      "Expand the bracket to get 3x + 6 = 2x + 11.",
      "Subtract 2x and then 6 from both sides to get x = 5.",
      "Check in the original equation. Both sides equal 21."
    ] },
    mistake: "Changing only one side breaks the equality. Apply each operation to both sides."
  },
  {
    topic: "Differentiation", subject: "maths", level: "challenge",
    source: "https://www.aqa.org.uk/subjects/mathematics/a-level/mathematics-7357/specification/subject-content/g-differentiation",
    sections: [
      { title: "Gradients and the power rule", points: [
        "The derivative gives the gradient of the tangent at a point. For x to a power n, the power rule gives n times x to the power n − 1.",
        "Differentiate a sum term by term. A constant has derivative zero."
      ] },
      { title: "Stationary points", points: [
        "At a stationary point the derivative is zero. Solve f′(x) = 0, then substitute into f(x) to find the coordinates.",
        "Where the second derivative is positive at a stationary point, the point is a local minimum. Where it is negative, it is a local maximum. A zero second derivative needs further investigation."
      ] }
    ],
    example: { question: "Find and classify the stationary point of f(x) = x² − 6x + 5.", steps: [
      "Differentiate to get f′(x) = 2x − 6. Set this equal to zero to obtain x = 3.",
      "Substitute x = 3 into f(x) to get −4. The point is (3, −4).",
      "The second derivative is 2, which is positive, so the point is a local minimum."
    ] },
    mistake: "The derivative gives a gradient. Use the original function to find the y-coordinate."
  },
  ...extraReferenceNotes,
  ...socialReferenceNotes,
  ...languageReferenceNotes,
];

export function referenceNotes(selection = {}) {
  const topic = String(selection.topic || "").trim().toLowerCase().replace(/\s+/g, " ");
  const matches = notes.filter((entry) => entry.level === selection.level && entry.topic.toLowerCase() === topic);
  const exact = matches.find((entry) => entry.subject === selection.subject);
  if (exact) return exact;
  if (selection.subject === "science") {
    const sciences = matches.filter((entry) => ["biology", "chemistry", "physics"].includes(entry.subject));
    if (sciences.length === 1) return sciences[0];
  }
  return null;
}

export function createReferenceNotes(selection) {
  const entry = referenceNotes(selection);
  if (!entry) return null;
  const el = (tag, text, cls = "") => {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };
  const section = el("section", "", "revision-section reference-notes");
  section.append(el("h2", "Get It? reference notes"),
    el("p", "Original study notes and a worked example. Compare these with your own taught ideas.", "small"));
  for (const group of entry.sections) {
    section.append(el("h3", group.title));
    const list = el("ul", "", "revision-points");
    for (const point of group.points) list.append(el("li", point));
    section.append(list);
  }
  const example = el("details", "", "reference-example");
  example.append(el("summary", "Worked example"), el("p", entry.example.question));
  const steps = el("ol");
  for (const step of entry.example.steps) steps.append(el("li", step));
  example.append(steps);
  const source = el("a", "Curriculum scope reference");
  source.href = entry.source; source.target = "_blank"; source.rel = "noopener noreferrer";
  section.append(example, el("p", `Common mistake · ${entry.mistake}`, "small"), source);
  return section;
}
