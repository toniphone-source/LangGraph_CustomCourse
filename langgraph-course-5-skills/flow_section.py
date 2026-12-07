"""
"How it works" walkthroughs and "where you stand" status for course.html.
Used by build_site.py. You don't need to edit this file.

- flows.json (next to this file) holds one walkthrough per module: a small graph (nodes, edges) and
  the steps through it, each with the state at that moment.
- run_status() runs every exercise's self-check while the page is built, so the page can show where
  YOUR code stands right now.
"""
import datetime
import html
import json
import os
import pathlib
import re
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent


def load_flows():
    path = HERE / "flows.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# ---------------------------------------------------------------------------
# Status: run each self-check
# ---------------------------------------------------------------------------
def run_status(modules):
    """{folder: {"status": "done"|"progress"|"todo"|"error", "passed": n, "failed": m, "next": "..."}}"""
    if "--no-status" in sys.argv:
        return {}
    python = HERE / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        python = pathlib.Path(sys.executable)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    results = {}
    for folder, *_rest in modules:
        run_args = _rest[3] if len(_rest) > 3 else ""
        args = ["test"] if run_args.strip() == "test" else []
        exercise = HERE / folder / "exercise.py"
        if not exercise.exists():
            continue
        try:
            out = subprocess.run([str(python), str(exercise), *args], cwd=HERE, capture_output=True, text=True,
                                 timeout=120, env=env, stdin=subprocess.DEVNULL, encoding="utf-8", errors="replace")
            text = out.stdout + out.stderr
        except subprocess.TimeoutExpired:
            results[folder] = {"status": "error", "passed": 0, "failed": 0, "next": "The self-check didn't finish (an endless loop?)"}
            continue
        passed = len(re.findall(r"\[PASS\]", text))
        fails = [l.strip() for l in text.splitlines() if "[FAIL]" in l or "[NOK]" in l]
        if fails:
            status = "progress" if passed else "todo"
            nxt = fails[0].replace("[FAIL]", "").replace("[NOK]", "").strip()
        elif passed and "Traceback" not in out.stdout:
            status, nxt = "done", ""
        else:
            status, nxt = "error", "The exercise crashed before the self-check could run."
        results[folder] = {"status": status, "passed": passed, "failed": len(fails), "next": nxt[:220]}
        print(f"  status {folder:28} {status:8} ({passed} pass, {len(fails)} fail)")
    return results


STATUS_LABEL = {
    "done": ("✅", "All checks pass"),
    "progress": ("🟡", "In progress"),
    "todo": ("⚪", "Not started"),
    "error": ("🔴", "Doesn't run yet"),
}


def status_banner(folder, status):
    s = status.get(folder)
    if not s:
        return ""
    icon, label = STATUS_LABEL[s["status"]]
    detail = ""
    if s["status"] == "done":
        detail = f"{s['passed']} check{'s' if s['passed'] != 1 else ''} passing. Scroll to <b>How it works</b> at the bottom to see the whole flow."
    elif s["next"]:
        detail = f"{s['passed']} passing so far. Next to fix: <code>{html.escape(s['next'])}</code>"
    return (f'<div class="where-you-stand ws-{s["status"]}"><span class="ws-icon">{icon}</span>'
            f'<div><b>Your exercise right now: {label}</b><br><span>{detail}</span></div></div>')


def course_map(modules, status, flows):
    """The 'Where you stand' panel for the start page."""
    if not status:
        return ""
    rows, last_done, next_up = [], None, None
    for folder, badge, title, *_ in modules:
        s = status.get(folder)
        if not s:
            continue
        icon, label = STATUS_LABEL[s["status"]]
        if s["status"] == "done":
            last_done = (folder, badge, title)
        elif next_up is None:
            next_up = (folder, badge, title)
        rows.append(f'<tr><td><span class="nav-badge">{badge}</span></td><td><a href="#{folder}">{html.escape(title)}</a></td>'
                    f'<td>{icon} {label}</td><td class="ws-num">{s["passed"]} ✓ · {s["failed"]} ✗</td></tr>')
    when = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    summary = []
    if last_done:
        summary.append(f'Last finished: <a href="#{last_done[0]}">Module {last_done[1]} · {html.escape(last_done[2])}</a> '
                       f'(open it and click <b>Show how it works</b> at the bottom for a refresher).')
    if next_up:
        summary.append(f'Next: <a href="#{next_up[0]}">Module {next_up[1]} · {html.escape(next_up[2])}</a>.')
    else:
        summary.append("Every module passes. Course complete! 🎉")
    return (f'<section class="course-map"><h2>Where you stand</h2><p>{" ".join(summary)}</p>'
            f'<div class="cm-wrap"><table class="cm"><thead><tr><th></th><th>Module</th><th>Your exercise</th><th>Checks</th></tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table></div>'
            f'<p class="cm-note">Measured by running every self-check on {when}. Rebuild to refresh: '
            f'<code>.\\.venv\\Scripts\\python build_site.py</code></p></section>')


# ---------------------------------------------------------------------------
# The walkthrough widget
# ---------------------------------------------------------------------------
def flow_html(folder, flows):
    flow = flows.get(folder)
    if not flow:
        return ""
    details = "".join(f"<li>{d}</li>" for d in flow.get("details", []))
    data = json.dumps(flow).replace("</", "<\\/")
    return f"""
  <details class="peek flow-peek">
  <summary>Show how it works: a step-by-step walkthrough of this exercise (spoiler: finish the exercise first!)</summary>
  <section class="flow-widget" data-id="{folder}">
    <p class="eyebrow-flow">How it works</p>
    <h2>{html.escape(flow.get("title", "How this exercise works"))}</h2>
    <p class="flow-intro">{flow.get("intro", "Press <b>Next</b> to follow one run through the graph. The highlighted step is running; the state card shows every value at that moment (green = new, orange = changed).")}</p>
    <div class="flow-box">
      <div class="flow-graph"></div>
      <div class="flow-controls">
        <button class="btn flow-prev">Back</button>
        <button class="btn primary flow-next">Next</button>
        <button class="btn flow-play">Play</button>
        <button class="btn flow-reset">Reset</button>
        <span class="flow-count"></span>
      </div>
      <p class="flow-note"></p>
      <div class="flow-panels">
        <div class="flow-left">
          <p class="flow-label">This step returned</p><div class="flow-ret"></div>
          <div class="flow-extra-wrap"><p class="flow-label">Detail</p><div class="flow-extra"></div></div>
        </div>
        <div><p class="flow-label">State</p><div class="flow-state"></div></div>
      </div>
    </div>
    <h3 class="flow-details-title">Important details</h3>
    <ul class="flow-details">{details}</ul>
    <script type="application/json" class="flow-data">{data}</script>
  </section>
  </details>"""


FLOW_CSS = r"""
.where-you-stand { display: flex; gap: 12px; align-items: flex-start; border: 1px solid var(--line); border-radius: 12px; padding: 12px 14px; margin: 14px 0 4px; background: var(--surface); font-size: 0.95rem; }
.where-you-stand .ws-icon { font-size: 1.4rem; line-height: 1; }
.where-you-stand.ws-done { border-color: var(--accent); }
.where-you-stand.ws-progress { border-color: var(--warn); }
.where-you-stand span { color: var(--muted); }
.course-map { margin: 8px 0 28px; padding: 18px; border: 2px solid var(--accent); border-radius: 14px; background: var(--surface); }
.course-map h2 { margin-top: 0 !important; border: none !important; padding: 0 !important; }
.cm-wrap { overflow-x: auto; }
table.cm { display: table; }
.cm td, .cm th { white-space: nowrap; }
.cm .ws-num { font-variant-numeric: tabular-nums; color: var(--muted); }
.cm-note { color: var(--muted); font-size: 0.85rem; }
.flow-peek { margin-top: 2em; }
.flow-peek > summary { color: var(--accent); }
.flow-widget { margin-top: 1em; display: grid; gap: 12px; }
.flow-widget h2 { margin: 0; border: none; padding: 0; }
.eyebrow-flow { margin: 0; font: 600 12px/1 ui-monospace, Consolas, monospace; letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
.flow-intro { margin: 0; color: var(--muted); }
.flow-box { border: 1px solid var(--line); border-radius: 14px; background: var(--surface); overflow: hidden; }
.flow-graph { padding: 14px; overflow-x: auto; border-bottom: 1px solid var(--line); }
.flow-graph svg { display: block; width: 100%; max-width: 760px; margin: 0 auto; height: auto; min-width: 460px; color: var(--text); }
.flow-graph text { font: 12.5px system-ui, sans-serif; fill: currentColor; }
.flow-graph .fl-sub { font: 10.5px ui-monospace, Consolas, monospace; fill: var(--muted); }
.flow-graph .fl-lbl { font: 11px ui-monospace, Consolas, monospace; fill: var(--muted); }
.flow-graph .fl-box { fill: var(--surface); stroke: var(--accent); stroke-width: 1.6; transition: fill .2s, stroke-width .2s; }
.flow-graph .fl-term { fill: var(--text); }
.flow-graph .fl-term-t { fill: var(--surface); font: 600 10.5px ui-monospace, Consolas, monospace; }
.flow-graph .fl-edge { fill: none; stroke: var(--muted); stroke-width: 1.6; }
.flow-graph .fl-edge.dashed { stroke-dasharray: 6 5; }
.flow-graph .fl-edge.on { stroke: var(--warn); stroke-width: 2.6; }
.flow-graph .fl-ah { fill: var(--muted); }
.flow-graph .fl-ah.on { fill: var(--warn); }
.flow-graph g.on .fl-box { fill: var(--warn-soft); stroke: var(--warn); stroke-width: 2.6; }
.flow-graph g.on .fl-term { fill: var(--warn); }
.flow-graph g.done .fl-box { fill: var(--bg); }
.flow-controls { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; padding: 10px 14px; border-bottom: 1px solid var(--line); }
.flow-count { margin-left: auto; font: 600 13px ui-monospace, Consolas, monospace; color: var(--muted); }
.flow-note { margin: 0; padding: 12px 14px; border-bottom: 1px solid var(--line); min-height: 3.2em; }
.flow-note b { color: var(--warn); }
.flow-panels { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; padding: 14px; }
@media (max-width: 760px) { .flow-panels { grid-template-columns: minmax(0, 1fr); } }
.flow-label { margin: 0 0 6px; font: 600 11px ui-monospace, Consolas, monospace; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.flow-ret, .flow-extra { font: 12.5px/1.55 ui-monospace, Consolas, monospace; background: var(--bg); border: 1px dashed var(--line); border-radius: 8px; padding: 9px 11px; white-space: pre-wrap; overflow-wrap: anywhere; }
.flow-extra-wrap { margin-top: 12px; }
.flow-state { border: 2px solid var(--warn); border-radius: 12px; background: var(--warn-soft); padding: 4px; }
.flow-state table { display: table; width: 100%; margin: 0; border-collapse: collapse; font: 12.5px/1.45 ui-monospace, Consolas, monospace; }
.flow-state td { padding: 6px 9px; border: none; vertical-align: top; }
.flow-state td:first-child { color: var(--muted); width: 1%; white-space: nowrap; }
.flow-state td:last-child { overflow-wrap: anywhere; }
.flow-state tr.added td { background: var(--accent-soft); }
.flow-state tr.added td:last-child::after { content: "  new"; color: var(--accent); font-weight: 600; }
.flow-state tr.changed td { background: var(--surface); }
.flow-state tr.changed td:last-child::after { content: "  changed"; color: var(--warn); font-weight: 600; }
.flow-list { display: grid; gap: 4px; }
.flow-item { padding: 3px 7px; border-radius: 6px; border: 1px solid var(--line); background: var(--surface); }
.flow-item.new { background: var(--accent-soft); border-color: var(--accent); }
.flow-details { margin: 0; padding-left: 1.2em; }
.flow-details li { margin-bottom: .4em; }
.flow-details-title { margin: 8px 0 0; }
"""

FLOW_JS = r"""
<script>
(() => {
  const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  const COLW = 200, ROWH = 86, PADX = 40, PADY = 58;

  function geometry(flow) {
    const nodes = {};
    let maxC = 0, maxR = 0;
    for (const n of flow.nodes) {
      maxC = Math.max(maxC, n.col); maxR = Math.max(maxR, n.row);
      // box width follows the text (label ~7.2px per character, sub ~6.4px), between 130 and 188 px
      const fit = Math.max(n.label.length * 7.2, (n.sub || "").length * 6.4) / 2 + 12;
      nodes[n.id] = { ...n, cx: PADX + 65 + n.col * COLW, cy: PADY + 26 + n.row * ROWH,
                      hw: n.term ? 34 : Math.min(94, Math.max(65, Math.ceil(fit))), hh: n.term ? 16 : (n.sub ? 24 : 22) };
    }
    return { nodes, w: PADX * 2 + 130 + maxC * COLW, h: PADY * 2 + 52 + maxR * ROWH };
  }

  function edgePath(f, t) {
    const bez = (p0, p1, p2, p3) => ({ d: `M${p0[0]},${p0[1]} C${p1[0]},${p1[1]} ${p2[0]},${p2[1]} ${p3[0]},${p3[1]}`,
      m: [0.125 * p0[0] + 0.375 * p1[0] + 0.375 * p2[0] + 0.125 * p3[0], 0.125 * p0[1] + 0.375 * p1[1] + 0.375 * p2[1] + 0.125 * p3[1]] });
    if (f.id === t.id) {
      const a = [f.cx - 22, f.cy - f.hh], b = [f.cx + 22, f.cy - f.hh - 2];
      const r = bez(a, [a[0] - 14, a[1] - 56], [b[0] + 14, b[1] - 56], b); r.m = [f.cx, f.cy - f.hh - 46]; return r;
    }
    if (f.row === t.row && t.col > f.col) {
      const a = [f.cx + f.hw, f.cy], b = [t.cx - t.hw - 3, t.cy];
      return { d: `M${a[0]},${a[1]} L${b[0]},${b[1]}`, m: [(a[0] + b[0]) / 2, a[1] - 8] };
    }
    if (f.row === t.row && t.col < f.col) {             // back edge: arc ABOVE the boxes
      const a = [f.cx, f.cy - f.hh], b = [t.cx, t.cy - t.hh - 3];
      const r = bez(a, [a[0], a[1] - 50], [b[0], b[1] - 50], b); r.m[1] -= 6; return r;
    }
    if (f.col === t.col) {
      const down = t.cy > f.cy;
      const a = [f.cx, down ? f.cy + f.hh : f.cy - f.hh], b = [t.cx, down ? t.cy - t.hh - 3 : t.cy + t.hh + 3];
      return { d: `M${a[0]},${a[1]} L${b[0]},${b[1]}`, m: [a[0] + 8, (a[1] + b[1]) / 2 + 4], anchor: "start" };
    }
    if (t.col > f.col) {
      const a = [f.cx + f.hw, f.cy + (t.cy > f.cy ? 6 : -6)], b = [t.cx - t.hw - 3, t.cy], mx = (a[0] + b[0]) / 2;
      const r = bez(a, [mx, a[1]], [mx, b[1]], b);
      r.anchor = "end"; r.m = [r.m[0] - 7, r.m[1] + 4];    // label beside the curve, not on it
      return r;
    }
    const a = [f.cx - f.hw, f.cy], b = [t.cx + t.hw + 3, t.cy], mx = (a[0] + b[0]) / 2;
    return bez(a, [mx, a[1]], [mx, b[1]], b);
  }

  function draw(el, flow, id) {
    const g = geometry(flow);
    let s = `<svg viewBox="0 0 ${g.w} ${g.h}" role="img" aria-label="${esc(flow.title || "")}"><defs>`;
    for (const on of [false, true]) s += `<marker id="${id}-ah${on ? "on" : ""}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path class="fl-ah${on ? " on" : ""}" d="M0,0 L10,5 L0,10 z"/></marker>`;
    s += "</defs>";
    for (const e of flow.edges) {
      const p = edgePath(g.nodes[e.from], g.nodes[e.to]);
      s += `<path class="fl-edge${e.dashed ? " dashed" : ""}" data-e="${e.from}>${e.to}" d="${p.d}" marker-end="url(#${id}-ah)"/>`;
      if (e.label) s += `<text class="fl-lbl" x="${p.m[0]}" y="${p.m[1]}" text-anchor="${p.anchor || "middle"}">${esc(e.label)}</text>`;
    }
    for (const n of Object.values(g.nodes)) {
      if (n.term) {
        s += `<g data-n="${n.id}"><rect class="fl-term" x="${n.cx - n.hw}" y="${n.cy - n.hh}" width="${n.hw * 2}" height="${n.hh * 2}" rx="${n.hh}"/><text class="fl-term-t" x="${n.cx}" y="${n.cy + 4}" text-anchor="middle">${esc(n.label)}</text></g>`;
      } else {
        const two = !!n.sub;
        s += `<g data-n="${n.id}"><rect class="fl-box" x="${n.cx - n.hw}" y="${n.cy - n.hh}" width="${n.hw * 2}" height="${n.hh * 2}" rx="9"/>` +
             `<text x="${n.cx}" y="${n.cy + (two ? -2 : 4)}" text-anchor="middle" font-weight="600">${esc(n.label)}</text>` +
             (two ? `<text class="fl-sub" x="${n.cx}" y="${n.cy + 13}" text-anchor="middle">${esc(n.sub)}</text>` : "") + "</g>";
      }
    }
    el.innerHTML = s + "</svg>";
  }

  function valueHTML(now, was) {
    if (Array.isArray(now)) {
      const before = Array.isArray(was) ? was.length : 0;
      if (!now.length) return "[ ]  (empty list)";
      return `<div class="flow-list">${now.map((v, k) => `<div class="flow-item${was !== undefined && k >= before ? " new" : ""}">[${k}] ${esc(v)}</div>`).join("")}</div>`;
    }
    return esc(now);
  }

  function setup(widget) {
    const flow = JSON.parse(widget.querySelector(".flow-data").textContent);
    const id = "fw-" + widget.dataset.id;
    const q = (c) => widget.querySelector(c);
    draw(q(".flow-graph"), flow, id);
    const keys = flow.keys || Object.keys(flow.steps[0].state || {});
    let i = 0, timer = null;

    function render() {
      const st = flow.steps[i], prev = i ? flow.steps[i - 1] : null;
      const at = [].concat(st.at || []);
      const seen = new Set(flow.steps.slice(0, i).flatMap((x) => [].concat(x.at || [])));
      widget.querySelectorAll("g[data-n]").forEach((g) => {
        g.classList.toggle("on", at.includes(g.dataset.n));
        g.classList.toggle("done", seen.has(g.dataset.n) && !at.includes(g.dataset.n));
      });
      widget.querySelectorAll(".fl-edge").forEach((p) => {
        const on = p.dataset.e === st.edge;
        p.classList.toggle("on", on);
        p.setAttribute("marker-end", `url(#${id}-ah${on ? "on" : ""})`);
      });
      q(".flow-note").innerHTML = st.note || "";
      q(".flow-ret").textContent = st.ret || "—";
      q(".flow-extra-wrap").hidden = !st.extra;
      q(".flow-extra").innerHTML = st.extra ? esc(st.extra) : "";
      const rows = keys.map((k) => {
        const now = (st.state || {})[k], was = prev ? (prev.state || {})[k] : undefined;
        if (now === undefined) return "";
        let cls = "";
        if (prev && JSON.stringify(now) !== JSON.stringify(was)) cls = (was === undefined || was === "—") ? "added" : "changed";
        if (Array.isArray(now)) cls = "";
        return `<tr class="${cls}"><td>${esc(k)}</td><td>${valueHTML(now, prev ? was : undefined)}</td></tr>`;
      }).join("");
      q(".flow-state").innerHTML = `<table>${rows}</table>`;
      q(".flow-count").textContent = `step ${i + 1} / ${flow.steps.length}`;
      q(".flow-prev").disabled = i === 0;
      q(".flow-next").disabled = i === flow.steps.length - 1;
    }
    const stop = () => { clearInterval(timer); timer = null; q(".flow-play").textContent = "Play"; };
    q(".flow-next").addEventListener("click", () => { stop(); if (i < flow.steps.length - 1) { i++; render(); } });
    q(".flow-prev").addEventListener("click", () => { stop(); if (i > 0) { i--; render(); } });
    q(".flow-reset").addEventListener("click", () => { stop(); i = 0; render(); });
    q(".flow-play").addEventListener("click", () => {
      if (timer) return stop();
      if (i === flow.steps.length - 1) i = 0;
      render(); q(".flow-play").textContent = "Pause";
      timer = setInterval(() => { if (i < flow.steps.length - 1) { i++; render(); } else stop(); }, 2200);
    });
    render();
  }
  document.querySelectorAll(".flow-widget").forEach(setup);
})();
</script>
"""

