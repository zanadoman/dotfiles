---
name: hyprland
description: Only on a Hyprland desktop (`$HYPRLAND_INSTANCE_SIGNATURE` set); on any other desktop never use it. Run test windows on the hidden Hyprland special workspace `claude`, and interact with them where project tooling cannot. Covers the silent launch and placement check, application volume, fallback resize, capture, input, and close, gap reports, and asking the user for help such as focus. Use it before launching any app, game, GUI, browser, emulator, or other window, including through another skill, an MCP tool, a test runner, or a dev server, and whenever project tooling cannot do an interaction with a running app, even when Hyprland is not named.
---

# hyprland

Only on Hyprland: `[ -n "$HYPRLAND_INSTANCE_SIGNATURE" ]` must succeed. On any other desktop, stop: none of this applies.

The skill has two parts:

| Part | Applies |
|---|---|
| Workspace: launch, placement, cleanup | Always, for every test window |
| Interaction: anything done with the running application | Only for what project tooling cannot do |

The hidden workspace `special:claude` keeps tests off the visible workspaces and away from input meant for other windows. Project tooling talks to the application directly, so it is more precise than desktop tools and needs no focus or visibility.

Commands use Hyprland's Lua dispatcher syntax for version 0.57.2. If one fails on another version, check `hyprctl version` and `/usr/share/hypr/stubs/hl.meta.lua`.

## Scope

- Act only on windows created for the test.
- Send desktop notifications only about the test. Never run `hyprctl dismissnotify`: it removes notifications of other sessions and programs.
- Do not change other windows, visible workspaces, focus, input, or the clipboard, and do not toggle `special:claude`.
- Do not change Hyprland's configuration or runtime settings (`eval`, `keyword`, `reload`), or install tools. When a test needs either, propose the exact change and wait for approval.

## Workspace

### Launch

A process started from a shell, MCP launcher, or test runner opens on the visible workspace. Start it through Hyprland instead, which attaches placement rules to the process:

1. Finish all builds. Placement rules expire after one minute, so launch the built executable, not a command that compiles first.
2. Set the application's volume as in *Sound*, before anything can play.
3. Record the active window and existing windows as in *Verify placement*.
4. Launch:

```sh
hyprctl dispatch 'hl.dsp.exec_cmd([[cd /absolute/dir && exec env NAME="value" /absolute/app --flag]], { workspace = "special:claude silent", float = true, size = { "monitor_w * 0.66", "monitor_h * 0.66" }, no_initial_focus = true, render_unfocused = true, suppress_event = "activate activatefocus fullscreen maximize fullscreenoutput" })'
```

Every rule is required:

| Rule | Purpose |
|---|---|
| `workspace` with `silent` | Places the window without showing or switching to the workspace |
| `float`, `size` | Sets floating size. Configured rules that match on workspace run before a silent launch reaches it, so they cannot do this |
| `no_initial_focus` | Prevents focus on open |
| `render_unfocused` | Keeps drawing frames while hidden |
| `suppress_event` | Blocks activation, and fullscreen requests that would resize the window or move it to a visible workspace |

The command sits inside shell single quotes and a Lua `[[ ]]` string, so it cannot contain `'` or `]]`. Put a command that needs them into a script in the scratch directory and launch that.

The process inherits Hyprland's environment, and its output is discarded. Use absolute paths, pass needed variables through `env`, and when logs are needed redirect output inside the command (`> /path/log 2>&1`) to a writable place within the permitted scope. An `ok` response only confirms that the shell started.

An application can still mark its window urgent, which status bars may highlight. This moves no focus and needs no action.

For a tool with its own launcher, keep its environment, arguments, and port, launch with the command above, then attach the tool to the process and use it for the rest of the test.

Ask before launching when placement cannot be guaranteed:

- The application hands off to a running instance, as many browsers, editors, and Electron apps do. Use a separate profile or instance where supported.
- The application opens several windows or a splash screen. Placement rules apply only to the first window.
- The window opens more than a minute after launch, or a dev server reopens it on restart.
- The launcher cannot be replaced by a command.

Say which window cannot be placed and, where it helps, propose a temporary window rule. Match `initial_class`, or `initial_title` when the class is empty, as it often is when a window opens. Never match an empty value: it selects unrelated windows.

### Sound

A hidden window still plays through the speakers, so its volume depends on who is testing:

| Test | Volume |
|---|---|
| The agent tests alone | Zero |
| The user tests, interacts, or gives focus | Normal, from just before the ready notification until the test ends |
| Audio is checked | Normal, announced by a notification first, until the check ends |

- Change only the application's own volume, so its audio code keeps running. Do not hide audio devices from it or change system or stream volume.
- Set zero before launch through a settings file in the scratch directory, with the application's config and data directories pointed there. Without such a file, use a launch option, or ask before launching.
- Take the setting's path and key from the application's source or from a file it wrote, and read the value back right after launch. An unknown key is often ignored, which leaves the default volume. If the value is not zero, set it through project tooling or close the application at once.
- Change it during the test through project tooling and read the value back. Where that is impossible, relaunch at the needed volume.
- Return to zero whenever a test with the user ends, a failed wait included.

### Verify placement

Run before launching and again after the window opens:

```sh
hyprctl activewindow -j | python3 -I -c 'import json, sys; print("active", json.load(sys.stdin).get("stableId"))'
hyprctl clients -j | python3 -I -c 'import json, sys; [print(c["stableId"], c["pid"], c["address"], c["workspace"]["name"], c["floating"], c["size"], repr(c["initialClass"])) for c in json.load(sys.stdin)]'
```

The test window is a new stable ID whose PID runs the launched command (`ps -o args= -p PID`). Addresses do not identify new windows, because Hyprland reuses them.

Confirm the window is on `special:claude`, floating, and not active. It may be active only when the user has already shown the workspace, which `--wait-shown 0` of the script in *Target* confirms. Keep its stable ID, PID, and address for later commands.

If a check fails, close the window, report the failure, and find the cause before retrying. This close is the one command run without the script, which refuses windows outside the workspace, so confirm the stable ID and PID first:

```sh
hyprctl dispatch 'hl.dsp.window.close({ window = "stableid:STABLE_ID" })'
```

If no window appears, read the application's log before retrying, so no duplicate instance starts.

### Clean up

Close every test window when the test ends, through project tooling or else as in *Close*, then confirm both the window and its process are gone:

```sh
timeout 10 tail --pid=PID -f /dev/null && echo exited
```

A closed window can leave its process running. If it does not exit, report the PID with the command to stop it. Leave a window open only when handing it over, and say that it remains open.

## Interaction

Choose per interaction, in this order:

1. **Project tooling:** the project's MCP servers, skills, remote protocols, test drivers, and CLIs.
2. **Desktop fallback:** Hyprland and Wayland tools, when project tooling lacks the interaction or has been seen failing at it. A gap in one interaction does not move the others to the fallback.
3. **User help:** when neither can do it, or when it needs focus, physical input, visibility, or human judgment.

Confirm the effect of each interaction: project tools and dispatchers can both report success without one.

### Report gaps

Report every use of steps 2 and 3 when it happens and again in the final summary, so gaps in project tooling can be fixed:

- the interaction needed
- what project tooling lacked, or the error it returned
- the fallback used, or the help needed

Never work around a gap silently, skip the step, or present it as tested.

### Target

Run `scripts/verify_window.py` before every fallback command, in the same command, joined by `&&`, as below. It checks stable ID, PID, address, and workspace, so a stale value cannot reach another window.

Select windows only with `stableid:`. An address can belong to a newer window, a selector without a known prefix is matched as a class pattern, and a dispatcher without `window` acts on the focused window.

### Resize

```sh
python3 -I ~/.claude/skills/hyprland/scripts/verify_window.py STABLE_ID PID 0xADDRESS && hyprctl dispatch 'hl.dsp.window.resize({ x = 1280, y = 720, window = "stableid:STABLE_ID" })'
```

Read the size back: the application's minimum and maximum size may limit it.

### Capture

```sh
python3 -I ~/.claude/skills/hyprland/scripts/verify_window.py STABLE_ID PID 0xADDRESS && grim -T STABLE_ID /path/capture.png
```

Capture only by identifier: `grim` without `-T`, or with a region or output, records the visible workspace.

### Focus and visibility

While the test window has focus, the user can neither read the conversation nor reply. Never ask the user to confirm focus, or anything done while focused: detect it with the script or project tooling. Replying moves focus to the conversation, so such a confirmation would be false anyway. Notifications carry every signal to the user:

```sh
hyprctl notify 0 15000 'rgb(ff3344)' fontsize:20 'MESSAGE'
```

Keep the message plain text, without quotes.

1. Finish all setup first, so focus is needed only for seconds.
2. In the conversation, give every step in advance: what to press, what happens, how long it takes, and that notifications mark each step. Unless the user already said to start, wait for agreement. This is the last reply to expect until focus is free.
3. Restore normal volume, notify that the test is ready and what to do, then wait in the same command as the action that follows.
4. Notify each further step when it is due, and notify when the test is done and focus is free. Then return the volume to zero.
5. If a wait fails, stop: return the volume to zero, notify that the test has ended and focus is free, clean up, and report. Do not extend or repeat the wait.

Wait only with the script's `--wait-focus`, `--wait-shown`, and `--wait-hidden`, for at most 15 seconds per step. Each fails when the window is gone, which would otherwise look hidden, because closing the last window also hides the workspace.

A manual test is the one exception, as the user sets the pace: after `--wait-shown 15`, run `--wait-hidden 1800` in the background. The user is done when the workspace is hidden or the window is closed. Ask for findings only then.

```sh
python3 -I ~/.claude/skills/hyprland/scripts/verify_window.py STABLE_ID PID 0xADDRESS --wait-hidden 15
```

### Keyboard input

Keyboard input needs focus, so follow *Focus and visibility*, and wait and send in the same command:

```sh
python3 -I ~/.claude/skills/hyprland/scripts/verify_window.py STABLE_ID PID 0xADDRESS --wait-focus 15 && hyprctl dispatch 'hl.dsp.send_shortcut({ mods = "", key = "Return", window = "stableid:STABLE_ID" })'
```

Never send without this wait. Even with `window` set, the dispatcher moves keyboard focus while delivering, and between two XWayland windows it delivers to the focused one. `wtype` and `ydotool` always send to the focused window, so they need the same wait.

### Close

```sh
python3 -I ~/.claude/skills/hyprland/scripts/verify_window.py STABLE_ID PID 0xADDRESS && hyprctl dispatch 'hl.dsp.window.close({ window = "stableid:STABLE_ID" })'
```

### Pausing

A hidden application does not always pause. Check before asking for help: read its clock or pause state through project tooling, or compare two captures. If it paused, resume it through project tooling, and ask for the workspace to be shown only when that fails. Check again after the workspace was shown and hidden, as the application then sees a real loss of focus.

### User help

Say what is needed, why, and for how long. Anything that needs focus or a shown workspace follows *Focus and visibility*, so it is detected, never confirmed by a reply:

| Need | Request |
|---|---|
| Focus | Focus the test window, as in *Keyboard input* |
| Pointer input | Do the described click, drag, or scroll |
| Pause that tooling cannot resume | Show the workspace |
| Frame rate or timing | Show the workspace. Hidden windows get frames at `misc:render_unfocused_fps` (15 by default) |
| Visual, audio, or feel judgment | Check the described behavior on `special:claude` |
