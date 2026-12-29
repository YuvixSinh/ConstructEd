# Product review and validation plan

## Decision

Continue a small, measured pilot. There is evidence of spending on study tools and tutoring, and a direct competitor already offers teaching an AI student. There is no evidence yet that people will pay for Get It?, return regularly, or learn more with it. A broad paid launch is premature.

The initial hypothesis is that learners revising for a specific GCSE or A-level subject will value a short explanation and a persistent record of their own ideas. Begin with adults revising A-level material, including resit learners, so purchasing decisions can be observed directly. Test a separate parent and learner cohort before drawing conclusions about younger students. These are proposed segments, not validated customers.

## Evidence and limits

| Question | What is known | What remains unknown |
| --- | --- | --- |
| Do people use AI for study? | [HEPI’s 2026 survey](https://www.hepi.ac.uk/reports/student-generative-ai-survey-2026/) found 95% of 1,054 full-time UK undergraduates used AI in at least one way. | Undergraduates differ from the intended school-level users. The survey does not measure this workflow or payment. |
| Do families seek extra support? | [Sutton Trust](https://www.suttontrust.com/wp-content/uploads/2026/02/Private-Tutoring-2026.pdf) reports 29% of surveyed secondary pupils in England and Wales had received private tutoring at some point. | Tutoring is a different service. This figure cannot be used as the addressable market for this app. |
| Do people pay for study software? | [Chegg’s 2024 filing](https://www.sec.gov/Archives/edgar/data/1364954/000136495425000013/chgg-20241231.htm) reports 6.6 million subscribers across its services in 2024, down 14% year over year. | This is a multi-product business and cannot establish conversion for Get It?. |
| Is the method useful? | A [classroom testing meta-analysis](https://pubmed.ncbi.nlm.nih.gov/33683913/) covered 222 studies and 48,478 students, finding an average effect of g = 0.499. A [small teachable-agent study](https://arxiv.org/html/2412.15226) studied 41 university students and reported mixed outcomes. | Neither tested Get It?. The first examines testing practice broadly, and the second does not establish durable learning gains for this product. |
| Is the idea distinctive? | [TeachBack](https://tryteachback.app/help) advertises teaching AI students, follow-ups, scoring and paid upgrades. [ChatGPT Study Mode](https://openai.com/index/chatgpt-study-mode/) is an adjacent substitute. | Relative quality, retention and willingness to switch have not been measured. See [competitive research](market-competition.md). |
| Will customers pay? | Competitor list prices and adjacent subscription revenue show spending in the category. See [demand research](market-demand.md). | Get It? has no observed paid conversion, renewal or refund data in this review. Price and market size remain unknown. |

## Product and implementation review

| Area | Finding and action |
| --- | --- |
| Core experience | Explaining a topic can expose gaps, but asking for a 50-mark test before every lesson creates friction. Quick recall now starts without exam generation, asks the learner to recall independently, and shows recorded ideas for comparison. It has no verified score or leaderboard points. |
| Full assessment | The existing bot exam remains available for learners who want it. It generates and checks ten questions, and scores the bot’s supported answers. It measures the bot’s output, not the learner’s independent mastery. Model marking can be wrong. |
| Memory | One topic notebook persists across lessons. Notes now update locally as ideas change, keeping unaffected points and removing stale references. New notes initially use the recorded ideas, so they may need editing in the next explanation. They are not independently fact-checked. |
| Efficiency | Quick recall makes one combined model request per teaching turn. Full checks retain separate notebook and reply calls. Notes are read locally with no model request. Large teaching notebooks use a bounded relevant working set. Stored topic messages omit duplicate image data, while lesson history retains drawings. |
| Curriculum | The catalogue supports UK KS3, GCSE and A-level topics. It provides broad objectives, not a guarantee of exam-board alignment. Ask subject specialists to review priority topics before selling curriculum accuracy. |
| Identity and history | A browser-local profile preserves one bot. Clearing browser storage can lose access to that profile. Cross-device accounts and recovery are absent. Test whether this blocks repeat use before investing in accounts. |
| Operations | SQLite supports a single worker with persistent disk. PostgreSQL supports shared lesson coordination and estimated model usage, with a paid deployment blueprint and local multi-worker tests. Target-host capacity and real provider performance remain unverified. See [launch readiness](launch-readiness.md). |
| Accessibility | Text and drawing input, keyboard controls, reduced motion and graph text alternatives exist. Test with learners using assistive technology and on small screens. Automated tests cannot establish usability. |
| Distribution | No acquisition channel or customer interviews were supplied. Start with tutor-led recruitment and direct learner interviews. School purchasing and classroom workflows would require separate validation. |

## Unit economics

Google’s [Gemini pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite) lists standard paid-tier 3.5 Flash-Lite input at $0.30 and output including thinking at $2.50 per million tokens. Prices can change. The app records estimated usage and cost. Provider retries and other models may change the bill.

For an illustration only, suppose a quick lesson uses ten turns, each with 2,000 input and 500 output tokens including thinking. That is 20,000 input and 5,000 output tokens, or about $0.0185 in model charges at the rates above. Ten such lessons would cost about $0.185. These token counts are assumptions, not measurements. Full exams, retries, longer messages and drawings can increase cost. Hosting, payment fees, support, acquisition and taxes are excluded.

Measure actual per-lesson usage, latency and completion rates during the pilot. Record the median and 90th percentile cost by mode. Compare net receipts after fees with all variable costs before setting a price.

## Pilot design

1. Recruit 20 adult A-level learners who have an upcoming exam. Ask about their last revision session, current tools and actual spending. Record refusals and reasons.
2. Observe each learner using a current method and Get It? on comparable topics. Counterbalance the order where possible. Record time to first explanation, completion, confusion and whether they return unaided.
3. Offer an explicitly described paid pilot at a stated price, for example £4 for one month. Record the number offered, purchases, refunds and repeat use. The [operator reporting instructions](launch-readiness.md#data-operations) cover manual offer and payment recording. Do not count expressions of interest as sales.
4. Use independent, comparable topic questions immediately and after a week. Score without knowing which method was used where feasible. Report individual results and missing follow-ups. A small pilot cannot prove causal learning gains.
5. As an exploratory decision rule, look for at least five genuine purchases out of twenty offers and at least half of purchasers returning in week two. These are planning thresholds. If they are missed, interview non-buyers and revise the segment or stop expansion.

## Priorities after the pilot

- Compare the workflow with TeachBack and a free general-purpose study assistant on the same topic. Test whether saved evidence and quick recall provide a reason to return.
- Pasted course references and local excerpts are available. Test whether learners use them and whether they improve independent recall.
- If tutors are the buyer, test a tutor review workflow and explicit sharing with learner consent before building classroom management.
- Review cost and latency from actual usage before adding more model calls or paid tiers. Validate any learning claims with an appropriately designed study.
