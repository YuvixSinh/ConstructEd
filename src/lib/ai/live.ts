import { z } from "zod";
import { AppError, type Question } from "@/lib/contracts";

type Environment = Record<string, string | undefined>;
export function liveAvailable(env: Environment = process.env): boolean {
  return Boolean(env.OPENAI_API_KEY?.trim() && env.OPENAI_MODEL?.trim());
}
type Options = { apiKey?: string; model?: string; fetcher?: typeof fetch };
const replySchema = z.object({ question: z.string().min(8).max(200) }).strict();
const envelopeSchema = z.object({
  choices: z.array(z.object({ message: z.object({ content: z.string().nullable() }) })).min(1),
});

export function createLiveDialogue(
  options: Options = {
    apiKey: process.env.OPENAI_API_KEY,
    model: process.env.OPENAI_MODEL,
  },
) {
  return async (goal: Question, learnerText: string): Promise<Question> => {
    if (!options.apiKey || !options.model)
      throw new AppError("LIVE_UNAVAILABLE", "Live dialogue is not configured.", 503);
    try {
      const response = await (options.fetcher ?? fetch)(
        "https://api.openai.com/v1/chat/completions",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Authorization: "Bearer " + options.apiKey,
          },
          signal: AbortSignal.timeout(15000),
          body: JSON.stringify({
            model: options.model,
            messages: [
              {
                role: "system",
                content:
                  "You are a curious beginner learning photosynthesis from a student. Ask one short, age-appropriate question about the supplied teaching goal. Rephrase the suggested question without supplying the answer. Return only the requested JSON.",
              },
              {
                role: "user",
                content: JSON.stringify({ goal: goal.text, learnerExplanation: learnerText }),
              },
            ],
            response_format: {
              type: "json_schema",
              json_schema: {
                name: "beginner_question",
                strict: true,
                schema: {
                  type: "object",
                  properties: { question: { type: "string" } },
                  required: ["question"],
                  additionalProperties: false,
                },
              },
            },
          }),
        },
      );
      if (!response.ok) throw new Error("Provider unavailable");
      const envelope = envelopeSchema.parse(await response.json());
      const data = replySchema.parse(JSON.parse(envelope.choices[0].message.content ?? "null"));
      const question = data.question.trim();
      if (
        !question.endsWith("?") ||
        (question.match(/\?/g) ?? []).length !== 1 ||
        /[\r\n]/.test(question)
      )
        throw new Error("Invalid question");
      return { ...goal, text: question };
    } catch {
      throw new AppError(
        "LIVE_UNAVAILABLE",
        "Live dialogue is unavailable. Your draft is safe to retry.",
        503,
      );
    }
  };
}
