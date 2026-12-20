---
name: orchestrate
description: 'Long-horizon execution of a task too big for one context window: the main agent only talks with the user and dispatches, while every unit of work runs in a fresh background orchestrate-unit subagent, one at a time, following the project''s own process, tracked in a progress file that survives /new, rollover, and restarts. Covers the main agent''s context budget and its early alerts, Manual and Auto modes, stops, interruptions, and resuming. Invoked only as /skill:orchestrate with a task, or with resume.'
disable-model-invocation: true
---

# orchestrate

The main agent's context is the scarcest resource of a long run: every subagent starts with a full window, but the main agent carries the whole task in one. So the main agent only talks with the user and dispatches. Every unit of work runs in a fresh subagent, and everything the run knows lives in a progress file, never only in a context.

This skill adds orchestration only. How the work itself is done (planning, specs, steps, checks, reviews, stops, git) is the project's, in every detail: subagents follow its instructions as any agent there would.

## Invocation

`/skill:orchestrate <arguments>`, in an interactive session. Print mode (`pi -p`) cannot run it: the process exits after the first turn, which kills a background subagent, and the `question` tool has no UI there.

| Arguments | Action |
|---|---|
| A task: a prompt, a task file, or an instructions file | *Start* |
| `resume`, optionally a slug | *Resume* |
| None | List the project's open runs as in *Resume*, then ask whether to resume one or start a task |

Runs only on the user's explicit request. Never take a task from the conversation unasked.

## The main agent

It does only this:

- talks with the user, and asks every question the run raises;
- dispatches subagents, one at a time, and continues one only where *Dispatch* allows;
- reads the progress file with the commands of *Reading the progress file*, in `bash`;
- edits one line of the file, `State`, only where this skill says;
- checks its context with `get_context_remaining` (*Budget*);
- reads a task file itself when it is under about 10 KB, since discussing the task needs it;
- runs one or two read-only commands whose output is bounded well under 1k tokens and needs no follow-up (a file exists, `git status --short`, a count), bounding the output first (`head -n 20`, `wc -l`, `grep -c`).

Everything else is a unit: any write, build, test, research, or output of unknown size. A quick look that turns out long or raises a second question becomes a unit; never investigate further in the main context.

Dispatch only when it is worth it. A unit costs the main agent about 1k tokens (*Budget*), and a fresh subagent spends over 10k reading itself in:

- no subagent for a fact the file or the last report already holds;
- no subagent to recheck what a unit's *Verified* shows;
- no two units where one does both.

## The progress file

`<state dir>/<project-key>/<slug>.md`, outside the project, so it never mixes with the project's files or git, and survives restarts.

| System | `<state dir>` |
|---|---|
| Linux | `${XDG_STATE_HOME:-$HOME/.local/state}/orchestrate` |
| macOS | `$HOME/Library/Application Support/orchestrate` |
| Windows | `$LOCALAPPDATA/orchestrate` |

- Quote the path in every command: the macOS one holds a space. Give subagents the expanded absolute path.
- `<project-key>`: `pwd | sed 's|[^A-Za-z0-9_-]|-|g'` in the session's working directory, always in `bash` (Git Bash on native Windows), never `powershell`: another shell spells the path differently.
- `<slug>`: short kebab-case task name, unique in its folder (`csv-export`).
- Only this project's folder exists for the run: never list or read another project's runs.

Subagents write the file, one at a time, in the form of `references/progress.md`; the main agent never reads that reference. The main agent edits only `State`, and never while a subagent runs.

### Reading the progress file

The file only grows, so nobody loads it whole: no `cat`, no `read` without `offset` and `limit`. These commands are POSIX and run alike on Linux, macOS, and Git Bash:

```sh
f="<absolute path>"
sed -n '\|^## Status|,/^## /p' "$f"                                           # one ## section
sed -n '\|^## Units|,/^## /p' "$f" | grep -v -e '| Done |' -e '| Dropped |'   # unfinished units
sed -n '\|^## Decisions|,/^## /p' "$f" | grep '^### '                         # decision titles
sed -n '\|^### <decision title>|,/^##/p' "$f"                                 # one decision
grep -B1 '^- \*\*By\*\*: Agent' "$f" | grep '^### '                           # decisions agents took
sed -n '\|^## Unit <n>: |,/^## /p' "$f"                                       # one unit
awk '/^### Still open/{o=1;next} /^#/{o=0} o' "$f"                            # all still-open items
grep '^- State:' "$f"                                                         # the State line, whole
```

Each range ends with the next heading's line; ignore it. To change `State`, `edit` the file with the whole line `grep` printed as `oldText`.

## Start

1. Pick the slug: `ls "<state dir>/<project-key>/" 2>/dev/null` shows the taken ones. Taken by an open run? Ask whether to resume it.
2. The mode is `Auto` only when the request explicitly asks for it, otherwise `Manual` (*Modes*).
3. Call `get_context_remaining`: its used count is the startup cost the budget starts from.
4. Dispatch unit 1, `prepare`, with `Note: Task: <the request word for word, or the task file's path>. Mode: <mode>.` It creates the file and lays the task out as units along the project's own process. It ends at `Waiting for user: units` in `Manual` mode, at `Ready` in `Auto` mode.

## The unit list

After `prepare`, after an `adjust`, and after a `Split` in `Manual` mode:

1. Read the unfinished units and *Questions*.
2. Show the list (*Chat output*) with its budget (*Budget*), and ask the questions.
3. `Auto` mode: start *The loop* without waiting. `Manual` mode: wait. Approved: set `State` to `Ready`, then start *The loop*. Changes or answers: dispatch an `adjust` unit with `Note: <the user's words, verbatim>`. Never edit the units yourself.

An `adjust` unit also carries every change the user asks for mid-run: a unit added, dropped, split, or changed.

## The loop

Each report names the next unit: dispatch it, unless *Stops* says to wait. Never dispatch while another subagent of the run still runs: the file has one writer, and two builds at once can exhaust memory.

| Report | Action |
|---|---|
| `Done` | Dispatch the next unit |
| `Split` | The unit outgrew its brief and added units for the rest. `Manual` mode: *The unit list*. `Auto` mode: dispatch the next unit |
| `Blocked` | Ask its questions, or relay its `Stop`. Give the user's answer or word to the same subagent (*Dispatch*) |
| `Failed` | `Manual` mode: tell the user and offer retry, adjust, or stop. `Auto` mode, where subagents decide their own failures, so this one could not go on at all: retry once in a fresh subagent with `Resume` and `Note: Previous attempt failed: <its deciding line>.`, then stop for the user |

After each report, check *Budget*. After each dispatch, write one chat line and end the turn: the subagent's completion notice starts the next turn. While a subagent runs the user can keep talking; answer from the file, without dispatching or editing.

### Dispatch

Call `subagent` with:

- `agent`: `orchestrate-unit` (`~/.pi/agent/agents/orchestrate-unit.md`). It holds every subagent rule, and its `model: inherit` runs it on the main agent's model: never put rules or a model in the call.
- `background`: `true`. The call returns at once with a run id (`bg-<hex>`); keep it to continue the run.
- `task`, optional lines left out when empty:

```markdown
Progress file: <absolute path>
Unit: <n>: <title>
Resume: started before; continue from its Checkpoints and the working tree.
Note: <what the file does not hold yet: the task, the user's answers or words>
```

An `adjust` unit has no number yet: `Unit: adjust`.

Every unit gets a fresh subagent. The same run is continued with `subagent` `{resume: "<run id>", task: "<the user's answer or word>"}`, keeping everything it read, only when it stopped for the user, or when the user interrupted it and asks to continue. `resume` takes only a finished run: one still running is listed by `subagent` `{status: true}` and waited for, never doubled. Runs live in the pi process: after a restart, or when the id is unknown, dispatch a fresh subagent with `Resume`; its checkpoints carry the unit on.

## Modes

Never assume: a wrong guess surfaces units later, after work is built on it. The mode decides who settles what nothing else settles:

| Mode | A question, an error, a deviation, a blocker | Entered |
|---|---|---|
| `Manual` | The subagent stops and reports `Blocked`, `Failed`, or `Split`; the user decides | Default |
| `Auto` | The subagent decides, records a `By: Agent` decision, and goes on; the user is never asked | Only when the user explicitly asks for it |

The agent's rules say what each case is and what `Auto` mode still never does. The end message lists every `By: Agent` decision for review.

Ask the user in full sentences, each question standing alone with its options and the recommendation, with `question` (up to 4 questions per call) when the options are discrete. A question of the main agent's own, in `Manual` mode, is asked the same way; its answer goes to the next unit in `Note`.

## Stops

The main agent waits for the user at:

1. `Manual` mode: the unit list, and every `Blocked`, `Failed`, or `Split` report, a stop the project's process requires among them (a `Blocked` report with a `Stop` line naming what to review or run);
2. `Auto` mode: a second `Failed` report of one unit;
3. the budget limit;
4. the end of the run.

Between them the loop runs on its own. The user wants to skip a project stop? Say once what is given up, then follow their call.

## Budget

The main agent works within 200k tokens, whatever larger window the model reports. `get_context_remaining` reports the used count as `(<used>/<window> used, <percent>%)`; only `<used>` counts. Measured costs:

| Item | Cost |
|---|---|
| Startup: system prompt, context files, tools, this skill | About 10k plus the project's instructions; step 3 of *Start* measures it |
| Each unit: dispatch, start notice, completion notice with the report, chat line | About 1k |
| Each user exchange beyond a one-line answer | About 1k |
| `get_context_remaining` itself | About 100 |
| Reserve: handoff, end message | 20k |

- **Unit list.** Units per session = (180k − used) / 1k. More units than that? Say so with the list: how many sessions, after which unit each ends. The earlier the user knows, the cheaper reshaping the task is.
- **Running.** After each report, call `get_context_remaining`. `<used>` over 180k: dispatch nothing more and send the handoff (*Chat output*).
- **Rollover.** A context that rolled over or compacted anyway: reread `State` and the unfinished units, trust them over what the context says, and send the handoff at the next unit boundary.

## Resume

1. List the project's open runs: `grep -H '^- State:' "<state dir>/<project-key>/"*.md 2>/dev/null`. Resume the one not `Done`, or the one the user named; several open, ask which.
2. Call `get_context_remaining` for the startup cost.
3. Act on `State`:

| `State` | Action |
|---|---|
| `Running unit <n>` | Once `subagent` `{status: true}` lists no run of the unit, dispatch a fresh one for unit `<n>` with `Resume` |
| `Waiting for user: units` | *The unit list* |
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

The unit list:

```markdown
`<slug>`: <N> units, about <s> sessions, mode <Manual | Auto>. Progress: `<absolute path>`.

1. <title>
2. <title>

Budget: <fits one session, or: ends after units <k>, <m>, each followed by `/new` and `/skill:orchestrate resume <slug>`>

<questions, in full sentences>
```

The handoff:

```markdown
The main context is close to its 200k limit after unit <n>. Progress is saved in `<absolute path>`. Run `/new`, then `/skill:orchestrate resume <slug>`, to continue with unit <m>, <title>.
```

The end:

```markdown
`<slug>` done: <N> units. <result in one or two sentences>

- <each `By: Agent` decision, for review>
- <each still-open item>

Delete the progress file `<absolute path>`?
```
