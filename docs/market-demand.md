# Demand and willingness to pay

The optional in-app pilot survey records usefulness, intended reuse, a monthly UK-pound price range and the main obstacle. Run `python -m tools.feedback_report` for aggregate responses. The survey is self-selected, and price intentions cannot substitute for a real purchase decision. Record invitations, payments and refunds separately.

Research date 29 December 2026. Public evidence is about adjacent products and learning methods. No source below establishes demand or willingness to pay for Get It? itself.

## Evidence

- Pew surveyed 1,391 US teens in September–October 2024. 26% reported using ChatGPT for schoolwork, up from 13% in 2023. This measures past usage, not frequency, payment or preference for teaching a bot. [Pew survey](https://www.pewresearch.org/short-reads/2025/01/15/about-a-quarter-of-us-teens-have-used-chatgpt-for-schoolwork-double-the-share-in-2023/)
- Chegg reported 6.6 million students subscribed to its subscription services during 2024, down 14% from 7.7 million in 2023. These are people who paid at any time in the period, across multiple products including Busuu. Chegg cited generative AI alternatives as a negative business factor. This shows actual payments for adjacent offerings and material competitive pressure. [Chegg 2024 Form 10-K](https://www.sec.gov/Archives/edgar/data/1364954/000136495425000013/chgg-20241231.htm)
- Khanmigo advertises $4/month or $44/year for US parents and learners, with teacher access free in supported locations. Quizlet advertises annual plans at $35.99 and $44.99. Knowt's [pricing page](https://knowt.com/plans?tab=Student+Ultra) displays $95.99/year or $24.99/month for student Ultra. Its help article states $149.99/year. These are listed prices, not verified conversion or prices for a comparable teaching-only tool. Prices and eligibility can change. [Khanmigo](https://khanmigo.ai/learners), [Quizlet](https://quizlet.com/upgrade/), [Knowt](https://help.knowt.com/en/articles/16905163-what-s-included-in-the-free-plan-for-students)
- A 2024 preprint studied 41 university students learning one programming task. The teachable-agent group showed advantages in some outcomes including code clarity, with no significant difference in code correctness. This small, short study does not establish long-term learning gains for this product. [Chen et al.](https://arxiv.org/html/2412.15226)

## Verdict and tests

Paid study software has a market. Demand for this particular workflow and willingness to pay remain unvalidated. The best initial hypothesis is students preparing for an imminent conceptual exam who can name a topic they struggle to explain. Test this with adults first, where feasible, to avoid relying on parent or school purchasing. Interview students about their last revision session and existing spending, then observe an unassisted session against their existing method. Offer a clearly described paid pilot at a stated price and track actual purchases, repeat sessions and independent delayed test results. Record refusals and refunds. Teachers may value evidence of misconceptions but school purchasing and classroom adoption are separate hypotheses requiring direct interviews and pilots.

Suggested decision rule for an exploratory pilot, not a market statistic: recruit 20 target learners, seek at least 5 genuine paid pilot commitments and at least half of purchasers returning for a second week. If results fall short, investigate the reasons before scaling. A small convenience sample cannot estimate market-wide conversion.

## Commercial evidence and alternatives

An ICS.AI-sponsored survey of 1,000 UK higher-education students aged 18–30 reported 77% used free versions only and 2.3% used paid subscriptions. The sponsor's summary does not establish that respondents were buying study-specific tools, and its sample should not be treated as a product conversion rate. [Survey sponsor](https://www.ics.ai/post/uk-students-face-bring-your-own-ai-crisis)

The strongest free substitute is ChatGPT Study Mode. OpenAI says it is available across plans including Free and offers guided questions, knowledge checks, material uploads and optional memory. Get It? must demonstrate a useful advantage through persistent evidence-linked teaching and incremental notes. A student can also explain a topic to a friend or use existing notes and flashcards. Anki offers free desktop flashcards and scheduled reviews. [OpenAI](https://openai.com/index/chatgpt-study-mode/), [Anki](https://apps.ankiweb.net/)

RemNote lists a free notes and flashcards plan, Pro at $96/year and Pro with AI at $216/year, including AI grading and chat. These are advertised prices for broader bundles, not a demonstrated price for Get It?. [RemNote pricing](https://www.remnote.com/pricing)

## Buyer hypotheses

| Segment | Potential reason to adopt | Main uncertainty |
| --- | --- | --- |
| University students approaching a conceptual exam | Find gaps by explaining a topic and keep revision notes | Free substitutes, low willingness to pay, seasonal use |
| Adult professional qualification learners | Repeated topic practice for a defined examination | Requires accurate syllabus coverage and evidence of benefit |
| Teachers or tutors | Inspect explanations and identify common misconceptions | Time to assign and review, institution procurement and distinct buyer |
| Younger pupils and parents | Structured revision and visible progress | Parent is often the buyer; classroom acceptance and age-appropriate experience need testing |

These are hypotheses. Start with one adult exam cohort and one topic. The product has no verified customer purchases, retention or measured learning advantage in the available evidence. Avoid extrapolating a total market from broad AI usage.

## Illustrative unit economics

Google lists standard Gemini 3.5 Flash-Lite paid-tier text input at $0.30 per million tokens and output including thinking at $2.50 per million, with cached input $0.03 per million. This matches the repository's default rates. Rates and actual model choice can change. [Google pricing](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.5-flash-lite)

Assume 12 sessions per paid user per month, 8 turns per session, 3,000 input and 500 billed output tokens per turn, plus one assessment per session at 6,000 input and 2,000 output tokens. With no caching this is 360,000 input and 72,000 output tokens, or $0.288 per user per month. Adding an illustrative 25% for retries and other calls gives $0.36. Real usage, image handling, extra extraction calls and reasoning tokens must be measured from provider usage records.

At an assumed $5 monthly price, US domestic card processing at 2.9% + $0.30 costs about $0.445, leaving $4.195 before infrastructure, support, taxes, refunds and acquisition. Five times the usage at the same per-session cost leaves about $2.755. These are scenarios, not observed margins. [Stripe fees](https://stripe.com/payments/pricing)

At an assumed acquisition cost of $20 per paying customer, the first scenario needs roughly 4.8 paid months to recover acquisition cost before fixed costs. A short exam-season subscription may not last that long. Record actual usage and retention by cohort before investing in paid acquisition.

## Validation gates

1. Recruit 20 adults studying the same exam topic. Ask about their last revision session, tools actually used and money spent. Observe whether they complete a lesson without help.
2. Offer a clearly described, real $5 one-month pilot. An exploratory gate is at least 5 purchases from the 20 invited, with at least 3 purchasers completing a second session in week two. Record refusals, refunds and why people stop. These thresholds are proposed decisions, not industry benchmarks.
3. Compare delayed, independently scored explanations against the learner's usual study method. Use matched topics or randomized assignment where possible, record time spent, and report uncertainty. A 20-person convenience pilot cannot prove efficacy.
4. If the pilot misses purchase or return gates, interview nonbuyers and revise the segment or proposition before scaling. If it clears them, replicate with a new cohort and measure cost per completed session and acquisition cost. For teachers, run separate interviews and seek a funded classroom pilot before assuming a school sale.
