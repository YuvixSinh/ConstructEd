// The drawing pad. Every stroke is kept, so undo simply redraws without the last one.
export class Pad {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.actions = [];
    this.stroke = null;
    this.tool = "pen";
    this.locked = false;
    canvas.addEventListener("pointerdown", (e) => this.start(e));
    canvas.addEventListener("pointermove", (e) => this.move(e));
    for (const end of ["pointerup", "pointercancel"]) canvas.addEventListener(end, () => (this.stroke = null));
    this.redraw();
  }
  get empty() {
    const last = this.actions.map((a) => a.clear).lastIndexOf(true);
    return !this.actions.slice(last + 1).some((a) => a.tool === "pen" || a.image);
  }
  point(e) {
    const r = this.canvas.getBoundingClientRect();
    return [((e.clientX - r.left) * this.canvas.width) / r.width, ((e.clientY - r.top) * this.canvas.height) / r.height];
  }
  start(e) {
    if (this.locked || e.button > 0 || this.stroke) return;
    e.preventDefault();
    this.canvas.setPointerCapture(e.pointerId);
    this.stroke = { tool: this.tool, points: [this.point(e)] };
    this.actions.push(this.stroke);
    this.redraw();
  }
  move(e) {
    if (!this.stroke) return;
    const moves = e.getCoalescedEvents?.() ?? [];
    for (const ev of moves.length ? moves : [e]) this.stroke.points.push(this.point(ev));
    this.redraw();
  }
  undo() { this.actions.pop(); this.stroke = null; this.redraw(); }
  clear() { if (!this.empty) this.actions.push({ clear: true }); this.redraw(); }
  reset() { this.actions = []; this.stroke = null; this.redraw(); }
  show(image) { this.actions = [{ image }]; this.redraw(); }
  redraw() {
    const { ctx, canvas } = this;
    const blank = () => { ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, canvas.width, canvas.height); };
    blank();
    ctx.lineCap = ctx.lineJoin = "round";
    for (const a of this.actions) {
      if (a.clear) { blank(); continue; }
      if (a.image) {
        const k = Math.min(canvas.width / a.image.width, canvas.height / a.image.height);
        const w = a.image.width * k, h = a.image.height * k;
        ctx.drawImage(a.image, (canvas.width - w) / 2, (canvas.height - h) / 2, w, h);
        continue;
      }
      ctx.strokeStyle = a.tool === "pen" ? "#1d1d1f" : "#fff";
      ctx.lineWidth = a.tool === "pen" ? 6 : 44;
      ctx.beginPath();
      ctx.moveTo(...a.points[0]);
      if (a.points.length === 1) ctx.lineTo(a.points[0][0] + 0.1, a.points[0][1]);
      for (const p of a.points.slice(1)) ctx.lineTo(...p);
      ctx.stroke();
    }
  }
  png() { return this.canvas.toDataURL("image/png"); }
}
