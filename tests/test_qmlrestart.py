#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Running-build gap tests (v0.2.7 — the founder's fifth
catch, 2026-12-03 ~03:21 PT). Forma's probe carried the
diagnosis in its own state the whole time — lastVerdict
"updated plugin 0.3.0 -> 0.3.1 — restart the shell to load
it" — while the founder spent twenty minutes trying doors
against a shell still running the old build (the shell
caches compiled QML per path; SOM-DOC-11067 capability 6).

Here, against fixture fleets:

  qmlverb    own verb; its update rewrites Panel.qml
             -> the row gains the suffix; a single update
                prints the CLI outcome line with it
  plainverb  own verb; its update touches no QML
             -> no suffix, no outcome line, no claim
  genqml     no verb; the repo clone changes Panel.qml
             -> generic apply: the row gains the suffix
                and the apply's own verdict earns its
                restart clause from the snapshot/clone diff
  genplain   no verb; the clone changes data only
             -> generic apply: no suffix, and the verdict
                does NOT claim a restart
  forma      check-current; its state dir's ui-state.json
             carries the founder's exact lastVerdict shape
             -> check notes the restart owed
  logverb    check-current; the record rides
             verdicts.jsonl instead -> the note appears
  stale      check-current; the record landed a DIFFERENT
             version than the one installed -> no note
  conversation check-current; no state record at all
             -> no note (never invented)

The update --all summary gains exactly one line when any
updated row carried QML: "2 updated plugin(s) carry QML
changes: the running shell still serves the old build
until it restarts."

Run: python3 tests/test_qmlrestart.py   (exit 0 = green)
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
CLI = os.path.join(TREE, "bin", "somacomarchy")

PASS = []
FAIL = []

SUFFIX = " — restart the shell to load it"
NOTE = ("installed current; running build predates the "
        "last update (shell restart owed)")
SUMMARY_LINE = ("2 updated plugin(s) carry QML changes: "
                "the running shell still serves the old "
                "build until it restarts.")


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("ok   %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s  %s" % (name, detail))


def write(path, content, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, mode)


def base_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")}
    if extra:
        env.update(extra)
    return env


def git(repo, *args):
    proc = subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True,
                          env=base_env())
    assert proc.returncode == 0, (args, proc.stderr)
    return proc.stdout.strip()


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


def stub_check(state, cur="1.0.0", lat="1.0.0"):
    return STUB + 'echo \'{"state": "%s", "current": "%s", ' \
                  '"latest": "%s"}\'\n' % (state, cur, lat)


def manifest(pid, version):
    return json.dumps({"id": pid, "version": version})


def entry(pid, repo, version):
    return {"id": pid, "name": pid.split(".")[-1],
            "version": version, "status": "built",
            "repo": repo, "note": "",
            "install": "omarchy plugin add %s --enable" % repo
            if repo else None}


def make_repo(path, files):
    os.makedirs(path, exist_ok=True)
    subprocess.run(["git", "init", "--quiet", path],
                   capture_output=True, env=base_env())
    git(path, "config", "user.email", "t@t")
    git(path, "config", "user.name", "t")
    for rel, content in files.items():
        write(os.path.join(path, rel), content, 0o644)
    git(path, "add", "-A")
    git(path, "commit", "--quiet", "-m", "fixture")
    return path


# An update verb that actually lands its update: it bumps
# its own tree's manifest and rewrites the named files,
# the way a real verb's install step does.
def stub_update(changes):
    body = "\n".join(
        'with open(os.path.join(tree, %r), "w") as fh:\n'
        '    fh.write(%r)' % (rel, content)
        for rel, content in changes.items())
    return '''#!/usr/bin/env python3
import json, os
tree = os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))
with open(os.environ["STUB_LOG"], "a") as fh:
    fh.write(os.path.basename(__file__) + "\\n")
%s
print("verdict: updated plugin 1.0.0 -> 2.0.0")
''' % body


class Env:
    def __init__(self, root, fleet_json=False):
        self.root = root
        self.fleet_json = fleet_json
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        self.plugins = os.path.join(
            self.home, ".config", "omarchy", "plugins")
        self.state = os.path.join(self.home, ".local",
                                  "state")
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"), STUB)
        write(os.path.join(stubbin, "omarchy-shell"), STUB)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()

        repos = os.path.join(root, "repos")
        self.genqml_repo = make_repo(
            os.path.join(repos, "genqml"),
            {"manifest.json": manifest("fixture.genqml",
                                       "2.0.0"),
             "Panel.qml": "import QtQuick\n// new qml\n"})
        self.genplain_repo = make_repo(
            os.path.join(repos, "genplain"),
            {"manifest.json": manifest("fixture.genplain",
                                       "2.0.0"),
             "data.txt": "new data\n"})

        fleet = [
            entry("fixture.qmlverb",
                  "https://example.invalid/qmlverb", "2.0.0"),
            entry("fixture.plainverb",
                  "https://example.invalid/plainverb",
                  "2.0.0"),
            entry("fixture.genqml", self.genqml_repo,
                  "2.0.0"),
            entry("fixture.genplain", self.genplain_repo,
                  "2.0.0"),
            entry("somacomarchy.forma",
                  "https://example.invalid/forma", "0.3.1"),
            entry("somacomarchy.conversation",
                  "https://example.invalid/conversation",
                  "0.3.0"),
            entry("fixture.stale",
                  "https://example.invalid/stale", "2.0.0"),
            entry("fixture.logverb",
                  "https://example.invalid/logverb",
                  "1.2.0"),
        ]
        self.index_repo = make_repo(
            os.path.join(root, "index-repo"),
            {"fleet.json": json.dumps(fleet)})
        self._install_trees()
        self._seed_state()

        self.env = base_env()
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = self.state
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = \
            self.index_repo
        self.env.pop("SOMACOMARCHY_FLEET_JSON", None)
        if fleet_json:
            # The single-act seam (test_branch / test_install
            # precedent): an operator-named fleet file is
            # what name resolution reads before any refresh.
            path = os.path.join(root, "fleet-fixture.json")
            write(path, json.dumps(fleet), 0o644)
            self.env["SOMACOMARCHY_FLEET_JSON"] = path

    def _plain(self, pid, version, bins, files=None):
        pdir = os.path.join(self.plugins, pid)
        write(os.path.join(pdir, "manifest.json"),
              manifest(pid, version), 0o644)
        for rel, content in (files or {}).items():
            write(os.path.join(pdir, rel), content, 0o644)
        for verb, body in (bins or {}).items():
            write(os.path.join(pdir, "bin", verb), body)
        return pdir

    def _install_trees(self):
        self._plain("fixture.qmlverb", "1.0.0", {
            "qmlverb-update-check": stub_check(
                "available", "1.0.0", "2.0.0"),
            "qmlverb-update": stub_update({
                "manifest.json": manifest(
                    "fixture.qmlverb", "2.0.0"),
                "Panel.qml": "import QtQuick\n// new qml\n"})},
            files={"Panel.qml": "import QtQuick\n"
                                "// old qml\n"})
        self._plain("fixture.plainverb", "1.0.0", {
            "plainverb-update-check": stub_check(
                "available", "1.0.0", "2.0.0"),
            "plainverb-update": stub_update({
                "manifest.json": manifest(
                    "fixture.plainverb", "2.0.0"),
                "notes.txt": "new notes\n"})},
            files={"notes.txt": "old notes\n"})
        self._plain("fixture.genqml", "1.0.0", None,
                    files={"Panel.qml": "import QtQuick\n"
                                        "// old qml\n"})
        self._plain("fixture.genplain", "1.0.0", None,
                    files={"data.txt": "old data\n"})
        self._plain("somacomarchy.forma", "0.3.1", {
            "forma-update-check": stub_check(
                "current", "0.3.1", "0.3.1"),
            "forma-update": STUB})
        self._plain("somacomarchy.conversation", "0.3.0", {
            "conversation-update-check": stub_check(
                "current", "0.3.0", "0.3.0"),
            "conversation-update": STUB})
        self._plain("fixture.stale", "2.0.0", {
            "stale-update-check": stub_check(
                "current", "2.0.0", "2.0.0"),
            "stale-update": STUB})
        self._plain("fixture.logverb", "1.2.0", {
            "logverb-update-check": stub_check(
                "current", "1.2.0", "1.2.0"),
            "logverb-update": STUB})

    def _seed_state(self):
        # forma's shape: ui-state.json carrying lastVerdict,
        # the founder's exact line.
        write(os.path.join(self.state, "omarchy", "forma",
                           "ui-state.json"),
              json.dumps({
                  "updateState": "current",
                  "lastVerdict": "verdict: updated plugin "
                                 "0.3.0 -> 0.3.1" + SUFFIX}),
              0o644)
        # stale's record landed a different version than
        # the one installed (1.5.0 vs 2.0.0): no claim.
        write(os.path.join(self.state, "omarchy", "stale",
                           "ui-state.json"),
              json.dumps({
                  "lastVerdict": "verdict: updated plugin "
                                 "1.0.0 -> 1.5.0" + SUFFIX}),
              0o644)
        # logverb's shape: verdicts.jsonl.
        write(os.path.join(self.state, "omarchy", "logverb",
                           "verdicts.jsonl"),
              json.dumps({
                  "ts": "2026-12-03T10:00:00+00:00",
                  "line": "verdict: updated plugin "
                          "1.1.0 -> 1.2.0" + SUFFIX}) + "\n",
              0o644)
        # conversation: deliberately nothing seeded.

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-qml-")

    # ---- single updates, in a fresh env ----
    env = Env(os.path.join(root, "single"), fleet_json=True)
    p = env.run(["update", "qmlverb"])
    check("single verb update, QML changed: the CLI "
          "outcome line carries the suffix",
          p.returncode == 0
          and ("update qmlverb: updated 1.0.0 -> 2.0.0"
               + SUFFIX) in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-500:]))
    p = env.run(["update", "plainverb"])
    check("single verb update, no QML: no suffix, no "
          "restart claim anywhere",
          p.returncode == 0
          and "restart the shell" not in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-500:]))
    p = env.run(["update", "genqml"])
    check("single generic update, QML in the clone diff: "
          "the verdict earns its restart clause",
          p.returncode == 0
          and ("verdict: updated plugin 1.0.0 -> 2.0.0"
               + SUFFIX) in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-500:]))
    p = env.run(["update", "genplain"])
    check("single generic update, data only: the verdict "
          "does NOT claim a restart",
          p.returncode == 0
          and "verdict: updated plugin 1.0.0 -> 2.0.0"
          in p.stdout
          and "restart the shell" not in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-500:]))

    # ---- the pass, in a fresh env ----
    env = Env(os.path.join(root, "pass"))
    p = env.run(["update", "--all"])
    out = p.stdout
    check("pass: the QML verb row gains the suffix",
          ("update all — qmlverb: updated 1.0.0 -> 2.0.0"
           + SUFFIX) in out, out[-900:])
    check("pass: the plain verb row does not",
          "update all — plainverb: updated 1.0.0 -> 2.0.0"
          in out
          and ("update all — plainverb: updated 1.0.0 -> "
               "2.0.0" + SUFFIX) not in out, out[-900:])
    check("pass: the generic QML row gains the suffix",
          ("update all — genqml: updated 1.0.0 -> 2.0.0"
           + SUFFIX) in out, out[-900:])
    check("pass: the generic data-only row does not",
          "update all — genplain: updated 1.0.0 -> 2.0.0"
          in out
          and ("update all — genplain: updated 1.0.0 -> "
               "2.0.0" + SUFFIX) not in out, out[-900:])
    check("pass: the summary gains the QML line, "
          "counted at 2",
          SUMMARY_LINE in out, out[-900:])
    check("pass: exit 0 — every row updated or current",
          p.returncode == 0, "rc=%s" % p.returncode)

    # ---- check notes (same env; checks mutate nothing) --
    p = env.run(["check", "forma"])
    check("check forma: the state's restart record "
          "surfaces as the note",
          p.returncode == 0
          and ("forma: " + NOTE) in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-400:]))
    p = env.run(["--json", "check", "forma"])
    obj = json.loads(p.stdout.strip().splitlines()[-1])
    check("check forma --json: restartOwed rides the "
          "object",
          (obj.get("restartOwed") or {}).get("to")
          == "0.3.1", p.stdout[-300:])
    p = env.run(["check", "logverb"])
    check("check logverb: the verdicts.jsonl shape "
          "surfaces too",
          ("logverb: " + NOTE) in p.stdout,
          p.stdout[-400:])
    p = env.run(["check", "stale"])
    check("check stale: a record that landed another "
          "version earns no note",
          NOTE not in p.stdout, p.stdout[-400:])
    p = env.run(["check", "conversation"])
    check("check conversation: no record, no note — "
          "nothing invented",
          NOTE not in p.stdout, p.stdout[-400:])

    print("\n%d passed, %d failed" % (len(PASS),
                                      len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
