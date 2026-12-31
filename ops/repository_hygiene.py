#!/usr/bin/env python3
"""Repository hygiene audit for the Aether repositories.

Measures only quantities available to automation:
- GitHub repository size (API size field, KiB; Git storage estimate)
- tracked source-tree blob bytes at the default branch
- locally generated compressed source archive estimate (when git is available)
- non-default branches and their associated pull-request state

Only stale Dependabot branches whose associated PR is closed and merged are
eligible for deletion. GitHub-managed refs/pull/* are not ordinary branches
and are deliberately never touched.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.github.com"
# Owner, 2026-12-31: at most this much each, 3 GiB for all six together.
LIMIT_KIB = {
    "ecooorg/Aether": 100 * 1024,
    "ecooorg/Aether_Lab": 500 * 1024,
    "ecooorg/Aether_Train": 1024 * 1024,
    "ecooorg/Aether_Genesis": 50 * 1024,
    "ecooorg/Aether_Reverse": 50 * 1024,
    "ecooorg/Aether-data": 1024 * 1024,  # same limit as ops/store.py DATA_LIMIT_BYTES
}
TOTAL_LIMIT_KIB = 3 * 1024 * 1024
REPOSITORIES = tuple(LIMIT_KIB)
# The cross-repository hygiene audit includes private Aether-data. Prefer its
# dedicated read token when present; a same-repo GITHUB_TOKEN cannot inspect it.
TOKEN = (
    os.environ.get("ECOOORG_DATA_TOKEN")
    or os.environ.get("REPOSITORY_HYGIENE_TOKEN")
    or os.environ.get("GITHUB_TOKEN", "")
)


def api(path: str, method: str = "GET") -> object:
    headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(API + path, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as response:
            body = response.read()
            return json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        if exc.code == 404 and method == "GET":
            return None
        raise


def archive_bytes(repo: str, branch: str) -> int:
    """Return the actual compressed GitHub source archive size in bytes."""
    encoded_branch = urllib.parse.quote(branch, safe="")
    url = f"{API}/repos/{repo}/zipball/{encoded_branch}"
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    if TOKEN:
        request.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(request, timeout=120) as response:
        total = 0
        while chunk := response.read(1024 * 1024):
            total += len(chunk)
        return total


def tree_bytes(repo: str, branch: str) -> tuple[int, int]:
    encoded = urllib.parse.quote(branch, safe="")
    tree = api(f"/repos/{repo}/git/trees/{encoded}?recursive=1")
    if not isinstance(tree, dict):
        return 0, 0
    entries = tree.get("tree", [])
    total = sum(int(item.get("size", 0)) for item in entries if item.get("type") == "blob")
    return total, len(entries)


def branch_pr_state(repo: str, branch: str) -> list[dict]:
    query = urllib.parse.urlencode({"state": "all", "head": f"{repo.split('/')[0]}:{branch}", "per_page": 100})
    prs = api(f"/repos/{repo}/pulls?{query}")
    return prs if isinstance(prs, list) else []


def audit(repo: str, prune: bool) -> dict:
    meta = api(f"/repos/{repo}")
    if not isinstance(meta, dict):
        return {"repository": repo, "error": "repository metadata unavailable"}
    branch = meta["default_branch"]
    tree_size, tree_entries = tree_bytes(repo, branch)
    archive_size = archive_bytes(repo, branch)
    branches = api(f"/repos/{repo}/branches?per_page=100")
    branch_report = []
    for item in branches if isinstance(branches, list) else []:
        name = item["name"]
        if name == branch:
            continue
        prs = branch_pr_state(repo, name) if name.startswith("dependabot/") else []
        merged_closed = bool(prs) and all(p.get("state") == "closed" and p.get("merged_at") for p in prs)
        deleted = False
        reason = "retained: not a merged, closed Dependabot branch"
        if name.startswith("dependabot/") and merged_closed and prune:
            if repo == os.environ.get("GITHUB_REPOSITORY"):
                ref = urllib.parse.quote(name, safe="/")
                api(f"/repos/{repo}/git/refs/heads/{ref}", method="DELETE")
                deleted = True
                reason = "deleted: all associated PRs are closed and merged"
            else:
                reason = "eligible, but cross-repository deletion requires REPOSITORY_HYGIENE_TOKEN with contents:write"
        elif name.startswith("dependabot/") and merged_closed:
            reason = "eligible for deletion; audit-only mode"
        branch_report.append({"name": name, "deleted": deleted, "reason": reason})
    size_kib = int(meta.get("size", 0))
    return {
        "repository": repo,
        "default_branch": branch,
        "github_size_kib": size_kib,
        "github_limit_kib": LIMIT_KIB[repo],
        "github_size_within_limit": size_kib <= LIMIT_KIB[repo],
        "github_zip_bytes": archive_size,
        "github_zip_mib": round(archive_size / (1024 * 1024), 3),
        "github_zip_limit_mib": LIMIT_KIB[repo] / 1024,
        "github_zip_within_limit": archive_size <= LIMIT_KIB[repo] * 1024,
        "default_branch_tree_bytes": tree_size,
        "default_branch_tree_files_and_dirs": tree_entries,
        "branches": branch_report,
        "github_size_note": "API size is a Git-storage estimate, not a downloadable ZIP size.",
        "archive_note": (
            "Measured by downloading the same GitHub-generated ZIP archive used by the "
            "repository Download ZIP action."
        ),
    }


def main() -> int:
    prune = os.environ.get("PRUNE_MERGED_DEPENDABOT_BRANCHES") == "true"
    report = {"mode": "prune" if prune else "audit", "repositories": [audit(repo, prune) for repo in REPOSITORIES]}
    total = sum(item.get("github_size_kib", 0) for item in report["repositories"])
    report["total"] = {"github_size_kib": total, "limit_kib": TOTAL_LIMIT_KIB, "within_limit": total <= TOTAL_LIMIT_KIB}
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if any("error" in item for item in report["repositories"]) else 0


if __name__ == "__main__":
    raise SystemExit(main())
