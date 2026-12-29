// A local, self-rated recall queue. Ratings never change exam leaderboard scores.
export function setupReview({ api, profileId, show, goHome, openTopic, subjectName, levelName, showExcerpts }) {
  const $ = (id) => document.getElementById(id);
  const base = `/profiles/${encodeURIComponent(profileId)}/bot/reviews`;
  let current = null, queue = null, request = 0, loadRequest = 0, saving = false, returnToPlan = null, plannedKey = null, returnLabel = "plan";
  const date = (stamp) => new Date(stamp * 1000).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
  function element(tag, text, cls = "") {
    const node = document.createElement(tag); node.textContent = text; if (cls) node.className = cls; return node;
  }
  async function refresh() {
    const mine = ++request;
    try {
      const data = await api(base);
      if (mine !== request) return;
      queue = data;
      $("review-banner").hidden = !data.due_count && !data.next_due_at;
      $("review-status").textContent = data.due_count
        ? `${data.due_count} ${data.due_count === 1 ? "topic is" : "topics are"} ready to review.`
        : data.next_due_at ? `Next review ${date(data.next_due_at)}.` : "Teach a topic to add it to your recall queue.";
      $("review-start").disabled = !data.due_count && !data.next_due_at;
      $("review-start").textContent = data.due_count ? "Start review" : "Review early";
    } catch {
      if (mine === request) { $("review-status").textContent = "Review queue unavailable right now."; $("review-start").disabled = true; }
    }
  }
  async function load(early = false, topicKey = null) {
    const mine = ++loadRequest;
    $("review-card").hidden = $("review-empty").hidden = true; current = null;
    $("review-prompt").hidden = true;
    $("review-message").textContent = "Loading review queue…";
    try {
      const data = topicKey
        ? { items: [await api(`${base}/item?${new URLSearchParams({ topic_key: topicKey })}`)] }
        : await api(base + (early ? "?include_upcoming=true" : ""));
      if (mine !== loadRequest) return;
      current = data.items?.[0] || null;
      if (!current) {
        $("review-empty-title").textContent = data.next_due_at ? "You're caught up" : "No reviews scheduled";
        $("review-empty-detail").textContent = data.next_due_at ? `Next review ${date(data.next_due_at)}.` : "Teach a topic to add it to your queue.";
        $("review-early").hidden = !data.next_due_at;
        $("review-empty").hidden = false;
        $("review-message").textContent = "";
        return;
      }
      $("review-context").textContent = `${subjectName(current.subject)} · ${levelName(current.level)} · ${topicKey ? "Planned review" : early ? "Reviewing early" : `${data.due_count} due`}`;
      $("review-topic").textContent = current.topic;
      $("review-question").textContent = `Without looking, explain ${current.topic} in your own words. Include a reason or example.`;
      $("review-text").value = ""; $("review-revealed").hidden = true;
      $("review-excerpts").replaceChildren();
      $("review-reveal").hidden = false; $("review-card").hidden = false;
      $("review-message").textContent = "";
      const item = current;
      try {
        const prompt = await api(`${base}/prompt?${new URLSearchParams({ topic_key: item.topic_key })}`);
        if (mine === loadRequest && current === item && prompt.prompt) {
          $("review-question").textContent = "Complete this saved idea, then explain it in your own words.";
          $("review-prompt").textContent = prompt.prompt; $("review-prompt").hidden = false;
        }
      } catch { /* Topic-level recall remains available. */ }
    } catch { $("review-message").textContent = "Could not load reviews. Try refreshing the queue."; }
  }
  async function open() { returnToPlan = plannedKey = null; updateBack(); show("review"); await load(!queue?.due_count); }
  function updateBack() {
    $("review-back").textContent = returnToPlan ? `← Back to ${returnLabel}` : "← Back to home";
    $("review-home").textContent = returnToPlan ? `Back to ${returnLabel}` : "Back to home";
  }
  function back() {
    const callback = returnToPlan; returnToPlan = plannedKey = null; updateBack();
    if (callback) callback(); else goHome();
    refresh();
  }
  $("review-start").addEventListener("click", open);
  $("review-back").addEventListener("click", back);
  $("review-home").addEventListener("click", back);
  $("review-early").addEventListener("click", () => load(true));
  $("review-refresh").addEventListener("click", () => load(false, plannedKey));
  $("review-reveal").addEventListener("click", async () => {
    if (!current) return;
    const item = current, button = $("review-reveal"); button.disabled = true;
    try {
      const query = new URLSearchParams({ topic: item.topic, subject: item.subject, level: item.level });
      const data = await api(`/profiles/${encodeURIComponent(profileId)}/bot/notes/revision?${query}`);
      if (item !== current) return;
      const points = (data.revision?.sections || []).flatMap((section) => section.points || []);
      $("review-ideas").replaceChildren(...points.map((point) => element("li", point.text + (point.uncertain ? " · Needs review" : ""))));
      if (!points.length) $("review-ideas").append(element("li", "No current ideas were found."));
      $("review-revealed").hidden = false; button.hidden = true;
      $("review-message").textContent = "Compare your explanation, then rate your recall.";
      showExcerpts?.(item, $("review-text").value.trim());
    } catch { $("review-message").textContent = "Saved ideas could not be loaded. Try again."; }
    finally { button.disabled = false; }
  });
  $("review-notes").addEventListener("click", () => { if (current) openTopic(current); });
  for (const button of document.querySelectorAll("[data-rating]")) button.addEventListener("click", async () => {
    if (!current || saving) return;
    saving = true;
    const buttons = [...document.querySelectorAll("[data-rating]")]; buttons.forEach((b) => { b.disabled = true; });
    try {
      const result = await api(`${base}/rate`, { topic_key: current.topic_key, version: current.version,
        rating: button.dataset.rating, recall_text: $("review-text").value.trim() });
      if (returnToPlan) {
        current = null; $("review-card").hidden = true; $("review-empty").hidden = false;
        $("review-empty-title").textContent = "Review saved";
        $("review-empty-detail").textContent = `Next review ${date(result.next_due_at)}.`;
        $("review-early").hidden = true; $("review-message").textContent = `Your ${returnLabel} will update when you return.`;
        await refresh(); return;
      }
      await load(); await refresh();
      $("review-message").textContent = `Review saved. Next review ${date(result.next_due_at)}.${current ? " Continue with the next topic." : ""}`;
    } catch (error) {
      $("review-message").textContent = error.status === 409 ? "This review changed. Refresh the queue." : "Review could not be saved. Try again.";
    } finally { saving = false; buttons.forEach((b) => { b.disabled = false; }); }
  });
  async function openTopic(topicKey, onReturn, label = "plan") {
    returnLabel = label; returnToPlan = onReturn; plannedKey = topicKey; updateBack(); show("review"); await load(true, topicKey);
  }
  return { refresh, openTopic };
}
