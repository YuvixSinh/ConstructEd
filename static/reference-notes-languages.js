const curriculum = "https://www.gov.uk/government/publications/national-curriculum-in-england-languages-progammes-of-study/national-curriculum-in-england-languages-progammes-of-study";
const gcse = "https://www.gov.uk/government/publications/gcse-french-german-and-spanish-subject-content";
const aqa = (language, code) => `https://www.aqa.org.uk/subjects/${language}/a-level/${language}-${code}/specification/subject-content/grammar`;
const note = (subject, level, topic, source, sections, question, steps, mistake) => ({
  subject, level, topic, source, sections: sections.map(([title, ...points]) => ({ title, points })),
  example: { question, steps }, mistake,
});

export const languageReferenceNotes = [
  note("french", "foundation", "Present tense of regular verbs", curriculum, [
    ["Regular -er verbs", "Remove -er from the infinitive. Add -e, -es, -e, -ons, -ez or -ent for je, tu, il/elle, nous, vous or ils/elles respectively.", "The ending agrees with the subject. In writing, several endings sound alike but are spelled differently."],
  ], "Write ‘we speak’ using parler.", ["Remove -er from parler to get parl-.", "Nous takes -ons, giving nous parlons."], "Keep the written -ent for ils and elles even though it is normally silent."),
  note("french", "standard", "Past tense narration", gcse, [
    ["Passé composé with avoir", "Use the present tense of avoir followed by a past participle to describe a completed past action.", "For regular -er verbs, replace -er with -é. Regular -ir and -re examples include fini and vendu."],
    ["Time and agreement", "A time phrase such as hier can establish when an action happened. Some verbs use être and need a different agreement pattern."],
  ], "Write ‘Yesterday we played’ using jouer.", ["Use nous avons for the auxiliary avoir.", "The participle of jouer is joué. The sentence is Hier, nous avons joué."], "Do not use the infinitive after avons. Use the past participle."),
  note("french", "challenge", "Subjunctive triggers", aqa("french", "7652"), [
    ["Necessity and possibility", "Expressions such as il faut que and il est possible que commonly introduce the present subjunctive. The verb in the subordinate clause agrees with its own subject.", "Common forms include soit from être, ait from avoir and fasse from faire. Many regular forms resemble the present indicative."],
    ["Concessions", "Bien que introduces a concession and normally takes the subjunctive. With an impersonal necessity followed directly by an infinitive, no que clause is needed."],
  ], "Complete Il faut que nous ___ prêts (être).", ["Il faut que expresses necessity and introduces a separate clause.", "The nous form of être in the present subjunctive is soyons: Il faut que nous soyons prêts."], "Do not assume every que requires the subjunctive. The introducing expression matters."),
  note("spanish", "foundation", "Present tense of regular verbs", curriculum, [
    ["Regular endings", "For -ar verbs use -o, -as, -a, -amos, -áis, -an. For -er verbs use -o, -es, -e, -emos, -éis, -en. For -ir verbs use -o, -es, -e, -imos, -ís, -en.", "The order is yo, tú, él/ella/usted, nosotros, vosotros, ellos/ellas/ustedes. The subject pronoun is often omitted when clear."],
  ], "Write ‘we speak’ using hablar.", ["Remove -ar to get habl-.", "Nosotros takes -amos, giving hablamos."], "Do not use -amos for every verb. Check the infinitive ending."),
  note("spanish", "standard", "Past tense narration", gcse, [
    ["Completed actions", "The preterite commonly describes completed past actions. Regular -ar endings are -é, -aste, -ó, -amos, -asteis, -aron.", "Regular -er and -ir endings are -í, -iste, -ió, -imos, -isteis, -ieron. Some common verbs are irregular."],
    ["Time markers", "Ayer and el sábado pasado can place an event in the past. Use context to distinguish a completed event from an ongoing or habitual past action."],
  ], "Write ‘Yesterday she ate’ using comer.", ["The stem is com-. The third-person singular preterite ending is -ió.", "Ayer comió means ‘Yesterday she or he ate’."], "Keep the written accent in comió. Como without an accent can be present tense."),
  note("spanish", "challenge", "Subjunctive triggers", aqa("spanish", "7692"), [
    ["Desire and necessity", "A change of subject after expressions such as quiero que or es necesario que often requires the subjunctive in the subordinate clause.", "For many present subjunctive forms, take the present yo form, remove -o and add opposite-vowel endings. Hablar gives hable; comer gives coma."],
    ["Other triggers", "Doubt and emotional reactions can also introduce the subjunctive. Some verbs, including ser and estar, have irregular forms such as sea and esté."],
  ], "Complete Quiero que ella ___ español (hablar).", ["Quiero que expresses a wish about a different subject.", "Use the third-person singular present subjunctive hable: Quiero que ella hable español."], "When the same subject performs both actions, querer commonly takes an infinitive instead."),
  note("german", "foundation", "Present tense of regular verbs", curriculum, [
    ["Weak verbs", "Remove -en from a regular infinitive such as machen. Common present endings are -e, -st, -t, -en, -t, -en for ich, du, er/sie/es, wir, ihr, sie/Sie.", "Some stems need an extra vowel in certain forms, as in du arbeitest."],
  ], "Write ‘we make’ using machen.", ["The stem of machen is mach-.", "Wir takes -en, giving wir machen."], "Use -st for many du forms and -t for many er/sie/es forms."),
  note("german", "standard", "Past tense narration", gcse, [
    ["The Perfekt", "The conversational past often uses a present-tense form of haben or sein plus a past participle. Many verbs take haben; some movement and change-of-state verbs take sein.", "Regular participles often use ge- plus the stem plus -t, as in gemacht. Other verbs have different participle patterns."],
    ["Word order", "In a simple main clause, the finite auxiliary occupies the second position and the participle normally comes at the end."],
  ], "Write ‘Yesterday we played’ using spielen.", ["Spielen takes haben and its participle is gespielt.", "With gestern first, use Gestern haben wir gespielt."], "Do not put the participle in the second position of an ordinary main clause."),
  note("german", "challenge", "Subordinate clause word order", aqa("german", "7662"), [
    ["Subordinating conjunctions", "Conjunctions such as weil, dass and obwohl introduce subordinate clauses. In a typical subordinate clause the finite verb comes at the end.", "A comma separates the main and subordinate clauses. In a perfect-tense subordinate clause, the finite auxiliary normally follows the participle."],
    ["Clause order", "If the subordinate clause comes first, the finite verb of the following main clause comes immediately after the comma."],
  ], "Join ‘Ich bleibe zu Hause’ and ‘ich bin krank’ with weil.", ["Weil introduces the reason clause.", "Move bin to the end of that clause: Ich bleibe zu Hause, weil ich krank bin."], "Weil is different from coordinating denn, which does not send the finite verb to the end."),
];
