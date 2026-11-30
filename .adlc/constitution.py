"""The ASF constitution (specification §15.1).

``CONSTITUTION.md`` at the project root holds numbered, versioned articles. A
project may add articles but may not remove or change one: compared with the
base branch, a missing or edited article is a weakened gate. Rulings must cite
an article that exists.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

CONSTITUTION_FILE = "CONSTITUTION.md"
VERSION_LINE = re.compile(r"^Version: (\d+\.\d+\.\d+)\s*$", re.M)
ARTICLE_HEADING = re.compile(r"^## (A[1-9][0-9]*)\. (\S.*)$")
ARTICLE_ID = re.compile(r"^A[1-9][0-9]*$")
# Raw HTML and code fences can hide text from a reader while the parser still
# sees it, so the constitution is plain Markdown only.
HIDING_CONSTRUCTS = re.compile(r"<[A-Za-z/!?]|^\s*(?:```|~~~)")
REGULAR_MODES = (b"100644", b"100755")


class ConstitutionError(ValueError):
    """The constitution is missing, malformed or weakened."""


@dataclass(frozen=True)
class Constitution:
    version: str
    articles: dict[str, str]  # article ID -> normalized heading and body


def parse_constitution(text: str, source: str = CONSTITUTION_FILE) -> Constitution:
    for number, line in enumerate(text.splitlines(), start=1):
        if HIDING_CONSTRUCTS.search(line):
            raise ConstitutionError(
                f"{source} line {number}: raw HTML (including comments) and code "
                "fences are not allowed (they can hide articles)"
            )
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


def _decode(data: bytes, source: str) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ConstitutionError(f"{source} is not valid UTF-8") from error


def load_constitution(project_root: Path) -> Constitution:
    path = project_root / CONSTITUTION_FILE
    if path.is_symlink():
        raise ConstitutionError(f"{CONSTITUTION_FILE} must be a regular file")
    try:
        data = path.read_bytes()
    except FileNotFoundError as error:
        raise ConstitutionError(f"missing {CONSTITUTION_FILE}") from error
    except OSError as error:
        raise ConstitutionError(f"cannot read {CONSTITUTION_FILE}") from error
    return parse_constitution(_decode(data, CONSTITUTION_FILE))


def _git(project_root: Path, *arguments: str) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ("git", *arguments),
        cwd=project_root,
        capture_output=True,
        timeout=30,
        check=False,
    )


def _blob(project_root: Path, mode: bytes, blob: bytes, source: str) -> Constitution:
    if mode not in REGULAR_MODES:
        raise ConstitutionError(f"{source} is not a regular file")
    content = _git(project_root, "cat-file", "blob", blob.decode("ascii"))
    if content.returncode != 0:
        raise ConstitutionError(f"cannot read {source}")
    return parse_constitution(_decode(content.stdout, source), source)


def tree_constitution(project_root: Path, ref: str) -> Constitution | None:
    """The constitution committed at ``ref``; ``None`` only if provably absent."""
    listing = _git(project_root, "ls-tree", "-z", ref, "--", CONSTITUTION_FILE)
    if listing.returncode != 0:
        raise ConstitutionError(f"cannot read the tree of {ref}")
    if not listing.stdout:
        return None
    mode, kind, blob = listing.stdout.split(b"\t", 1)[0].split(b" ")
    if kind != b"blob":
        raise ConstitutionError(f"{ref}:{CONSTITUTION_FILE} is not a regular file")
    return _blob(project_root, mode, blob, f"{ref}:{CONSTITUTION_FILE}")


def index_constitution(project_root: Path) -> Constitution | None:
    """The staged constitution; ``None`` only if it is not in the index."""
    listing = _git(project_root, "ls-files", "-s", "-z", "--", CONSTITUTION_FILE)
    if listing.returncode != 0:
        raise ConstitutionError("cannot read the index")
    entries = [item for item in listing.stdout.split(b"\0") if item]
    if not entries:
        return None
    if len(entries) != 1:
        raise ConstitutionError(f"{CONSTITUTION_FILE} has unresolved index entries")
    mode, blob, _stage = entries[0].split(b"\t", 1)[0].split(b" ")
    return _blob(project_root, mode, blob, f"the staged {CONSTITUTION_FILE}")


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
    """Describe every base article removed or changed in the candidate.

    The candidate is the working tree, the index and the commit at ``HEAD``: a
    commit that weakens an article fails even if the working copy restores it.
    """
    findings: list[str] = []
    candidates: dict[str, Constitution | None] = {}
    readers: list[tuple[str, Callable[[], Constitution | None]]] = [
        ("working tree", lambda: load_constitution(project_root)),
        ("index", lambda: index_constitution(project_root)),
    ]
    if _git(project_root, "rev-parse", "--verify", "--quiet", "HEAD").returncode == 0:
        readers.append(("HEAD commit", lambda: tree_constitution(project_root, "HEAD")))
    for label, reader in readers:
        try:
            candidates[label] = reader()
        except ConstitutionError as error:
            findings.append(str(error))
    if findings:
        return findings
    for ref in refs:
        try:
            base = tree_constitution(project_root, ref)
        except ConstitutionError as error:
            findings.append(str(error))
            continue
        if base is None:
            continue  # the base has no constitution yet: this change adds it
        for label, candidate in candidates.items():
            if candidate is None:
                findings.append(
                    f"the {label} has no {CONSTITUTION_FILE} but {ref} does"
                )
                continue
            for article_id, body in base.articles.items():
                if article_id not in candidate.articles:
                    findings.append(
                        f"article {article_id} of {ref} was removed in the {label}"
                    )
                elif candidate.articles[article_id] != body:
                    findings.append(
                        f"article {article_id} of {ref} was changed in the {label}"
                    )
    return findings
