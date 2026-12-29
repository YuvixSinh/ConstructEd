// Self-reported evidence stays separate from the correctness score.
export function reflectionFields(questionId, node) {
  const details = node("details", undefined, "practice-reflection");
  details.append(node("summary", "Add confidence and reasoning (optional)"));
  const confidenceLabel = node("label", "How confident are you?");
  const confidence = node("select");
  confidence.name = `confidence-${questionId}`;
  for (const [value, text] of [["", "Skip confidence"], ["low", "Low"], ["medium", "Medium"], ["high", "High"]]) {
    const option = node("option", text);
    option.value = value;
    confidence.append(option);
  }
  confidenceLabel.append(confidence);
  const reasonLabel = node("label", "Why did you choose this answer?");
  const reason = node("textarea");
  reason.name = `reason-${questionId}`;
  reason.rows = 2;
  reason.maxLength = 500;
  reasonLabel.append(reason);
  details.append(confidenceLabel, reasonLabel);
  return details;
}

export function answerWithReflection(questionId, data, skip = false) {
  const answer = { question_id: questionId, option_index: Number(data.get(questionId)) };
  if (!skip) {
    const confidence = data.get(`confidence-${questionId}`);
    const reason = String(data.get(`reason-${questionId}`) || "").trim().slice(0, 500);
    if (["low", "medium", "high"].includes(confidence)) answer.confidence = confidence;
    if (reason) answer.reason = reason;
  }
  return answer;
}
