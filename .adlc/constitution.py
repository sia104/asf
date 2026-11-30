"""The ASF constitution (specification §15.1).

``CONSTITUTION.md`` at the project root holds numbered, versioned articles. A
project may add articles but may not remove or change one: compared with the
base branch, a missing or edited article is a weakened gate. Rulings must cite
an article that exists.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

CONSTITUTION_FILE = "CONSTITUTION.md"
VERSION_LINE = re.compile(r"^Version: (\d+\.\d+\.\d+)\s*$", re.M)
ARTICLE_HEADING = re.compile(r"^## (A[1-9][0-9]*)\. (\S.*)$")
ARTICLE_ID = re.compile(r"^A[1-9][0-9]*$")


class ConstitutionError(ValueError):
    """The constitution is missing, malformed or weakened."""


@dataclass(frozen=True)
class Constitution:
    version: str
    articles: dict[str, str]  # article ID -> normalized heading and body


def parse_constitution(text: str, source: str = CONSTITUTION_FILE) -> Constitution:
    version = VERSION_LINE.search(text)
    if version is None:
        raise ConstitutionError(f"{source} has no 'Version: X.Y.Z' line")
    articles: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.splitlines():
        heading = ARTICLE_HEADING.match(line)
        if heading:
            article_id = heading.group(1)
            if article_id in articles:
                raise ConstitutionError(f"{source} defines {article_id} twice")
            current = articles[article_id] = [line.rstrip()]
        elif line.startswith("#"):
            current = None
        elif current is not None:
            current.append(line.rstrip())
    if not articles:
        raise ConstitutionError(f"{source} defines no articles")
    normalized = {
        key: "\n".join(" ".join(part.split()) for part in lines if part.strip())
        for key, lines in articles.items()
    }
    return Constitution(version.group(1), normalized)


def load_constitution(project_root: Path) -> Constitution:
    path = project_root / CONSTITUTION_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as error:
        raise ConstitutionError(f"missing {CONSTITUTION_FILE}") from error
    return parse_constitution(text)


def require_article(project_root: Path, article: str | None) -> str:
    """Return ``article`` if it names an existing article; raise otherwise."""
    if not article or not ARTICLE_ID.fullmatch(article.strip()):
        raise ConstitutionError(
            "a ruling must cite a constitution article by ID (for example A4)"
        )
    article = article.strip()
    if article not in load_constitution(project_root).articles:
        raise ConstitutionError(f"{CONSTITUTION_FILE} has no article {article}")
    return article


def constitution_weakening(project_root: Path, refs: list[str]) -> list[str]:
    """Describe every article of a base ref that is removed or changed."""
    try:
        current = load_constitution(project_root)
    except ConstitutionError as error:
        return [str(error)]
    findings: list[str] = []
    for ref in refs:
        shown = subprocess.run(
            ("git", "show", f"{ref}:{CONSTITUTION_FILE}"),
            cwd=project_root,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        if shown.returncode != 0:
            continue  # the base has no constitution yet: this change adds it
        try:
            base = parse_constitution(shown.stdout, f"{ref}:{CONSTITUTION_FILE}")
        except ConstitutionError as error:
            findings.append(str(error))
            continue
        for article_id, body in base.articles.items():
            if article_id not in current.articles:
                findings.append(f"article {article_id} of {ref} was removed")
            elif current.articles[article_id] != body:
                findings.append(f"article {article_id} of {ref} was changed")
    return findings
