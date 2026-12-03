#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Rehearsal: `somacomarchy update --all`, end to end, on
this machine, against the REAL fleet index and the REAL
plugin repos (founder order, 2026-12-03 ~04:46 PT:
"somacomarchy update needs to successfully update
everything").

Individual plugin updates were proven on the founder's
box (forma 0.4.1 -> 0.4.4 the same night); the ALL-at-once
act was proven nowhere. This rehearsal is the VM grade of
that act. The founder's box remains the acceptance grade.

Shape:
  1. A sandbox HOME. The fleet is installed into it
     through the CLI's own install path (`somacomarchy
     install <panel>`, riding a stub `omarchy` whose
     `plugin add` does what the shell's does: clone the
     repo into ~/.config/omarchy/plugins/<manifest id>;
     `omarchy-shell` is stubbed to a logging no-op — the
     rescan/enable calls are recorded, and no shell runs
     in a rehearsal).
  2. Every installed tree is then checked out at its
     PREVIOUS release (the newest commit on its tracked
     branch whose manifest carries the old version — the
     CLI itself one version back included), on a local
     branch of that name: the state of a box that
     installed then and never updated.
  3. `somacomarchy update --all` runs (the sandbox's own
     installed copy drives — the pre-update binary, as on
     the box). Every row is graded from the installed
     manifests afterwards: updated to the repo's current
     version / already current / FAILED with the pass's
     own words.
  4. It runs a second time: every row already current,
     exit clean — idempotence is part of "successfully".
  5. Phase 2 grades the rows the released driver was
     convicted on (the manager's refused-verdict row and
     RYD's wrong-branch "ahead", both from the founder's
     own box run of the pass) against the FIXED driver —
     this tree's CLI — under the box's own conditions
     (the manager's stale fetched index seeded at the
     0.1.1-era index commit), plus the widgets install
     by name that the stale shipped snapshot refused.

The fleet index the pass grades against is the live one
(begin_sweep refreshes it from SoMaCoSF/somacomarchy-
plugins); where the index and a repo disagree (a repo
that shipped after the index was bumped), the repo is
the update contract's authority and both numbers are
printed.

Usage: python3 tests/rehearse_update_all.py [--sandbox DIR]
Exit 0 = every plugin row updated (run 1) and current
(run 2), package rows stated. The sandbox is kept and
its path printed, either way.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

GITHUB = "https://github.com/SoMaCoSF"

# key -> (repo, tracked branch, previous-release version,
#         plugin id)
OLD = {
    "tessera": ("omarchy-tessera", "master", "0.12.1",
                "somacomarchy.tessera"),
    "ryd": ("omarchy-remove-your-data", "imbuement-first-class",
            "0.5.1", "somacomarchy.removeyourdata"),
    "conversation": ("omarchy-conversation", "main", "0.4.7",
                     "somacomarchy.conversation"),
    "mem": ("omarchy-imbuuid-mem", "main", "0.2.0",
            "somacomarchy.imbuuid-mem"),
    "forma": ("omarchy-forma", "main", "0.4.4",
              "somacomarchy.forma"),
    "manager": ("omarchy-manager", "main", "0.1.2",
                "somacomarchy.manager"),
    "preflight": ("omarchy-preflight", "main", "0.4.3",
                  "somacomarchy.preflight"),
    "container": ("omarchy-container", "main", "0.5.1",
                  "somacomarchy.container"),
    "widgets": ("omarchy-widget-board", "main", "0.1.0",
                "somacomarchy.widgets"),
    "cli": ("omarchy-cli", "main", "0.2.7",
            "somacomarchy.cli"),
}
ORDER = ["tessera", "ryd", "conversation", "mem", "forma",
         "manager", "preflight", "container", "widgets", "cli"]

STUB_OMARCHY = '''#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile
log = os.environ.get("STUB_LOG")
if log:
    with open(log, "a") as f:
        f.write("omarchy %s\\n" % " ".join(sys.argv[1:]))
args = sys.argv[1:]
if args[:2] == ["plugin", "add"]:
    url = args[2]
    plugins = os.path.join(os.path.expanduser("~"),
                           ".config", "omarchy", "plugins")
    os.makedirs(plugins, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="plugin-add-")
    proc = subprocess.run(["git", "clone", "-q", url,
                           os.path.join(tmp, "clone")])
    if proc.returncode:
        sys.exit(proc.returncode)
    with open(os.path.join(tmp, "clone",
                           "manifest.json")) as f:
        man = json.load(f)
    dest = os.path.join(plugins, man["id"])
    if os.path.exists(dest):
        shutil.rmtree(dest)
    shutil.move(os.path.join(tmp, "clone"), dest)
    print("added %s %s" % (man["id"], man.get("version")))
    sys.exit(0)
if args[:2] == ["plugin", "update"]:
    # What the shell's update does, in git terms: the
    # installed checkout is brought to its tracked
    # branch's tip. (Tessera's verb delegates here; a
    # stub that merely exits 0 once made that verb look
    # broken when the stub was the broken half.)
    dest = os.path.join(plugins, args[2])
    branch = subprocess.run(
        ["git", "-C", dest, "rev-parse", "--abbrev-ref",
         "HEAD"], capture_output=True,
        text=True).stdout.strip()
    subprocess.run(["git", "-C", dest, "fetch", "-q",
                    "origin", branch])
    proc = subprocess.run(
        ["git", "-C", dest, "reset", "--hard", "-q",
         "origin/" + branch])
    sys.exit(proc.returncode)
if args[:2] == ["plugin", "remove"]:
    shutil.rmtree(os.path.join(plugins, args[2]),
                  ignore_errors=True)
sys.exit(0)
'''

STUB_SHELL = ('#!/bin/sh\n'
              'echo "omarchy-shell $@" >> "$STUB_LOG"\n'
              'exit 0\n')


def run(argv, env, timeout=1200):
    proc = subprocess.run(argv, env=env, capture_output=True,
                          text=True, timeout=timeout)
    return proc


def git(repo, *args):
    proc = subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True)
    assert proc.returncode == 0, (args, proc.stderr)
    return proc.stdout.strip()


def manifest_version(path):
    try:
        with open(os.path.join(path, "manifest.json")) as f:
            return json.load(f).get("version")
    except (OSError, ValueError):
        return None


def resolve_old_commit(src, branch, version):
    """The newest commit on the branch whose manifest
    carries `version` — the tip of that release line."""
    for commit in git(src, "log", "--format=%H",
                      "origin/" + branch).splitlines():
        show = subprocess.run(
            ["git", "-C", src, "show",
             "%s:manifest.json" % commit],
            capture_output=True, text=True)
        if show.returncode:
            continue
        try:
            if json.loads(show.stdout).get("version") == version:
                return commit
        except ValueError:
            continue
    return None


def branch_tip_version(src, branch):
    show = subprocess.run(
        ["git", "-C", src, "show",
         "origin/%s:manifest.json" % branch],
        capture_output=True, text=True)
    return json.loads(show.stdout).get("version")


def main():
    sandbox = None
    args = sys.argv[1:]
    if "--sandbox" in args:
        sandbox = args[args.index("--sandbox") + 1]
    if not sandbox:
        sandbox = tempfile.mkdtemp(
            prefix="somacomarchy-rehearsal-")
    home = os.path.join(sandbox, "home")
    stubbin = os.path.join(sandbox, "stubbin")
    srcs = os.path.join(sandbox, "src")
    for d in (home, stubbin, srcs):
        os.makedirs(d, exist_ok=True)
    print("sandbox: %s" % sandbox)

    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")
           and k not in ("SOMACOMARCHY_FLEET_JSON",
                         "SOMACOMARCHY_INDEX_REPO_URL",
                         "SOMACOMARCHY_SEAT_PACKAGE_DIR")}
    env.update({
        "HOME": home,
        "XDG_STATE_HOME": os.path.join(home, ".local",
                                       "state"),
        "PATH": os.pathsep.join(
            [stubbin, os.path.join(home, ".local", "bin"),
             os.environ["PATH"]]),
        "STUB_LOG": os.path.join(sandbox, "stub.log"),
    })

    for name, body in (("omarchy", STUB_OMARCHY),
                       ("omarchy-shell", STUB_SHELL)):
        path = os.path.join(stubbin, name)
        with open(path, "w") as f:
            f.write(body)
        os.chmod(path, 0o755)

    plugins_dir = os.path.join(home, ".config", "omarchy",
                               "plugins")
    somacomarchy = os.path.join(home, ".local", "bin",
                                "somacomarchy")

    def plugin_dir(pid):
        return os.path.join(plugins_dir, pid)

    # --- clone the sources once; resolve old + tip ------
    info = {}
    for key in ORDER:
        repo, branch, old_ver, pid = OLD[key]
        src = os.path.join(srcs, repo)
        if not os.path.isdir(src):
            proc = run(["git", "clone", "-q",
                        "%s/%s" % (GITHUB, repo), src], env)
            assert proc.returncode == 0, proc.stderr
        old_commit = resolve_old_commit(src, branch, old_ver)
        assert old_commit, (key, old_ver)
        info[key] = {"repo": repo, "branch": branch,
                     "old": old_ver, "pid": pid,
                     "old_commit": old_commit,
                     "tip": branch_tip_version(src, branch)}
        print("pin %s: %s @ %s (branch %s, tip %s)"
              % (key, old_ver, old_commit[:9], branch,
                 info[key]["tip"]))

    # --- bootstrap the CLI at its previous release ------
    proc = run(["omarchy", "plugin", "add",
                "%s/omarchy-cli" % GITHUB, "--enable"], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    cli_dir = plugin_dir("somacomarchy.cli")
    git(cli_dir, "checkout", "-q", "-B", "main",
        info["cli"]["old_commit"])
    assert manifest_version(cli_dir) == "0.2.7"
    proc = run([os.path.join(cli_dir, "bin", "cli-install")],
               env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    proc = run([somacomarchy, "--version"], env)
    print("driver: %s" % proc.stdout.strip())
    assert "0.2.7" in proc.stdout, proc.stdout

    # --- install the fleet through the CLI's own path ---
    for key in ORDER:
        if key == "cli":
            continue
        if key == "widgets":
            # DEFECT (found by this rehearsal, round 1): a
            # single `somacomarchy install widgets` refuses
            # "unknown install target" on a fresh box —
            # act_install resolves names from load_fleet()
            # without ever refreshing the index, and the
            # shipped snapshot beside the binary predates
            # the widgets entry. The founder's box had the
            # row installed by the shell route itself, so
            # the rehearsal installs this one row the same
            # way (the stub route the CLI would invoke);
            # the CLI fix is fixture-proven in the suite.
            proc = run(["omarchy", "plugin", "add",
                        "%s/omarchy-widget-board" % GITHUB,
                        "--enable"], env, timeout=600)
            assert proc.returncode == 0, proc.stderr
            pid = OLD[key][3]
            git(plugin_dir(pid), "checkout", "-q", "-B",
                OLD[key][1], info[key]["old_commit"])
            got = manifest_version(plugin_dir(pid))
            assert got == OLD[key][2], (key, got)
            print("installed %s at %s (shell route — see "
                  "DEFECT note; downgraded to previous "
                  "release)" % (key, got))
            continue
        proc = run([somacomarchy, "install", key], env,
                   timeout=600)
        pid = OLD[key][3]
        assert os.path.isfile(os.path.join(
            plugin_dir(pid), "manifest.json")), \
            (key, proc.stdout, proc.stderr)
        git(plugin_dir(pid), "checkout", "-q", "-B",
            OLD[key][1], info[key]["old_commit"])
        got = manifest_version(plugin_dir(pid))
        assert got == OLD[key][2], (key, got)
        print("installed %s at %s (downgraded to previous "
              "release)" % (key, got))

    # --- the live index, for the record -----------------
    proc = run(["git", "clone", "-q", "--depth", "1",
                "%s/somacomarchy-plugins" % GITHUB,
                os.path.join(sandbox, "index")], env)
    index = {}
    if proc.returncode == 0:
        with open(os.path.join(sandbox, "index",
                               "fleet.json")) as f:
            for e in json.load(f):
                index[e["id"]] = e.get("version")

    before = {key: manifest_version(plugin_dir(OLD[key][3]))
              for key in ORDER}

    # --- run 1 ------------------------------------------
    print("\n===== update --all (run 1) =====")
    proc1 = run([somacomarchy, "update", "--all"], env,
                timeout=2400)
    sys.stdout.write(proc1.stdout)
    if proc1.stderr:
        sys.stderr.write(proc1.stderr)
    print("run 1 exit: %s" % proc1.returncode)
    after1 = {key: manifest_version(plugin_dir(OLD[key][3]))
              for key in ORDER}
    proc = run([somacomarchy, "--version"], env)
    cli_bin_after1 = proc.stdout.strip()

    # --- run 2 ------------------------------------------
    print("\n===== update --all (run 2) =====")
    proc2 = run([somacomarchy, "update", "--all"], env,
                timeout=2400)
    sys.stdout.write(proc2.stdout)
    if proc2.stderr:
        sys.stderr.write(proc2.stderr)
    print("run 2 exit: %s" % proc2.returncode)
    after2 = {key: manifest_version(plugin_dir(OLD[key][3]))
              for key in ORDER}

    # --- grade ------------------------------------------
    row_lines = {}
    for line in proc1.stdout.splitlines():
        if line.startswith("update all — "):
            body = line[len("update all — "):]
            row_lines[body.split(":")[0]] = body

    print("\n===== rehearsal table (phase 1: the "
          "released driver) =====")
    # manager and ryd are the two rows the released driver
    # (pre-0.2.9) is convicted on — manager: its verb's
    # refused verdict trusted on exit 0, a false "updated"
    # over an unmoved tree; ryd: its pre-branch check
    # verb's "ahead" taken at face value. They are graded
    # in phase 2, against the fixed driver; here their
    # rows are printed as the conviction record.
    convicted = {"manager", "ryd"}
    failures = []
    for key in ORDER:
        pid = OLD[key][3]
        tip = info[key]["tip"]
        ok1 = after1[key] == tip
        ok2 = after2[key] == tip
        if key in convicted:
            verdict = "CONVICTED (phase 2 grades the fix)"
        else:
            verdict = "PASS" if (ok1 and ok2) else "FAIL"
            if verdict == "FAIL":
                failures.append(key)
        print("%-12s before=%-7s index=%-7s repo=%-7s "
              "after1=%-7s after2=%-7s %s | %s"
              % (key, before[key], index.get(pid),
                 tip, after1[key], after2[key], verdict,
                 row_lines.get(key, "(no row line)")))
    print("cli binary after run 1: %s" % cli_bin_after1)
    print("run exits: %s / %s" % (proc1.returncode,
                                  proc2.returncode))
    if proc2.returncode != 0:
        failures.append("(run 2 exit)")

    failures += phase2(sandbox, info)

    if failures:
        print("REHEARSAL FAILED: %s" % ", ".join(failures))
        return 1
    print("REHEARSAL PASSED (sandbox kept: %s)" % sandbox)
    return 0


# The stale index copy the founder's manager-install read:
# the super-repo commit whose fleet.json claims manager
# 0.1.1 (the fetched copy on his box was of that era; the
# CLI's own refresh writes a different state dir and never
# reaches the manager's copy).
MANAGER_STALE_INDEX = "c2f279c4a44b00b689f5cc39294b1d74f92bc13e"


def phase2(sandbox, info):
    """Phase 2: the convicted rows, against the FIXED
    driver (this tree's CLI, assembled as the sandbox's
    installed CLI plugin):

      manager  installed at its previous release, its own
               fetched index seeded at the 0.1.1-era commit
               — the founder's box conditions. Its verb
               must refuse on the disagreement, and the
               pass must NOT print a bare "updated": the
               generic apply lands the row with the
               refusal named on the row line.
      ryd      installed at 0.5.1 on its declared branch:
               the pass must update it to the branch tip
               (its check verb's wrong-branch "ahead" no
               longer strands it).
      widgets  installed BY NAME through the fixed CLI's
               install path (the stale-snapshot refusal
               was the third defect).

    Returns a list of failure labels ([] = passed)."""
    print("\n===== phase 2: the convicted rows, fixed "
          "driver =====")
    failures = []
    root = os.path.join(sandbox, "phase2")
    home = os.path.join(root, "home")
    stubbin = os.path.join(root, "stubbin")
    for d in (home, stubbin):
        os.makedirs(d, exist_ok=True)
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")
           and k not in ("SOMACOMARCHY_FLEET_JSON",
                         "SOMACOMARCHY_INDEX_REPO_URL",
                         "SOMACOMARCHY_SEAT_PACKAGE_DIR",
                         "MANAGER_SEED", "MANAGER_STATE_DIR",
                         "MANAGER_PLUGINS_DIR")}
    env.update({
        "HOME": home,
        "XDG_STATE_HOME": os.path.join(home, ".local",
                                       "state"),
        "PATH": os.pathsep.join(
            [stubbin, os.path.join(home, ".local", "bin"),
             os.environ["PATH"]]),
        "STUB_LOG": os.path.join(root, "stub.log"),
    })
    for name, body in (("omarchy", STUB_OMARCHY),
                       ("omarchy-shell", STUB_SHELL)):
        path = os.path.join(stubbin, name)
        with open(path, "w") as f:
            f.write(body)
        os.chmod(path, 0o755)
    plugins_dir = os.path.join(home, ".config", "omarchy",
                               "plugins")
    os.makedirs(plugins_dir, exist_ok=True)

    def plugin_dir(pid):
        return os.path.join(plugins_dir, pid)

    # the fixed driver: this tree, as the installed CLI
    tree = os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))
    cli_dir = plugin_dir("somacomarchy.cli")
    shutil.copytree(
        tree, cli_dir,
        ignore=shutil.ignore_patterns(
            ".git", "__pycache__", "*.bk-*"))
    proc = run([os.path.join(cli_dir, "bin",
                             "cli-install")], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    somacomarchy = os.path.join(home, ".local", "bin",
                                "somacomarchy")
    proc = run([somacomarchy, "--version"], env)
    print("phase 2 driver: %s" % proc.stdout.strip())

    # widgets by name, through the fixed install path
    proc = run([somacomarchy, "install", "widgets"], env,
               timeout=600)
    wver = manifest_version(plugin_dir("somacomarchy."
                                       "widgets"))
    if proc.returncode == 0 and wver == info["widgets"]["tip"]:
        print("widgets: installed by name at %s (install "
              "path refreshes first)" % wver)
    else:
        failures.append("phase2 widgets install")
        print("widgets: FAILED rc=%s version=%s out=%s"
              % (proc.returncode, wver,
                 (proc.stdout + proc.stderr)[-300:]))

    # manager at its previous release + the stale copy
    proc = run([somacomarchy, "install", "manager"], env,
               timeout=600)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    mgr_dir = plugin_dir("somacomarchy.manager")
    git(mgr_dir, "checkout", "-q", "-B", "main",
        info["manager"]["old_commit"])
    assert manifest_version(mgr_dir) == "0.1.2"
    mgr_state = os.path.join(
        home, ".local", "state", "omarchy",
        "somacomarchy-manager")
    os.makedirs(mgr_state, exist_ok=True)
    proc = run(["git", "clone", "-q",
                "%s/somacomarchy-plugins" % GITHUB,
                os.path.join(mgr_state, "repo")], env)
    assert proc.returncode == 0, proc.stderr
    git(os.path.join(mgr_state, "repo"), "checkout", "-q",
        MANAGER_STALE_INDEX)
    seeded = json.load(open(os.path.join(
        mgr_state, "repo", "fleet.json")))
    claim = next(e["version"] for e in seeded
                 if e["id"] == "somacomarchy.manager")
    print("manager: installed 0.1.2; its fetched index "
          "seeded at the %s claim" % claim)
    assert claim == "0.1.1"

    # ryd at 0.5.1 on its declared branch
    proc = run([somacomarchy, "install", "ryd"], env,
               timeout=600)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    ryd_dir = plugin_dir("somacomarchy.removeyourdata")
    git(ryd_dir, "checkout", "-q", "-B",
        "imbuement-first-class", info["ryd"]["old_commit"])
    assert manifest_version(ryd_dir) == "0.5.1"

    proc1 = run([somacomarchy, "update", "--all"], env,
                timeout=2400)
    sys.stdout.write(proc1.stdout)
    if proc1.stderr:
        sys.stderr.write(proc1.stderr)
    print("phase 2 run 1 exit: %s" % proc1.returncode)
    mgr_after = manifest_version(mgr_dir)
    ryd_after = manifest_version(ryd_dir)
    mgr_line = next(
        (l for l in proc1.stdout.splitlines()
         if l.startswith("update all — manager:")), "")
    if "verdict: failed at step check: fleet.json claims "\
            "0.1.1" in proc1.stdout:
        print("manager: its verb refused on the seeded "
              "disagreement, in its own words")
    else:
        failures.append("phase2 manager refusal not shown")
    if mgr_after == info["manager"]["tip"] \
            and "via the generic apply" in mgr_line \
            and "refusing to install on a disagreement" \
            in mgr_line:
        print("manager: %s | %s" % (mgr_after, mgr_line))
    else:
        failures.append("phase2 manager row")
        print("manager: FAILED after=%s line=%s"
              % (mgr_after, mgr_line))
    if ryd_after == info["ryd"]["tip"]:
        print("ryd: updated to the branch tip %s"
              % ryd_after)
    else:
        failures.append("phase2 ryd row")
        print("ryd: FAILED after=%s (tip %s)"
              % (ryd_after, info["ryd"]["tip"]))
    if proc1.returncode != 0:
        failures.append("phase2 run 1 exit")

    proc2 = run([somacomarchy, "update", "--all"], env,
                timeout=2400)
    print("phase 2 run 2 exit: %s" % proc2.returncode)
    if proc2.returncode != 0 \
            or manifest_version(mgr_dir) != mgr_after \
            or manifest_version(ryd_dir) != ryd_after:
        failures.append("phase2 run 2 not idempotent")
    return failures


if __name__ == "__main__":
    sys.exit(main())
