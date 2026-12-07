"""
Builds course.html: the whole course as one local web page you can open in Chrome.

Re-run this after editing any LESSON.md or exercise file:
    .\\.venv\\Scripts\\python build_site.py
"""
import html
import json
import pathlib
import re

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from flow_section import FLOW_CSS, FLOW_JS, course_map, flow_html, load_flows, run_status

COURSE = pathlib.Path(__file__).resolve().parent
OUT = COURSE / "course.html"

# folder, badge, title, minutes, run arguments, solution file
MODULES = [
    # folder, badge, title, minutes, "try" = no Claude in it, solution file(s) joined by "|"
    ('module1_call_cost', '1', 'What one call costs', 20, '', 'module1_call_cost.py'),
    ('module2_tracing', '2', 'Tracing a run', 30, '', 'module2_tracing.py'),
    ('module3_cost_per_task', '3', 'Cost per task', 25, '', 'module3_cost_per_task.py'),
    ('module4_latency', '4', 'Where the time goes', 25, '', 'module4_latency.py'),
    ('module5_debugging', '5', 'Debugging an execution', 30, '', 'module5_debugging.py'),
    ('module6_caching', '6', 'Cutting cost 1: caching and lean context', 30, '', 'module6_caching.py'),
    ('module7_tradeoffs', '7', 'Cutting cost 2: effort, output, model, batch', 30, '', 'module7_tradeoffs.py'),
    ('module8_monitoring', '8', 'Monitoring and alerts', 25, '', 'module8_monitoring.py'),
    ('final_challenge', '★', 'Five times cheaper, not one answer worse', 30, '', 'final_challenge.py'),
]


def vscode_link(path: pathlib.Path) -> str:
    # Placeholder: the page turns it into a real vscode:// link using its own location,
    # so the links keep working wherever the course folder is unzipped.
    return "vscode-rel:" + path.relative_to(COURSE).as_posix()


def md_to_html(text: str) -> str:
    # Python-Markdown needs a blank line before a list; GitHub doesn't. Add it outside code blocks.
    parts = re.split(r"(```.*?```)", text, flags=re.S)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r"(?m)^((?!- |\d+\. |\s).+)\n(- |\d+\. )", r"\1\n\n\2", parts[i])
    text = "".join(parts)
    return markdown.markdown(
        text,
        extensions=["tables", "fenced_code", "codehilite"],
        extension_configs={"codehilite": {"guess_lang": False, "css_class": "hl"}},
    )


def code_to_html(code: str) -> str:
    return highlight(code, PythonLexer(), HtmlFormatter(cssclass="hl"))


def home_html() -> str:
    readme = (COURSE / "README.md").read_text(encoding="utf-8")
    readme = readme.split("## Progress tracker")[0]               # progress is tracked by the page
    readme = re.sub(r"### Running an exercise.*?(?=\n---)", "", readme, flags=re.S)  # shown per module
    for folder, *_ in MODULES:
        readme = readme.replace(f"({folder}/LESSON.md)", f"(#{folder})")
    return md_to_html(readme)


def module_html(folder, badge, title, minutes, run_args, solution) -> str:
    lesson = (COURSE / folder / "LESSON.md").read_text(encoding="utf-8")
    exercise_path = COURSE / folder / "exercise.py"
    lesson = lesson.replace("(exercise.py)", f"({vscode_link(exercise_path)})")
    lesson = lesson.replace("(../course_helpers.py)", f"({vscode_link(COURSE / 'course_helpers.py')})")
    def local_link(m):   # any link to a course file -> open it in VS Code
        target = (COURSE / folder / m.group(1)).resolve()
        if target.exists() and (target == COURSE or COURSE in target.parents):
            return f"]({vscode_link(target)})"
        return m.group(0)
    lesson = re.sub(r"\]\((?!https?:|#|vscode)([^)\s]+)\)", local_link, lesson)
    body = md_to_html(lesson)

    exercise_code = exercise_path.read_text(encoding="utf-8")
    solution_code = "\n\n".join(f"# ===== {f} =====\n" + (COURSE / "solutions" / f).read_text(encoding="utf-8")
                                for f in solution.split("|"))
    run_cmd = f".\\.venv\\Scripts\\python {folder}\\exercise.py"
    chat_cmd = f".\\.venv\\Scripts\\python {folder}\\exercise.py live"

    fake_cmd = chat_cmd.replace(" live", " fake")
    try_cmd = chat_cmd.replace(" live", " try")
    if run_args == "try":
        chat_row = f"""
        <p class="step-label">All TODOs <code>[OK]</code>? Try it yourself (plain Python, no Claude, free):</p>
        <div class="cmd"><code>{html.escape(try_cmd)}</code><button class="copy" data-copy="{html.escape(try_cmd)}">Copy</button></div>"""
    else:
        chat_row = f"""
        <p class="step-label">All TODOs <code>[OK]</code>? Try it for free with the pretend Claude:</p>
        <div class="cmd"><code>{html.escape(fake_cmd)}</code><button class="copy" data-copy="{html.escape(fake_cmd)}">Copy</button></div>
        <p class="step-label">Or with the real Claude (needs an API key, costs a few cents):</p>
        <div class="cmd"><code>{html.escape(chat_cmd)}</code><button class="copy" data-copy="{html.escape(chat_cmd)}">Copy</button></div>"""

    return f"""
<section class="module" id="{folder}" data-minutes="{minutes}" hidden>
  <div class="module-head">
    <span class="badge">{badge}</span>
    <div>
      <p class="eyebrow">Module {badge} · {minutes} min</p>
      <h1 class="module-title">{html.escape(title)}</h1>
    </div>
    <div class="timer" data-seconds="{minutes * 60}">
      <span class="timer-display">{minutes:02d}:00</span>
      <button class="timer-btn">Start timer</button>
    </div>
  </div>

  <article class="lesson">{body}</article>

  <div class="task">
    <h2>Do the exercise</h2>
    <ol class="task-steps">
      <li>
        <p class="step-label">Open the exercise in VS Code and fill in every <code>TODO</code>:</p>
        <a class="btn primary" href="{vscode_link(exercise_path)}">Open {folder}/exercise.py in VS Code</a>
      </li>
      <li>
        <p class="step-label">Run it in the VS Code terminal (from the course folder). First the free self-check:</p>
        <div class="cmd"><code>{html.escape(run_cmd)}</code><button class="copy" data-copy="{html.escape(run_cmd)}">Copy</button></div>{chat_row}
      </li>
      <li>
        <p class="step-label">All TODOs <code>[OK]</code>? Mark it done:</p>
        <label class="done"><input type="checkbox" data-done="{folder}"> I passed module {badge}</label>
      </li>
    </ol>

    <details class="peek">
      <summary>Show the exercise file here (read-only)</summary>
      {code_to_html(exercise_code)}
    </details>
    <details class="peek solution">
      <summary>Show the solution (try for at least 5 minutes first!)</summary>
      {code_to_html(solution_code)}
    </details>
  </div>

  <nav class="pager"></nav>
</section>"""


def build():
    def pyg(style, scope):  # only token colors; drop pygments' global pre/linenos rules
        css = HtmlFormatter(style=style).get_style_defs(scope)
        return "\n".join(l for l in css.splitlines() if l.startswith(scope))

    light_css = pyg("friendly", ".hl")
    dark_media_css = pyg("monokai", ':root:not([data-theme="light"]) .hl')
    dark_forced_css = pyg("monokai", ':root[data-theme="dark"] .hl')
    flows = load_flows()
    status = run_status(MODULES)   # runs every self-check (skip with: build_site.py --no-status)

    def with_extras(m):
        section = module_html(*m)
        return section.replace('<nav class="pager"></nav>', flow_html(m[0], flows) + '\n  <nav class="pager"></nav>', 1)

    sections = "\n".join(with_extras(m) for m in MODULES)
    nav = "\n".join(
        f'<a href="#{f}" data-nav="{f}"><span class="nav-badge">{b}</span><span class="nav-title">{html.escape(t)}</span>'
        f'<span class="nav-min">{m}m</span><span class="nav-check" data-check="{f}">✓</span></a>'
        for f, b, t, m, *_ in MODULES
    )
    module_ids = json.dumps([m[0] for m in MODULES])

    page = TEMPLATE
    for key, value in {
        "%%LIGHT_CSS%%": light_css,
        "%%DARK_MEDIA_CSS%%": dark_media_css,
        "%%DARK_FORCED_CSS%%": dark_forced_css,
        "%%NAV%%": nav,
        "%%HOME%%": course_map(MODULES, status, flows) + home_html(),
        "%%SECTIONS%%": sections,
        "%%MODULE_IDS%%": module_ids,
    }.items():
        page = page.replace(key, value)
    page = page.replace("</style>", FLOW_CSS + "</style>", 1).replace("</body>", FLOW_JS + "</body>", 1)
    OUT.write_text(page, encoding="utf-8")
    print(f"Built {OUT}")
    print(f"Open it in Chrome:  file:///{OUT.as_posix()}")


TEMPLATE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LangGraph Course 9: Cost & debugging</title>
<style>
:root {
  --bg: #f7f6f2; --surface: #ffffff; --surface-2: #f0eee8; --text: #1d1d1b; --muted: #66645e;
  --border: #e2dfd6; --accent: #2f6f5e; --accent-text: #ffffff; --accent-soft: #e3efe9;
  --warn-soft: #fbf0dc; --warn: #8a5a00; --code-bg: #faf9f6;
  --radius: 10px; --sidebar: 260px;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #161715; --surface: #1f201e; --surface-2: #272825; --text: #ecebe6; --muted: #a3a19a;
    --border: #34352f; --accent: #6cc3a6; --accent-text: #0f1f1a; --accent-soft: #1e3029;
    --warn-soft: #33291a; --warn: #e3b25f; --code-bg: #272822;
  }
}
:root[data-theme="dark"] {
  --bg: #161715; --surface: #1f201e; --surface-2: #272825; --text: #ecebe6; --muted: #a3a19a;
  --border: #34352f; --accent: #6cc3a6; --accent-text: #0f1f1a; --accent-soft: #1e3029;
  --warn-soft: #33291a; --warn: #e3b25f; --code-bg: #272822;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; background: var(--bg); color: var(--text);
  font: 16px/1.65 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
}
a { color: var(--accent); }
code { font-family: "Cascadia Code", Consolas, ui-monospace, monospace; font-size: .9em; }
:not(pre) > code { background: var(--surface-2); padding: .1em .35em; border-radius: 4px; }

/* layout */
.topbar {
  position: sticky; top: 0; z-index: 10; display: flex; align-items: center; gap: 16px;
  padding: 10px 20px; background: var(--surface); border-bottom: 1px solid var(--border);
}
.topbar .brand { font-weight: 650; text-decoration: none; color: var(--text); white-space: nowrap; }
.progress { flex: 1; display: flex; align-items: center; gap: 10px; min-width: 0; }
.progress-track { flex: 1; height: 8px; background: var(--surface-2); border-radius: 99px; overflow: hidden; max-width: 320px; }
.progress-fill { height: 100%; width: 0; background: var(--accent); transition: width .3s; }
.progress-label { font-size: 14px; color: var(--muted); white-space: nowrap; }
.theme-btn { background: none; border: 1px solid var(--border); color: var(--text); border-radius: 8px; padding: 4px 10px; cursor: pointer; font: inherit; font-size: 14px; }

.layout { display: grid; grid-template-columns: var(--sidebar) minmax(0, 1fr); max-width: 1200px; margin: 0 auto; }
.sidebar { position: sticky; top: 53px; align-self: start; height: calc(100vh - 53px); overflow-y: auto; padding: 20px 12px; border-right: 1px solid var(--border); }
.sidebar a {
  display: grid; grid-template-columns: 28px 1fr auto 16px; align-items: center; gap: 8px;
  padding: 8px 10px; border-radius: 8px; color: var(--text); text-decoration: none; font-size: 15px;
}
.sidebar a:hover { background: var(--surface-2); }
.sidebar a.active { background: var(--accent-soft); font-weight: 600; }
.nav-badge { display: inline-grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--surface-2); font-size: 13px; font-weight: 650; }
.sidebar a.active .nav-badge { background: var(--accent); color: var(--accent-text); }
.nav-min { color: var(--muted); font-size: 13px; }
.nav-check { color: var(--accent); font-weight: 700; visibility: hidden; }
.nav-check.on { visibility: visible; }
.sidebar .home-link { grid-template-columns: 28px 1fr; margin-bottom: 8px; }

main { padding: 32px 40px 80px; min-width: 0; }
.module, #home { max-width: 780px; }

/* content */
h1, h2, h3 { line-height: 1.25; }
.lesson h1:first-child { display: none; } /* the module header already shows the title */
.lesson h2 { margin-top: 2em; padding-top: .5em; border-top: 1px solid var(--border); }
#home h1 { font-size: 2rem; margin-top: 0; }
table { border-collapse: collapse; width: 100%; margin: 1em 0; font-size: 15px; display: block; overflow-x: auto; }
th, td { text-align: left; padding: 8px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
th { background: var(--surface-2); }
blockquote { margin: 1em 0; padding: 10px 16px; background: var(--warn-soft); border-left: 4px solid var(--warn); border-radius: 0 var(--radius) var(--radius) 0; }
blockquote p { margin: .3em 0; }
hr { border: none; border-top: 1px solid var(--border); margin: 2em 0; }

.hl { position: relative; background: var(--code-bg) !important; border: 1px solid var(--border); border-radius: var(--radius); margin: 1em 0; }
.hl pre { margin: 0; padding: 14px 16px; overflow-x: auto; font-size: 14px; line-height: 1.5; background: transparent !important; }
.hl .copy { position: absolute; top: 8px; right: 8px; opacity: 0; transition: opacity .15s; }
.hl:hover .copy, .hl .copy:focus { opacity: 1; }

/* module header */
.module-head { display: flex; align-items: center; gap: 16px; margin-bottom: 8px; flex-wrap: wrap; }
.badge { display: grid; place-items: center; width: 52px; height: 52px; border-radius: 14px; background: var(--accent); color: var(--accent-text); font-size: 24px; font-weight: 700; flex: none; }
.eyebrow { margin: 0; color: var(--muted); font-size: 14px; }
.module-title { margin: 0; font-size: 1.8rem; }
.timer { margin-left: auto; display: flex; align-items: center; gap: 10px; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius); padding: 6px 8px 6px 14px; }
.timer-display { font-variant-numeric: tabular-nums; font-weight: 650; font-size: 18px; }
.timer.over .timer-display { color: var(--warn); }

/* buttons */
button, .btn { font: inherit; cursor: pointer; }
.copy, .timer-btn {
  background: var(--surface-2); color: var(--text); border: 1px solid var(--border);
  border-radius: 7px; padding: 4px 10px; font-size: 13px;
}
.copy:hover, .timer-btn:hover { border-color: var(--accent); }
.btn { display: inline-block; padding: 10px 16px; border-radius: 8px; text-decoration: none; border: 1px solid var(--border); background: var(--surface); color: var(--text); }
.btn.primary { background: var(--accent); border-color: var(--accent); color: var(--accent-text); font-weight: 600; }
.btn:hover { filter: brightness(1.05); }

/* task panel */
.task { margin-top: 2.5em; padding: 24px; background: var(--surface); border: 2px solid var(--accent); border-radius: 14px; }
.task h2 { margin-top: 0; border: none; padding: 0; }
.task-steps { padding-left: 1.2em; margin: 0 0 1em; }
.task-steps li { margin-bottom: 1.2em; }
.step-label { margin: 0 0 8px; }
.cmd { display: flex; align-items: center; gap: 10px; background: var(--code-bg); border: 1px solid var(--border); border-radius: 8px; padding: 8px 8px 8px 14px; }
.cmd code { flex: 1; min-width: 0; overflow-x: auto; white-space: nowrap; background: none; padding: 0; }
.done { display: inline-flex; align-items: center; gap: 10px; font-weight: 600; cursor: pointer; padding: 8px 14px; border-radius: 8px; background: var(--accent-soft); }
.done input { width: 20px; height: 20px; accent-color: var(--accent); }
.peek { border-top: 1px solid var(--border); padding: 10px 0 0; margin-top: 10px; }
.peek summary { cursor: pointer; color: var(--muted); font-weight: 600; padding: 4px 0; }
.peek.solution summary { color: var(--warn); }

.pager { display: flex; justify-content: space-between; gap: 12px; margin-top: 32px; }
.pager .btn { max-width: 48%; }

.toast { position: fixed; bottom: 20px; left: 50%; transform: translateX(-50%) translateY(80px); background: var(--text); color: var(--bg); padding: 10px 18px; border-radius: 8px; font-size: 14px; transition: transform .2s; z-index: 20; }
.toast.show { transform: translateX(-50%) translateY(0); }

/* syntax colors */
%%LIGHT_CSS%%
@media (prefers-color-scheme: dark) {
%%DARK_MEDIA_CSS%%
}
%%DARK_FORCED_CSS%%

/* phone / narrow */
@media (max-width: 820px) {
  .layout { grid-template-columns: minmax(0, 1fr); }
  .progress-track { min-width: 40px; }
  .sidebar { position: static; height: auto; border-right: none; border-bottom: 1px solid var(--border); padding: 8px 16px; display: flex; gap: 4px; overflow-x: auto; }
  .sidebar a { grid-template-columns: auto; padding: 6px; }
  .sidebar .nav-title, .sidebar .nav-min, .sidebar .nav-check { display: none; }
  main { padding: 20px 16px 60px; }
  .topbar { padding: 10px 16px; }
  .progress-label { display: none; }
  .timer { margin-left: 0; }
  .task { padding: 16px; }
}
</style>
</head>
<body>
<header class="topbar">
  <a class="brand" href="#home">LangGraph · Course 9: Cost & debugging</a>
  <div class="progress">
    <div class="progress-track"><div class="progress-fill"></div></div>
    <span class="progress-label">0 / 9 done</span>
  </div>
  <button class="theme-btn" title="Toggle light/dark">◐</button>
</header>

<div class="layout">
  <nav class="sidebar">
    <a href="#home" data-nav="home" class="home-link"><span class="nav-badge">⌂</span><span class="nav-title">Start here</span></a>
    %%NAV%%
  </nav>
  <main>
    <section id="home" class="module-home">%%HOME%%
      <div class="pager"><span></span><a class="btn primary" href="#module1_call_cost">Start Module 1 →</a></div>
    </section>
    %%SECTIONS%%
  </main>
</div>
<div class="toast"></div>

<script>
const MODULES = %%MODULE_IDS%%;
const TITLES = {};
document.querySelectorAll(".sidebar a[data-nav]").forEach(a => {
  const t = a.querySelector(".nav-title"); if (t) TITLES[a.dataset.nav] = t.textContent;
});

// storage (never required, page works without it)
function load(key, fallback) { try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; } }
function save(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) {} }

// "Open in VS Code" links, relative to wherever this page lives
const pageDir = decodeURIComponent(location.pathname).replace(/\/[^\/]*$/, "");
document.querySelectorAll('a[href^="vscode-rel:"]').forEach(a => {
  a.href = "vscode://file" + pageDir + "/" + a.getAttribute("href").slice("vscode-rel:".length);
});

// routing: one module visible at a time
function show() {
  const id = (location.hash || "#home").slice(1);
  const target = document.getElementById(id) && (id === "home" || MODULES.includes(id)) ? id : "home";
  document.querySelectorAll("main > section").forEach(s => s.hidden = s.id !== target);
  document.querySelectorAll(".sidebar a").forEach(a => a.classList.toggle("active", a.dataset.nav === target));
  window.scrollTo(0, 0);
  save("lg9-last", target);
}
window.addEventListener("hashchange", show);
if (!location.hash) { const last = load("lg9-last", "home"); if (last !== "home") history.replaceState(null, "", "#" + last); }

// prev / next buttons
MODULES.forEach((id, i) => {
  const pager = document.querySelector(`#${id} .pager`);
  const prev = i === 0 ? ["home", "Start here"] : [MODULES[i - 1], TITLES[MODULES[i - 1]]];
  pager.innerHTML = `<a class="btn" href="#${prev[0]}">← ${prev[1]}</a>` +
    (i < MODULES.length - 1 ? `<a class="btn primary" href="#${MODULES[i + 1]}">${TITLES[MODULES[i + 1]]} →</a>` : `<span></span>`);
});

// progress checkboxes
const done = load("lg9-done", {});
function renderProgress() {
  const n = MODULES.filter(m => done[m]).length;
  document.querySelector(".progress-fill").style.width = (n / MODULES.length * 100) + "%";
  document.querySelector(".progress-label").textContent = `${n} / ${MODULES.length} done`;
  document.querySelectorAll("[data-check]").forEach(el => el.classList.toggle("on", !!done[el.dataset.check]));
}
document.querySelectorAll("[data-done]").forEach(box => {
  box.checked = !!done[box.dataset.done];
  box.addEventListener("change", () => {
    done[box.dataset.done] = box.checked; save("lg9-done", done); renderProgress();
    if (box.checked) toast("Nice work! On to the next one.");
  });
});
renderProgress();

// copy buttons (command boxes + every code block)
document.querySelectorAll(".lesson .hl, .peek .hl").forEach(block => {
  const b = document.createElement("button"); b.className = "copy"; b.textContent = "Copy";
  b.dataset.copy = block.innerText; block.appendChild(b);
});
async function copyText(text) {
  try { await navigator.clipboard.writeText(text); return true; }
  catch (e) {
    const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select();
    let ok = false; try { ok = document.execCommand("copy"); } catch (e2) {}
    ta.remove(); return ok;
  }
}
document.addEventListener("click", async e => {
  const b = e.target.closest(".copy"); if (!b) return;
  const text = b.dataset.copy.replace(/\nCopy$/, "");
  toast(await copyText(text) ? "Copied!" : "Couldn't copy, select the text manually");
});

// timers
document.querySelectorAll(".timer").forEach(t => {
  const display = t.querySelector(".timer-display"), btn = t.querySelector(".timer-btn");
  const total = +t.dataset.seconds; let left = total, handle = null;
  const fmt = s => { const a = Math.abs(s); return (s < 0 ? "+" : "") + String(Math.floor(a / 60)).padStart(2, "0") + ":" + String(a % 60).padStart(2, "0"); };
  btn.addEventListener("click", () => {
    if (handle) { clearInterval(handle); handle = null; btn.textContent = "Resume"; return; }
    btn.textContent = "Pause";
    handle = setInterval(() => {
      left--; display.textContent = fmt(left);
      if (left === 0) { t.classList.add("over"); toast("Time's up! Finish your thought, or peek at the solution."); }
    }, 1000);
  });
  display.addEventListener("dblclick", () => { clearInterval(handle); handle = null; left = total; display.textContent = fmt(left); t.classList.remove("over"); btn.textContent = "Start timer"; });
  display.title = "Double-click to reset";
});

// theme toggle
const root = document.documentElement;
const savedTheme = load("lg9-theme", null); if (savedTheme) root.dataset.theme = savedTheme;
document.querySelector(".theme-btn").addEventListener("click", () => {
  const dark = root.dataset.theme ? root.dataset.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = dark ? "light" : "dark"; save("lg9-theme", root.dataset.theme);
});

// toast
let toastTimer;
function toast(msg) {
  const el = document.querySelector(".toast"); el.textContent = msg; el.classList.add("show");
  clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove("show"), 1800);
}

show();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
