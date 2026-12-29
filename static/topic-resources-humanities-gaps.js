// Curated 29 December 2026. Board-specific pages may cover only part of a topic.
// GCSE and A-level examples are labelled by board. Recap links are labelled below.
import { GCSE_TOPIC_RESOURCES } from "./topic-resources-gcse.js";
import { EXTRA_TOPIC_RESOURCES } from "./topic-resources-extra.js";

const sources = {
  gg2928: {"note":{"title":"Coastal Slumping and Mass Movement","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/3-physical-landscapes-in-the-uk/3-2-coastal-landscapes-in-the-uk/3-2-1-coastal-processes/","board":"AQA"},"questions":{"title":"Coastal Landscapes in the UK","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/3-physical-landscapes-in-the-uk/3-2-coastal-landscapes-in-the-uk/exam-questions/","board":"AQA"}},
  weather: {"note":{"title":"2.4 Weather","url":"https://cdn.savemyexams.com/pdfs/N_VSVDP3GJD86BAi.pdf#page=3","board":""},"questions":{"title":"Weather, Paper 2","url":"https://www.savemyexams.com/igcse/geography/cie/20/topic-questions/2-the-natural-environment/2-4-weather/paper-2/","board":"Cambridge"}},
  pop: {"note":{"title":"Population Density of the UK","url":"https://www.savemyexams.com/gcse/geography/edexcel/a/18/revision-notes/4-changing-cities/4-1-urbanisation/4-1-2-urbanisation-in-the-uk/","board":"Edexcel"},"questions":{"title":" Urbanisation","url":"https://www.savemyexams.com/gcse/geography/edexcel/a/18/topic-questions/4-changing-cities/4-1-urbanisation/exam-questions/","board":"Edexcel"}},
  migration: {"note":{"title":"Causes of Migration","url":"https://www.savemyexams.com/igcse/geography/cie/25/revision-notes/changing-populations/causes-and-impacts-of-international-migration/causes-of-migration/","board":"Cambridge"},"questions":{"title":"Causes & Impacts of International Migration","url":"https://www.savemyexams.com/igcse/geography/cie/25/topic-questions/changing-populations/causes-and-impacts-of-international-migration/exam-questions/","board":"Cambridge"}},
  development: {"note":{"title":"Indicators of development","url":"https://www.savemyexams.com/igcse/geography/cie/25/revision-notes/development/measuring-development/indicators-of-development/","board":"Cambridge"},"questions":{"title":"Measuring Development","url":"https://www.savemyexams.com/igcse/geography/cie/25/topic-questions/development/measuring-development/exam-questions/","board":"Cambridge"}},
  biomes: {"note":{"title":"Biome Distribution IGCSE Geography","url":"https://www.savemyexams.com/igcse/geography/edexcel/19/revision-notes/5-rural-environments/5-1-the-worlds-biomes/5-1-1-distribution-and-characteristic-of-biomes/","board":"Edexcel"},"questions":{"title":"The World's Biomes","url":"https://www.savemyexams.com/igcse/geography/edexcel/19/topic-questions/5-rural-environments/5-1-the-worlds-biomes/exam-questions/","board":"Edexcel"}},
  water: {"note":{"title":"Hydrological Cycle Geography IGCSE","url":"https://www.savemyexams.com/igcse/geography/edexcel/19/revision-notes/1-river-environments/1-1-the-water-cycle-and-drainage-basin-system/1-1-1-the-hydrological-cycle/","board":"Edexcel"},"questions":{"title":"The Water Cycle & Drainage Basin System","url":"https://www.savemyexams.com/igcse/geography/edexcel/19/topic-questions/1-river-environments/1-1-the-water-cycle-and-drainage-basin-system/exam-questions/","board":"Edexcel"}},
  gg2890: {"note":{"title":"Resource management challenge Geography","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/6-the-challenge-of-resource-management/6-1-the-challenge-of-resource-management/6-1-1-resource-management/","board":"AQA"},"questions":{"title":"The Challenge of Resource Management","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/6-the-challenge-of-resource-management/6-1-the-challenge-of-resource-management/exam-questions/","board":"AQA"}},
  gg2969: {"note":{"title":"GCSE geography fieldwork questions","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/8-fieldwork/8-1-fieldwork/8-1-1-fieldwork-questions/","board":"AQA"},"questions":{"title":"Fieldwork","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/8-fieldwork/8-1-fieldwork/exam-questions/","board":"AQA"}},
  gg2970: {"note":{"title":"Environmental quality surveys GCSE Geography","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/8-fieldwork/8-1-fieldwork/8-1-2-data-collection/","board":"AQA"}},
  gg2895: {"note":{"title":"Factors affecting hazard risk GCSE Geography","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/1-the-challenge-of-natural-hazards/1-1-natural-hazards/1-1-1-natural-hazards/","board":"AQA"},"questions":{"title":"Natural Hazards","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/1-the-challenge-of-natural-hazards/1-1-natural-hazards/exam-questions/","board":"AQA"}},
  gg2898: {"note":{"title":"Manage Hazards","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/1-the-challenge-of-natural-hazards/1-2-tectonic-hazards/1-2-3-management-of-tectonic-hazards/","board":"AQA"},"questions":{"title":"Tectonic Hazards","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/1-the-challenge-of-natural-hazards/1-2-tectonic-hazards/exam-questions/","board":"AQA"}},
  gg2904: {"note":{"title":"Climate change cause & effect GCSE Geography","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/1-the-challenge-of-natural-hazards/1-4-climate-change/1-4-1-climate-change-causes-and-effects/","board":"AQA"},"questions":{"title":"Climate Change","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/1-the-challenge-of-natural-hazards/1-4-climate-change/exam-questions/","board":"AQA"}},
  urban: {"note":{"title":"Urban Strategies","url":"https://www.savemyexams.com/gcse/geography/edexcel/b/18/revision-notes/5-the-uks-evolving-human-landscape/5-2-dynamic-uk-cities/5-2-4-urban-strategies/","board":"Edexcel"},"questions":{"title":"Dynamic UK Cities","url":"https://www.savemyexams.com/gcse/geography/edexcel/b/18/topic-questions/5-the-uks-evolving-human-landscape/5-2-dynamic-uk-cities/exam-questions/","board":"Edexcel"}},
  gg2948: {"note":{"title":"Economic Causes Of Uneven Development GCSE Geography ","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/5-the-changing-economic-world/5-1-the-changing-economic-world/5-1-1-global-variations-in-economic-development/","board":"AQA"},"questions":{"title":"The Changing Economic World","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/5-the-changing-economic-world/5-1-the-changing-economic-world/exam-questions/","board":"AQA"}},
  gg2915: {"note":{"title":"Value of tropical rainforests AQA Geography","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/2-the-living-world/2-2-tropical-rainforests/2-2-4-management-of-tropical-rainforests/","board":"AQA"},"questions":{"title":"Tropical Rainforests","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/2-the-living-world/2-2-tropical-rainforests/exam-questions/","board":"AQA"}},
  gg2935: {"note":{"title":"Glacial Landforms: Troughs & Corries","url":"https://www.savemyexams.com/gcse/geography/aqa/18/revision-notes/3-physical-landscapes-in-the-uk/3-4-glacial-landscapes-in-the-uk/3-4-2-glacial-landforms/","board":"AQA"},"questions":{"title":"Glacial Landscapes in the UK","url":"https://www.savemyexams.com/gcse/geography/aqa/18/topic-questions/3-physical-landscapes-in-the-uk/3-4-glacial-landscapes-in-the-uk/exam-questions/","board":"AQA"}},
  ag2964: {"note":{"title":"Hazards Geographical Context Geography","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/5-hazards/5-1-the-concept-of-hazards/5-1-1-hazards-in-geographical-context/","board":"AQA"},"questions":{"title":"The Concept of Hazards","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/5-hazards/5-1-the-concept-of-hazards/exam-questions/","board":"AQA"}},
  ag2965: {"note":{"title":"Hazard Response","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/5-hazards/5-1-the-concept-of-hazards/5-1-2-human-responses-to-hazards/","board":"AQA"}},
  ag2910: {"note":{"title":"Water and Carbon Cycles","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/1-water-and-carbon-cycles/1-3-water-carbon-and-life-on-earth/1-3-2-water-carbon-and-climate-change/","board":"AQA"},"questions":{"title":"Water, Carbon & Life on Earth","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/1-water-and-carbon-cycles/1-3-water-carbon-and-life-on-earth/exam-questions/","board":"AQA"}},
  regeneration: {"note":{"title":"Urban Regeneration","url":"https://www.savemyexams.com/a-level/geography/edexcel/18/revision-notes/5-regenerating-places/5-2-regeneration/5-2-3-need-for-regeneration/","board":"Edexcel"},"questions":{"title":"Regeneration","url":"https://www.savemyexams.com/a-level/geography/edexcel/18/topic-questions/5-regenerating-places/5-2-regeneration/exam-questions/","board":"Edexcel"}},
  econ: {"note":{"title":"GNI","url":"https://www.savemyexams.com/a-level/geography/edexcel/18/revision-notes/4-globalisation/4-3-consequences-of-globalisation/4-3-1-changes-in-development/","board":"Edexcel"},"questions":{"title":"Consequences of Globalisation","url":"https://www.savemyexams.com/a-level/geography/edexcel/18/topic-questions/4-globalisation/4-3-consequences-of-globalisation/exam-questions/","board":"Edexcel"}},
  eco: {"note":{"title":"Ecosystems","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/6-ecosystems-under-stress/6-2-ecosystems-and-processes/6-2-1-nature-of-ecosystems/","board":"AQA"},"questions":{"title":"Ecosystems & Processes","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/6-ecosystems-under-stress/6-2-ecosystems-and-processes/exam-questions/","board":"AQA"}},
  ag2996: {"note":{"title":"What Are Biomes?","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/6-ecosystems-under-stress/6-3-biomes/6-3-1-nature-of-biomes/","board":"AQA"},"questions":{"title":"Biomes","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/6-ecosystems-under-stress/6-3-biomes/exam-questions/","board":"AQA"}},
  ag2952: {"note":{"title":"Glacial Landscapes","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/4-glacial-systems-and-landscapes/4-4-glaciated-landscape-development/4-4-1-glacial-landscapes/","board":"AQA"},"questions":{"title":"Glaciated Landscape Development","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/4-glacial-systems-and-landscapes/4-4-glaciated-landscape-development/exam-questions/","board":"AQA"}},
  ag2945: {"note":{"title":"Glacial Systems","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/4-glacial-systems-and-landscapes/4-1-glaciers-as-natural-systems/4-1-1-glacial-systems/","board":"AQA"},"questions":{"title":"Glaciers as Natural Systems","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/4-glacial-systems-and-landscapes/4-1-glaciers-as-natural-systems/exam-questions/","board":"AQA"}},
  ag2899: {"note":{"title":"Global Water Cycle","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/1-water-and-carbon-cycles/1-1-the-water-cycle/1-1-2-the-global-water-cycle/","board":"AQA"},"questions":{"title":"The Water Cycle","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/1-water-and-carbon-cycles/1-1-the-water-cycle/exam-questions/","board":"AQA"}},
  ag2904: {"note":{"title":"Carbon Cycle","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/1-water-and-carbon-cycles/1-2-the-carbon-cycle/1-2-1-carbon-cycle-stores/","board":"AQA"},"questions":{"title":"The Carbon Cycle","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/1-water-and-carbon-cycles/1-2-the-carbon-cycle/exam-questions/","board":"AQA"}},
  places: {"note":{"title":"Dynamics of Change","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/8-changing-places/8-2-relationships-and-connections/8-2-1-dynamics-of-change/","board":"AQA"},"questions":{"title":"Relationships & Connections","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/8-changing-places/8-2-relationships-and-connections/exam-questions/","board":"AQA"}},
  ag2933: {"note":{"title":"Coastal Systems","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/3-coastal-systems-and-landscapes/3-1-coasts-as-natural-systems/3-1-1-coasts-as-a-system/","board":"AQA"},"questions":{"title":"Coasts as Natural Systems","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/3-coastal-systems-and-landscapes/3-1-coasts-as-natural-systems/exam-questions/","board":"AQA"}},
  gis: {"note":{"title":"Geospatial Data","url":"https://www.savemyexams.com/a-level/geography/aqa/18/revision-notes/8-changing-places/8-4-quantitative-and-qualitative-skills/8-4-1-using-geospatial-data/","board":"AQA"},"questions":{"title":"Quantitative & Qualitative skills","url":"https://www.savemyexams.com/a-level/geography/aqa/18/topic-questions/8-changing-places/8-4-quantitative-and-qualitative-skills/exam-questions/","board":"AQA"}},
  gh2547: {"note":{"title":"What is the Feudal System?","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-power-the-people-c1170-present/challenging-the-feudal-system/what-is-the-feudal-system/","board":"AQA"}},
  gh2595: {"note":{"title":"King John","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-power-the-people-c1170-present/challenging-the-feudal-system/king-john/","board":"AQA"}},
  virginia: {"note":{"title":"Attempted Colonisation of Virginia","url":"https://www.savemyexams.com/gcse/history/edexcel/24/british-depth-study-paper-2-booklet-b/revision-notes/early-elizabethan-england-1558-88/elizabethan-society-1558-1588/attempted-colonisation-of-virginia/","board":"Edexcel"}},
  ww2: {"note":{"title":"Britain Declares War on Germany - AQA History Revision Notes","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-wider-world-depth-study/revision-notes/conflict-tension-the-inter-war-years-1918-1939/origins-outbreak-second-world-war/why-britain-france-declare-war-germany/","board":"AQA"}},
  gh2587: {"note":{"title":"The Impact of World War Two on Surgery","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-health-the-people-c1000-present/modern-medicine/the-impact-of-world-war-two-on-surgery/","board":"AQA"}},
  crusades: {"questions":{"title":"The Crusades, c1095–1204 · 2021 paper","url":"https://pmt.physicsandmathstutor.com/download/History/A-level/Past-Papers/Edexcel/Paper-1/June%202021%20QP%20-%20Paper%201A%20Edexcel%20History%20A-level.pdf#page=2","board":"Edexcel A level"}},
  interpretations: {"note":{"title":"The 8 Mark \"How Convincing is the Interpretation About\" Question: Elizabethan England (Q1)","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-british-depth-study/revision-notes/elizabethan-england-c1568-1603/exam-skills-elizabethan-england-c1568-1603/bc-elizabethan-england-q1-how-convincing-question/","board":"AQA GCSE"},"questions":{"title":"How convincing is the interpretation? Elizabethan England","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-british-depth-study/topic-questions/elizabethan-england-c1568-1603/exam-skills-elizabethan-england-c1568-1603/exam-questions-how-convincing-is-the-interpretation-about-q1/","board":"AQA GCSE"}},
  sourceEval: {"note":{"title":"Methods & Evidence in History","url":"https://www.savemyexams.com/dp/core/ib/theory-of-knowledge/20/revision-notes/areas-of-knowledge/history/methods-and-evidence-in-history/","board":""}},
  gh2594: {"note":{"title":"The 16 Mark \"Factors\" Question: Power & the People (Q4)","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-power-the-people-c1170-present/exams-skills-britain-power-the-people/ab-britain-power-the-people-q4-factors-question/","board":"AQA"}},
  ah2585: {"note":{"title":"Elizabeth I: Society, Change & Rebellion","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1c-the-tudors-england-1485-1603/the-triumph-of-elizabeth-1563-1603/elizabeth-i-society---continuity-change-and-rebellion/","board":"AQA"}},
  gh2592: {"note":{"title":"The 8 Mark \"Explain the Significance\" Question: Power & the People (Q2)","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-power-the-people-c1170-present/exams-skills-britain-power-the-people/ab-britain-power-the-people-q2-explain-the-significance-question/","board":"AQA"}},
  gh2591: {"note":{"title":"The 8 Mark \"How Useful\" Question: Power & the People (Q1)","url":"https://www.savemyexams.com/gcse/history/aqa/16/aqa-thematic-study/revision-notes/britain-power-the-people-c1170-present/exams-skills-britain-power-the-people/ab-britain-power-the-people-q1-how-useful-question/","board":"AQA"}},
  ah2604: {"note":{"title":"Social Class in Tsarist Russia to 1894","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/autocracy-reform-and-revolution-russia-1855-1894/social-developments-and-class-structure-in-tsarist-russia-to-1894/","board":"AQA"}},
  ah2578: {"note":{"title":"Elizabeth I: Early Economic & Social Change","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1c-the-tudors-england-1485-1603/instability-and-consolidation-the-mid-tudor-crisis-1547-1563/elizabeth-i-early-economic-social-and-religious-developments/","board":"AQA"}},
  ah2602: {"note":{"title":"Tsarist Industrialisation to 1892","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/autocracy-reform-and-revolution-russia-1855-1894/economic-development-under-the-tsars-industrialisation-to-1892/","board":"AQA"}},
  ah2552: {"note":{"title":"Henry VII Economic Development – AQA","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1c-the-tudors-england-1485-1603/consolidation-of-the-tudor-dynasty-henry-vii-1485-1509/henry-vii-economic-development/","board":"AQA"}},
  ah2614: {"note":{"title":"The February/March Revolution, 1917","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/the-collapse-of-autocracy-russia-1894-1917/the-februarymarch-revolution-1917-the-fall-of-the-tsar/","board":"AQA"}},
  ah2567: {"note":{"title":"Edward VI: Government, Somerset & Northumberland","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1c-the-tudors-england-1485-1603/instability-and-consolidation-the-mid-tudor-crisis-1547-1563/edward-vi-government-somerset-and-northumberland/","board":"AQA"}},
  ah2617: {"note":{"title":"Lenin's One-Party State, 1917–1924","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/the-emergence-of-communist-dictatorship-1917-1941/lenins-government-building-the-one-party-state-1917-1924/","board":"AQA"}},
  ah2566: {"note":{"title":"Henry VIII's Religion & the Henrician Reformation","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1c-the-tudors-england-1485-1603/consolidation-of-the-tudor-dynasty-henry-viii-1509--1547/henry-viii-religion-and-the-henrician-reformation/","board":"AQA"}},
  ah2605: {"note":{"title":"Russian Orthodox Church to 1894","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/autocracy-reform-and-revolution-russia-1855-1894/the-russian-orthodox-church-and-cultural-developments-to-1894/","board":"AQA"}},
  ah2628: {"note":{"title":"Soviet Attacks on Religion","url":"https://www.savemyexams.com/a-level/history/aqa/15/component-1-breadth-study/revision-notes/1h-tsarist-and-communist-russia-1855-1964/the-emergence-of-communist-dictatorship-1917-1941/soviet-attacks-on-religion-communism-vs-the-church/","board":"AQA"}},
};

const selections = [
  ["geography","standard","Coastal processes",["gg2928"],false],
  ["geography","foundation","Coastal processes",["gg2928"],true],
  ["geography","standard","Weather and climate",["weather"],false],
  ["geography","foundation","Weather and climate",["weather"],true],
  ["geography","standard","Population distribution",["pop"],false],
  ["geography","foundation","Population distribution",["pop"],true],
  ["geography","standard","Migration",["migration"],false],
  ["geography","foundation","Migration",["migration"],true],
  ["geography","standard","Development",["development"],false],
  ["geography","foundation","Development",["development"],true],
  ["geography","standard","Biomes",["biomes"],false],
  ["geography","foundation","Biomes",["biomes"],true],
  ["geography","standard","Water cycle",["water"],false],
  ["geography","foundation","Water cycle",["water"],true],
  ["geography","standard","Resource management",["gg2890"],false],
  ["geography","foundation","Resource management",["gg2890"],true],
  ["geography","standard","Geographical fieldwork",["gg2969","gg2970"],false],
  ["geography","foundation","Geographical fieldwork",["gg2969","gg2970"],true],
  ["geography","standard","Hazard management",["gg2895","gg2898"],false],
  ["geography","standard","Climate change",["gg2904"],false],
  ["geography","standard","Urban regeneration",["urban"],false],
  ["geography","standard","Economic development",["gg2948"],false],
  ["geography","standard","Ecosystem management",["gg2915"],false],
  ["geography","standard","Glacial landscapes",["gg2935"],false],
  ["geography","challenge","Hazard management",["ag2964","ag2965"],false],
  ["geography","challenge","Climate change",["ag2910"],false],
  ["geography","challenge","Urban regeneration",["regeneration"],false],
  ["geography","challenge","Economic development",["econ"],false],
  ["geography","challenge","Ecosystem management",["eco","ag2996"],false],
  ["geography","challenge","Glacial landscapes",["ag2952","ag2945"],false],
  ["geography","challenge","Water and carbon cycles",["ag2899","ag2904"],false],
  ["geography","challenge","Changing places",["places"],false],
  ["geography","challenge","Landscape systems",["ag2933","ag2945"],false],
  ["geography","challenge","Hazards and resilience",["ag2964","ag2965"],false],
  ["geography","challenge","Geographical information systems",["gis"],false],
  ["geography","challenge","Coastal systems",["ag2933"],false],
  ["geography","challenge","Glacial systems",["ag2945"],false],
  ["history","standard","Medieval England",["gh2547","gh2595"],false],
  ["history","foundation","Medieval England",["gh2547","gh2595"],true],
  ["history","standard","British Empire",["virginia"],false],
  ["history","foundation","British Empire",["virginia"],true],
  ["history","standard","Second World War",["ww2","gh2587"],false],
  ["history","foundation","Second World War",["ww2","gh2587"],true],
  ["history","foundation","The Crusades",["crusades"],true],
  ["history","standard","The Crusades",["crusades"],true],
  ["history","foundation","Historical interpretations",["interpretations"],true],
  ["history","standard","Historical interpretations",["interpretations"],false],
  ["history","challenge","Historical interpretations",["interpretations","sourceEval"],true],
  ["history","standard","Historical causation",["gh2594"],false],
  ["history","challenge","Historical causation",["gh2594"],false],
  ["history","standard","Change and continuity",["ah2585"],false],
  ["history","challenge","Change and continuity",["ah2585"],false],
  ["history","standard","Historical significance",["gh2592"],false],
  ["history","challenge","Historical significance",["gh2592"],false],
  ["history","standard","Historical enquiry",["sourceEval","gh2591"],false],
  ["history","challenge","Historical enquiry",["sourceEval","gh2591"],false],
  ["history","standard","Political and social history",["ah2604","ah2578"],false],
  ["history","challenge","Political and social history",["ah2604","ah2578"],false],
  ["history","challenge","Historical arguments",["gh2594"],true],
  ["history","challenge","Historiography",["sourceEval","interpretations"],true],
  ["history","challenge","Historical evidence evaluation",["sourceEval","gh2591"],true],
  ["history","challenge","Economic history",["ah2602","ah2552"],false],
  ["history","challenge","Revolutions",["ah2614"],false],
  ["history","challenge","Government and authority",["ah2567","ah2617"],false],
  ["history","challenge","Religion and society",["ah2566","ah2605","ah2628"],false],
  ["history","challenge","Historical causation and consequence",["ah2614","gh2594"],false],
];

function qualification(id, item) {
  if (id === "sourceEval") return "IB Theory of Knowledge";
  if (id === "weather") return "IGCSE";
  if (id === "crusades") return "A level";
  if (item.url.includes("/a-level/")) return "A level";
  if (item.url.includes("/igcse/")) return "IGCSE";
  if (item.url.includes("/gcse/")) return "GCSE";
  return "";
}

const curated = selections.filter(([subject, level, topic]) =>
  !(subject === "geography" && level === "standard" && ["Development", "Climate change"].includes(topic))
).map(([subject, level, topic, ids, recap]) => ({
  subject, level, topic,
  resources: ids.flatMap((id) => {
    const source = sources[id];
    const worked = source.note && /\/exam[s-]*skills-/.test(source.note.url);
    return [[source.note, worked ? "Worked question" : "Revision notes"], [source.questions, "Practice questions"]]
      .filter(([item]) => item)
      .map(([item, type]) => {
        const course = qualification(id, item);
        const board = id === "weather" ? "Cambridge IGCSE"
          : [item.board, item.board && /GCSE|IGCSE|A level|IB/.test(item.board) ? "" : course].filter(Boolean).join(" ");
        const hint = id === "sourceEval" ? "Cross-course example"
          : course === "A level" && level !== "challenge" ? "A level extension"
          : ["GCSE", "IGCSE"].includes(course) && level !== "standard" ? `${course} recap`
          : course === "IGCSE" ? "IGCSE example" : recap ? "Related example" : "";
        return { ...item, board, provider: id === "crusades" ? "Physics & Maths Tutor" : "Save My Exams",
          type, ...(hint ? { levelHint: hint } : {}), access: "Access may be limited" };
      });
  }),
}));

// Reuse the exact GCSE topic resources as clearly labelled KS3 recaps.
const recapTopics = {
  history: ["Historical sources", "Norman Conquest", "Tudor England", "English Civil Wars",
    "Industrial Revolution", "First World War", "Holocaust", "Cold War", "Civil rights movements"],
  geography: ["River processes", "River landforms", "Coastal landforms", "Plate tectonics", "Urban growth", "Map skills"],
};
const recaps = Object.entries(recapTopics).flatMap(([subject, topics]) => topics.flatMap((topic) => {
  const matches = [...GCSE_TOPIC_RESOURCES, ...EXTRA_TOPIC_RESOURCES]
    .filter((entry) => entry.subject === subject && entry.level === "standard" && entry.topic === topic);
  const resources = matches.flatMap((entry) => entry.resources.map((resource) => ({ ...resource, levelHint: "GCSE recap" })));
  return resources.length ? [{ subject, level: "foundation", topic, resources }] : [];
}));

export const HUMANITIES_GAP_TOPIC_RESOURCES = [
  ...curated, ...recaps,
  { subject: "history", level: "challenge", topic: "Historical sources", resources: [
    { ...sources.sourceEval.note, provider: "Save My Exams", board: "IB Theory of Knowledge", type: "Revision notes", levelHint: "Cross-course example", access: "Access may be limited" },
    { ...sources.gh2591.note, provider: "Save My Exams", board: "AQA GCSE", type: "Worked question", levelHint: "GCSE recap", access: "Access may be limited" },
  ] },
  { subject: "geography", level: "challenge", topic: "Independent geographical investigation", resources:
    curated.find((entry) => entry.subject === "geography" && entry.level === "standard" && entry.topic === "Geographical fieldwork")
      .resources.map((resource) => ({ ...resource, levelHint: "GCSE recap" })) },
];
