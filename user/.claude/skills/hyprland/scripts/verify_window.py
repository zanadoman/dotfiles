"""Verify the identity of a test window before a command acts on it.

Exits 0 only when a window on special:claude has the given stable ID, PID, and
address. Addresses are reused after a window closes, so none is trusted alone.
The --wait options also wait until that window is focused, shown, or hidden,
and fail as soon as it is gone: closing the last window also hides the
workspace, so hidden alone does not mean that the window still exists.
"""

import argparse
import json
import subprocess
import sys
import time

WORKSPACE = "special:claude"


def query(command):
	return json.loads(subprocess.check_output(["hyprctl", "-j", command]))


def is_focused(stable_id):
	return query("activewindow").get("stableId") == stable_id


def is_shown():
	return any(m["specialWorkspace"]["name"] == WORKSPACE for m in query("monitors"))


def is_hidden():
	return not is_shown()


def main():
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("stable_id")
	parser.add_argument("pid", type=int)
	parser.add_argument("address")
	waits = parser.add_mutually_exclusive_group()
	waits.add_argument("--wait-focus", type=float, metavar="SECONDS")
	waits.add_argument("--wait-shown", type=float, metavar="SECONDS")
	waits.add_argument("--wait-hidden", type=float, metavar="SECONDS")
	args = parser.parse_args()

	condition, waited, seconds = None, None, 0
	checks = (("focus", lambda: is_focused(args.stable_id)), ("shown", is_shown), ("hidden", is_hidden))
	for name, check in checks:
		value = getattr(args, f"wait_{name}")
		if value is not None:
			condition, waited, seconds = check, name, value

	expected = (args.stable_id, args.pid, args.address)
	deadline = time.monotonic() + seconds

	while True:
		met = condition is None or condition()
		# Checked after the condition, so that a window closing cannot pass as hidden.
		if not any(
			(w["stableId"], w["pid"], w["address"]) == expected
			and w["workspace"]["name"] == WORKSPACE
			for w in query("clients")
		):
			sys.exit(f"window is gone: none on {WORKSPACE} matches {expected}")
		if met:
			return
		if time.monotonic() >= deadline:
			sys.exit(f"timed out after {seconds:g} s of --wait-{waited}")
		time.sleep(0.2)


if __name__ == "__main__":
	main()
