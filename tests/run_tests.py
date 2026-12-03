#!/usr/bin/env python3
"""Stub test suite for the somacomarchy CLI (SOM-DOC-11051),
carried into the wrapped plugin tree (SOM-DOC-11055) with
only the paths adapted: the command under test is
bin/somacomarchy (byte-identical to the 11051 file) and the
installer under test is bin/cli-install.

Builds a fake HOME with stub plugin trees (every bin logs its
argv to $STUB_LOG and prints canned contract output), a stub
omarchy-shell / omarchy on PATH, and drives the real CLI
against them. Nothing touches a real plugin, shell, or HOME.

Run: python3 tests/run_tests.py   (exit 0 = all green)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
CLI = os.path.join(TREE, "bin", "somacomarchy")
INSTALLER = os.path.join(TREE, "bin", "cli-install")

PASS = []
FAIL = []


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


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


def stub_check(state, cur="1.0.0", lat="1.0.0"):
    return STUB + 'echo \'{"state": "%s", "current": "%s", ' \
                  '"latest": "%s"}\'\n' % (state, cur, lat)


def stub_verdict(line):
    return STUB + 'echo "working..."\necho "%s"\n' % line


PANELS = {
    "somacomarchy.conversation": ("0.3.0", {
        "conversation-update-check": stub_check("current"),
        "conversation-update": stub_verdict(
            "verdict: updated plugin 0.1.0 -> 0.3.0")}),
    "somacomarchy.tessera": ("0.12.0", {
        "tessera-update-check": stub_check("current"),
        "plugin-update": stub_verdict(
            "verdict: updated plugin 0.11.0 -> 0.12.0"),
        "tessera-serve": STUB + 'echo "serve $1"\n'}),
    "somacomarchy.removeyourdata": ("0.5.0", {
        "ryd-update-check": stub_check("current"),
        "ryd-plugin-update": stub_verdict(
            "verdict: updated plugin 0.5.0 -> 0.5.0"),
        "ryd-install": stub_verdict(
            "verdict: installed engine e5d69b2, patches 11/17"),
        "ryd-serve": STUB + 'echo "ryd-serve $1"\n'}),
    "somacomarchy.forma": ("0.3.0", {
        "forma-update-check": stub_check("available", "0.2.0",
                                          "0.3.0"),
        "forma-update": stub_verdict(
            "verdict: updated plugin 0.2.0 -> 0.3.0")}),
    "somacomarchy.imbuuid-mem": ("0.2.0", {
        "mem-update-check": stub_check("current"),
        "mem-update": stub_verdict(
            "verdict: updated plugin 0.1.0 -> 0.2.0"),
        "mem-tail": STUB + 'echo "record one"\n',
        "mem-search": STUB + 'echo "hit for $@"\n',
        "mem-stats": STUB + 'echo "{\\"records\\": 3}"\n',
        "mem-add": STUB + 'echo "{\\"id\\": \\"stub\\"}"\n'}),
    "somacomarchy.manager": ("0.1.1", {
        "manager-probe": stub_check("current"),
        "manager-install": stub_verdict(
            "verdict: updated Manager 0.1.1"),
        "manager-fetch": STUB + 'echo "fetched"\n'}),
    "somacomarchy.preflight": ("0.1.0", {
        "preflight-update-check": stub_check("current"),
        "preflight-update": stub_verdict(
            "verdict: updated plugin 0.1.0 -> 0.1.0"),
        "preflight-run": STUB + 'echo "47 items graded"\n'}),
}


def build_home(root, with_mem=True):
    home = os.path.join(root, "home")
    os.makedirs(home)
    for pid, (version, bins) in PANELS.items():
        if pid == "somacomarchy.imbuuid-mem" and not with_mem:
            continue
        pdir = os.path.join(home, ".config", "omarchy",
                            "plugins", pid)
        write(os.path.join(pdir, "manifest.json"),
              json.dumps({"id": pid, "version": version}),
              0o644)
        for verb, body in bins.items():
            write(os.path.join(pdir, "bin", verb), body)
    stubbin = os.path.join(root, "stubbin")
    write(os.path.join(stubbin, "omarchy-shell"), STUB)
    write(os.path.join(stubbin, "omarchy"), STUB)
    return home, stubbin


class Env:
    def __init__(self, root, with_mem=True):
        self.home, self.stubbin = build_home(root, with_mem)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env["PATH"] = self.stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        # Hermetic sweeps (v0.2.1): check-all / install-all
        # refresh the fleet index first; in this suite the
        # refresh target is a nonexistent local path, so it
        # fails fast and the sweeps proceed on the shipped
        # snapshot, as they are specified to.
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = os.path.join(
            root, "no-such-index-repo")
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        self.inv_log = os.path.join(
            self.home, ".local", "state", "omarchy",
            "somacomarchy-cli", "invocations.jsonl")

    def run(self, args, stdin=""):
        return subprocess.run([sys.executable, CLI] + args,
                              input=stdin, capture_output=True,
                              text=True, env=self.env)

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]

    def invocations(self):
        if not os.path.exists(self.inv_log):
            return []
        with open(self.inv_log) as f:
            return [json.loads(l) for l in f if l.strip()]


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-cli-test-")
    try:
        env = Env(root)

        # -- menu renders all sections --
        p = env.run([], stdin="0\n")
        check("menu renders sections",
              all(s in p.stdout for s in
                  ("Panels", "Updates", "Fleet", "Services",
                   "Memory")), p.stdout[:200])
        check("menu exits 0", p.returncode == 0)

        # -- open dispatch --
        env.run(["open", "conversation"])
        check("open conversation uses its own door",
              "omarchy-shell somacomarchy.conversation open"
              in env.stub_lines(), str(env.stub_lines()))
        env.run(["open", "ryd"])
        check("open ryd uses the generic toggle + derived id",
              "omarchy-shell shell toggle "
              "somacomarchy.removeyourdata" in env.stub_lines())
        env.run(["close", "forma"])
        check("close is the same toggle",
              "omarchy-shell shell toggle somacomarchy.forma"
              in env.stub_lines())

        # -- check aggregation --
        p = env.run(["check", "conversation"])
        check("check one parses the typed state",
              "conversation: current" in p.stdout, p.stdout)
        p = env.run(["check", "all"])
        check("check all aggregates stub states",
              "conversation: current" in p.stdout
              and "forma: available" in p.stdout
              and "manager: current" in p.stdout, p.stdout)

        # -- update / services / misc dispatch --
        before = len(env.stub_lines())
        env.run(["update", "forma"])
        env.run(["serve", "status"])
        env.run(["serve", "start"])
        env.run(["ryd-install"])
        env.run(["ryd-serve", "restart"])
        env.run(["preflight"])
        env.run(["mem", "stats"])
        env.run(["mem", "search", "hello"])
        env.run(["refresh"])
        env.run(["install", "forma"])
        lines = env.stub_lines()[before:]
        joined = "\n".join(lines)
        for want in ("forma-update", "tessera-serve status",
                     "tessera-serve start", "ryd-install",
                     "ryd-serve stop", "ryd-serve start",
                     "preflight-run", "mem-stats",
                     "mem-search hello", "manager-fetch",
                     "omarchy plugin add "
                     "https://github.com/SoMaCoSF/omarchy-forma "
                     "--enable"):
            check("dispatch: %s" % want, want in joined, joined)

        # -- list --
        p = env.run(["list"])
        check("list shows the name map + doorless rows",
              all(s in p.stdout for s in
                  ("conversation", "somacomarchy.removeyourdata",
                   "seat", "theme", "0.12.0")), p.stdout)

        # -- dry run executes nothing (the verb, that is; the
        # invocation's own mem receipt still fires, by design) --
        before = [l for l in env.stub_lines()
                  if l.startswith("forma-update")]
        p = env.run(["--dry-run", "update", "forma"])
        after = [l for l in env.stub_lines()
                 if l.startswith("forma-update")]
        check("--dry-run executes nothing",
              before == after and p.returncode == 0)

        # -- unknown names --
        p = env.run(["frobnicate"])
        check("unknown subcommand exits 2 with usage",
              p.returncode == 2 and "usage:" in p.stderr)
        p = env.run(["open", "nosuchpanel"])
        check("unknown panel exits 2 with usage",
              p.returncode == 2 and "usage:" in p.stderr)

        # -- --json shape --
        p = env.run(["--json", "open", "conversation"])
        try:
            obj = json.loads(p.stdout)
        except ValueError:
            obj = None
        check("--json prints exactly one object with the "
              "contract keys",
              obj is not None and all(
                  k in obj for k in
                  ("action", "target", "argv", "exit", "verdict",
                   "invocation", "actor", "memReceipt"))
              and obj["argv"] == ["omarchy-shell",
                                  "somacomarchy.conversation",
                                  "open"]
              and obj["exit"] == 0, p.stdout[:300])
        check("--json memReceipt recorded when mem-add present",
              obj and obj["memReceipt"] == "recorded",
              p.stdout[:300])
        p = env.run(["--json", "check", "forma"])
        obj = json.loads(p.stdout)
        check("--json check carries the typed state",
              obj.get("state") == "available", p.stdout[:300])

        # -- invocation log: append, distinct GYST UUIDs --
        inv = env.invocations()
        uuids = [r["uuid"] for r in inv]
        check("invocation log appended (>= 10 records)",
              len(inv) >= 10, str(len(inv)))
        check("invocation UUIDs are distinct",
              len(set(uuids)) == len(uuids))
        check("invocation UUIDs are GYST-shaped (v8, variant)",
              all(u[14] == "8" and u[19] in "89ab"
                  for u in uuids), uuids[:1])
        check("invocation records carry actor/action/exit",
              all(r.get("actor") == "human" and r.get("action")
                  and "exit" in r for r in inv))

        # -- agent face: sensitive refusal + human-present --
        before = [l for l in env.stub_lines()
                  if l.startswith("forma-update")]
        p = env.run(["--actor", "agent:conversation",
                     "update", "forma"])
        after = [l for l in env.stub_lines()
                 if l.startswith("forma-update")]
        check("agent sensitive action refuses without "
              "--human-present",
              p.returncode == 3 and before == after,
              "rc=%s" % p.returncode)
        inv = env.invocations()
        check("the refusal itself is receipted",
              inv and inv[-1]["exit"] == "refused"
              and inv[-1]["actor"] == "agent:conversation")
        p = env.run(["--actor", "agent:conversation",
                     "--human-present", "update", "forma"])
        after = [l for l in env.stub_lines()
                 if l.startswith("forma-update")]
        check("agent + --human-present runs the verb",
              p.returncode == 0 and len(after) == len(before) + 1)
        p = env.run(["--actor", "agent:conversation",
                     "check", "forma"])
        check("agent read-class action is free",
              p.returncode == 0)

        # -- mem absent: stated, not failed --
        root2 = os.path.join(root, "nomem")
        os.makedirs(root2)
        env2 = Env(root2, with_mem=False)
        p = env2.run(["--json", "check", "tessera"])
        obj = json.loads(p.stdout)
        check("mem absent is stated, action still succeeds",
              obj["memReceipt"] == "absent"
              and obj["exit"] == 0, p.stdout[:300])
        p = env2.run(["open", "mem"])
        check("not-installed panel is a clean refusal",
              p.returncode == 1
              and "not installed" in p.stdout, p.stdout)
        p = env2.run(["doctor"])
        check("doctor runs preflight when it is installed",
              p.returncode == 0, "rc=%s" % p.returncode)

        # -- installer into a fake HOME --
        root3 = os.path.join(root, "inst")
        home3 = os.path.join(root3, "home")
        os.makedirs(home3)
        fixture = "# my bashrc\nexport EDITOR=vim\n"
        with open(os.path.join(home3, ".bashrc"), "w") as f:
            f.write(fixture)
        ienv = dict(os.environ)
        ienv["HOME"] = home3
        ienv.pop("SOMACOMARCHY_BIN_DIR", None)
        r = subprocess.run(["bash", INSTALLER], capture_output=True,
                           text=True, env=ienv)
        bindir = os.path.join(home3, ".local", "bin")
        check("installer lands binary + fleet.json",
              r.returncode == 0
              and os.access(os.path.join(bindir, "somacomarchy"),
                            os.X_OK)
              and os.path.exists(os.path.join(bindir,
                                              "fleet.json")),
              r.stdout + r.stderr)
        with open(os.path.join(home3, ".bashrc")) as f:
            rc1 = f.read()
        check("installer writes the alias block routing "
              "through the CLI",
              "panel-chat='somacomarchy open conversation'"
              in rc1 and "SOM-DOC-11051" in rc1)
        bks1 = sorted(f for f in os.listdir(home3) if ".bk-" in f)
        r = subprocess.run(["bash", INSTALLER], capture_output=True,
                           text=True, env=ienv)
        bks2 = sorted(f for f in os.listdir(home3) if ".bk-" in f)
        check("installer is idempotent (unchanged, no NEW backup;"
              " the first install's backup stands)",
              "unchanged" in r.stdout and bks1 == bks2,
              r.stdout + str(bks2))
        # doctor in a home with no plugins at all: clean refusal
        denv = dict(ienv)
        denv["XDG_STATE_HOME"] = os.path.join(home3, ".local",
                                              "state")
        p = subprocess.run([sys.executable, CLI, "doctor"],
                           capture_output=True, text=True, env=denv)
        check("doctor without preflight refuses cleanly",
              p.returncode == 1
              and "not installed" in p.stdout, p.stdout)
        r = subprocess.run(["bash", INSTALLER, "--remove"],
                           capture_output=True, text=True, env=ienv)
        with open(os.path.join(home3, ".bashrc")) as f:
            rc2 = f.read()
        check("--remove restores the rc byte-exact + drops "
              "the binary",
              rc2 == fixture
              and not os.path.exists(os.path.join(
                  bindir, "somacomarchy")), repr(rc2))

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
