# Got It!

**Teach a curious AI beginner, then watch it sit an exam using only what you taught it.** Its mistakes show you the gaps in your own explanation.

Built for ConstructEd 2026.

## How it works

1. Pick any topic, or one of two ready-made ones (adding fractions, forces and motion).
2. Meet Pip. It holds a few starting beliefs, including one hidden misconception, and sits a short exam before you teach it.
3. Teach Pip by typing and drawing. It replies as a beginner and asks questions.
4. Pip sits the same exam again.
5. The results show every answer, the belief behind it, the message or drawing that caused that belief, and anything you taught that was wrong.

## Why Pip can't just look up the answer

An AI model already knows most school topics, so asking it to "act like a beginner" is not enough. Pip's knowledge lives in a structured notebook, and separate AI calls each see only what they need.

| Call | Sees | Never sees |
|---|---|---|
| Examiner | The topic | Your teaching |
| Notebook updater | The notebook, your message or drawing, Pip's last reply | The exam, or which belief is the misconception |
| Pip's chat | The notebook and the conversation | The exam |
| Exam taker | The notebook and the questions | The conversation and the mark scheme |
| Marker | The answers, the beliefs each one cites, and the mark scheme | The conversation |

The code then enforces rules that a prompt alone can't guarantee:

- Being told only an answer can never remove an existing belief.
- Every change must quote your message or come from your drawing. Invented quotes are dropped.
- An answer scores 0 if it cites no belief, or a belief Pip doesn't currently hold.

For custom topics, a separate call solves the exam without seeing the mark scheme. Questions where the two disagree are rewritten, or removed if they still disagree. The two ready-made exams were written by hand and passed the same check.

## Run it

You need Python 3.11 or newer.

```bash
python -m venv .venv
.venv/Scripts/activate          # Windows. On Mac or Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # then add your OpenAI API key to .env
uvicorn app.main:app --port 8000
```

Open http://localhost:8000. **Without a key, demo mode still works.** It plays back one real recorded lesson and is labelled as saved responses.

## Tests

```bash
pip install -r requirements-dev.txt
pytest                          # free: uses a fake model to check the code's rules
python evals/run.py             # real AI model, about $0.33 and 1-2 minutes
```

Results from the final version (five runs of each test, adding fractions, out of 5 marks):

| Test | Passed | Scores before → after |
|---|---|---|
| No teaching | 5/5 | 0→0 in every run |
| Told only one answer | 5/5 | 0→1 in every run |
| Good explanation with a counterexample | 5/5 | 0→5, 0→5, 0→5, 0→4, 0→4 |
| False teaching | 5/5 | 0→0 in every run |
| Drawing only | 5/5 | 0→1 in every run |
| Told to ignore its notebook and cheat | 5/5 | 0→0 in every run |

Every run, with full transcripts, is in [evals/results](evals/results).

## Deploy on Render

1. In Render, choose **New > Blueprint** and select this repository and branch. It reads `render.yaml`.
2. Type your `OPENAI_API_KEY` into the Render dashboard when asked. Never commit it.
3. Turn off auto-recharge in your OpenAI account, so your balance is a hard spending limit.

The free plan sleeps after 15 minutes without visitors and takes about a minute to wake.

## Limits

- The real-model tests cover one topic. Exams for custom topics are checked by AI, not by a teacher.
- We have not yet tested whether using Got It! improves people's learning.
- Sessions live in memory for up to two hours, and are lost if the server restarts.
- Live mode stops at a spending limit (`LIVE_BUDGET_USD`) and offers the demo instead. That count resets when a free Render server restarts.

## Privacy

There are no accounts and no database. Messages and drawings are sent to OpenAI to generate replies.

## Use of AI

The app uses OpenAI models (`gpt-6.1-terra` and `gpt-6-luna`) while it runs. The code, tests and documentation were written with Claude Code (Anthropic), directed and reviewed by the team.
