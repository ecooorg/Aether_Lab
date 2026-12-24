"""Hourly health check of the tools that run the experiments (not of the experiment results).

Canonical source: ecooorg/Aether mirror-assets/health_check.py; the mirrors get published copies.

Reads GitHub only (``gh api``), decides with plain rules from ``.github/health-check.json`` and, when something is wrong, opens or
updates ONE issue labelled ``health`` that mentions the owner (GitHub then e-mails the owner and pushes to the GitHub app). When
every check passes again the issue is closed. The job fails when a check fails, so the run itself is red as well.

Checks (each is written to the job summary with its value, so a green run is a positive confirmation, not an absence of news):
  red       the newest completed run of every workflow on main is not a failure (cancelled and skipped runs are ignored)
  liveness  a workflow had a successful run within ``max_age_min`` (the experiments and the loop around them are really running)
  branch    a data branch received a commit within ``max_age_min``; ``self_heal`` dispatches a workflow when it is stale
  unrecorded  every finished worker run older than ``min_age_min`` has an entry on the ledger branch (nothing is lost)
  extra     results of steps that ran before this script (``--extra`` file), e.g. ``ace validate-state`` on the ledger
  peer      the health checks of the other repositories ran within ``max_age_min`` (a dead check cannot report itself)
Standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from typing import Any

RED = {"failure", "timed_out", "startup_failure"}
IGNORED = {"cancelled", "skipped", "neutral", "stale", "action_required", None, ""}
REMIND_HOURS = 12  # an unchanged problem is repeated in the issue after this long
LABEL = "health"
MARKER = "<!-- health-check"


def parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def age_minutes(value: str, now: datetime) -> int:
    return int((now - parse_time(value)).total_seconds() // 60)


def check(name: str, ok: bool, detail: str) -> dict[str, Any]:
    return {"name": name, "ok": ok, "detail": detail}


# ---- pure evaluation (tested without GitHub) ---------------------------------------------------------------------------------

SELF = "Health Check"  # never judged by its own previous result: a red run would otherwise keep itself red for ever


def evaluate_red(runs: list[dict], ignore: set[str]) -> list[dict]:
    ignore = ignore | {SELF}
    latest: dict[str, dict] = {}
    for run in runs:
        if run.get("conclusion") in IGNORED or run.get("name") in ignore:
            continue
        if run["name"].startswith("Graph Update:"):
            continue  # GitHub's own dependency scan: not a tool of this project
        # keyed by workflow file (2026-12-18): a run that failed to parse is named after its file path, so
        # keying by name kept that red entry for ever after the same workflow had succeeded under its real name
        key = run.get("workflow_id") or run["name"]
        if key not in latest or run["created_at"] > latest[key]["created_at"]:
            latest[key] = run
    return [
        check(
            f"red: {run['name']}",
            run["conclusion"] not in RED,
            f"latest run {run['id']} {run['conclusion']} at {run['created_at']}",
        )
        for run in sorted(latest.values(), key=lambda item: item["name"])
    ]


def evaluate_liveness(runs: list[dict], rules: list[dict], now: datetime) -> list[dict]:
    out = []
    for rule in rules:
        good = [
            run
            for run in runs
            if run["name"] == rule["workflow"] and run.get("conclusion") == "success"
        ]
        if not good:
            out.append(
                check(
                    f"alive: {rule['workflow']}",
                    False,
                    f"no successful run in the window read (limit {rule['max_age_min']} min)",
                )
            )
            continue
        newest = max(good, key=lambda run: run["created_at"])
        minutes = age_minutes(newest["created_at"], now)
        out.append(
            check(
                f"alive: {rule['workflow']}",
                minutes <= rule["max_age_min"],
                f"last success {minutes} min ago (limit {rule['max_age_min']}), run {newest['id']}",
            )
        )
    return out


def evaluate_branch(rule: dict, commit_time: str | None, now: datetime) -> dict:
    if not commit_time:
        return check(
            f"branch: {rule['branch']}", False, "the branch or its newest commit could not be read"
        )
    minutes = age_minutes(commit_time, now)
    return check(
        f"branch: {rule['branch']}",
        minutes <= rule["max_age_min"],
        f"newest commit {minutes} min ago (limit {rule['max_age_min']})",
    )


def evaluate_unrecorded(
    rule: dict, runs: list[dict], recorded: set[str], skipped: set[str], now: datetime
) -> dict:
    lost = sorted(
        str(run["id"])
        for run in runs
        if run["name"] == rule["workflow"]
        and run.get("conclusion") in {"success", "failure"}
        and str(run["id"]) not in recorded
        and str(run["id"]) not in skipped
        and age_minutes(run["created_at"], now) >= rule["min_age_min"]
    )
    return check(
        "ledger: every finished worker run is recorded",
        not lost,
        "all recorded"
        if not lost
        else f"{len(lost)} run(s) without an entry for over {rule['min_age_min']} min: "
        + ", ".join(lost[:8]),
    )


def evaluate_extra(items: list[dict]) -> list[dict]:
    return [
        check(
            f"extra: {item.get('name', '?')}",
            bool(item.get("ok")),
            str(item.get("detail", ""))[:400],
        )
        for item in items
    ]


def evaluate_peer(repo: str, runs: list[dict] | None, max_age: int, now: datetime) -> dict:
    if runs is None:
        return check(f"peer: {repo}", False, "its run list could not be read")
    done = [run for run in runs if run.get("conclusion") in {"success", "failure"}]
    if not done:
        return check(
            f"peer: {repo}", True, "its health check has not run yet (not counted as a failure)"
        )
    minutes = age_minutes(max(run["created_at"] for run in done), now)
    return check(
        f"peer: {repo}",
        minutes <= max_age,
        f"its health check last ran {minutes} min ago (limit {max_age})",
    )


def fingerprint(problems: list[dict]) -> str:
    return hashlib.sha1("\n".join(sorted(item["name"] for item in problems)).encode()).hexdigest()[
        :12
    ]


def render(repo: str, checks: list[dict], now: datetime) -> str:
    lines = [
        f"Health of `{repo}` at {now.strftime('%Y-%m-%d %H:%M')} UTC",
        "",
        "| | check | value |",
        "|---|---|---|",
    ]
    for item in checks:
        lines.append(
            f"| {'OK' if item['ok'] else '**PROBLEM**'} | {item['name']} | {item['detail']} |"
        )
    return "\n".join(lines)


def issue_text(
    repo: str, owner: str, problems: list[dict], table: str, fp: str, now: datetime
) -> str:
    listing = "\n".join(f"- **{item['name']}**: {item['detail']}" for item in problems)
    return (
        f"@{owner} the tools of `{repo}` need attention ({len(problems)} problem(s)).\n\n{listing}\n\n{table}\n\n"
        f"This issue is kept up to date by the hourly health check (`scripts/health_check.py`) and closes itself when every check passes. "
        f"A first assistant step: read the failing runs named above; nothing here analyses experiment results.\n"
        f"{MARKER} fp={fp} notified={now.strftime('%Y-%m-%dT%H:%M:%SZ')} -->"
    )


def decide_issue(existing: dict | None, problems: list[dict], now: datetime) -> str:
    """'open', 'update' (changed), 'remind', 'quiet', 'close' or 'none'."""
    if not problems:
        return "close" if existing else "none"
    if not existing:
        return "open"
    body = existing.get("body") or ""
    fp = body.split("fp=", 1)[1].split()[0] if "fp=" in body else ""
    if fp != fingerprint(problems):
        return "update"
    stamp = body.split("notified=", 1)[1].split()[0] if "notified=" in body else ""
    try:
        if now - parse_time(stamp) >= timedelta(hours=REMIND_HOURS):
            return "remind"
    except ValueError:
        return "remind"
    return "quiet"


# ---- GitHub access -----------------------------------------------------------------------------------------------------------


def gh(args: list[str], stdin: str | None = None, token: str | None = None) -> str:
    env = {**os.environ, "GH_TOKEN": token} if token else None
    result = subprocess.run(
        ["gh", "api", *args],
        input=stdin,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
        env=env,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip()[:300] or f"gh api {args[0]} failed")
    return result.stdout


def read_runs(repo: str, since: str, workflow_file: str | None = None) -> list[dict]:
    path = (
        f"repos/{repo}/actions/workflows/{workflow_file}/runs"
        if workflow_file
        else f"repos/{repo}/actions/runs"
    )
    out = gh(
        [
            "--paginate",
            f"{path}?per_page=100&status=completed&branch=main&created=%3E%3D{since}",
            "--jq",
            ".workflow_runs[] | {id, name, workflow_id, conclusion, created_at, event}",
        ]
    )
    return [json.loads(line) for line in out.splitlines() if line.strip()]


def current_workflows(repo: str) -> set[int]:
    """Ids of the workflows that exist now; empty when the list cannot be read (then every run is judged)."""
    try:
        out = gh(
            [
                "--paginate",
                f"repos/{repo}/actions/workflows?per_page=100",
                "--jq",
                ".workflows[].id",
            ]
        )
        return {int(line) for line in out.split()}
    except (RuntimeError, ValueError):
        return set()


def commit_time(
    repo: str, branch: str, path: str | None = None, token: str | None = None
) -> str | None:
    """Newest commit of a branch, or the newest one touching ``path`` on main (data stores are
    folders of main, Core C2)."""
    try:
        if path:
            query = f"repos/{repo}/commits?sha=main&path={path}&per_page=1"
            return gh([query, "--jq", ".[0].commit.committer.date"], token=token).strip() or None
        return (
            gh([f"repos/{repo}/commits/{branch}", "--jq", ".commit.committer.date"]).strip() or None
        )
    except RuntimeError:
        return None


def read_ledger_ids(repo: str, branch: str, directory: str) -> tuple[set[str], set[str]]:
    listing = json.loads(gh([f"repos/{repo}/git/trees/{branch}?recursive=1"]))
    recorded = {
        item["path"].rsplit("/", 1)[-1][:-5]
        for item in listing["tree"]
        if item["path"].startswith(directory + "/") and item["path"].endswith(".json")
    }
    skipped: set[str] = set()
    try:
        text = gh(
            [
                f"repos/{repo}/contents/skipped.txt?ref={branch}",
                "-H",
                "Accept: application/vnd.github.raw",
            ]
        )
        skipped = {line.split()[0] for line in text.splitlines() if line.strip()}
    except RuntimeError:
        pass
    return recorded, skipped


def dispatch(repo: str, workflow_file: str) -> str:
    try:
        gh(
            [
                "-X",
                "POST",
                f"repos/{repo}/actions/workflows/{workflow_file}/dispatches",
                "-f",
                "ref=main",
            ]
        )
        return "dispatched"
    except RuntimeError as exc:
        return f"dispatch failed: {exc}"


def sync_issue(
    repo: str, owner: str, problems: list[dict], table: str, now: datetime, dry: bool
) -> str:
    existing = None
    try:
        found = json.loads(gh([f"repos/{repo}/issues?labels={LABEL}&state=open&per_page=5"]))
        existing = next((item for item in found if "pull_request" not in item), None)
    except RuntimeError:
        found = []
    action = decide_issue(existing, problems, now)
    if dry or action in {"none", "quiet"}:
        return action + (" (dry run)" if dry else "")
    fp = fingerprint(problems)
    title = f"Health alert: {repo.split('/')[-1]}"
    body = issue_text(repo, owner, problems, table, fp, now)
    if action == "open":
        try:
            gh(["-X", "POST", f"repos/{repo}/labels", "-f", f"name={LABEL}", "-f", "color=b60205"])
        except RuntimeError:
            pass  # exists
        gh(
            [
                "-X",
                "POST",
                f"repos/{repo}/issues",
                "-f",
                f"title={title}",
                "-f",
                f"body={body}",
                "-f",
                f"labels[]={LABEL}",
            ]
        )
    elif action in {"update", "remind"}:
        number = existing["number"]  # type: ignore[index]
        gh(["-X", "PATCH", f"repos/{repo}/issues/{number}", "-f", f"body={body}"])
        verb = "The set of problems changed." if action == "update" else "Still not fixed."
        gh(
            [
                "-X",
                "POST",
                f"repos/{repo}/issues/{number}/comments",
                "-f",
                f"body=@{owner} {verb}\n\n"
                + "\n".join(f"- **{p['name']}**: {p['detail']}" for p in problems),
            ]
        )
    elif action == "close":
        number = existing["number"]  # type: ignore[index]
        gh(
            [
                "-X",
                "POST",
                f"repos/{repo}/issues/{number}/comments",
                "-f",
                f"body=Every check passes again at {now.strftime('%Y-%m-%d %H:%M')} UTC. Closing.",
            ]
        )
        gh(
            [
                "-X",
                "PATCH",
                f"repos/{repo}/issues/{number}",
                "-f",
                "state=closed",
                "-f",
                "state_reason=completed",
            ]
        )
    return action


# ---- main --------------------------------------------------------------------------------------------------------------------


def run(
    config: dict,
    now: datetime,
    extras: list[dict],
    dry: bool,
    fetch: Callable[..., Any] | None = None,
) -> tuple[list[dict], str]:
    repo = config["repo"]
    since = (now - timedelta(hours=config.get("window_hours", 26))).strftime("%Y-%m-%dT%H:%M:%SZ")
    checks: list[dict] = []
    try:
        runs = read_runs(repo, since)
    except RuntimeError as exc:
        return [
            check("github: the run list of this repository", False, f"could not be read: {exc}")
        ], "none"
    current = current_workflows(repo)  # a deleted workflow cannot turn green again
    judged = [run for run in runs if not current or run.get("workflow_id") in current]
    checks += evaluate_red(judged, set(config.get("ignore_red", [])))
    checks += evaluate_liveness(runs, config.get("liveness", []), now)
    notes = []
    for rule in config.get("branches", []):
        # a rule with "repo" reads a store in another repository (the private Aether-data) with
        # STORE_READ_TOKEN
        other = rule.get("repo")
        token = os.environ.get("STORE_READ_TOKEN") if other else None
        when = commit_time(other or repo, rule["branch"], rule.get("path"), token)
        item = evaluate_branch(rule, when, now)
        if not item["ok"] and rule.get("self_heal") and not dry:
            item["detail"] += (
                f"; self-heal: {rule['self_heal']} {dispatch(repo, rule['self_heal'])}"
            )
            notes.append(rule["branch"])
        checks.append(item)
    rule = config.get("unrecorded")
    if rule:
        try:
            recorded, skipped = read_ledger_ids(repo, rule["branch"], rule["entries_dir"])
            checks.append(evaluate_unrecorded(rule, runs, recorded, skipped, now))
        except (RuntimeError, ValueError, KeyError) as exc:
            checks.append(
                check(
                    "ledger: every finished worker run is recorded",
                    False,
                    f"the ledger branch could not be read: {exc}",
                )
            )
    checks += evaluate_extra(extras)
    for peer in config.get("peers", []):
        try:
            peer_runs = read_runs(
                peer, (now - timedelta(hours=26)).strftime("%Y-%m-%dT%H:%M:%SZ"), "health-check.yml"
            )
        except RuntimeError as exc:
            peer_runs = (
                [] if "404" in str(exc) else None
            )  # 404: the workflow is not deployed there yet
        checks.append(evaluate_peer(peer, peer_runs, config.get("peer_max_age_min", 240), now))
    return checks, "ok"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default=".github/health-check.json")
    parser.add_argument(
        "--extra", default="", help="JSON list of {name, ok, detail} from earlier steps"
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="print only: no issue is written and nothing is dispatched",
    )
    args = parser.parse_args(argv)
    with open(args.config, encoding="utf-8") as handle:
        config = json.load(handle)
    extras = []
    if args.extra and os.path.exists(args.extra):
        with open(args.extra, encoding="utf-8") as handle:
            extras = json.load(handle)
    now = datetime.now(timezone.utc)
    checks, _ = run(config, now, extras, args.dry_run)
    table = render(config["repo"], checks, now)
    print(table)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(table + "\n")
    problems = [item for item in checks if not item["ok"]]
    try:
        action = sync_issue(
            config["repo"],
            config.get("owner_mention", config["repo"].split("/")[0]),
            problems,
            table,
            now,
            args.dry_run,
        )
    except RuntimeError as exc:
        action = f"issue not written: {exc}"
        print(f"::error::{action}")
    print(f"issue: {action}; {len(problems)} problem(s) of {len(checks)} checks")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
