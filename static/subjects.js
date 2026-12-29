export const SUBJECT_NAMES = Object.freeze({
  maths: "Maths", science: "Science", biology: "Biology", chemistry: "Chemistry", physics: "Physics",
  computing: "Computing", english: "English", history: "History", geography: "Geography",
  business: "Business", economics: "Economics", psychology: "Psychology", sociology: "Sociology",
  religious_studies: "Religious studies", french: "French", spanish: "Spanish", german: "German", other: "Other",
});
export const SUBJECTS = Object.freeze(Object.keys(SUBJECT_NAMES));
export const subjectName = (subject) => SUBJECT_NAMES[subject] || "Other";
