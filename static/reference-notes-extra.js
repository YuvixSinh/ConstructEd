import { scopeSources } from "./reference-scope-sources.js";

// Original concise notes. Each entry is keyed to the same scope as its check.
function note(subject, level, topic, heading, points, question, steps, mistake) {
  return { subject, level, topic, source: scopeSources[[subject, level, topic].join("|")],
    sections: [{ title: heading, points }], example: { question, steps }, mistake };
}

export const extraReferenceNotes = [
  note("biology", "foundation", "Photosynthesis", "How plants make sugars", [
    "Green plants use light energy to make glucose from carbon dioxide and water. Oxygen is released.",
    "Chlorophyll in chloroplasts absorbs light.",
    "A shortage of light, water or carbon dioxide can limit photosynthesis."
  ], "A plant has water and carbon dioxide but is in darkness. Why is photosynthesis limited?", [
    "Photosynthesis needs energy from light.", "Without light, the plant cannot sustain photosynthesis."
  ], "Plants also respire; photosynthesis and respiration are different processes."),
  note("biology", "standard", "Photosynthesis", "Rate and leaf structure", [
    "The balanced overall equation is 6CO₂ + 6H₂O → C₆H₁₂O₆ + 6O₂, with light energy absorbed.",
    "Light intensity, carbon dioxide concentration and temperature can limit the rate.",
    "Palisade cells contain chloroplasts. Stomata allow gas exchange and thin leaves shorten diffusion distances."
  ], "A rate rises with light intensity and then levels off. What could explain the plateau?", [
    "Light may have limited the rate at first.", "Another factor, such as carbon dioxide concentration, may now limit it."
  ], "A plateau alone does not identify which other factor is limiting."),
  note("biology", "challenge", "Photosynthesis", "Light reactions and carbon fixation", [
    "Light-dependent reactions in thylakoid membranes produce ATP and reduced NADP. Splitting water releases oxygen.",
    "In the stroma, RuBisCO catalyses carbon fixation with RuBP. ATP and reduced NADP support subsequent reactions in the Calvin cycle.",
    "RuBP is regenerated so fixation can continue. Photorespiration can reduce net carbon gain in C₃ plants."
  ], "Why can a shortage of light reduce carbon fixation even when CO₂ is available?", [
    "Light-dependent reactions supply ATP and reduced NADP.", "A reduced supply can limit the reactions that regenerate RuBP and produce triose phosphate."
  ], "The oxygen released in the light-dependent reactions comes from water."),
  note("chemistry", "foundation", "Chemical bonding", "Atoms, compounds and charge", [
    "A compound contains atoms of different elements chemically bonded together.",
    "An atom that loses an electron becomes a positive ion. Gaining an electron makes a negative ion.",
    "Covalent bonds involve shared pairs of electrons. Opposite electrical charges attract."
  ], "What charge does an atom have after gaining one electron?", [
    "It has one more electron than before.", "If it started neutral, its charge is now −1."
  ], "A chemical bond is not the same as simply mixing two substances."),
  note("chemistry", "standard", "Chemical bonding", "Bonding and properties", [
    "Ionic bonding is electrostatic attraction between oppositely charged ions in a lattice.",
    "Covalent bonds contain shared electron pairs. Simple molecular substances often have low boiling points because intermolecular forces are relatively weak.",
    "Metals have mobile delocalised electrons. Ionic substances conduct when molten or dissolved if their ions can move."
  ], "Why does solid sodium chloride not conduct well while molten sodium chloride does?", [
    "In the solid lattice, ions cannot move freely.", "In the molten material, mobile ions carry charge."
  ], "Boiling a simple molecular substance usually overcomes intermolecular forces."),
  note("chemistry", "challenge", "Chemical bonding", "Shape, polarity and structure", [
    "Electron regions repel. Two bonding regions with no lone pairs on a central atom give a linear arrangement.",
    "A bond can be polar when bonded atoms have different electronegativities. Molecular polarity depends on the resultant of the bond dipoles.",
    "Giant covalent structures have networks of strong bonds. Graphite also has delocalised electrons within its layers."
  ], "Why is carbon dioxide non-polar despite having polar bonds?", [
    "The molecule is linear with two oppositely directed C–O bond dipoles.", "The equal dipoles cancel."
  ], "A molecule with polar bonds does not necessarily have a permanent dipole."),
  note("geography", "foundation", "Climate", "Weather and climate", [
    "Weather describes atmospheric conditions over a short period. Climate describes patterns over many years.",
    "Latitude, altitude and distance from the sea can influence temperature.",
    "Rain gauges measure rainfall, thermometers measure temperature and wind vanes show wind direction."
  ], "Why can a coastal town have a smaller annual temperature range than an inland town?", [
    "Water heats and cools more slowly than land.", "The sea can moderate temperatures near the coast."
  ], "One cold day does not establish a place's climate."),
  note("geography", "standard", "Climate", "Factors affecting local climate", [
    "Latitude, altitude, ocean currents and distance from the sea influence climate.",
    "Moist air rising over high ground can cool and condense. Descending air on the leeward side can create a rain shadow.",
    "Built surfaces can store heat and release it at night, contributing to the urban heat island effect."
  ], "Explain why a settlement on the leeward side of a hill may be drier.", [
    "Moist air rises and cools on the windward side, allowing condensation and rain.", "Air descending on the other side warms and becomes relatively drier."
  ], "A rain shadow depends on the prevailing wind direction."),
  note("geography", "challenge", "Climate", "Energy balance and evidence", [
    "The climate system gains energy when absorbed incoming energy exceeds outgoing energy over time.",
    "A feedback changes the effect of an initial change. Reduced ice cover can lower albedo and increase absorption.",
    "Climate proxies provide indirect evidence of past conditions. Calibration and comparison with other records help assess uncertainty."
  ], "How can loss of reflective ice amplify an initial warming?", [
    "Less ice exposes darker surfaces that absorb more sunlight.", "Extra absorbed energy can contribute to further warming and ice loss."
  ], "A positive feedback amplifies a change; the term does not mean the effect is beneficial."),
  note("maths", "foundation", "Fractions", "Equal parts", [
    "The denominator tells you how many equal parts make a whole. The numerator tells you how many parts are selected.",
    "Equivalent fractions name the same amount. Multiply or divide both numbers by the same non-zero number.",
    "For addition and subtraction, make the denominators equal before combining the numerators."
  ], "Calculate 1/2 + 1/4.", ["Write 1/2 as 2/4.", "Add the numerators to get 3/4."],
  "Adding the denominators changes the size of the parts."),
  note("maths", "foundation", "Algebra", "Letters and equations", [
    "A letter can represent an unknown number or a number that varies.",
    "Substitute a given value for the letter and follow the order of operations.",
    "To solve a simple equation, apply the same inverse operation to both sides."
  ], "Solve x + 4 = 9.", ["Subtract 4 from both sides.", "x = 5, and 5 + 4 = 9."],
  "Changing one side alone can break the equality."),
  note("maths", "foundation", "Percentages", "Percent means out of 100", [
    "Divide a percentage by 100 to write it as a decimal.",
    "Find a percentage of an amount by multiplying the amount by the decimal.",
    "For a decrease, subtract the percentage of the original amount."
  ], "Find 15% of £40.", ["10% is £4 and 5% is £2.", "Add them to get £6."],
  "A 20% decrease from £50 gives £40, not £30."),
  note("maths", "standard", "Ratio and proportion", "Sharing and scaling", [
    "A ratio compares quantities in the same units. Add the parts to find the number of equal shares.",
    "In direct proportion, the ratio of the two quantities stays constant.",
    "For inverse proportion, the product stays constant when the relationship is exactly inverse."
  ], "Share £45 in the ratio 2:3.", ["Five parts make £45, so one part is £9.", "The shares are £18 and £27."],
  "The first share of 2:3 is two fifths of the total."),
  note("maths", "standard", "Quadratic equations", "Roots and factors", [
    "A quadratic equation has a non-zero coefficient on x² and can be written with zero on one side.",
    "If a product is zero, at least one factor is zero.",
    "The quadratic formula can find roots when simple factorisation is difficult."
  ], "Solve x² − 5x + 6 = 0.", ["Factorise to (x − 2)(x − 3) = 0.", "The roots are x = 2 and x = 3."],
  "A squared term can produce two roots. Check both in the original equation."),
  note("maths", "standard", "Probability", "Chance and frequency", [
    "A probability lies between 0 and 1. For equally likely outcomes, divide favourable outcomes by all outcomes.",
    "For independent events, multiply their probabilities to find the probability that both happen.",
    "Relative frequency is the number of observed successes divided by the number of trials."
  ], "Find the probability of two heads in two fair independent coin tosses.", ["Each head has probability 1/2.", "Multiply 1/2 by 1/2 to get 1/4."],
  "Observed frequency can differ from theoretical probability in a small sample."),
  note("maths", "challenge", "Integration", "Antiderivatives", [
    "An indefinite integral represents a family of antiderivatives, so include a constant of integration.",
    "For n ≠ −1, integrate xⁿ by increasing the power to n + 1 and dividing by n + 1.",
    "A definite integral is the antiderivative at the upper limit minus its value at the lower limit."
  ], "Evaluate the integral of 2x from 1 to 3.", ["An antiderivative is x².", "Evaluate 3² − 1² = 8."],
  "A definite integral can be negative when the curve lies below the axis."),
  note("maths", "challenge", "Trigonometry", "Ratios and equations", [
    "On the unit circle, cosine is the horizontal coordinate and sine is the vertical coordinate.",
    "The identity sin²θ + cos²θ = 1 holds for every real angle.",
    "For an equation on an interval, check every relevant quadrant and the interval endpoints."
  ], "Solve sin θ = 1/2 for 0° ≤ θ ≤ 180°.", ["The reference angle is 30°.", "Sine is positive in both quadrants, giving 30° and 150°."],
  "One calculator result may omit another solution in the interval."),
  note("biology", "foundation", "Cell structure", "Plant and animal cells", [
    "The cell membrane controls movement of substances into and out of a cell.",
    "The nucleus contains most of the genetic material in a typical plant or animal cell.",
    "Green plant cells can contain chloroplasts. Plant cells also have a cell wall and usually a large permanent vacuole."
  ], "Which structure in a green leaf cell absorbs light?", ["Chlorophyll is found in chloroplasts.", "Chloroplasts absorb light for photosynthesis."],
  "Animal cells have a cell membrane but do not have a cell wall."),
  note("biology", "standard", "Cell structure", "Transport and specialisation", [
    "Diffusion is the net movement of particles down a concentration gradient.",
    "Osmosis is the net movement of water through a partially permeable membrane from higher to lower water potential.",
    "Active transport moves substances against a concentration gradient using energy."
  ], "A root cell takes up mineral ions against their concentration gradient. Which process is involved?", [
    "The ions move against the gradient.", "Active transport supplies the energy needed for that movement."
  ], "Osmosis describes water movement, not mineral-ion transport."),
  note("biology", "challenge", "Cell structure", "Membranes and transport", [
    "A phospholipid bilayer has hydrophilic heads facing water and hydrophobic tails facing inward.",
    "Channel and carrier proteins provide routes for substances that cross the bilayer poorly.",
    "Facilitated diffusion is passive. Active transport uses energy to move substances against their gradient."
  ], "Why does an ion often need a membrane protein to cross?", [
    "An ion is charged and the bilayer interior is hydrophobic.", "A suitable protein provides a route through the membrane."
  ], "Facilitated diffusion does not require a supply of ATP for movement down the gradient."),
  note("chemistry", "foundation", "Atomic structure", "Particles in atoms", [
    "An atom has a small nucleus containing protons and neutrons.",
    "Electrons occupy regions around the nucleus. Protons are positive, electrons negative and neutrons neutral.",
    "A neutral atom has the same number of protons and electrons."
  ], "An atom has 6 protons. How many electrons does it have if neutral?", ["A neutral atom has no overall charge.", "It has 6 electrons."],
  "The mass number counts protons and neutrons, not electrons."),
  note("chemistry", "standard", "Atomic structure", "Atomic and mass numbers", [
    "The atomic number is the number of protons. The mass number is protons plus neutrons.",
    "Isotopes of an element have the same proton number and different neutron numbers.",
    "An ion forms when an atom gains or loses electrons, changing its overall charge."
  ], "An atom has mass number 23 and atomic number 11. Find its neutron number.", [
    "The atom has 11 protons.", "Subtract 11 from 23 to get 12 neutrons."
  ], "Losing an electron changes charge without changing the atomic number."),
  note("chemistry", "challenge", "Atomic structure", "Orbitals and electron configurations", [
    "Electrons occupy orbitals with specific energies. Each orbital holds at most two electrons with opposite spins.",
    "Subshells contain different numbers of orbitals. An s subshell has one and a p subshell has three.",
    "Electron configurations fill lower-energy orbitals first, with exceptions that require individual consideration."
  ], "How many electrons can a full p subshell hold?", ["A p subshell has three orbitals.", "At two electrons per orbital, it holds six."],
  "A p subshell is not a single orbital."),
  note("physics", "foundation", "Energy", "Energy stores and transfers", [
    "Energy can be stored in ways including kinetic, thermal, chemical and gravitational stores.",
    "Energy can transfer between stores through pathways such as heating or mechanical work.",
    "Energy is conserved. A system may transfer energy to its surroundings."
  ], "What happens when a falling ball speeds up?", ["Its gravitational energy store decreases.", "Its kinetic energy store increases, with some transfer to the surroundings."],
  "Energy does not disappear when an object slows down."),
  note("physics", "standard", "Energy", "Calculating energy", [
    "Kinetic energy is E = ½mv², with mass in kilograms and speed in metres per second.",
    "Gravitational potential energy change near Earth is ΔE = mgΔh.",
    "Power is the rate of energy transfer, P = E/t."
  ], "Find the kinetic energy of a 2 kg object moving at 3 m/s.", ["Use E = ½ × 2 × 3².", "The result is 9 J."],
  "Speed is squared in the kinetic energy formula."),
  note("physics", "challenge", "Energy", "Work and conservation", [
    "Work done by a constant force is W = Fs cos θ, where θ is the angle between force and displacement.",
    "The net work done on an object equals its change in kinetic energy.",
    "Power is the rate of work done. For force parallel to velocity, instantaneous power is P = Fv."
  ], "A constant net force of 4 N acts along a 3 m displacement. Find the change in kinetic energy.", [
    "The force is parallel, so W = 4 × 3.", "The kinetic energy increases by 12 J."
  ], "Use the net force for the work–energy relation."),
  note("computing", "foundation", "Algorithms", "Instructions and decisions", [
    "An algorithm is a sequence of steps used to solve a problem.",
    "Sequence runs steps in order. Selection chooses a path based on a condition.",
    "A loop repeats instructions while a condition holds or for a set number of times."
  ], "Describe an algorithm to count even numbers in a list.", [
    "Start a count at zero and examine each number.", "Increase the count when the number is divisible by two."
  ], "A condition must be checked against the intended rule."),
  note("computing", "standard", "Algorithms", "Tracing and testing", [
    "Trace an algorithm by recording variable values as each instruction runs.",
    "A linear search examines items in order until it finds the target or reaches the end.",
    "A binary search repeatedly halves a sorted search interval."
  ], "Trace a linear search for 7 in [4, 7, 9].", ["Compare 7 with 4, then with 7.", "The second item matches."],
  "Binary search requires a sorted search space."),
  note("computing", "challenge", "Algorithms", "Efficiency and correctness", [
    "Time complexity describes how the number of operations grows with input size.",
    "A linear search has linear worst-case growth. Binary search has logarithmic worst-case growth on a sorted sequence.",
    "Test boundary cases as well as typical inputs when checking correctness."
  ], "Why does binary search need roughly one more comparison when a large sorted list doubles?", [
    "Each comparison halves the remaining interval.", "Doubling the initial interval adds about one halving."
  ], "A faster algorithm still needs to return the correct result."),
  note("english", "foundation", "Language analysis", "Words and effects", [
    "A simile compares using words such as like or as. A metaphor describes one thing in terms of another.",
    "Choose a short quotation and explain what a word suggests in its context.",
    "Different readers can have different responses. Support an interpretation with evidence."
  ], "What might the word ‘flickered’ suggest in ‘the lamp flickered’?", [
    "The verb suggests an unsteady light.", "In context it could create a sense of uncertainty."
  ], "Naming a technique alone does not explain its effect."),
  note("english", "standard", "Language analysis", "Evidence and interpretation", [
    "Analyse the particular words and structures in the passage before making a claim about their effect.",
    "A word can carry associations beyond its literal meaning. Check those associations against the surrounding text.",
    "Use a precise quotation and explain how it supports the interpretation."
  ], "How could ‘the empty station swallowed her footsteps’ create an atmosphere?", [
    "The verb ‘swallowed’ gives the station an active, almost human quality.", "It can suggest isolation or an unsettling silence."
  ], "Avoid claiming that every reader must feel the same emotion."),
  note("english", "challenge", "Language analysis", "Close reading", [
    "Connect patterns of diction, imagery and syntax to the passage's developing ideas.",
    "Consider how a word's possible associations interact with voice, genre and context.",
    "Test an interpretation against other details and acknowledge plausible alternatives."
  ], "Analyse the shift in ‘I waited. I waited. Then the door moved.’", [
    "The repeated short clauses prolong the wait.", "The final sentence introduces movement and changes the rhythm."
  ], "Context should support a reading of the text, not replace close analysis."),
  note("history", "foundation", "Historical sources", "Questions about sources", [
    "A primary source comes from the period being studied. A later account can be a secondary source for that period.",
    "Ask who made a source, when, why and for whom.",
    "Compare sources to see where their accounts agree or differ."
  ], "A diary was written during a strike. What can it tell us?", [
    "It can reveal what its writer experienced or believed.", "Compare it with other evidence before generalising about all workers."
  ], "A primary source can be mistaken or selective."),
  note("history", "standard", "Historical sources", "Usefulness and context", [
    "A source's usefulness depends on the historical question being asked.",
    "Consider content alongside provenance, including the creator's purpose and audience.",
    "Corroborate claims with other evidence and explain limitations using specifics."
  ], "How useful is a recruitment poster for studying official messages during a war?", [
    "Its wording and images reveal the message promoted to its audience.", "It cannot alone show how the audience responded."
  ], "Calling a source biased does not explain its usefulness for a particular question."),
  note("history", "challenge", "Historical sources", "Interrogating evidence", [
    "Distinguish a source's explicit claims from inferences drawn from its language and context.",
    "Evaluate provenance in relation to the claim being tested, including access to information and purpose.",
    "A source's silences can matter, but an absence needs contextual evidence before drawing conclusions."
  ], "A minister's report praises a policy. How would you test a claim about its effects?", [
    "Identify the report's audience and the minister's interest in the policy.", "Compare the claim with independent evidence about outcomes."
  ], "A source's purpose is evidence to consider, not proof that every claim is false."),
  note("geography", "foundation", "Rivers", "A river system", [
    "A river flows from its source towards its mouth. A tributary joins a larger river.",
    "Erosion removes material, transport moves it and deposition leaves it behind.",
    "A meander is a bend in a river channel."
  ], "What happens when a tributary reaches a larger river?", [
    "The smaller stream joins the main channel.", "The meeting point is called a confluence."
  ], "Deposition means material is left behind."),
  note("geography", "standard", "Rivers", "Erosion and deposition", [
    "Hydraulic action is the force of water acting on the channel. Abrasion occurs when carried material wears the bed or banks.",
    "Water often moves faster at the outside of a meander, where lateral erosion can occur.",
    "Slower flow on the inside of a bend can deposit sediment and build a slip-off slope."
  ], "Explain why the outside of a meander may erode.", [
    "Flow can be faster near the outside bank.", "The water and transported material can erode that bank."
  ], "A bend can experience erosion and deposition at the same time in different places."),
  note("geography", "challenge", "Rivers", "Catchment response", [
    "A storm hydrograph plots river discharge through time alongside rainfall.",
    "Lag time is the interval between peak rainfall and peak discharge.",
    "Antecedent soil moisture, slope, land cover and rainfall intensity can influence runoff and lag time."
  ], "Why might an urban catchment respond quickly to heavy rain?", [
    "Impermeable surfaces reduce infiltration.", "Drainage channels can move runoff quickly to the river."
  ], "Lag time varies between storms as well as between catchments."),
];
