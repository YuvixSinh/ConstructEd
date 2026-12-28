# TeachBack — Final Project Plan

## 1. Vision

**TeachBack** is a visual, voice- and text-based learning app where students demonstrate and deepen understanding by teaching a friendly AI peer who begins knowing nothing about a selected topic.

The AI is deliberately a **curious fellow beginner**, not an answer-giving tutor. It listens, asks one adaptive question at a time, identifies missing causal links and misconceptions, and requests examples, comparisons, and transfer applications. As the learner teaches, the app visibly builds the AI peer’s **Brain**, **Learning Tree**, and **Concept Map** from evidence in the student’s own words.

After teaching, the student’s AI peer takes a controlled **Bot Knowledge Check**. The bot can answer only from knowledge the student successfully taught during the session. The verified result powers opt-in, topic-specific leaderboards. This makes competition about teaching clearly and completely—not getting an AI to provide answers.

**Tagline:** *Teach it. Watch it grow. Prove it understands.*

---

## 2. Educational problem

Students often mistake recognition for understanding. They may reread notes, watch videos, or get familiar questions right, but still struggle to explain an idea, describe why a process works, connect concepts, correct a misconception, or apply knowledge in a new context. Normal quizzes show an incorrect answer without revealing the reasoning gap that caused it.

TeachBack uses learning-by-teaching, retrieval practice, elaboration, formative feedback, metacognition, and transfer practice. Students privately teach a nonjudgmental AI beginner, organizing and defending what they know until gaps become visible and repairable.

---

## 3. Product principles

1. **The learner explains; the AI inquires.** The AI never becomes an answer vending machine.
2. **Evidence before visuals.** Every brain node, tree branch, map edge, and assessment result needs validated transcript evidence.
3. **Understanding is connected.** Causal relationships, prerequisites, and applications matter as much as vocabulary.
4. **One focused question per turn.** Preserve cognitive bandwidth.
5. **Correction is growth.** Misconceptions create gentle revisit signals, never punitive failure states.
6. **Voice and text are equal.** All speech has captions/transcripts; all text can be read aloud.
7. **Competition must be healthy.** Rankings are opt-in, transparent, topic-specific, and never the only measure of progress.
8. **No false claims.** The AI Brain records what was taught in a session; it is not permanent AI training or a mastery certification.
9. **Privacy by default.** Conversations are private. Public rankings use aliases and limited achievement data.

---

## 4. MVP scope

Build one polished learning loop before expanding subjects.

### Initial topic pack: Photosynthesis

The first release includes:

- Photosynthesis topic selection.
- Text, voice, and hybrid teaching modes.
- AI beginner conversation with grounded adaptive questions.
- Evidence-linked AI Brain, Learning Tree, Concept Map, and timeline.
- Transfer prompt and reflection report.
- Controlled Bot Knowledge Check.
- Opt-in Photosynthesis leaderboard by season and difficulty level.
- Seeded deterministic demo conversations and test results.

### Later topic packs

- Cellular respiration
- Natural selection
- Linear equations
- Newton’s laws
- Introductory programming loops

A new topic requires a curated concept graph, misconception set, question bank, transfer prompts, and assessment rubric before release.

---

## 5. Core learner journey

### 1. Choose a topic and mode

The learner selects Photosynthesis and chooses:

- **Text:** type explanations and read replies.
- **Voice:** hold to talk; receive captions and spoken replies.
- **Hybrid:** speak with an editable transcript while reading and hearing the bot.

### 2. Meet the AI beginner

Example opening:

> “I heard plants make their own food, but I am brand new to this. Can you teach me what photosynthesis is from the beginning?”

### 3. Teach, question, and revise

The learner explains. The system extracts claims and relationships against the active topic pack. The bot briefly acknowledges the idea and asks one purposeful next question.

Question categories:

- Open explanation
- Clarification
- Mechanism
- Cause and effect
- Prerequisite check
- Example or counterexample
- Comparison
- Misconception check
- Transfer scenario
- Final synthesis

### 4. Watch the AI learn visually

Validated explanations update the Brain, Tree, Map, and timeline. The learner can inspect any update to see the exact words that caused it.

### 5. Complete transfer and synthesis

Example transfer prompt:

> “A plant has water and carbon dioxide but stays in darkness. What would happen, and why?”

### 6. Run the Bot Knowledge Check

Once core explanation, key relationships, a clarification/misconception opportunity, transfer, and synthesis are complete, the learner can test their AI peer. The assessment bot answers only from the session’s validated knowledge state.

### 7. Reflect and optionally compete

The learner receives an evidence-linked report, can reteach weak areas, and may publish an alias-only verified result to the appropriate leaderboard.

---

## 6. AI beginner persona

### Required behavior

- Be a supportive, curious classmate.
- Briefly acknowledge the learner’s idea.
- Ask exactly one main question each turn.
- Ask for reasoning before correction.
- Ask for connections when concepts are mentioned separately.
- Give a small hint only on request or after repeated difficulty.
- Celebrate revision, specificity, and persistence.
- Use plain, age-appropriate language.

### Prohibited behavior

- Giving a polished answer before the learner tries.
- Asking multiple independent questions together.
- Declaring one-session “mastery.”
- Claiming permanent model training.
- Inventing facts or updates outside the curated topic pack.
- Shaming or comparing users inside the conversation.

---

## 7. Visual-first experience

Every meaningful state is visual—not only a text label or numeric score.

### AI Brain

**Purpose:** Show what the AI peer has learned in this session.

- Stylized, accessible brain with concept nodes and relationship pathways.
- A concept node glows after accurate teaching.
- A pathway strengthens only when the learner explains the actual connection.
- Developing ideas have soft dotted outlines.
- A question-mark pulse marks a concept to revisit, not an error.
- Tapping a node opens **What you taught me**, **evidence from your words**, and **what I still wonder**.
- Replay mode animates the visual state with the session transcript.

Transparency copy:

> “This brain is a visual record of what your AI partner has understood from this session. It is not permanent AI training.”

### Learning Tree

**Purpose:** Make connected learning feel visible and motivating.

- **Roots:** prerequisites.
- **Trunk:** central topic.
- **Branches:** mechanisms and sub-concepts.
- **Leaves:** validated claims, examples, and definitions.
- **Flowers/fruit:** successful transfer and synthesis.
- **Buds:** ideas not yet explained.
- **Signposts:** calm invitations to revisit misconceptions.

The tree never dies, breaks, or loses leaves as punishment.

### Learner Concept Map

**Purpose:** Provide an inspectable academic model.

- Nodes are concepts.
- Edges are prerequisite, causes, produces, transforms, contrasts-with, or applies-to.
- States are demonstrated, developing, revisit, and unexplored.
- Each state links to transcript evidence.
- Learners can add a node to a **Teach next** queue.

### Session timeline

The timeline records first explanation, prerequisite established, concept activated, connection made, misconception reconsidered, example added, transfer blossom, synthesis, and Knowledge Check result.

### Assessment Observatory

During the Bot Knowledge Check:

- Questions appear as signal cards.
- The bot’s allowed concept paths light up as it reasons.
- A shield visually confirms that the bot is limited to the student-taught knowledge state.
- Supported answers add stars to relevant branches.
- Unsupported answers become revisit buds, not punishment animations.
- The result explains which connections helped or limited the bot.

---

## 8. Photosynthesis topic model

### Essential concepts

- Photosynthesis
- Chloroplast
- Chlorophyll
- Light energy
- Water
- Carbon dioxide
- Glucose
- Oxygen
- Matter and energy
- Chemical energy storage
- Cellular respiration relationship

### Essential relationships

- Light provides energy for photosynthesis.
- Carbon dioxide contributes carbon to glucose.
- Water contributes matter and is involved in oxygen release.
- Glucose stores chemical energy and matter.
- Oxygen is an output.
- Photosynthesis and cellular respiration are related but not identical.
- Most plant biomass comes largely from carbon in atmospheric carbon dioxide, not mainly soil.

### Common misconceptions

- Plants get food mainly from soil.
- Plants do not perform cellular respiration.
- Sunlight is matter or directly becomes matter.
- Photosynthesis is simply plant “breathing.”
- Carbon dioxide and oxygen roles are reversed.
- Photosynthesis happens only in leaves, with no cellular/chloroplast role.

### Each versioned topic pack must include

- Concepts, edges, prerequisites, and importance weights.
- Evidence criteria and accepted paraphrases.
- Gentle misconception probes.
- Question templates by teaching goal.
- Progressive hints.
- Transfer prompts.
- Secure assessment blueprint and question bank.
- Source-review record and version.

---

## 9. Bot Knowledge Check and leaderboard

### Purpose

This feature motivates replay and makes the result of teaching tangible. It must remain educational: students compete on how completely and clearly they taught a defined body of knowledge—not speed, popularity, or prompting an unrestricted model.

### Assessment architecture

The system separates three layers:

1. **Teaching record:** validated concepts, relationships, evidence excerpts, and session state.
2. **Restricted bot responder:** receives only the structured validated teaching record. It cannot access the answer key or unrestricted topic knowledge.
3. **Independent evaluator:** grades answers against a hidden, versioned rubric and keeps an audit trail.

The assessment bank is never provided to the tutoring bot before the session ends.

### Test categories

Use balanced items across:

- Core concepts
- Causal mechanisms
- Relationships and comparisons
- Misconception safety
- New-context transfer

Use short responses, scenario prediction, reasoning selection, and evidence matching. Avoid trivia and wording memorization.

### Result dashboard

Show a transparent breakdown:

- Concept coverage
- Connected reasoning
- Misconception-safe explanation
- Transfer to new context
- Teaching clarity

An overall verified result may determine rank, but the report emphasizes the breakdown and next teaching step.

### Leaderboard rules

- Explicit opt-in only.
- Display a user-selected alias, avatar, topic, difficulty band, season, verified result, and date.
- Never show private transcripts or personal details.
- Separate boards by topic, level, and season.
- Prioritize personal-best and friends/classroom boards over global ranking.
- Allow opt-out and alias changes at any time.
- Reset seasonal boards while keeping private history.
- Do not make public rankings default for minors or school deployments without appropriate consent/review.

### Fairness and anti-gaming

- Rankable bots answer only from a server-signed validated knowledge snapshot.
- Test form is selected after teaching ends from a hidden versioned bank.
- Use equivalent forms rather than identical repeated tests.
- Limit ranked attempts by daily best-attempt or season policy.
- Require minimum teaching completeness before ranking.
- Store topic-pack and assessment-rubric versions per result.
- Flag anomalous repeated patterns for review without public accusations.
- Offer unlimited unranked practice mode.
- Publish a clear **How scoring works** explanation and a correction/appeal flow.

### Healthy competition

- No lowest-performer lists.
- No failure animations or streak punishment.
- Celebrate non-score achievements: causal connection, misconception revision, and transfer blossom.
- Teachers can disable global boards in classroom contexts.

---

## 10. Reflection and additional features

### Reflection report

Every session provides:

- **What you taught clearly**
- **What your bot can now explain**
- **Ideas to revisit** with transcript evidence
- **Your next teaching prompt**
- **Transfer result**
- **Private visual snapshot** of the Brain, Tree, and Map
- Choice to publish a verified alias-only result, practice, or keep it private

Use language like **demonstrated**, **developing**, **ready to revisit**, and **try in a new context**—not failed or mastered.

### Teach-Again Loop

Learners select a bud or dotted pathway and reteach only that idea. The app shows the before-and-after visual change.

### Misconception Museum

A private gallery records misconceptions successfully revised, including the old claim, helpful question, and corrected connection. It normalizes revision.

### Memory Garden

Stretch feature: one tree per completed topic, with bridges connecting shared concepts such as energy between photosynthesis and cellular respiration.

### Explain in Different Ways

The bot requests an analogy, labeled drawing, real-world example, or three-step summary. This supports different expression styles without replacing precision.

### Confidence Check-ins

Before major explanations, learners can select unsure, somewhat sure, or very sure. The report gently compares confidence to evidence quality.

### Teacher Insights (stretch)

With consent, show aggregate anonymous concept patterns and commonly revisited links; never expose transcripts by default.

### Demo Replay Mode

Judges can run strong-explanation, misconception, or partial-understanding seed sessions with deterministic visuals and assessment results.

---

## 11. Accessibility and interaction

### Text mode

- Full chat history
- Prompt chips: Start simply, Give an example, I need a hint
- Read-aloud for AI messages
- Clear pending, error, retry, and demo/offline states

### Voice mode

- Push-to-talk default
- Live/interim transcript and editable final transcript
- Captions for every reply
- Playback speed, pause, mute, replay, and voice selection
- Permission help and text fallback

### Hybrid mode

- Speak with editable transcript.
- Read and hear AI replies.
- Switch modes anytime without losing session state.

### Universal requirements

- Keyboard accessibility and strong focus states
- Color never as the only state indicator
- High contrast, scalable text, dyslexia-friendly font option
- Reduced-motion option
- Responsive mobile UI
- Screen-reader labels for graphs and changing states
- No required voice, audio, account, or public sharing

---

## 12. AI orchestration

### Per-turn pipeline

1. Receive typed content or finalized transcript.
2. Normalize input and handle irrelevant prompt injection.
3. Extract claims, concepts, relationships, examples, uncertainty, and learner questions.
4. Compare evidence with the active versioned topic graph.
5. Update validated learner state and save evidence references.
6. Select the highest-value next question.
7. Generate a short grounded beginner-persona response.
8. Validate structured output and apply guardrails.
9. Emit typed Brain, Tree, Map, and Timeline events.
10. Render and optionally synthesize speech.

### Question policy priority

1. Resolve high-impact misconception or contradiction.
2. Establish an essential concept without evidence.
3. Ask for a relationship between separately named concepts.
4. Request an example/counterexample.
5. Ask a transfer question.
6. Request concise synthesis.

### Structured output must include

- acknowledgement
- one question
- question type
- optional allowed hint
- concept assessments
- evidence-linked visual events
- next session phase

Reject unknown concept IDs, invalid state changes, unsupported facts, empty questions, multiple independent questions, and visual events without evidence.

---

## 13. Technical architecture

| Layer | Recommendation | Purpose |
|---|---|---|
| Web app | Next.js with TypeScript | UI, routes, secure server endpoints |
| UI | Tailwind CSS and accessible primitives | Responsive consistent interface |
| Client state | Zustand or reducer React context | Session and visualization state |
| Server state | TanStack Query | Queries, mutations, caching |
| Graphs | React Flow plus custom SVG/D3 | Maps, expressive Brain and Tree |
| Motion | Framer Motion | Accessible animation |
| Database/Auth | Supabase Postgres and Auth | Persistence, optional accounts |
| Validation | Zod | API, topic pack, and model output validation |
| AI | Server-side provider adapter | Provider flexibility and key privacy |
| Speech recognition | Browser Web Speech API for MVP | Voice prototype |
| Speech synthesis | Browser SpeechSynthesis for MVP | Spoken bot replies |
| Tests | Vitest, React Testing Library, Playwright | Unit/component/end-to-end coverage |
| Deploy | Vercel and Supabase | Hackathon deployment |

### Boundaries

- Browser code never holds provider secrets.
- Components never derive learning state from raw LLM prose.
- Topic packs are versioned data, not scattered rules.
- Visualization components consume typed visual events.
- Assessment is isolated from tutoring and consumes a signed knowledge state.
- All model and assessment output is validated server-side before persistence.

---

## 14. Data model

### Tables

- `users` — account and public alias settings
- `user_preferences` — accessibility, voice, privacy, leaderboard opt-in
- `topics` — metadata and active pack version
- `sessions` — topic, mode, phase, timestamps, completion
- `conversation_turns` — speaker, raw/final text, transcript metadata
- `concept_evidence` — per-session concept state and evidence references
- `visual_events` — immutable replayable events
- `reflection_reports` — strengths, revisits, transfer, next steps
- `assessment_runs` — test version, score breakdown, audit state
- `assessment_items` — secured item references and rubric version
- `leaderboard_entries` — alias, topic, level, season, verified result
- `achievement_events` — non-rank milestones

### Assessment record requirements

Store session ID, topic-pack version, assessment blueprint version, signed knowledge-state snapshot, result breakdown, practice/ranked mode, audit status, and timestamp. Do not put public answers or full transcripts in a leaderboard record.

---

## 15. API surface

- `POST /api/sessions` — create session
- `POST /api/sessions/:sessionId/turns` — send learner turn and return validated AI/visual update
- `GET /api/sessions/:sessionId` — resume session
- `POST /api/sessions/:sessionId/summary` — create/refetch report
- `DELETE /api/sessions/:sessionId` — delete session
- `POST /api/assessments` — create eligible practice/ranked check
- `POST /api/assessments/:assessmentId/complete` — restricted bot response and independent evaluation
- `GET /api/assessments/:assessmentId` — private result and observatory data
- `GET /api/leaderboards` — filter by topic, level, season
- `POST /api/leaderboards/publish` — explicit result publication
- `DELETE /api/leaderboards/:entryId` — remove public entry
- `POST /api/speech` — production speech-adapter endpoint if needed

---

## 16. Repository structure

```text
teachback/
├── README.md
├── package.json
├── next.config.ts
├── tsconfig.json
├── .env.example
├── docs/
│   ├── product-spec.md
│   ├── architecture.md
│   ├── agent-contract.md
│   ├── ai-behavior.md
│   ├── visual-system.md
│   ├── assessment-and-leaderboards.md
│   ├── privacy-and-safety.md
│   ├── evaluation-plan.md
│   └── demo-script.md
├── public/
│   ├── icons/
│   └── demo-assets/
├── src/
│   ├── app/
│   │   ├── page.tsx
│   │   ├── topics/page.tsx
│   │   ├── learn/[topicId]/page.tsx
│   │   ├── session/[sessionId]/summary/page.tsx
│   │   ├── assessment/[assessmentId]/page.tsx
│   │   ├── leaderboard/page.tsx
│   │   ├── garden/page.tsx
│   │   ├── settings/accessibility/page.tsx
│   │   └── api/{sessions,assessments,leaderboards,speech}/
│   ├── components/
│   │   ├── conversation/
│   │   ├── voice/
│   │   ├── visualizations/
│   │   ├── assessment/
│   │   ├── leaderboard/
│   │   ├── summary/
│   │   ├── accessibility/
│   │   └── ui/
│   ├── features/
│   │   ├── session/
│   │   ├── pedagogy/
│   │   ├── topic-packs/
│   │   ├── visualization-state/
│   │   ├── assessment/
│   │   ├── leaderboard/
│   │   ├── speech/
│   │   └── reflection/
│   ├── lib/
│   │   ├── ai/{provider,orchestrator,prompts,schemas,guardrails}.ts
│   │   ├── assessment/{test-builder,restricted-bot,evaluator,scoring,audit}.ts
│   │   ├── db/
│   │   ├── auth/
│   │   ├── analytics/
│   │   └── utils/
│   ├── data/topic-packs/photosynthesis-v1.json
│   ├── hooks/
│   ├── stores/
│   ├── types/
│   └── styles/
├── supabase/{migrations,seed.sql}
├── tests/{unit,integration,e2e,fixtures}/
└── scripts/
    ├── validate-topic-pack.ts
    ├── validate-assessment-bank.ts
    ├── seed-demo-session.ts
    └── seed-demo-leaderboard.ts
```

---

## 17. GPT-6 Luna agent structure

Create `docs/agent-contract.md` before implementation. It defines stack choices, shared types, API conventions, topic schemas, accessibility, privacy, quality gates, and file ownership.

### Agent 0 — Product and Architecture Orchestrator

**Owns:** root configuration, contracts, architecture documentation, integration, dependency-aware tickets.

**Success:** Every agent can build without guessing ownership, routes, data structures, or learning rules.

### Agent 1 — UX, UI, and Visual Systems

**Owns:** layouts, UI library, visualizations, visual docs.

**Builds:** topic picker, teaching shell, Brain, Tree, Map, timeline, Assessment Observatory, leaderboard UI from fixtures.

**Success:** Visuals are inspectable, keyboard accessible, responsive, and reduced-motion compatible before AI integration.

### Agent 2 — Conversation and Speech

**Owns:** chat, voice UI, speech adapters, interaction tests.

**Builds:** push-to-talk, transcript editor, captions, speech playback, and mode switching.

**Success:** Learners finish a mocked session in any mode without lost state.

### Agent 3 — Pedagogy and Topic Packs

**Owns:** topic pack, validators, question templates, assessment fixtures, pedagogy docs.

**Builds:** Photosynthesis graph, evidence criteria, misconception probes, question ladder, hints, transfer prompts, assessment blueprint.

**Success:** A coherent beginner-to-transfer dialogue works without open-ended model recall.

### Agent 4 — AI Orchestration and Safety

**Owns:** provider adapter, prompts, schemas, guardrails, pedagogy policy, AI routes.

**Builds:** claim extraction, evidence assessment, next-question selection, structured output validation, fallback behavior.

**Success:** Fixed learner turns reliably produce one grounded question and evidence-supported visual events.

### Agent 5 — Assessment and Integrity

**Owns:** assessment engine, restricted bot, evaluator, score/audit modules, leaderboard rules.

**Builds:** hidden item blueprint, signed knowledge snapshot, practice/ranked modes, attempt rules, publication flow, anomaly checks.

**Success:** Rankable results are reproducible and cannot use unrestricted model knowledge.

### Agent 6 — Data, Auth, and Privacy

**Owns:** database, migrations, auth, persistence, row-level security, environment docs.

**Builds:** sessions, evidence/events, assessment records, alias settings, leaderboard opt-in, deletion.

**Success:** Rankings contain no private content and no secret is exposed in the client.

### Agent 7 — Quality, Evaluation, and Demo

**Owns:** tests, CI, demo fixtures, evaluation plan, demo script, submission material.

**Builds:** critical-flow tests, accessibility checks, seeded scenarios, deterministic assessment replay, pilot protocol.

**Success:** The live or fallback demo works and every impact claim is supportable.

### Agent sequence

1. Agent 0 scaffolds repository, contract, and tickets.
2. Agents 1, 3, and 6 build visual fixtures, topic pack, and foundation in parallel.
3. Agents 2, 4, and 5 build to mock contracts in parallel.
4. Agent 0 integrates services and shared types.
5. Agent 7 validates the journey and prepares the demo.
6. All agents perform accessibility, privacy, safety, and leaderboard fairness review.

### GPT-6 Luna master instruction

> You are the lead implementation agent for TeachBack. First scaffold the repository and shared agent contract from this plan. Decompose work into small dependency-aware tickets assigned to specialized agents. Preserve the central behavior: the learner teaches and the AI beginner asks one grounded adaptive question at a time. Use curated versioned topic packs, server-side model calls, typed visual events, and schema validation. Build one polished Photosynthesis flow before adding subjects. The Bot Knowledge Check must restrict the evaluated bot to a signed knowledge state derived from validated learner teaching evidence; never use unrestricted model knowledge for a rankable result. Implement opt-in alias-only topic-specific seasonal leaderboards, a practice mode, auditability, accessibility, privacy controls, deterministic demo fixtures, and quality checks at every milestone.

---

## 18. Delivery milestones

### Milestone 0 — Foundation

- Scaffold Next.js, TypeScript, tests, CI, and environment template.
- Create shared types, topic-pack schema, assessment schema, and fixtures.
- Build landing page and topic picker.

**Checkpoint:** Static Photosynthesis session shell works.

### Milestone 1 — Visual prototype

- Build Brain, Tree, Map, timeline, evidence drawer, and Assessment Observatory with fixtures.
- Add responsive/reduced-motion behavior.

**Checkpoint:** A seeded misconception correction visibly updates all views with source evidence.

### Milestone 2 — Conversation and voice

- Build deterministic text conversation, mode selector, transcript editor, voice capture, TTS, captions, and retry states.

**Checkpoint:** A learner completes a fixture session through typing or speech.

### Milestone 3 — Grounded pedagogy

- Complete topic pack.
- Build claim/evidence pipeline, adaptive question generation, output validation, visual events.

**Checkpoint:** A real learner explanation updates valid concepts and produces one useful question.

### Milestone 4 — Reflection and check

- Build transfer, synthesis, report, restricted bot test, evaluator, and Observatory.

**Checkpoint:** Completed session yields an evidence-linked report and reproducible private result.

### Milestone 5 — Leaderboard integrity

- Build alias selection, opt-in publication, season/topic filters, personal best, practice mode, attempt limits, audits.

**Checkpoint:** Verified result ranks correctly without exposing private data or using unrestricted AI knowledge.

### Milestone 6 — Submission polish

- Audit accessibility and mobile support.
- Add privacy copy, failures/rate limits, deterministic demo, pilot materials, and ConstructEd write-up.

**Checkpoint:** A two-minute demo works live and via fallback.

---

## 19. Evaluation plan

Do not claim learning gains without testing; describe early work as a feasibility pilot.

### Questions

- Can learners explain more essential causal links after TeachBack?
- Can they identify and revise misconceptions?
- Can they apply the concept in a new scenario?
- Do the visuals help them name knowledge gaps?
- Does optional competition motivate return use without causing pressure?

### Protocol

1. Pre-prompt: explain photosynthesis and where tree mass comes from.
2. Run a short TeachBack session.
3. New transfer prompt: predict what happens with water and carbon dioxide but no light.
4. Use a short rubric for causal links, misconception revision, and transfer reasoning.
5. Ask about clarity, visual usefulness, motivation, and leaderboard pressure.

### Measures

- Essential relationships explained
- Misconceptions present/revised
- Transfer-explanation quality
- Ability to name a discovered gap
- Completion and reteach rates
- Voluntary leaderboard opt-in/opt-out
- Feedback on clarity, motivation, and pressure

---

## 20. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Generic chatbot behavior | Curated topic pack, policy engine, structured outputs, transcript tests |
| AI gives answers away | One-question rule, gated hints, guardrails |
| Visuals overstate understanding | Evidence-linked states, inspectable evidence, no mastery claims |
| Leaderboard gaming | Restricted bot, signed state, hidden tests, independent evaluator, attempt limits |
| Competition harms confidence | Opt-in, topic boards, personal bests, non-score achievements, opt-out |
| Voice errors | Editable transcript, captions, text fallback |
| Scope expansion | One topic and one complete loop first |
| Demo service failure | Deterministic seeded conversations and assessment replay |
| Privacy concerns | Minimal data, alias-only publication, deletion, no training by default |
| Late accessibility | Build captions, keyboard support, contrast, reduced motion, text alternatives from day one |

---

## 21. ConstructEd submission

### Recommended tracks

- **Primary:** App/Software Development
- **Also relevant:** Machine Learning/AI Workflow

### Thematic alignment

- **Understand and Diagnose:** Evidence-linked maps reveal gaps and misconceptions.
- **Explain and Explore:** Learners explain, connect, and transfer ideas.
- **Support and Empower:** Private practice, kind questioning, access modes, and constructive revision build confidence.

### One-sentence pitch

> TeachBack is a visual voice- and text-based learning app where students teach a curious AI beginner, watch its evidence-based Brain and Learning Tree grow, then test how well their bot learned through a fair restricted knowledge check that powers optional topic leaderboards.

### Demo story

1. A learner says they understand photosynthesis.
2. They initially explain that plants get food from soil.
3. The bot asks where a tree’s added mass comes from.
4. The learner revises the explanation.
5. The carbon-dioxide-to-glucose connection lights up in the Brain and Tree.
6. The Knowledge Check shows strong inputs/outputs understanding but an energy-versus-matter gap.
7. The learner reteaches that bud, improves the bot’s score, and may publish an alias-only seasonal result.

### AI disclosure

Disclose AI assistance used during development where applicable. Explain that AI supports constrained conversation and claim analysis, while human-authored topic packs, validation, restricted assessment, and guardrails control educational behavior.

---

## 22. Definition of done

TeachBack is ready when a learner can select Photosynthesis, choose voice or text, teach a friendly AI beginner, receive one grounded question at a time, watch evidence-based Brain/Tree/Map updates, complete transfer, receive an honest report, test only the knowledge they taught their bot through a controlled assessment, and optionally publish a verified alias-only result to a fair topic-specific leaderboard.

More subjects, teacher dashboards, cross-topic gardens, social sharing, avatars, and advanced gamification are secondary until this complete learning loop is accessible, private, reliable, and polished.