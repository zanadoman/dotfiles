---
name: orchestrate
description: 'Run a task too long for one context window: the main agent only talks with the user and dispatches, while every unit of work, planning included, runs in a fresh background subagent, one at a time, tracked in a progress file that survives /clear, compaction, and restarts. Covers the plan review, the main agent''s context budget and its early alerts, questions, autonomous mode, project stops, interruptions, and resuming. Invoked only as /orchestrate with a task, or /orchestrate resume.'
argument-hint: '<task, task file, or resume [slug]>'
disable-model-invocation: true
---

# orchestrate

The main agent's context is the scarcest resource of a long run: every subagent starts with a full window, but the main agent carries the whole task in one. So the main agent only talks with the user and dispatches. Every unit of work, planning and replanning included, runs in a fresh subagent, and everything the run knows lives in a progress file, never only in a context. When this skill and a habit disagree ("I will just look at this one file"), the skill wins.

## Invocation

| Arguments | Action |
|---|---|
| A task: a prompt, a task file (issue, feature, plan), or an instructions file | *Start* |
| `resume`, optionally a slug | *Resume* |
| None | List open runs as in *Resume*, then ask whether to resume one or start a task |

Runs only on the user's explicit request. Never take a task from the conversation unasked.

## The main agent

It does only this:

- talks with the user, and asks every question the run raises;
- dispatches subagents, one at a time, and continues one with `SendMessage` only where *Dispatch* allows;
- reads the progress file with the commands of *Reading the progress file*;
- edits two lines of the file, `State` and `Session`, only where this skill says;
- reads a task file itself when it is under about 10 KB, since discussing the task needs it;
- runs one or two read-only calls whose output is bounded well under 1k tokens and needs no follow-up (a file exists, `git status --short`, a count), bounding the output first (`head -n 20`, `wc -l`, `grep -c`).

Everything else is a unit: any write to the project or the plan, builds, tests, research, any output of unknown size. A quick look that turns out long or raises a second question becomes a unit; never investigate further in the main context.

Dispatch only when it is worth it. A unit costs the main agent about 4k tokens:

- no subagent for a fact the file or the last report already holds;
- no subagent to recheck what a unit's *Verified* shows;
- no two units where one does both.

## The progress file

`<state dir>/<project-key>/<slug>.md`, outside the project, so it never mixes with the project's files or git, and survives restarts.

| System | `<state dir>` |
|---|---|
| Linux | `${XDG_STATE_HOME:-$HOME/.local/state}/orchestrate` |
| macOS | `$HOME/Library/Application Support/orchestrate` |
| Windows | `$LOCALAPPDATA/orchestrate` (Git Bash) |

- Quote the path in every command: the macOS one holds a space. Give subagents the expanded absolute path.
- `<project-key>`: `pwd | sed 's|[^A-Za-z0-9_-]|-|g'` in the session's working directory, always in the same shell (Git Bash on Windows): another shell spells the path differently.
- `<slug>`: short kebab-case task name, unique in its folder (`csv-export`).

Subagents write the file, one at a time, in the form of `references/progress.md`; the main agent never reads that reference. The main agent edits only `State` and `Session`, and never while a subagent runs.

### Reading the progress file

The file only grows, so nobody loads it whole: no `cat`, no `Read` without `offset` and `limit`. These commands are POSIX and run alike on Linux, macOS, and Git Bash:

```sh
f="<absolute path>"
sed -n '\|^## Status|,/^## /p' "$f"                                           # one ## section
sed -n '\|^## Units|,/^## /p' "$f" | grep -v -e '| Done |' -e '| Dropped |'   # unfinished units
sed -n '\|^## Decisions|,/^## /p' "$f" | grep '^### '                         # decision titles
sed -n '\|^### <decision title>|,/^##/p' "$f"                                 # one decision
grep -B1 '^- \*\*By\*\*: Agent' "$f" | grep '^### '                           # decisions agents took
sed -n '\|^## Unit <n>: |,/^## /p' "$f"                                       # one unit
awk '/^### Still open/{o=1;next} /^#/{o=0} o' "$f"                            # all still-open items
grep -n '^- State:' "$f"                                                      # a line's number, for an edit
```

Each range ends with the next heading's line; ignore it. To change a line, `Read` it with its `offset` and `limit: 1`, then `Edit` it.

## Start

1. Pick the slug; `ls "<state dir>/<project-key>/"` shows the taken ones. Taken by an open run? Ask whether to resume it.
2. The mode is `Autonomous` only when the request explicitly asks for it, otherwise `Ask` (*Questions*).
3. Dispatch unit 1, `survey`, with `Note: Task: <the request word for word, or the task file's path>. Mode: <mode>.` The survey creates the file, plans the run, and ends at `Waiting for user: plan review`.

## The plan review

At `Waiting for user: plan review`, after the survey or a replan:

1. Read *Task*, the `Stops` line of *Constraints*, *Questions*, and the unfinished units.
2. Present the plan (*Chat output*) with its budget (*Budget*), and ask the questions.
3. Approved: set `State` to `Ready`, then start *The loop*.
4. Changes or answers: dispatch a `replan` unit with `Note: <the user's words, verbatim>`. Never edit the plan yourself.

A `replan` unit also carries every change of plan the user asks for mid-run: a unit added, dropped, split, or changed.

## The loop

Each report names the next unit: dispatch it, unless *Stops* says to wait. Never dispatch while another subagent of the run still runs: the file has one writer, and two builds at once can exhaust memory.

| Report | Action |
|---|---|
| `Done` | Dispatch the next unit |
| `Split` | The unit outgrew its brief and added units for the rest. Recheck *Budget*, then dispatch the next unit |
| `Blocked` | Ask its questions, or relay its `Stop`. Send the user's answer or word to the same subagent with `SendMessage` |
| `Failed` | `Ask` mode: tell the user and offer retry, replan, or stop. `Autonomous` mode: retry once in a fresh subagent with `Resume` and `Note: Previous attempt failed: <its deciding line>.`, then stop for the user |

After each dispatch, write one chat line and end the turn: the report arrives as a notification. While a subagent runs the user can keep talking; answer from the file, without dispatching or editing.

### Dispatch

Call `Agent` with:

- `subagent_type`: `orchestrate-unit`, the global agent `~/.claude/agents/orchestrate-unit.md`. It holds every subagent rule: never put them in the prompt.
- `run_in_background`: `true`, where the tool offers it.
- `description`: `Unit <n>: <title>`.
- No `model`: the agent inherits the main agent's.
- `prompt`, optional lines left out when empty:

```markdown
Progress file: <absolute path>
Unit: <n>: <title>
Resume: started before; continue from its Checkpoints and the working tree.
Note: <what the file does not hold yet: the task, the user's answers or words>
```

A `replan` unit has no number yet: `Unit: replan`.

Every unit gets a fresh subagent. `SendMessage` continues the same one only when it stopped for the user and the user answered, or when the user interrupted it and asks to continue. It no longer answers (restart, new session)? Dispatch a fresh one with `Resume`.

## Questions

Never assume: a wrong guess surfaces units later, after work is built on it.

- `Ask` mode: a subagent stops at every decision nothing settles and reports `Blocked`. Ask the user in full sentences, each question standing alone with its options and the recommendation; use the question tool when the options are discrete.
- `Autonomous` mode: subagents decide and record `By: Agent` decisions, stopping only where the agent's rules say. The end message lists those decisions for review.
- A question of the main agent's own: ask it the same way; its answer goes to the next unit in `Note`.

## Stops

The main agent waits for the user at:

1. the plan review;
2. a `Blocked` or `Failed` report;
3. every stop the project requires (`Stops` in *Constraints*): the unit reports `Blocked` with a `Stop` line naming what to review or run;
4. the session's budget limit;
5. the end of the run.

Between them the loop runs on its own. The user wants to skip a project stop? Say once what is given up, then follow their call.

## Budget

The main agent's window is about 200k tokens:

| Item | Cost |
|---|---|
| Startup: system prompt, instructions, this skill | 20k, or what the session shows |
| Reserve: handoff, end message | 20k |
| Each unit: dispatch, report, chat line | 4k |
| Each user exchange beyond a one-line answer | 2k |

That is about 40 units per session, fewer when discussion runs long.

- **Plan review.** More units than one session holds? Say so before unit 1: how many sessions, after which unit each ends. The earlier the user knows, the cheaper reshaping the task is.
- **Running.** `Session` counts the session's units. At the limit, dispatch nothing more and send the handoff (*Chat output*).
- **Compaction or a context warning.** Reread `State` and the unfinished units, trust them over the summary, and send the handoff at the next unit boundary.

## Resume

1. List the open runs: `grep -H '^- State:' "<state dir>/<project-key>/"*.md`. Resume the one not `Done`, or the one the user named; several open, ask which.
2. Set `Session` to `<s + 1>, 0 units`.
3. Act on `State`:

| `State` | Action |
|---|---|
| `Running unit <n>` | Once no subagent of the run still runs, dispatch a fresh one for unit `<n>` with `Resume` |
| `Waiting for user: plan review` | *The plan review* |
| `Waiting for user: <other>` | Read *Questions* or the unit it names, and ask |
| `Ready` | Dispatch the first unfinished unit |
| `Done` | Send the end message |

The file is the truth: never redo a `Done` unit because memory says otherwise.

## Finish

The last unit sets `State` to `Done` and reports `Next unit: None.` Send the end message. The file stays until the user says to delete it.

## Chat output

The templates fix the content; wording follows the user's and the project's voice rules. Routine lines stay one line: every word stays in the main context.

Per unit:

```markdown
Unit <n>, <title>: <Done | Split | Blocked | Failed>. <result in one sentence> Next: unit <m>, <title>.
```

The plan review:

```markdown
Plan `<slug>`: <N> units, about <s> sessions, mode <Ask | Autonomous>. Progress: `<absolute path>`.

1. <title>
2. <title>

Budget: <fits one session, or: ends after units <k>, <m>, each followed by `/clear` and `/orchestrate resume <slug>`>
Stops: <the project's stops, or none beyond questions>

<questions, in full sentences>
```

The handoff:

```markdown
The main context is close to full after unit <n>. Progress is saved in `<absolute path>`. Run `/clear`, then `/orchestrate resume <slug>`, to continue with unit <m>, <title>.
```

The end:

```markdown
`<slug>` done: <N> units. <result in one or two sentences>

- <each `By: Agent` decision, for review>
- <each still-open item>

Delete the progress file `<absolute path>`?
```
