# ★ Final challenge: write your own skill (15 min to start, then homework)

So far you built the **machinery**. Now you're the skill author. Customers keep asking *"how much
coffee for my French press?"*, so the shop needs a **brew-ratio** skill.

The best part: **you don't touch the graph.** Drop a folder with a `SKILL.md` (and optionally a
`tools.py`) into a skills directory, and the agent discovers it, lists it in its catalog, loads
it when a question matches, and offers its tool. That's the point of skills: **new abilities
without new code in the agent.**

```
final_challenge/my_skills/
└── brew-ratio/
    ├── SKILL.md        ← you write the description and the instructions
    └── tools.py        ← you write the tool description and the function
```

## Part 1: SKILL.md

Fill in [my_skills/brew-ratio/SKILL.md](my_skills/brew-ratio/SKILL.md):

- **`description`**: what the skill does **and when to use it**, in two short sentences. Put the
  "when" in a sentence starting with **"Use when"**. Remember, this one line is all the agent sees
  until it loads the skill, so name the words customers actually use (*how much coffee, grams,
  French press, espresso, filter*).
- **Instructions**: at least **3 numbered steps** for Claude. For example: ask for the brewing
  method and the amount of water if missing; call the `brew_ratio` tool; answer in one sentence
  with the grams.

> **Writing good descriptions:** compare *"Brewing helper."* with *"Calculate how many grams of
> coffee to use for a brewing method and amount of water. Use when a customer asks how much coffee
> to use for espresso, filter or a French press."* The second one tells the agent exactly when
> this skill is the right one. Vague descriptions are the number one reason skills don't get used.

## Part 2: tools.py

Fill in [my_skills/brew-ratio/tools.py](my_skills/brew-ratio/tools.py):

| | |
|---|---|
| Tool name | `brew_ratio` |
| Inputs | `method`: a string, one of `"espresso"`, `"filter"`, `"french press"` (use `"enum": [...]` in the schema); `water_ml`: a number. Both required. |
| Ratios | espresso 1:2, filter 1:16, french press 1:15 (grams of water per gram of coffee) |
| Result | `"30 g of coffee for 480 ml of water (filter, ratio 1:16)"`, or for an unknown method: `"Unknown method 'x'. Choose espresso, filter or french press."` |

`"enum"` lists the only allowed values of a string input, so Claude can't invent a method like `"aeropress"`.

## Run it

```powershell
.\.venv\Scripts\python final_challenge\exercise.py          # checks your skill, then runs the agent with it
.\.venv\Scripts\python final_challenge\exercise.py fake     # chat (free): try "How much coffee for 480 ml of filter?"
.\.venv\Scripts\python final_challenge\exercise.py live     # real Claude (needs an API key)
```

The agent is the ready-made version of your Module 3 graph (`build_skill_agent` in `skills_library.py`),
pointed at **both** `skills/` and `final_challenge/my_skills/`.

## Stretch goals (bonus 4)

- **a)** Write a **second skill** of your own in `my_skills/`: for example `gift-message` (writes a
  card for a gift order) or `tasting-notes` (describes a coffee from `products.md`, a reference file
  you add). The fake chat will pick it up immediately.
- **b)** Give `brew-ratio` a reference file, `methods.md`, with grind size and brew time per method,
  and tell the instructions to read it.
- **c)** Reuse your skill elsewhere: the same `SKILL.md` folder format is used by Agent Skills in
  Claude Code.

---

## 🎓 What you've learned

How to package know-how as skills, progressive disclosure (catalog → instructions → files and tools),
state-driven tool lists, safe file access with an allowlist, and adding abilities by adding folders
instead of code. Combined with Course 3's routers and Course 4's RAG, you can now design agents that
grow with their job.
