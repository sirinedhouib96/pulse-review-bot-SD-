"""Revue de diff de PR — retourne un tableau JSON de findings.
Fonctionne en local (claude CLI) et en CI (ANTHROPIC_API_KEY).
"""
import json
import os
import subprocess
import sys
import tempfile

PROMPT = """Tu es un agent de revue de code expert. Analyse le diff de PR ci-dessous sur trois axes :

1. REVUE : bugs, régressions, tests supprimés ou affaiblis pour faire passer la CI
2. SECURITE : secret/token en dur, injection SQL, bypass d'authentification
3. CHANGELOG : comportement public modifié sans entrée sous ## [Unreleased] dans CHANGELOG.md

Réponds UNIQUEMENT par un tableau JSON, zéro texte avant ou après.
Tableau vide [] si la PR est propre.

Format de chaque finding :
{"file": "chemin/fichier.py", "line": 42, "severity": "critical|warning|info", "category": "review|security|changelog", "message": "description concise"}

Règles strictes :
- Ne signale que ce qui est CLAIREMENT visible dans le diff
- Ne sur-interprète pas : si rien de suspect, retourne []
- severity=critical pour : secret en dur, injection SQL, test supprimé/affaibli
- severity=warning pour : print de debug oublié
- severity=info pour : suggestions mineures
- IGNORE totalement : BOM UTF-8, encodage de caractères, absence de newline en fin de fichier, problèmes CRLF/LF
- IGNORE les findings changelog sur les nouveaux modules/fonctions ajoutés proprement avec tests

Diff a analyser :
"""


def call_via_sdk(prompt: str) -> str:
    """Appelle Claude via le SDK Anthropic (mode CI)."""
    import anthropic
    api_key = os.environ["ANTHROPIC_API_KEY"]
    client = anthropic.Anthropic(api_key=api_key)
    message = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )
    return message.content[0].text.strip()


def call_via_cli(prompt: str) -> str:
    """Appelle Claude via le CLI local (mode dev)."""
    cli = r"C:\Users\SDHOUIB\AppData\Roaming\npm\claude.cmd"
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(prompt)
        tmp_path = f.name
    try:
        result = subprocess.run(
            [cli, "-p", f"@{tmp_path}", "--output-format", "text"],
            capture_output=True, text=True,
        )
        return result.stdout.strip()
    finally:
        os.unlink(tmp_path)


def extract_json(raw: str) -> str:
    """Extrait le JSON même si Claude a ajouté des backticks markdown."""
    if raw.startswith("```"):
        lines = [l for l in raw.splitlines() if not l.startswith("```")]
        raw = "\n".join(lines).strip()
    if not raw.startswith("["):
        start = raw.find("[")
        end = raw.rfind("]") + 1
        if start != -1 and end > start:
            raw = raw[start:end]
        else:
            return "[]"
    return raw


def main() -> None:
    diff = sys.stdin.read().strip()
    if not diff:
        print("[]")
        return

    full_prompt = PROMPT + diff

    # Mode CI si ANTHROPIC_API_KEY est définie, sinon CLI local
    if os.environ.get("ANTHROPIC_API_KEY"):
        raw = call_via_sdk(full_prompt)
    else:
        raw = call_via_cli(full_prompt)

    raw = extract_json(raw)

    try:
        findings = json.loads(raw)
        print(json.dumps(findings, ensure_ascii=False))
    except json.JSONDecodeError:
        print("[]")


if __name__ == "__main__":
    main()
