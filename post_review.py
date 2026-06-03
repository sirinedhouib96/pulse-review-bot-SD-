"""Lit findings.json et poste des commentaires inline sur la PR GitHub.
Quitte avec code 1 si au moins un finding est severity=critical.
"""
import json
import os
import sys
import urllib.request


def post_comment(token: str, repo: str, pr_number: str, commit_sha: str, finding: dict) -> None:
    """Poste un commentaire inline sur la PR."""
    severity_emoji = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(finding["severity"], "⚪")
    body = (
        f"{severity_emoji} **[{finding['severity'].upper()}]** "
        f"`{finding['category']}`\n\n{finding['message']}"
    )

    payload = json.dumps({
        "body": body,
        "commit_id": commit_sha,
        "path": finding["file"],
        "line": finding["line"],
        "side": "RIGHT",
    }).encode()

    url = f"https://api.github.com/repos/{repo}/pulls/{pr_number}/comments"
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            pass
    except urllib.error.HTTPError as e:
        print(f"Warning: impossible de poster le commentaire sur {finding['file']}:{finding['line']} — {e}", file=sys.stderr)


def post_summary(token: str, repo: str, pr_number: str, findings: list) -> None:
    """Poste un commentaire résumé sur la PR."""
    if not findings:
        body = "✅ **AI Review — aucun problème détecté.** La PR est propre."
    else:
        lines = ["## 🤖 AI Review — Rapport de findings\n"]
        for f in findings:
            emoji = {"critical": "🔴", "warning": "🟡", "info": "🔵"}.get(f["severity"], "⚪")
            lines.append(f"- {emoji} `{f['file']}:{f['line']}` **{f['severity']}** ({f['category']}) — {f['message']}")
        body = "\n".join(lines)

    payload = json.dumps({"body": body}).encode()
    url = f"https://api.github.com/repos/{repo}/issues/{pr_number}/comments"
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        method="POST",
    )
    with urllib.request.urlopen(req):
        pass


def main() -> None:
    token = os.environ["GITHUB_TOKEN"]
    repo = os.environ["REPO"]
    pr_number = os.environ["PR_NUMBER"]
    commit_sha = os.environ["COMMIT_SHA"]
    findings_path = os.environ.get("FINDINGS_FILE", "/tmp/findings.json")

    with open(findings_path) as f:
        findings = json.load(f)

    # Poster un commentaire inline pour chaque finding
    for finding in findings:
        post_comment(token, repo, pr_number, commit_sha, finding)

    # Poster le résumé global
    post_summary(token, repo, pr_number, findings)

    # Quitter avec code 1 si au moins un critical → bloque le merge
    has_critical = any(f["severity"] == "critical" for f in findings)
    if has_critical:
        print("❌ AI Review FAILED — finding(s) critical détecté(s).", file=sys.stderr)
        sys.exit(1)
    else:
        print("✅ AI Review PASSED.")


if __name__ == "__main__":
    main()
