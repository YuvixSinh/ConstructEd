# Competitive landscape

Research date 29 December 2026. Public product pages are vendor descriptions; prices can vary by country and billing period. These are alternatives and signals of category spending, not evidence of demand for Get It?.

| Alternative | What the vendor offers | Price signal | Implication |
| --- | --- | --- | --- |
| [TeachBack](https://tryteachback.app/help) | Closest direct match. Upload notes or documents, explain by voice or text to AI students, receive follow-up questions and clarity, accuracy and completeness scores. | One teaching session daily free. Paid tier advertises unlimited sessions, exam bank and practice mode. Public help page does not state price. | Learning by teaching and an AI student are already offered. A distinctive benefit needs testing. |
| [ChatGPT Study Mode](https://openai.com/index/chatgpt-study-mode/) | Socratic prompts, scaffolding, personalization and knowledge checks. [Help](https://help.openai.com/en/articles/11780217-using-study-mode-in-chatgpt) describes using course materials and quizzes. | OpenAI announced availability on Free and paid plans. | A free general-purpose substitute makes generic questioning hard to sell. |
| [Khanmigo](https://support.khanacademy.org/hc/en-us/articles/25921448458893-What-features-are-available-in-the-Learner-Parent-and-Teacher-Khanmigo-subscription-plans) | Learner, parent and teacher tools with separate plans. | US learner and parent subscriptions $4/month each, teacher tools free in supported locales per help page. | A low-priced education-specific alternative, backed by a curriculum provider. |
| [Quizlet](https://quizlet.com/upgrade/) | Flashcards, adaptive Learn and practice tests, plus textbook solutions. | Advertised annual plans $35.99/year Plus and $44.99/year Plus Unlimited. | Strong established study workflow and a low annual price anchor. |
| [Knowt](https://knowt.com/learn-mode) | Free unlimited Learn mode, practice tests and spaced repetition on flashcard sets. [Plans](https://help.knowt.com/en/articles/10298014-how-can-i-buy-a-subscription) describe paid premium AI features. | Free core study tools. | Competing on flashcard generation or basic testing alone faces a free alternative. |
| [Gemini Notebook](https://workspace.google.com/products/gemini-notebook/) | Source-grounded study and research with uploaded documents, mind maps and other outputs. | Google describes higher limits and features with qualifying Workspace plans. | Source-linked notes and maps are not sufficient alone as a differentiator. |
| [Feynman AI: Explain to Learn](https://apps.apple.com/us/app/feynman-ai-explain-to-learn/id6738237030) | Record or write explanations, receive clarity feedback, track progress and create flashcards. | US App Store lists $9.99 monthly, $59.99 annually, $29.99 quarterly and $5.99 weekly in-app purchases. | Direct overlap in explaining and feedback. This is a listing of prices, not verified sales. |
| [Feynman AI: Study & Memorize](https://play.google.com/store/apps/details?id=com.learning.feynmanai) | Explaining a concept in one's own words and AI feedback on gaps. | Google Play marks in-app purchases and displays 10K+ downloads. Price not established from the listing. | Downloads indicate some interest in this specific listing, without showing active or paying users. |
| [RemNote](https://www.remnote.com/pricing) | Notes, flashcards, PDF annotation, exam scheduler, AI tutor chat, grading and mastery tracking. | Free tier, Pro $8/month billed $96 yearly, Pro + AI Tutor $18/month billed $216 yearly at the displayed annual rate. | An established notes-to-practice workflow competes for the same study time. |
| [Knowt plans](https://knowt.com/plans?tab=Student+Ultra) | Free study tools; Ultra adds file summarization, AI voice tutor and exam preparation. | Student Ultra $7.99/month billed $95.99 annually or $24.99 billed monthly on the displayed page. | Bundled voice and source ingestion reduce the novelty of either feature alone. |
| [StudyFetch](https://www.studyfetch.com/) | Course uploads, study plans, tutoring, lecture notes, roleplay and games. | [Terms](https://sso.studyfetch.com/legal/tos) describe paid monthly or annual subscriptions; no public price verified here. | Competes on end-to-end course workflows. Its reported 9M+ users are not paying subscribers. |
| [StudySmarter](https://www.studysmarter.co.uk/) | Notes to flashcards, summaries, revision plans, mock exams and AI assistant. | UK site displays £6.67/month billed £79.99 annually for Premium. | A broad study bundle provides another price anchor. |
| [Brainscape](https://api.brainscape.com/pricing?paywall=upgrade) | Spaced-repetition flashcards and progress tracking. Pro adds unlimited certified cards and private content. | Free creation and study; page displays Pro $7.99/month with yearly selection. | Strong alternative for learners primarily trying to remember facts. |

Quizlet reports more than 60 million monthly active users on its [media kit](https://quizlet.com/ads/Audiences). This is vendor-reported usage, not a paid-user count or proof of demand for teaching a bot. [Vanderbilt's teachable-agent research](https://www.vanderbilt.edu/oele/teachable-agents/) provides pedagogical precedent, and the [Betty's Brain paper](https://aaalab.stanford.edu/assets/papers/2005/Learning_by_teaching_a_new_agent_paradigm.pdf) reports studies of an earlier system. Results cannot establish Get It?'s learning effects or willingness to pay.

## Customer needs and positioning hypotheses

1. Start with students preparing for a specific exam who already use active recall. They need rapid setup from their own materials, syllabus alignment, clear corrections and evidence of gaps. Test these needs in interviews and observed sessions.
2. The strongest candidate differentiation is a persistent, evidence-linked record of what the learner explained, with targeted follow-up and improvement over time. Show concrete value against TeachBack and a prompted free chatbot.
3. Teachers could value reviewable misconceptions and evidence linked to objectives. Class management, assignment workflows and institutional approval would be additional requirements to test before pursuing schools.
4. Treat price as unknown. Listed subscription prices show that competitors charge, and do not establish conversion. Run a real paid pilot with transparent pricing and measure repeat use and refunds.

The market evidence supports a focused validation experiment. It does not justify claims that users will pay for Get It? or that its learning outcomes exceed alternatives.

## Comparison against the current product

The following compares advertised competitor features with the repository specification and architecture. A missing item in a public description means it was not verified, not that the competitor lacks it. No competitor account or paid experience was tested.

| Workflow | Get It? | TeachBack | Other alternatives |
| --- | --- | --- | --- |
| Teach an AI student | Persistent named bot, text and drawings | Voice or text to AI students | Feynman AI supports explanations and feedback; ChatGPT supports guided questions. |
| Grounding | Curriculum objectives, stored taught ideas, pasted references and local PDF, DOCX or TXT extraction with editable previews | User-uploaded PDF, DOCX, PPTX, images or pasted text | Gemini Notebook and StudyFetch accept source materials. Get It? imports text locally and does not support image-only scans or PPTX. |
| Progress | Topic memory, evidence-linked graph, lesson history, notes, 50-mark bot checks | Clarity, accuracy and completeness scores, XP and rank | RemNote advertises mastery tracking, while Feynman AI tracks explanation progress. |
| Notes | Locally updated notes from taught ideas, with optional polished summaries | Study material upload and exam bank | Gemini Notebook offers source-grounded notes and mind maps, and StudySmarter generates summaries. |
| Continuity | Same bot restores subject, topic and level notebook across lessons | Progress and daily streaks advertised | ChatGPT can use previous chats if memory is enabled. RemNote syncs notes across devices. |
| Public evidence | Best completed topic results contribute to the leaderboard | Rank and XP advertised | The reviewed pages do not establish equivalent evidence-linked bot checks for these alternatives. |

## Prioritized differentiation tests

1. **Demonstrate that the bot knows only what the learner taught it.** Show the learner the exact explanation behind an answer, and a gap the bot cannot answer. Compare a timed task with TeachBack and a ChatGPT study prompt. The app's graph is an application record and does not train the model.
2. **Make corrections durable and visible.** Show a misconception before and after correction, then revisit it after a delay. Measure whether learners find the evidence and can explain the correction without looking. Do not assume the graph's link weights prove conceptual correctness.
3. **Test syllabus alignment.** Start with one exam topic and show objectives, taught evidence and an independent transfer question. Existing catalogue coverage is broad, but a topic entry does not establish quality of its assessments. Ask teachers to review alignment and compare to their own materials.
4. **Measure outcomes independently.** Compare delayed learner performance against equal-time retrieval practice and a free chatbot. A bot's mark derived from the learner's teaching is not an independent measure of learner mastery.
5. **Test payment and retention.** Offer a clearly priced pilot to a specified exam cohort, track actual purchases and return visits, and record refunds. Compare the proposed fee to the publicly listed price anchors above. Do not infer conversion from app downloads or vendor claims.

## Research limits

The sources were checked on 29 December 2026. Prices are public advertised offers and may vary by region, platform, taxes and billing period. The TeachBack help page confirms a paid tier without a price. The similarly named historical project plan in this repository does not establish any relationship with that external product.

Research on teaching offers a plausible mechanism, not proof for this product. In [Koh, Lee and Lim 2018](https://eric.ed.gov/?id=EJ1265499), teaching with retrieval and retrieval practice alone both outperformed teaching with notes and a control on a one-week comprehension test. The result suggests testing against retrieval practice. The [2024 IEEE Feynman Bot study](https://ieeexplore.ieee.org/abstract/document/10834370) reports a three-day, 14-participant experiment with higher learning gains than a passive group. Its small sample and passive comparison limit conclusions about competitive effectiveness. Neither study establishes willingness to pay.
