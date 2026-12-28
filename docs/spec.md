# Got It! product specification

## Purpose

Students learn by teaching a curious beginner bot, then inspect how its answers changed on a knowledge check. The original product vision remains in [Project_Plan_v1.md](../Project_Plan_v1.md).

## Landing experience

- Introduce the teaching loop and the bot on a responsive landing page using the existing lavender visual system.
- Let the learner choose a bot name, subject and study level before starting.
- Offer KS3, GCSE and A-level as clear starting points. Explain the selected level and use it to guide question complexity.
- Show a clearly labelled sample leaderboard. The sample rows are illustrative and do not represent real users or rankings.
- Keep custom topics and the saved demo available. Live lessons require an available AI provider.

## Teaching and assessment

- The learner explains or draws. The bot asks focused questions and keeps a notebook of what the learner taught.
- A before-and-after knowledge check uses the notebook. Results show answers, marks and the evidence behind them.
- The selected study level influences question generation and the bot's questioning. A saved demo uses its recorded questions and is clearly labelled.
- The animated brain represents the notebook. Connected neurons indicate supported connections, and the visualization does not claim the model has been permanently trained.

## Experience requirements

- Preserve keyboard access, readable labels, responsive layouts and reduced-motion preferences.
- The brain is supplementary. If WebGL is unavailable, retain a useful static visual and text.
- Never present sample rankings as live data. Public sharing and real rankings require a separate opt-in design.
