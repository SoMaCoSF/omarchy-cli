#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Shared update logic for somacomarchy.cli: the check behind
bin/cli-update-check and the apply behind bin/cli-update, per
the fleet UPDATE contract (SOM-DOC-11016) and the Panel
Standard's state-from-bytes rule (SOM-DOC-11033, clause C4).
Adapted from somacomarchy.preflight's updatelib (SOM-DOC-11044,
v0.2.1) with the authority rule intact — only the plugin's
identity, repo, and env prefix differ.

The state machine, in one paragraph: the installed version is
read from the installed copy's manifest in the shell's
plugins dir when one is present and verifiably this plugin,
else from the tree the verb runs from (on the box the two are
the same directory). Upstream is graded from BYTES, not
claims, and the authorities are ordered (founder directive
2026-12-02, the v0.2.1 fix): the repo is cloned (or pulled)
into this plugin's state dir in the check run itself, and
that fresh clone's manifest is the repo truth — it grades.
The raw manifest fetch is advisory only: it can lag the repo
behind a CDN cache (device receipt 2026-12-02: minutes after
the v0.2.0 push the fetch still claimed 0.1.0 while the clone
read 0.2.0, and the old disagreement veto graded the lagging
witness as co-equal and refused the update). A disagreement
between the fetch and a fresh clone is recorded in the
result's reason — fetch lag is a fact worth printing — but
it never vetoes the clone's grade. When the clone cannot be
made, the fetch grades as the fallback, with the clone
failure stated on the record; when neither source answers,
the state is `unknown` with the reason named. Versions
compare as versions (numeric dotted compare); an installed
build newer than the repo is `ahead` — a fact to state,
never an update to offer, and the apply verb refuses to
overwrite it. Every source failure degrades into the JSON,
never a crash and never a false verdict.

The check's only writes are in this plugin's own state dir:
the clone cache and the persisted result (update-check.json),
which the State tab renders. The installed plugin and the repo
are never written by the check.

Environment overrides (tests, and the fleet's standing seams):
  CLI_PANEL_REPO_URL        clone/ls-remote source
  CLI_PANEL_UPDATE_RAW_URL  raw manifest fetch URL
  CLI_PANEL_STATE_DIR       this panel's state dir
  CLI_PANEL_PLUGINS_DIR     the shell's plugins dir (apply)
"""

import datetime
import json
import os
import re
import shutil
import subprocess
import time
import urllib.request

PLUGIN_ID = "somacomarchy.cli"
REPO_URL = "https://github.com/SoMaCoSF/omarchy-cli"
RAW_URL = ("https://raw.githubusercontent.com/SoMaCoSF/"
           "omarchy-cli/main/manifest.json")
BRANCH = "main"


# ---------------------------------------------------------------- paths

def plugin_dir():
    """The tree the calling verb runs from: bin/ is one level
    under the plugin root. On the box that IS the installed
    copy; in the source tree it is the tree under test."""
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def state_dir():
    return os.environ.get(
        "CLI_PANEL_STATE_DIR",
        os.path.join(os.environ.get(
            "XDG_STATE_HOME", os.path.expanduser("~/.local/state")),
            "omarchy", "cli-panel"))


def plugins_dir():
    return os.environ.get(
        "CLI_PANEL_PLUGINS_DIR",
        os.path.join(os.environ.get(
            "XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
            "omarchy", "plugins"))


def clone_dir():
    return os.path.join(state_dir(), "clones", PLUGIN_ID)


def repo_url():
    return os.environ.get("CLI_PANEL_REPO_URL", REPO_URL)


def raw_url():
    return os.environ.get("CLI_PANEL_UPDATE_RAW_URL", RAW_URL)


# ---------------------------------------------------------------- helpers

def read_json_file(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return None


def run_cmd(argv, timeout=120):
    try:
        out = subprocess.run(argv, capture_output=True, text=True,
                             timeout=timeout)
        return out.returncode, (out.stdout or "") + (out.stderr or "")
    except Exception as exc:  # missing binary, timeout, ...
        return 1, str(exc)


def _tail(text, limit=200):
    text = (text or "").strip()
    return text[-limit:] if text else ""


def compare_versions(a, b):
    """Dotted-numeric compare: -1, 0, 1, or None when either
    side is not a dotted-numeric version (unorderable is
    unknown, never a guess — the contract's compare rule)."""
    def parts(v):
        if not isinstance(v, str) or not v:
            return None
        out = []
        for piece in v.strip().lstrip("v").split("."):
            m = re.match(r"^(\d+)", piece)
            if not m:
                return None
            out.append(int(m.group(1)))
        return out
    pa, pb = parts(a), parts(b)
    if pa is None or pb is None:
        return None
    n = max(len(pa), len(pb))
    pa += [0] * (n - len(pa))
    pb += [0] * (n - len(pb))
    if pa < pb:
        return -1
    if pa > pb:
        return 1
    return 0


def versions_agree(claim, actual):
    """True when a claimed version and a manifest's own version
    say the same thing. Orderable versions compare as versions;
    anything else must match as strings."""
    if claim is None or actual is None:
        return claim is actual
    cmp = compare_versions(claim, actual)
    if cmp is not None:
        return cmp == 0
    return str(claim).strip() == str(actual).strip()


def classify(current, latest):
    """current|available|ahead|unknown from two version strings."""
    cmp = compare_versions(current, latest)
    if cmp is None:
        return "unknown"
    if cmp < 0:
        return "available"
    if cmp > 0:
        return "ahead"
    return "current"


# ---------------------------------------------------------------- sources

def fetch_claim(url):
    """The advisory source: the repo's raw manifest, fetched.
    Returns (version, error) — exactly one of them is set.
    The fetch can lag the repo behind a CDN cache, so it
    never grades over a fresh clone; an http(s) fetch
    carries a cache-busting query param as a secondary
    measure against that lag."""
    if url.startswith(("http://", "https://")):
        sep = "&" if "?" in url else "?"
        url = "%s%scb=%d" % (url, sep, int(time.time()))
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "somacomarchy-cli-update"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        return None, _tail(str(exc), 120)
    if not isinstance(data, dict) or not data.get("version"):
        return None, "the fetched manifest carried no version"
    return str(data["version"]), None


def clone_or_pull(url, dest):
    """Clone url into dest, or pull when dest already clones
    it. A dest whose origin names a different repo is
    re-cloned. Returns (ok, action, error)."""
    git_dir = os.path.join(dest, ".git")
    if os.path.isdir(git_dir):
        rc, out = run_cmd(["git", "-C", dest, "remote", "get-url",
                           "origin"])
        if rc == 0 and out.strip() == url:
            rc, out = run_cmd(["git", "-C", dest, "pull", "--ff-only"],
                              timeout=180)
            if rc == 0:
                return True, "pulled", ""
            return False, "pull", _tail(out)
        shutil.rmtree(dest, ignore_errors=True)
    elif os.path.exists(dest):
        shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    rc, out = run_cmd(["git", "clone", "--quiet", url, dest],
                      timeout=300)
    if rc == 0:
        return True, "cloned", ""
    return False, "clone", _tail(out)


def git_head(path):
    if not os.path.isdir(os.path.join(path, ".git")):
        return None
    rc, out = run_cmd(["git", "-C", path, "rev-parse", "HEAD"])
    return out.strip() if rc == 0 and out.strip() else None


def manifest_of(path):
    data = read_json_file(os.path.join(path, "manifest.json"))
    return data if isinstance(data, dict) else None


# ---------------------------------------------------------------- the check

def compute_check():
    """The contract check (SOM-DOC-11016 §2) for this plugin's
    single component. Returns the typed JSON object as a dict;
    also persists it to the state dir (update-check.json) on a
    best-effort basis — the panel stores the typed result in
    the plugin's own state (contract §4)."""
    installed_path = plugin_dir()
    installed = manifest_of(installed_path)
    target = os.path.join(plugins_dir(), PLUGIN_ID)
    if os.path.isdir(target):
        occupant = manifest_of(target)
        if occupant and occupant.get("id") == PLUGIN_ID:
            installed_path, installed = target, occupant
    installed = installed or {}
    cur_version = installed.get("version")
    cur_pin = git_head(installed_path)

    claim, claim_err = fetch_claim(raw_url())
    clone_ok, _action, clone_err = clone_or_pull(repo_url(),
                                                 clone_dir())
    clone_manifest = manifest_of(clone_dir()) if clone_ok else None
    clone_version = clone_manifest.get("version") \
        if clone_manifest else None
    clone_pin = git_head(clone_dir()) if clone_ok else None

    state = "unknown"
    reason = None
    source = None
    graded = None
    checked = False
    up_version = None
    up_pin = None

    if clone_ok and clone_version:
        # Authority (v0.2.1): the clone was fetched in this
        # run, so its manifest IS the repo truth and it
        # grades. The raw fetch is advisory — a disagreement
        # (the classic case is CDN lag behind a fresh push)
        # is recorded in the reason, never a veto.
        up_version = clone_version
        up_pin = clone_pin
        checked = True
        source, graded = "clone", "primary"
        note = None
        if claim is None:
            note = ("the manifest fetch failed (%s) — graded "
                    "from the repo clone fetched in this run"
                    % (claim_err or "no answer"))
        elif not versions_agree(claim, clone_version):
            note = ("the manifest fetch claims %s but the repo "
                    "clone fetched in this run reads %s — graded "
                    "from the clone; the fetch is advisory, and "
                    "a lagging fetch is noted, never a veto"
                    % (claim, clone_version))
        state = classify(cur_version, clone_version)
        if state == "unknown":
            reason = ("versions could not be compared "
                      "(installed %r, published %r)"
                      % (cur_version, clone_version))
        else:
            reason = note
    elif claim is not None:
        # The clone could not supply bytes, so the advisory
        # fetch grades as the fallback — with the clone
        # failure stated on the record, so the grade's weaker
        # footing is printed, not hidden.
        up_version = claim
        up_pin = None
        checked = True
        source, graded = "manifest", "fallback"
        if clone_ok:
            problem = "the clone carried no readable manifest"
        else:
            problem = clone_err or "clone failed"
        state = classify(cur_version, claim)
        if state == "unknown":
            reason = ("versions could not be compared "
                      "(installed %r, fetched %r), and the repo "
                      "clone could not supply bytes (%s)"
                      % (cur_version, claim, problem))
        else:
            reason = ("the repo clone could not be made (%s) — "
                      "graded from the manifest fetch, "
                      "unverified against a clone" % problem)
    else:
        state = "unknown"
        reason = ("no upstream answer: the manifest fetch failed "
                  "(%s) and the repo clone failed (%s)"
                  % (claim_err or "no answer", clone_err or "failed"))

    out = {
        "contract": 1,
        "pluginId": PLUGIN_ID,
        "plugin": {
            "current": cur_version, "latest": up_version,
            "source": source, "checked": checked,
            "updateAvailable": state == "available",
            "state": state, "reason": reason,
        },
        "components": [{
            "name": "plugin",
            "current": {"version": cur_version, "pin": cur_pin},
            "upstream": {"version": up_version, "pin": up_pin,
                         "source": source, "graded": graded},
            "checked": checked,
            "state": state,
            "reason": reason,
        }],
        "state": state,
        "checkedAt": datetime.datetime.now(
            datetime.timezone.utc).astimezone().isoformat(),
    }
    try:
        os.makedirs(state_dir(), exist_ok=True)
        with open(os.path.join(state_dir(), "update-check.json"),
                  "w", encoding="utf-8") as fh:
            json.dump(out, fh, indent=2)
            fh.write("\n")
    except Exception:
        pass  # the printed verdict stands; persistence is best-effort
    return out
