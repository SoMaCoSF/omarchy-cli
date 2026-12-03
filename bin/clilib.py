#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""The carrier panel's own library for somacomarchy.cli
(SOM-DOC-11055): UI state, the shipped command's install
state, and the one status object the probe prints.

The plugin is a carrier for the `somacomarchy` command
(SOM-DOC-11051): the command ships in this tree as
bin/somacomarchy (byte-identical to the 11051 file) and
bin/cli-install puts it on the box. Everything this library
reports about the command is read from bytes and from the
command itself: the installed version is what the installed
copy answers to `--version`, the tree version is what the
shipped copy answers, and an absent command is stated as
absent — never inferred, never guessed.

Paths follow the fleet's seams:
  state dir   ${XDG_STATE_HOME:-~/.local/state}/omarchy/cli-panel
              (override CLI_PANEL_STATE_DIR) — the PANEL's state.
              The command keeps its own state beside it:
              ~/.local/state/omarchy/somacomarchy-cli, whose
              invocations.jsonl the Records block counts.
  bin dir     ${SOMACOMARCHY_BIN_DIR:-~/.local/bin} — where
              cli-install puts the command (the 11051 seam).
  plugins dir ${XDG_CONFIG_HOME:-~/.config}/omarchy/plugins
              (override CLI_PANEL_PLUGINS_DIR).
"""

import datetime
import json
import os
import subprocess

import updatelib

PLUGIN_ID = "somacomarchy.cli"
PLUGIN_NAME = "CLI"
REPO_URL = updatelib.REPO_URL
COMMAND_NAME = "somacomarchy"
ALIAS_BEGIN = "# >>> somacomarchy aliases"
ALIAS_END = "# <<< somacomarchy aliases"


def now_iso():
    return datetime.datetime.now(
        datetime.timezone.utc).astimezone().isoformat()


# ---------------------------------------------------------------- paths

def plugin_dir():
    return updatelib.plugin_dir()


def state_dir():
    return updatelib.state_dir()


def plugins_dir():
    return updatelib.plugins_dir()


def bin_dir():
    return os.environ.get("SOMACOMARCHY_BIN_DIR") or os.path.join(
        os.path.expanduser("~"), ".local", "bin")


def cli_state_dir():
    """The command's own state dir (SOM-DOC-11051)."""
    return os.path.join(os.environ.get(
        "XDG_STATE_HOME", os.path.expanduser("~/.local/state")),
        "omarchy", "somacomarchy-cli")


def read_json_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


# ---------------------------------------------------------------- ui state

STATE_DEFAULTS = {
    "activeTab": "status",
    "expanded": False,
}
TABS = ("status", "state", "docs")


class CliError(Exception):
    pass


def state_file():
    return os.path.join(state_dir(), "ui-state.json")


def load_state():
    data = read_json_file(state_file())
    out = dict(STATE_DEFAULTS)
    if isinstance(data, dict):
        for key in STATE_DEFAULTS:
            if key in data:
                out[key] = data[key]
    return out


def save_state(state):
    os.makedirs(state_dir(), exist_ok=True)
    tmp = state_file() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=1)
        fh.write("\n")
    os.replace(tmp, state_file())


def set_state(key, value):
    if key not in STATE_DEFAULTS:
        raise CliError("unknown setting %r (known: %s)"
                       % (key, ", ".join(sorted(STATE_DEFAULTS))))
    state = load_state()
    if key == "activeTab":
        if value not in TABS:
            raise CliError("activeTab must be one of %s"
                           % ", ".join(TABS))
        state[key] = value
    elif key == "expanded":
        state[key] = value in (True, "true", "1", 1)
    save_state(state)
    return state


# ---------------------------------------------------------------- the command

def command_version(path):
    """What a copy of the command answers to --version, or
    None when it cannot be run or does not answer in shape."""
    try:
        out = subprocess.run([path, "--version"], capture_output=True,
                             text=True, timeout=15)
    except Exception:
        return None
    text = (out.stdout or "").strip()
    # the command answers "somacomarchy 0.1.0"
    parts = text.split()
    if len(parts) == 2 and parts[0] == COMMAND_NAME:
        return parts[1]
    return None


def alias_block_state():
    """present | absent | broken — the marker block in
    ~/.bashrc, read-only. broken = a begin marker with no
    end marker (the installer refuses to touch that rc)."""
    rc = os.path.join(os.path.expanduser("~"), ".bashrc")
    try:
        with open(rc, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return "absent"
    begin = ALIAS_BEGIN in text
    end = ALIAS_END in text
    if begin and end:
        return "present"
    if begin or end:
        return "broken"
    return "absent"


def command_state():
    """The Status tab's core fact, from bytes + the command's
    own answer:
      state: current | stale | absent | unreadable
      installedPath / installedVersion: the copy in the bin dir
      treeVersion: what this tree's shipped copy answers
      fleetData: the fleet.json beside the installed copy —
        present | absent (the command's fleet data source)
      aliases: the marker block in ~/.bashrc."""
    tree_cmd = os.path.join(plugin_dir(), "bin", COMMAND_NAME)
    tree_version = command_version(tree_cmd) \
        if os.path.isfile(tree_cmd) else None
    installed_path = os.path.join(bin_dir(), COMMAND_NAME)
    installed = os.path.isfile(installed_path)
    installed_version = command_version(installed_path) \
        if installed else None
    if not installed:
        state = "absent"
    elif installed_version is None:
        state = "unreadable"
    elif tree_version is not None and \
            updatelib.compare_versions(installed_version,
                                       tree_version) == 0:
        state = "current"
    else:
        state = "stale"
    fleet_path = os.path.join(bin_dir(), "fleet.json")
    return {
        "state": state,
        "installedPath": installed_path if installed else None,
        "installedVersion": installed_version,
        "treeVersion": tree_version,
        "fleetData": "present" if os.path.isfile(fleet_path)
                     else "absent",
        "aliases": alias_block_state(),
    }


# ---------------------------------------------------------------- status

def dir_bytes(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return total


def footprint():
    base = state_dir()
    contents = []
    total = 0
    if os.path.isdir(base):
        for name in sorted(os.listdir(base)):
            path = os.path.join(base, name)
            if os.path.isdir(path):
                size = dir_bytes(path)
                contents.append({"name": name + "/", "bytes": size,
                                 "kind": "dir"})
            elif os.path.isfile(path):
                try:
                    size = os.path.getsize(path)
                except OSError:
                    size = 0
                contents.append({"name": name, "bytes": size,
                                 "kind": "file"})
            total += size
    return {"stateDir": base, "bytes": total, "contents": contents}


def read_jsonl_tail(path, limit=12):
    rows = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        return []
    return rows[-limit:]


def count_lines(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return sum(1 for line in fh if line.strip())
    except OSError:
        return 0


def append_verdict(line):
    try:
        os.makedirs(state_dir(), exist_ok=True)
        entry = {"ts": now_iso(), "line": line}
        with open(os.path.join(state_dir(), "verdicts.jsonl"),
                  "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")
    except Exception:
        pass


def build_status():
    """One JSON object for the panel: identity, settings, the
    command's install state (the Status tab), the persisted
    update check, and the State tab's blocks. Read-only; a
    piece that cannot be read is a null or a stated absence,
    never a crash."""
    state = load_state()
    update = read_json_file(os.path.join(state_dir(),
                                         "update-check.json"))
    verdicts = read_jsonl_tail(os.path.join(state_dir(),
                                            "verdicts.jsonl"),
                               limit=12)
    own_manifest = read_json_file(os.path.join(plugin_dir(),
                                               "manifest.json")) or {}
    log_path = os.path.join(cli_state_dir(), "invocations.jsonl")
    return {
        "plugin": {
            "id": PLUGIN_ID,
            "name": PLUGIN_NAME,
            "version": own_manifest.get("version"),
            "repo": REPO_URL,
        },
        "settings": state,
        "command": command_state(),
        "update": update,
        "footprint": footprint(),
        "records": {
            "invocations": count_lines(log_path),
            "invocationLog": log_path,
            "logPresent": os.path.isfile(log_path),
        },
        "verdicts": [v.get("line", "") for v in reversed(verdicts)],
    }
