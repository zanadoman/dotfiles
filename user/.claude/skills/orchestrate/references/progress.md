# The progress file

One run in one fixed form. Every reader comes cold and finds a section by its heading alone, with the commands of *Reading the progress file* in `SKILL.md`. Write from this template, never from the shape of the file in front of you: each unit copies the one before it, so one drifted heading spreads to every later unit. A file that deviates is put back into this form in the same edit.

## Template

```markdown
# <Task title>: progress

## Status

- Project: <absolute path of the session's working directory>
- Source: <the request, quoted when under about 300 characters and summarized otherwise, or the task file's absolute path>
- Mode: <Ask or Autonomous>
- State: <Running unit <n>, Waiting for user: <why>, Ready, or Done>
- Session: <s>, <k> units

## Task

- Goal: <what the run delivers>
- Scope: <what it covers>
- Out of scope: <what it leaves out, or `Nothing named.`>
- Done when: <the checks that show the whole task is done>

## Constraints

- Instructions: <the project's instruction files, rules, and skills that govern the work, or `None.`>
- Stops: <every point where the project requires a human, or `None.`>
- Checks: <the commands every unit leaves passing, or `None.`>
- Git: <`Project rules: <what they allow agents>`, `Skill-owned: branch <branch>`, or `None.`>

## Units

| Unit | Title | Status | Commit |
|---|---|---|---|
| 1 | survey | Running | |

## Decisions

None.

## Questions

None.

## Unit 1: survey

### Brief

- Goal: <what the unit delivers>
- Inputs: <files, sections, and earlier units it builds on>
- Done when: <the checks that show it is done>
- Out of scope: <optional>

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
- **Every field is present.** Only *Out of scope* of a brief and *Still open* are left out when empty. *Decisions* and *Questions* hold `None.` when empty.
- **Under a `###` heading, a bullet list**, one fact per item, except the four bold fields of a decision. No tables, no other bold labels. No hard-wrapping.
- **Headings are safe patterns.** No heading or title holds `'`, `|`, or a regex character (`. * [ ] ^ $ \`): the reading commands match headings as patterns, and such a character makes them print wrong lines, or nothing, without an error.
- **A unit's title** is a short lowercase noun phrase (`survey`, `export format`), the same in its *Units* row and its `## Unit <n>: <title>` heading.
- **Units keep their number.** A new unit takes the next free number; its row goes into *Units* at its place in the execution order, its section after the last unit section. A unit no longer needed becomes `Dropped`, with one *Still open* item saying why.
- **Unit statuses** are exactly `Planned`, `Running`, `Blocked`, `Done`, or `Dropped`. *Commit* holds the unit's short hash, or stays empty.
- **The file states the present.** A changed decision is rewritten in place, the set-aside choice and its reason added to *Why*. An answered question is deleted from *Questions*: its answer is now a decision. Only *Checkpoints* grows as a log.
- **Point, don't copy.** Where the project already tracks the work (a plan file, an issue, a workflow folder), *Task* and briefs name its path and section: a copy drifts from its source.

## Check

After every edit, run both commands, the second once for each unit section changed, and hold their output against the template. Neither loads the whole file.

```sh
sed -n '1,/^## Unit /p' "$f" | grep -nE '^#|^\| |^- (Project|Source|Mode|State|Session|Goal|Scope|Out of scope|Done when|Instructions|Stops|Checks|Git):|^- \*\*|^None\.$' | cut -c 1-120
sed -n '\|^## Unit <n>: |,/^## /p' "$f" | grep -nE '^#|^- (Goal|Inputs|Done when|Out of scope):'
```

Every heading and field is the template's, in its order; every unit status is one of the five; `State` agrees with *Units* (`Running unit <n>` only while unit `<n>` is `Running`); every decision has its four fields in order.
