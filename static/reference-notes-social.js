import { scopeSources } from "./reference-scope-sources.js";

// Original study notes. Foundation social sciences are introductory preparation.
function note(subject, level, topic, groups, question, steps, mistake) {
  return { subject, level, topic, source: scopeSources[[subject, level, topic].join("|")],
    sections: groups.map(([title, ...points]) => ({ title, points })),
    example: { question, steps }, mistake };
}
export const socialReferenceNotes = [
  note("business", "foundation", "Needs and wants", [
    ["Needs and wants", "A need is something necessary for well-being, such as safe drinking water. A want is something people would like beyond basic needs.",
      "A product can be a need in one context and a want in another. Explain the circumstances."],
    ["Choices and scarcity", "Money, time and materials are limited. Households and businesses must decide how to use them.",
      "An opportunity cost is the next best alternative given up when a choice is made."],
  ], "A pupil has £5 and can buy either lunch or a new notebook. How could they decide?", [
    "Identify the pupil's needs and what they already own.", "Compare the alternatives with the £5 budget and explain what is forgone."
  ], "A want is not necessarily unimportant. The distinction depends on context."),
  note("business", "standard", "Business ownership", [
    ["Ownership", "A sole trader owns the business individually. Partners share ownership under an agreement.",
      "A private limited company is a separate legal entity and cannot offer its shares to the general public."],
    ["Liability and decisions", "Sole traders generally have unlimited liability. Shareholders in a limited company generally have limited liability.",
      "Compare structures using control, finance, legal duties and financial risk."],
  ], "Two friends want to share skills and control. Why might they consider a partnership?", [
    "A partnership allows them to share responsibilities and bring different skills.", "They should agree how decisions, profits and liabilities will be handled."
  ], "Limited liability does not mean the company has no debts."),
  note("business", "challenge", "Investment appraisal", [
    ["Payback", "Simple payback measures how long net cash inflows take to recover the initial investment.",
      "With equal annual inflows, divide initial cost by annual net cash inflow. Uneven flows require cumulative totals."],
    ["Net present value", "NPV is discounted future net cash flows less the initial investment.",
      "Forecasts and the discount rate affect NPV. A positive value can support acceptance under the assumptions used."],
  ], "A project costs £75,000 and returns £25,000 net cash annually. Find simple payback.", [
    "Divide £75,000 by £25,000 per year.", "The payback period is 3 years. Consider later cash flows separately."
  ], "Simple payback ignores the time value of money and cash flows after recovery."),
  note("economics", "foundation", "Scarcity and choices", [
    ["Limited resources", "Scarcity means resources are limited relative to wants.",
      "Time, land and materials can have competing uses even when money is not involved."],
    ["Opportunity cost", "Choosing one option means giving up the next best alternative.",
      "Name the alternative and explain why it was the next best option."],
  ], "A council can use one plot for either a park or a library. What is the opportunity cost of the park if the library was next best?", [
    "Identify the chosen use as the park.", "The library is the next best use forgone."
  ], "Opportunity cost can be a benefit forgone rather than a cash payment."),
  note("economics", "standard", "Supply and demand", [
    ["Demand and supply", "Other things equal, quantity demanded usually falls as price rises and quantity supplied usually rises.",
      "A change in the good's own price causes movement along a curve. Other determinants can shift a curve."],
    ["Equilibrium", "Market equilibrium occurs where quantity supplied equals quantity demanded.",
      "At a price with excess demand, buyers want more than sellers offer. Excess supply is the reverse."],
  ], "At £6, buyers want 90 units and sellers offer 70. Find excess demand.", [
    "Subtract quantity supplied from quantity demanded.", "90 − 70 = 20 units of excess demand."
  ], "A price change alone does not shift the demand curve."),
  note("economics", "challenge", "Price elasticity of demand", [
    ["Calculating PED", "PED is the percentage change in quantity demanded divided by the percentage change in price.",
      "The sign is usually negative. Compare its absolute value with 1 to classify elasticity."],
    ["Revenue effects", "For a small price rise, elastic demand generally reduces total revenue and inelastic demand generally increases it.",
      "Availability of substitutes, time and the share of income spent can affect elasticity."],
  ], "Price rises 8% and quantity demanded falls 12%. Calculate PED.", [
    "Divide −12% by 8%.", "PED is −1.5, so demand is price elastic over this change."
  ], "Use percentage changes consistently. A negative sign alone does not mean demand is inelastic."),
  note("psychology", "foundation", "Memory basics", [
    ["Memory processes", "Encoding transforms information for memory, storage maintains it and retrieval accesses it.",
      "A cue can help bring an associated memory to mind."],
    ["Practising recall", "Try recalling an idea before checking the answer. Revisit it on later days.",
      "Memory can be incomplete or influenced by expectations."],
  ], "A learner closes a book and explains a new word. Which process are they practising?", [
    "The learner attempts to access stored information.", "This is retrieval. Checking afterwards can reveal gaps."
  ], "Remembering confidently does not guarantee an accurate memory."),
  note("psychology", "standard", "Memory models", [
    ["Multi-store model", "The model distinguishes sensory, short-term and long-term stores.",
      "Attention helps information enter short-term memory. Rehearsal is proposed to support transfer to long-term storage."],
    ["Evaluating models", "Working memory models describe several components of active processing.",
      "Different kinds of rehearsal and meaning can influence retention, which complicates a simple transfer account."],
  ], "A learner repeats a short number while writing it down. How might a multi-store account describe this?", [
    "Attention brings the number into short-term memory.", "Repetition is rehearsal, which can maintain the information temporarily."
  ], "A model is a simplified explanation. Its stores are not literal boxes in the brain."),
  note("psychology", "challenge", "Memory in psychology", [
    ["Working memory", "The phonological loop handles speech-based material and the visuospatial sketchpad handles visual and spatial material.",
      "The central executive coordinates attention. The episodic buffer helps integrate information from different sources."],
    ["Eyewitness memory", "Recall can be reconstructed using existing knowledge and information encountered later.",
      "When evaluating studies, consider task realism, controls and the limits of generalising to real witnesses."],
  ], "Why might reading words aloud interfere with remembering a spoken list?", [
    "Both tasks draw on speech-based processing.", "Competition for phonological resources can impair performance."
  ], "An influence on recall does not mean every witness will make the same error."),
  note("sociology", "foundation", "Social groups", [
    ["Groups and belonging", "A social group involves people who interact or share a social connection.",
      "A person can belong to several groups at once, such as a family, class and club."],
    ["Roles", "A role is a set of expectations associated with a social position.",
      "Expectations can vary between groups and change over time."],
  ], "A pupil is both a class member and a choir member. How might their roles differ?", [
    "In class the pupil may be expected to take turns speaking.", "In choir they may be expected to follow the conductor and sing with others."
  ], "People in the same group do not have to share every opinion."),
  note("sociology", "standard", "Socialisation", [
    ["Learning norms", "Socialisation involves learning social norms and values.",
      "Primary socialisation commonly occurs through early carers. Secondary socialisation occurs in settings such as schools and workplaces."],
    ["Agents and variation", "Peers and media can also communicate expectations and ideas.",
      "The influence of any agent varies with context, and people can question what they learn."],
  ], "A pupil learns to raise a hand before speaking in class. How does this illustrate socialisation?", [
    "The school communicates an expectation about turn-taking.", "Learning and applying that expectation illustrates secondary socialisation."
  ], "Socialisation continues beyond childhood."),
  note("sociology", "challenge", "Sociological perspectives", [
    ["Theoretical lenses", "Functionalist accounts often examine how institutions contribute to social order.",
      "Marxist accounts often focus on class and ownership. Feminist approaches examine gendered power and inequality."],
    ["Evaluation", "A perspective highlights particular mechanisms and assumptions.",
      "Compare explanations using relevant evidence and consider what each may overlook."],
  ], "How could functionalist and Marxist accounts approach education differently?", [
    "A functionalist might examine how schools transmit shared norms.", "A Marxist might examine how schooling can reproduce class inequalities."
  ], "Naming a perspective is only a starting point. Explain its reasoning and evaluate evidence."),
  note("religious_studies", "foundation", "Religious beliefs and practices", [
    ["Beliefs and practices", "A belief is an idea or conviction about meaning, reality or the sacred. A practice is an action people undertake.",
      "Beliefs may motivate practices such as prayer, worship or charitable giving."],
    ["Diversity", "Members of the same tradition can interpret teachings and practise in different ways.",
      "Describe whose perspective is being discussed and consider context."],
  ], "How could a belief about compassion influence a community's actions?", [
    "Identify compassion as the relevant belief or value.", "Explain how it might motivate helping neighbours or donating to a charity."
  ], "Avoid assuming every member of a tradition believes or practises identically."),
  note("religious_studies", "standard", "Arguments about existence", [
    ["Arguments", "Design arguments infer a designer from apparent order or purpose in the world.",
      "First cause arguments ask why a causal chain or the universe exists and propose a foundational cause."],
    ["Evaluation", "A critic can question whether an analogy supports the conclusion or whether a first cause needs further explanation.",
      "Present the argument fairly, examine an objection and give a reasoned judgement."],
  ], "How might natural selection challenge a biological design argument?", [
    "Identify the apparent adaptation that the design argument seeks to explain.", "Explain how selection offers a natural account of adaptation, then consider the scope of that objection."
  ], "An objection to one argument does not by itself settle every question about religious belief."),
  note("religious_studies", "challenge", "Philosophy of religion", [
    ["Problem of evil", "The logical problem asks whether certain claims about God and evil are consistent. The evidential problem asks how suffering bears on the likelihood of God's existence.",
      "A free-will defence addresses how moral evil could coexist with divine goodness."],
    ["Religious experience", "An experience may be interpreted as an encounter with the divine or sacred.",
      "Assess testimony, alternative explanations and limits on what an experience establishes."],
  ], "Distinguish moral evil from natural evil in an evaluation of a free-will defence.", [
    "Moral evil concerns harmful human actions. Natural evil concerns suffering from natural processes.", "Explain why an appeal to human freedom may address the former more directly."
  ], "Logical inconsistency and evidential weakness are different claims."),
];
