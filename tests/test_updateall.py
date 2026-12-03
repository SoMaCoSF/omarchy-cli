#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Update-all tests (v0.2.6 — the founder's fourth catch,
2026-12-03 ~02:10 PT: "still feel like im jumping through
hoops to update — on cli somacomarchy update --all need
to do them all").

Before v0.2.6 there was no `update --all` at all: the
words resolved "all" as a panel name and refused it as
unknown. Here, one fixture fleet behind a fixture index
repo (the refresh-first discipline proven by the rows
themselves — the fixture entries exist nowhere else),
driven in ONE invocation:

  forma        stale, its own verb        -> updated
  generic      stale, no verb             -> updated
               (the generic apply)
  branchy      stale on its DECLARED      -> updated
               branch, no verb               (clone-grade
                                              along the
                                              branch)
  cli          the index serves a newer   -> updated,
               CLI, mid-index in the list    SELF LAST
  conversation current                    -> current,
                                              verb never runs
  tessera      ahead                      -> ahead, verb
                                              never runs
  pkgseat      package route, record      -> updated, the
               moved                         route run
                                              with its
                                              SWEEP args
  pkgdesign    package, script: null      -> skipped by
                                              design
  pkggone      package, nowhere to be     -> package not
               found                         located,
                                              places named
  preflight    in the index, not          -> not installed
               installed
  rogue        a checkout on an           -> REFUSED in
               UNDECLARED branch             place, reason
                                              naming both
                                              branches, tree
                                              untouched —
                                              and the pass
                                              completes the
                                              rest

Exit code: 1 with the rogue in the fleet (the refused row
is named a failed row), 0 in the same fleet without it.
The agent gate refuses the whole pass at the door; the
dry-run executes nothing.

Run: python3 tests/test_updateall.py   (exit 0 = green)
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


def stub_verdict(line):
    return STUB + 'echo "working..."\necho "%s"\n' % line


def stub_check_own_tree(latest):
    """A check verb that grades its OWN tree: current read
    from the manifest beside it, latest fixed — the
    contract's shape, so a second pass sees the first
    pass's work (a hardcoded current would re-offer the
    update forever)."""
    return ("#!/usr/bin/env python3\n"
            "import json, os\n"
            "with open(os.environ['STUB_LOG'], 'a') as f:\n"
            "    f.write(os.path.basename(__file__)"
            " + '\\n')\n"
            "root = os.path.dirname(os.path.dirname("
            "os.path.abspath(__file__)))\n"
            "cur = json.load(open(os.path.join(root,"
            " 'manifest.json')))['version']\n"
            "state = 'current' if cur == '%s' else"
            " 'available'\n"
            "print(json.dumps({'state': state,"
            " 'current': cur, 'latest': '%s'}))\n"
            % (latest, latest))


def stub_working_update(target):
    """An update verb that DOES what it claims: rewrites
    its own tree's manifest to the target version, then
    prints its verdict. (v0.2.9's law: the pass verifies
    a verb's claim against the tree, so a fixture verb
    that claims an update must move it.)"""
    return ("#!/usr/bin/env python3\n"
            "import json, os\n"
            "with open(os.environ['STUB_LOG'], 'a') as f:\n"
            "    f.write(os.path.basename(__file__)"
            " + '\\n')\n"
            "root = os.path.dirname(os.path.dirname("
            "os.path.abspath(__file__)))\n"
            "mpath = os.path.join(root, 'manifest.json')\n"
            "man = json.load(open(mpath))\n"
            "old = man.get('version')\n"
            "man['version'] = '%s'\n"
            "json.dump(man, open(mpath, 'w'))\n"
            "print('verdict: updated plugin '"
            " + str(old) + ' -> %s')\n" % (target, target))


def manifest(pid, version):
    return json.dumps({"id": pid, "version": version})


def entry(pid, repo, version, branch=None):
    e = {"id": pid, "name": pid.split(".")[-1],
         "version": version, "status": "built", "repo": repo,
         "note": "",
         "install": "omarchy plugin add %s --enable" % repo
         if repo else None}
    if branch:
        e["branch"] = branch
    return e


PKG_SCRIPT = """#!/usr/bin/env python3
import json, os, sys
pkg = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(pkg, "artifact", "RECORD.json")) as fh:
    rec = json.load(fh)
state = os.environ["XDG_STATE_HOME"]
out = os.path.join(state, "omarchy", "pkgseat")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "installed.json"), "w") as fh:
    json.dump({"tool_version": rec["tool_version"],
               "installed_at": "2026-12-03T00:00:00Z",
               "args": sys.argv[1:]}, fh)
with open(os.path.join(os.path.expanduser("~"),
                       ".pkgseat-marker"), "w") as fh:
    fh.write("installed %s\\n" % rec["tool_version"])
with open(os.environ["STUB_LOG"], "a") as fh:
    fh.write("install-pkg%s\\n" % (
        " " + " ".join(sys.argv[1:]) if sys.argv[1:]
        else ""))
"""


def pkg_entry(pid, package):
    return {"id": pid, "name": pid.split(".")[-1],
            "version": "1.0.0", "status": "built",
            "repo": None, "install": None, "note": "",
            "package": package}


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


def commit_files(repo, files, message="advance"):
    for rel, content in files.items():
        write(os.path.join(repo, rel), content, 0o644)
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", message)
    return git(repo, "rev-parse", "HEAD")


class Env:
    def __init__(self, root, with_rogue=True):
        self.root = root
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
        # generic: one commit, manifest 2.0.0 on the
        # default branch.
        self.generic_repo = make_repo(
            os.path.join(repos, "generic"),
            {"manifest.json": manifest("fixture.generic",
                                       "2.0.0")})
        # branchy: default carries 1.0.0; declared-b
        # carries 1.5.0 then 2.0.0.
        self.branchy_repo = make_repo(
            os.path.join(repos, "branchy"),
            {"manifest.json": manifest("fixture.branchy",
                                       "1.0.0")})
        git(self.branchy_repo, "checkout", "--quiet",
            "-b", "declared-b")
        self.branchy_old = commit_files(
            self.branchy_repo,
            {"manifest.json": manifest("fixture.branchy",
                                       "1.5.0")}, "b1")
        commit_files(self.branchy_repo,
                     {"manifest.json": manifest(
                         "fixture.branchy", "2.0.0")}, "b2")
        # rogue: its own repo (the clone's manifest id
        # must be its own), declared-b ahead, the install
        # checked out on a branch nothing declares.
        self.rogue_repo = make_repo(
            os.path.join(repos, "rogue"),
            {"manifest.json": manifest("fixture.rogue",
                                       "1.0.0")})
        default = git(self.rogue_repo, "rev-parse",
                      "--abbrev-ref", "HEAD")
        git(self.rogue_repo, "checkout", "--quiet",
            "-b", "declared-b")
        commit_files(self.rogue_repo,
                     {"manifest.json": manifest(
                         "fixture.rogue", "2.0.0")}, "b2")
        git(self.rogue_repo, "checkout", "--quiet", default)

        # the package the pkgseat route runs from
        self.pkgdir = os.path.join(root, "pkgseat")
        write(os.path.join(self.pkgdir, "install-pkg.sh"),
              PKG_SCRIPT)
        write(os.path.join(self.pkgdir, "artifact",
                           "RECORD.json"),
              json.dumps({"tool_version": "2.0.0"}), 0o644)
        # its receipt: record 1.0.0 already installed
        write(os.path.join(self.state, "omarchy", "pkgseat",
                           "installed.json"),
              json.dumps({"tool_version": "1.0.0",
                          "installed_at":
                              "2026-12-02T00:00:00Z"}), 0o644)

        fleet = [
            entry("somacomarchy.forma",
                  "https://example.invalid/forma", "0.3.0"),
            entry("fixture.generic", self.generic_repo,
                  "2.0.0"),
            entry("fixture.branchy", self.branchy_repo,
                  "2.0.0", branch="declared-b"),
            entry("somacomarchy.cli",
                  "https://example.invalid/cli", "0.3.0"),
            entry("somacomarchy.conversation",
                  "https://example.invalid/conversation",
                  "0.3.0"),
            entry("somacomarchy.tessera",
                  "https://example.invalid/tessera",
                  "0.12.0"),
            pkg_entry("test.pkgseat", {
                "script": "install-pkg.sh",
                "args": [],
                "sweep_args": ["--sweep"],
                "locate_env": "TEST_PKGSEAT_DIR",
                "receipt": "${XDG_STATE_HOME}/omarchy/"
                           "pkgseat/installed.json",
                "receipt_field": "tool_version",
                "record_file": "artifact/RECORD.json",
                "record_field": "tool_version"}),
            pkg_entry("test.pkgdesign", {
                "script": None,
                "why": "design-only fixture: nothing to "
                       "install yet"}),
            pkg_entry("test.pkggone", {
                "script": "install-gone.sh",
                "locate_env": "TEST_PKGGONE_DIR",
                "dirs": [os.path.join(root, "no-such-dir")],
                "receipt": "${XDG_STATE_HOME}/omarchy/"
                           "pkggone/installed.json",
                "receipt_field": "tool_version",
                "record_file": "artifact/RECORD.json",
                "record_field": "tool_version"}),
            entry("somacomarchy.preflight",
                  "https://example.invalid/preflight",
                  "0.4.0"),
        ]
        if with_rogue:
            fleet.append(entry("fixture.rogue",
                               self.rogue_repo, "2.0.0",
                               branch="declared-b"))
        # the fixture index: a git repo whose fleet.json
        # the pass's refresh clones — the ONLY place these
        # rows exist.
        self.index_repo = make_repo(
            os.path.join(root, "index-repo"),
            {"fleet.json": json.dumps(fleet)})

        self._install_trees()
        self.env = base_env()
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = self.state
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = \
            self.index_repo
        self.env["TEST_PKGSEAT_DIR"] = self.pkgdir
        self.env.pop("SOMACOMARCHY_FLEET_JSON", None)
        self.env.pop("TEST_PKGGONE_DIR", None)
        self.inv_log = os.path.join(
            self.state, "omarchy", "somacomarchy-cli",
            "invocations.jsonl")

    def _plain(self, pid, version, bins):
        pdir = os.path.join(self.plugins, pid)
        write(os.path.join(pdir, "manifest.json"),
              manifest(pid, version), 0o644)
        for verb, body in (bins or {}).items():
            write(os.path.join(pdir, "bin", verb), body)
        return pdir

    def _install_trees(self):
        self._plain("somacomarchy.forma", "0.2.0", {
            "forma-update-check": stub_check_own_tree(
                "0.3.0"),
            "forma-update": stub_working_update("0.3.0")})
        self._plain("fixture.generic", "1.0.0", None)
        # branchy: a real checkout on its declared branch,
        # reset to the branch's older commit.
        dest = os.path.join(self.plugins, "fixture.branchy")
        subprocess.run(["git", "clone", "--quiet",
                        self.branchy_repo, dest],
                       check=True, env=base_env(),
                       capture_output=True)
        git(dest, "checkout", "--quiet", "declared-b")
        git(dest, "reset", "--quiet", "--hard",
            self.branchy_old)
        # cli: the self fixtures (test_self's shapes)
        self._plain("somacomarchy.cli", "0.2.0", {
            "cli-update-check": STUB + 'echo \'{"state": '
                '"available", "plugin": {"current": '
                '"0.2.0", "latest": "0.3.0"}}\'\n',
            "cli-update": STUB,
            "cli-install": STUB})
        self._plain("somacomarchy.conversation", "0.3.0", {
            "conversation-update-check": stub_check(
                "current", "0.3.0", "0.3.0"),
            "conversation-update": stub_verdict(
                "verdict: updated plugin 0.3.0 -> 0.3.0")})
        self._plain("somacomarchy.tessera", "0.13.0", {
            "tessera-update-check": stub_check(
                "ahead", "0.13.0", "0.12.0"),
            "plugin-update": stub_verdict(
                "verdict: updated plugin 0.13.0 -> "
                "0.12.0")})
        # preflight: in the index, not installed.
        # rogue: a real checkout on an undeclared branch.
        self.rogue_dir = os.path.join(self.plugins,
                                      "fixture.rogue")
        if os.path.isdir(os.path.dirname(self.rogue_dir)):
            subprocess.run(["git", "clone", "--quiet",
                            self.rogue_repo, self.rogue_dir],
                           check=True, env=base_env(),
                           capture_output=True)
            git(self.rogue_dir, "checkout", "--quiet",
                "-b", "rogue")
            self.rogue_head = git(self.rogue_dir,
                                  "rev-parse", "HEAD")

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip() for l in f if l.strip()]

    def invocations(self):
        if not os.path.exists(self.inv_log):
            return []
        with open(self.inv_log) as f:
            return [json.loads(l) for l in f if l.strip()]

    def installed_version(self, pid):
        data = json.loads(open(os.path.join(
            self.plugins, pid, "manifest.json")).read())
        return data.get("version")


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-updall-")
    env = Env(root)

    # ---- the pass, with the rogue in the fleet ----
    p = env.run(["update", "--all"])
    out = p.stdout
    lines = env.stub_lines()
    check("the pass refreshes the fixture index first",
          "fleet index: refreshed from" in out, out[:300])
    check("forma updated through its own verb",
          "forma-update" in lines
          and "update all — forma: updated 0.2.0 -> 0.3.0"
          in out, out[-800:])
    check("generic updated through the generic apply",
          env.installed_version("fixture.generic")
          == "2.0.0"
          and "update all — generic: updated 1.0.0 -> "
              "2.0.0" in out, out[-800:])
    check("branchy updated along its declared branch",
          env.installed_version("fixture.branchy")
          == "2.0.0"
          and "update all — branchy: updated 1.5.0 -> "
              "2.0.0" in out, out[-800:])
    check("no plugin adds ride an update pass",
          not any(l.startswith("omarchy plugin add")
                  for l in lines), str(lines))
    check("conversation current — its verb never ran",
          "conversation-update" not in lines
          and "update all — conversation: current" in out,
          str(lines))
    check("tessera ahead — left as is, verb never ran",
          "plugin-update" not in lines
          and "update all — tessera: ahead" in out,
          str(lines))
    check("the package route ran with its SWEEP args",
          "install-pkg --sweep" in lines
          and "update all — pkgseat: updated 1.0.0 -> "
              "2.0.0" in out, str(lines))
    with open(os.path.join(env.home, ".pkgseat-marker")) \
            as f:
        marker = f.read()
    check("the package route's marker landed at 2.0.0",
          marker == "installed 2.0.0\n", marker)
    check("pkgdesign skipped by design, named",
          "update all — pkgdesign: skipped by design" in
          out, out[-800:])
    check("pkggone not located, places named",
          "update all — pkggone: package not located"
          in out and "TEST_PKGGONE_DIR" in out,
          out[-800:])
    check("preflight not installed, stated",
          "update all — preflight: not installed" in out,
          out[-800:])
    check("rogue refused in place, both branches named",
          "update all — rogue: refused" in out
          and "rogue" in out and "declared-b" in out,
          out[-1200:])
    check("the rogue tree is untouched",
          env.installed_version("fixture.rogue") == "1.0.0"
          and git(env.rogue_dir, "rev-parse", "HEAD")
          == env.rogue_head
          and git(env.rogue_dir, "rev-parse",
                  "--abbrev-ref", "HEAD") == "rogue")
    check("the self ordering is stated on the pass",
          "the CLI itself is the final act" in out
          and "finishes the fleet pass on its own bytes"
          in out, out[-800:])
    check("the CLI updated, and LAST",
          "cli-update" in lines
          and "update all — cli: updated 0.2.0 -> 0.3.0"
          in out
          and lines.index("cli-update")
          > lines.index("forma-update")
          and lines.index("cli-update")
          > lines.index("install-pkg --sweep"),
          str(lines))
    summary = [l for l in out.splitlines()
               if l.startswith("update all:")]
    check("one summary, counts add up, failed row named",
          len(summary) == 1
          and "5 updated" in summary[0]
          and "1 current" in summary[0]
          and "1 ahead" in summary[0]
          and "1 refused" in summary[0]
          and "1 not installed" in summary[0]
          and "1 package not located" in summary[0]
          and "1 skipped by design" in summary[0]
          and "11 rows" in summary[0]
          and "failed rows: rogue" in summary[0],
          str(summary))
    check("exit 1 while a row refused",
          p.returncode == 1, "rc=%s" % p.returncode)
    inv = [r for r in env.invocations()
           if r.get("target") == "all"]
    check("the pass's own receipt carries the summary",
          inv and inv[-1]["exit"] == 1
          and "5 updated" in (inv[-1].get("verdict")
                              or ""), str(inv[-1:]))

    # ---- the same fleet without the rogue: exit 0 ----
    root2 = os.path.join(root, "clean")
    os.makedirs(root2)
    env2 = Env(root2, with_rogue=False)
    p = env2.run(["--json", "update", "--all"])
    objs = []
    for line in p.stdout.splitlines():
        try:
            objs.append(json.loads(line))
        except ValueError:
            pass
    final = [o for o in objs if o.get("target") == "all"]
    check("--json: the final object is the pass summary",
          bool(final)
          and final[-1]["summary"]["counts"].get(
              "updated", 0) == 5
          and sum(final[-1]["summary"]["counts"].values())
          == len(final[-1]["summary"]["rows"])
          == 10, p.stdout[-400:])
    check("--json: the clean pass exits 0",
          p.returncode == 0, "rc=%s" % p.returncode)
    p = env2.run(["update", "--all"])
    check("a clean fleet exits 0",
          p.returncode == 0
          and "failed rows" not in p.stdout,
          "rc=%s\n%s" % (p.returncode, p.stdout[-500:]))
    p = env2.run(["update", "all"])
    check("the bare spelling `update all` works too",
          p.returncode == 0
          and "update all:" in p.stdout,
          "rc=%s" % p.returncode)

    # ---- the agent gate refuses the pass at the door ----
    before = list(env.stub_lines())
    p = env.run(["--actor", "agent:test", "update",
                 "--all"])
    check("an agent without presence is refused whole",
          p.returncode == 3
          and env.stub_lines() == before,
          "rc=%s" % p.returncode)

    # ---- the dry-run executes nothing ----
    p = env.run(["--dry-run", "update", "--all"])
    new = env.stub_lines()[len(before):]
    check("dry-run: exit 0, plan printed, nothing ran",
          p.returncode == 0 and "[dry-run]" in p.stdout
          and not any("update" in l or "install-pkg" in l
                      for l in new),
          "rc=%s new=%s" % (p.returncode, new))

    run_refusal_scenario(os.path.join(root, "refusal"))

    print("\n%d passed, %d failed" % (len(PASS),
                                      len(FAIL)))
    return 1 if FAIL else 0


class RefusalEnv:
    """The v0.2.9 scenario (the founder's box, 2026-12-03
    ~04:58 PT): verbs whose words and exit codes disagree
    with the tree, and a check verb grading the wrong
    branch. Three rows:

      refuser   its update verb prints "verdict: failed
                at step check: fleet.json claims 0.1.1
                but the repo's manifest reads 1.0.0 —
                refusing to install on a disagreement"
                and exits 0 without moving its tree (the
                manager's shape, verbatim but the numbers)
      staller   its update verb prints a success verdict
                and exits 0, and still does not move
      branchy2  its check verb grades "ahead" from the
                default branch (latest 0.5.0) while its
                DECLARED branch carries 1.1.0; no update
                verb — the clone grade along the declared
                branch must govern, and the generic apply
                must land it

    Every row must end updated, with the verb's refusal
    named on the refuser's row line."""

    def __init__(self, root):
        self.root = root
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
        self.refuser_repo = make_repo(
            os.path.join(repos, "refuser"),
            {"manifest.json": manifest("fixture.refuser",
                                       "1.0.0")})
        self.staller_repo = make_repo(
            os.path.join(repos, "staller"),
            {"manifest.json": manifest("fixture.staller",
                                       "1.0.0")})
        # branchy2: default 0.5.0; side: 1.0.0 -> 1.1.0
        self.branchy2_repo = make_repo(
            os.path.join(repos, "branchy2"),
            {"manifest.json": manifest("fixture.branchy2",
                                       "0.5.0")})
        git(self.branchy2_repo, "checkout", "--quiet",
            "-b", "side")
        self.branchy2_old = commit_files(
            self.branchy2_repo,
            {"manifest.json": manifest("fixture.branchy2",
                                       "1.0.0")}, "s1")
        commit_files(self.branchy2_repo,
                     {"manifest.json": manifest(
                         "fixture.branchy2", "1.1.0")}, "s2")
        fleet = [
            entry("fixture.refuser", self.refuser_repo,
                  "1.0.0"),
            entry("fixture.staller", self.staller_repo,
                  "1.0.0"),
            entry("fixture.branchy2", self.branchy2_repo,
                  "1.1.0", branch="side"),
        ]
        self.index_repo = make_repo(
            os.path.join(root, "index-repo"),
            {"fleet.json": json.dumps(fleet)})
        self._plain("fixture.refuser", "0.9.0", {
            "refuser-update-check": stub_check(
                "available", "0.9.0", "1.0.0"),
            "refuser-update": stub_verdict(
                "verdict: failed at step check: fleet.json "
                "claims 0.1.1 but the repo's manifest reads "
                "1.0.0 — refusing to install on a "
                "disagreement")})
        self._plain("fixture.staller", "0.9.0", {
            "staller-update-check": stub_check(
                "available", "0.9.0", "1.0.0"),
            "staller-update": stub_verdict(
                "verdict: updated plugin 0.9.0 -> 1.0.0")})
        dest = os.path.join(self.plugins, "fixture.branchy2")
        subprocess.run(["git", "clone", "--quiet",
                        self.branchy2_repo, dest],
                       check=True, env=base_env(),
                       capture_output=True)
        git(dest, "checkout", "--quiet", "side")
        git(dest, "reset", "--quiet", "--hard",
            self.branchy2_old)
        write(os.path.join(dest, "bin",
                           "branchy2-update-check"),
              stub_check("ahead", "1.0.0", "0.5.0"))
        self.env = base_env()
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = self.state
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = \
            self.index_repo
        self.env.pop("SOMACOMARCHY_FLEET_JSON", None)

    def _plain(self, pid, version, bins):
        pdir = os.path.join(self.plugins, pid)
        write(os.path.join(pdir, "manifest.json"),
              manifest(pid, version), 0o644)
        for verb, body in (bins or {}).items():
            write(os.path.join(pdir, "bin", verb), body)
        return pdir

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def installed_version(self, pid):
        with open(os.path.join(self.plugins, pid,
                               "manifest.json")) as f:
            return json.load(f).get("version")


def run_refusal_scenario(root):
    os.makedirs(root)
    env = RefusalEnv(root)
    # the check surface first: branchy2's verb says ahead
    # (wrong branch); the clone grade must govern.
    p = env.run(["check", "branchy2"])
    check("branchy2 check: the declared branch's clone "
          "grade governs over the verb's ahead",
          "branchy2: available (1.0.0 -> 1.1.0)"
          in p.stdout, p.stdout[-400:])
    p = env.run(["update", "--all"])
    out = p.stdout
    check("refuser: the verb's refusal is echoed before "
          "the row line",
          "verdict: failed at step check: fleet.json "
          "claims 0.1.1" in out
          and out.index("verdict: failed at step check")
          < out.index("update all — refuser:"), out[-1200:])
    check("refuser: updated via the generic apply, the "
          "refusal named on the row",
          "update all — refuser: updated 0.9.0 -> 1.0.0"
          " — via the generic apply" in out
          and "refusing to install on a disagreement"
          in out
          and env.installed_version("fixture.refuser")
          == "1.0.0", out[-1200:])
    check("staller: a success verdict over an unmoved "
          "tree is not believed",
          "update all — staller: updated 0.9.0 -> 1.0.0"
          " — via the generic apply" in out
          and "did not move" in out
          and env.installed_version("fixture.staller")
          == "1.0.0", out[-1200:])
    check("branchy2: updated along its declared branch",
          "update all — branchy2: updated 1.0.0 -> 1.1.0"
          in out
          and env.installed_version("fixture.branchy2")
          == "1.1.0", out[-1200:])
    check("the refusal pass exits 0 — every row landed",
          p.returncode == 0
          and "3 updated" in out, out[-600:])
    p = env.run(["update", "--all"])
    check("the refusal fleet is idempotent: second pass "
          "all current, exit 0",
          p.returncode == 0
          and "3 current" in p.stdout, p.stdout[-600:])


if __name__ == "__main__":
    sys.exit(main())
