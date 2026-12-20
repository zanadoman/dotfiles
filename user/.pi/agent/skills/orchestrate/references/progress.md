# The progress file

One run in one fixed form. Every reader comes cold and finds a section by its heading alone, with the commands of *Reading the progress file* in `SKILL.md`. Write from this template, never from the shape of the file in front of you: each unit copies the one before it, so one drifted heading spreads to every later unit. A file that deviates is put back into this form in the same edit.

## Template

```markdown
# <Task title>: progress

## Status

- Project: <absolute path of the session's working directory>
- Source: <the request, quoted when under about 300 characters and summarized otherwise, or the task file's absolute path>
- Mode: <Manual or Auto>
- State: <Running unit <n>, Waiting for user: <why>, Ready, or Done>

## Units

| Unit | Title | Status | Commit |
|---|---|---|---|
| 1 | prepare | Running | |

## Decisions

None.

## Questions

None.

## Unit 1: prepare

### Brief

- Goal: <what the unit delivers>
- Inputs: <the project's documents, plan sections, and earlier units it builds on>
- Done when: <the checks that show it is done, as the project's process defines them>

### Checkpoints

- <what is done, where, what comes next>

### Result

- <one change or finding per item, paths included>

### Verified

- <what was run: its result>

### Still open

- <optional: what the unit leaves for the user or a later unit>
```

A decision, in place of `None.` under `## Decisions`:

```markdown
### Exports are written to a temporary file, then renamed
- **By**: User
- **Decided**: write each export to `<name>.tmp`, then rename it over the old file.
- **Why**: a crash mid-write must never leave a half-written file in place of a good one.
- **Shapes**: units 3 and 4
```

A question, in place of `None.` under `## Questions`:

```markdown
- Unit 3: Keep an export that fails validation as `<name>.bad`, or delete it? Options: keep; delete. Recommended: keep, so the user can inspect it.
```

## Rules

- **Headings and fields are the template's, word for word, in its order.** Anything else goes into the nearest section as a list item.
- **Every field is present.** A unit not yet started has only its `### Brief`; the other four subsections are added when it starts, *Still open* only when it holds an item. No placeholder items (`Not started.`, `None.`) under a unit. *Decisions* and *Questions* hold `None.` when empty.
- **Under a `###` heading, a bullet list**, one fact per item, except the four bold fields of a decision. No tables, no other bold labels, no hard-wrapping.
- **Headings are safe patterns.** No heading or title holds `'`, `|`, or a regex character (`. * [ ] ^ $ \`): the reading commands match headings as patterns, and such a character makes them print wrong lines, or nothing, without an error.
- **A unit's title** is a short lowercase noun phrase (`prepare`, `export format`), the same in its *Units* row and its `## Unit <n>: <title>` heading.
- **Units keep their number.** A new unit takes the next free number, its section after the last unit section. The rows of units not yet `Done` stand in execution order; the row of an `adjust`, done when it is added, goes last. A unit no longer needed becomes `Dropped`, with one *Still open* item saying why.
- **Unit statuses** are exactly `Planned`, `Running`, `Blocked`, `Done`, or `Dropped`. *Commit* holds the unit's short hash, or stays empty.
- **The file states the present.** A changed decision is rewritten in place, the set-aside choice and its reason added to *Why*. An answered question is deleted from *Questions*: its answer is now a decision. Only *Checkpoints* grows as a log.
- **Point, don't copy.** The project's own documents (plan, spec, steps, issue) are named by path and section in briefs, never copied: a copy drifts from its source.

## Check

After every edit, run both commands, the second once for each unit section changed, and hold their output against the template. Neither loads the whole file.

```sh
sed -n '1,/^## Unit /p' "$f" | grep -nE '^#|^\| |^- (Project|Source|Mode|State):|^- \*\*|^None\.$' | cut -c 1-120
sed -n '\|^## Unit <n>: |,/^## /p' "$f" | grep -nE '^#|^- (Goal|Inputs|Done when):'
```

Every heading and field is the template's, in its order; every unit status is one of the five; `State` agrees with *Units* (`Running unit <n>` only while unit `<n>` is `Running`); every decision has its four fields in order.
