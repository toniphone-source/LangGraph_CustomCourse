# Module 6: Cutting cost 1, caching and lean context (30 min)

Now you can measure, so you can optimize. Work through the levers in order: **first the ones that cost
nothing in quality**, and only then the trade-offs (Module 7). The first and largest is **prompt caching**.

## Why agents re-pay for the same tokens

Every call of the loop sends the whole conversation again: tools, system prompt, every earlier message.
A task with 5 calls sends its system prompt 5 times. With caching, the API keeps the prefix it has seen and
**charges a cache read** (5% of the input price on Opus 5.5) instead of full price.

```
[ tools | system prompt ]  [ the conversation .......... ]
  └── stable: cache it ──┘   └── grows every step ───────┘
```

```python
call_claude(..., cache=True)
# puts {"cache_control": {"type": "ephemeral"}} on the system prompt: "cache everything up to here"
```

## The rules that decide whether it works

- **It's a prefix match.** The cached part must be **byte-identical** to an earlier request: same tools,
  same system prompt, same model. Change one character and everything after it is a miss.
- **Entries live 5 minutes** (refreshed on every hit), or 1 hour if you pay the higher write price.
- **There's a minimum size**: 512 tokens on Opus 5.5, Sonnet 5.5 and Haiku 5.5 (more on some older models).
  A shorter prefix is **silently** not cached: no error, just zeros in the usage.
- **Verify from usage, not by reading the code.** On a warm loop, `cache_read_input_tokens` should be most of
  the input.

## The silent cache-breaker

The most common one: something that changes on every call **inside** the cached part. The current time in
the system prompt, a request id, a list of tools in a different order. Each call then **writes a new entry**
(1.25x the price) and never reads one. That's worse than no cache at all. In this module's config B, the cost
goes *up* by 10%.

`prefix_changes()` compares consecutive requests and names the part that changed. If a value really is
needed, put it **after** the cached prefix, in the user message.

## Lean context

The other free win: **don't send what the task doesn't need.** The original `search_catalog` tool returns the
whole catalog as JSON (2,700 tokens) for every product question, and that text then rides along in every later
call of the run. A narrow tool (`search_products(query, limit=3)`) returns 10 tokens. Narrow tools, `limit`
parameters and short tool results are the same lever.

---

## ✏️ Your task

In [exercise.py](exercise.py): `prefix_changes`, `cache_stats`, `CONFIG_C` and `CONFIG_D`,
`tool_output_tokens` and `saving`.

```powershell
.\.venv\Scripts\python module6_caching\exercise.py          # self-check (free)
.\.venv\Scripts\python module6_caching\exercise.py fake     # A, B, C and D side by side, free
```

Read the fake-mode table row by row: no cache, then a broken cache that costs more, then a working one, then
lean tools on top. All four keep every answer right, so these savings are free.

**Bonus 6:** config C's cache hit rate is only about half, and config D's is much higher. Explain why from the
usage numbers. (Hint: where does the catalog that the fat tool returns end up in the next request: before or
after the cache breakpoint?)
