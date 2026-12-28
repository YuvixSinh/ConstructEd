# TeachBack v1 demo and rehearsal

The v1 website delivers a private Photosynthesis teaching loop. The guided demo runs without an API key. Use it for a predictable walkthrough and keep optional live dialogue separate from the demonstration.

## Setup and launch

1. Install Node.js 22.13 or newer and run `npm ci` in the repository root.
2. On Windows, open `Start-TeachBack.cmd`. The launcher opens `http://127.0.0.1:3000` when the website is ready.
3. On macOS or Linux, use `npm run app:start`. Add `-- --no-open` to leave the browser closed.
4. To stop the launched server, open `Stop-TeachBack.cmd` on Windows or run `npm run app:stop` on any supported platform.

The launcher records its process and logs under `.local/`. Set `TEACHBACK_PORT` before starting to use a different port. For a foreground development session, use `npm run dev` and stop it with Ctrl+C. The stop launcher only stops its own recorded instance.

## Two-minute short walkthrough

| Step | Action | Expected view |
| --- | --- | --- |
| 1 | Select **Start teaching**, choose **Text** and **Guided demo**, then select **Start session**. | The Photosynthesis workspace opens with a beginner question and an empty learning record. |
| 2 | Enter `Plants get food from soil.` and select **Send explanation**. | The conversation acknowledges the turn and the record marks the claim for revisit. |
| 3 | Enter `Carbon dioxide supplies the carbon in sugar.` and send. | The carbon relationship becomes demonstrated. Select **Map**, then the carbon relationship, to inspect the source excerpt. |
| 4 | Switch between **Brain**, **Tree**, **Map** and **Timeline**. | Each view reflects the confirmed record. Close the evidence dialog to continue. |
| 5 | Select **End session** and review the teaching report. | Strengths, revisits and the next step appear for the current revision. An incomplete report is available at any point. |
| 6 | Select **Run practice check**. | The Bot Knowledge Check shows a result breakdown and supported or not-yet-taught paths. **View reflection** returns to the report. |
| 7 | Select **Reteach this idea** on the report or return to the workspace. | The same session opens with a suggested goal. Use **Pause** and **My sessions** to demonstrate resuming. |

## Full teaching loop rehearsal

The short walkthrough intentionally ends early. To demonstrate transfer and synthesis, start a fresh guided session and send the following statements one at a time. These examples match the v1 topic criteria.

1. `Light provides energy for photosynthesis.`
2. `Carbon dioxide supplies the carbon in sugar.`
3. `Water is a material input for photosynthesis.`
4. `Photosynthesis makes sugars.`
5. `Photosynthesis releases oxygen.`
6. `Sugar stores chemical energy.`
7. `Light provides energy, not matter.`

After the core links are demonstrated, answer the darkness scenario with `Without light, sugar production stops because photosynthesis needs light energy.` Then send a synthesis such as `Plants use light energy to make sugars from carbon dioxide and water. Oxygen is released, and sugars store chemical energy.` Review the report and run the private practice check. If a link remains developing or marked for revisit, inspect its evidence and follow the next question.

## Optional speech and live dialogue

- Voice and Hybrid use browser speech support. Start recording only when ready, review the editable transcript and explicitly send it. If permission is denied or speech is unsupported, switch to Text.
- Read-aloud is optional. Settings offer theme, motion, text size and contrast preferences for the browser.
- Live AI requires `OPENAI_API_KEY` and `OPENAI_MODEL` in `.env.local`. Restart after changing the configuration. Live dialogue sends the explanation and teaching goal to OpenAI and may incur charges. Choose **Guided demo** for the predictable offline path.
- If a live request fails, retry the preserved draft. A separate guided demo can be started from the topic picker.

## Scope and limitations

- v1 covers Photosynthesis and private practice. Public rankings, shared classroom accounts and additional topic packs are not available.
- Session data is stored locally in `.local/teachback.sqlite` by default. The browser keeps references to its sessions and drafts. A different browser may not list them.
- The learning record and practice score describe the current session evidence. They do not certify mastery or permanently train an AI model.
- Guided responses and evidence criteria are curated. Live AI can vary its wording. Speech availability depends on the browser and its settings.

## Rehearsal checks

- Verify the source excerpt shown in the evidence dialog matches the sent turn.
- Refresh the workspace, then pause and resume from **My sessions**.
- Try a narrow viewport, keyboard navigation and text fallback for speech.
- Check `npm test`, `npm run typecheck`, `npm run lint` and `npm run build`. For browser checks, run `npm run browser:install` followed by `npm run test:e2e`.
