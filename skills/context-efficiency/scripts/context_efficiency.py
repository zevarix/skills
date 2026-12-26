#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = [
#   "tiktoken>=0.7.0",
# ]
# ///
"""Context Efficiency Measurement, Discovery, Audit, and Comparison CLI.

Measures exact static repository and Agent Skill instruction-context tokens
using tiktoken (default encoding: o200k_base) on raw UTF-8 file contents.

All operations are read-only on scanned repositories. Static instruction-token
measurements exclude model reasoning tokens, tool outputs, prompt-cache
behavior, and provider billing telemetry.
"""

from __future__ import annotations

import argparse
import csv
import fnmatch
import hashlib
import io
import json
import os
import platform
import re
import statistics
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_TOKENIZER = "tiktoken"
DEFAULT_ENCODING = "o200k_base"
VALID_TOKENIZERS = ("tiktoken", "whitespace", "utf8-bytes")
VALID_FORMATS = ("summary", "json", "markdown", "csv")

EXIT_OK = 0
EXIT_RUNTIME_ERROR = 1
EXIT_USAGE_ERROR = 2

CANONICAL_TRACEABILITY_STATUSES = (
    "Preserved",
    "Consolidated",
    "Relocated with verified discovery path",
    "Explicitly superseded",
    "Intentionally retired with authorization",
    "Unresolved",
)
SENSITIVE_REQUIREMENT_CATEGORIES = frozenset(
    {"safety", "security", "approval", "authority", "destructive_ops", "privacy"}
)

EXCLUDED_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        ".venv",
        "venv",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
        ".next",
        ".nuxt",
        "target",
        ".terraform",
    }
)

SECRET_SUFFIXES = frozenset(
    {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore", ".kdbx"}
)
SECRET_DOTFILE_STEMS = frozenset({"env", "npmrc", "pypirc", "netrc", "htpasswd"})
SECRET_PLAIN_NAMES = frozenset({"token.json", "auth.json"})
SECRET_KEY_PREFIXES = ("id_rsa", "id_ed25519", "id_ecdsa", "id_dsa")

DOC_LINK_SUFFIXES = frozenset(
    {".md", ".markdown", ".mdc", ".txt", ".json", ".yaml", ".yml", ".in"}
)

STATIC_DISCLAIMER = (
    "Measured figures cover exact static repository governance and skill instruction "
    "tokens only (modeled static context). They do NOT measure or predict model "
    "reasoning tokens, tool outputs, prompt-cache hit rates, subscription usage, "
    "or provider billing."
)

PROJECTION_DISCLAIMER = (
    "Illustrative static instruction-token projection only, computed by "
    "multiplying modeled per-task static governance token delta by fresh-task "
    "count. Does NOT represent or predict model reasoning tokens, tool outputs, "
    "prompt-cache hit rates, or provider billing."
)


def _unit_info(tok: dict[str, Any]) -> dict[str, str]:
    """Return consistent terminology labels for exact vs approximate measurement modes."""
    name = str(tok.get("name", DEFAULT_TOKENIZER))
    kind = str(tok.get("count_kind", ""))
    if kind == "whitespace_units" or name == "whitespace":
        return {
            "count_kind": "whitespace_units",
            "unit": "whitespace_units",
            "short": "units",
            "plural": "whitespace units",
            "col_header": "Whitespace units",
            "display": "Measured whitespace units (approximate; not exact tokens)",
            "audit_heading": "Measured Whitespace Units (Approximate; Not Exact Tokens)",
            "projection_heading": "Illustrative Static Whitespace-Unit Projections (Approximate; Not Exact Tokens)",
        }
    if kind == "utf8_bytes" or name == "utf8-bytes":
        return {
            "count_kind": "utf8_bytes",
            "unit": "bytes",
            "short": "bytes",
            "plural": "UTF-8 bytes",
            "col_header": "UTF-8 bytes",
            "display": "Measured UTF-8 bytes (approximate; not exact tokens)",
            "audit_heading": "Measured UTF-8 Bytes (Approximate; Not Exact Tokens)",
            "projection_heading": "Illustrative Static UTF-8-Byte Projections (Approximate; Not Exact Tokens)",
        }
    ver = str(tok.get("version", "unknown"))
    enc = str(tok.get("encoding", DEFAULT_ENCODING))
    return {
        "count_kind": "exact_tokens",
        "unit": "tokens",
        "short": "tok",
        "plural": "tokens",
        "col_header": "Tokens",
        "display": f"Exact tokens ({name} {ver}, {enc})",
        "audit_heading": "Exact Token Counts",
        "projection_heading": "Illustrative Static Instruction-Token Projections",
    }


def static_disclaimer(tok: dict[str, Any]) -> str:
    """Return unit-accurate static measurement disclaimer."""
    u = _unit_info(tok)
    if u["count_kind"] == "exact_tokens":
        return STATIC_DISCLAIMER
    return (
        f"Measured figures cover static repository governance and skill instruction "
        f"{u['plural']} only (approximate; not exact tokens; modeled static context). "
        f"They do NOT measure exact BPE tokens, model reasoning tokens, tool outputs, "
        f"prompt-cache hit rates, subscription usage, or provider billing."
    )


def projection_disclaimer(tok: dict[str, Any]) -> str:
    """Return unit-accurate illustrative projection disclaimer."""
    u = _unit_info(tok)
    if u["count_kind"] == "exact_tokens":
        return PROJECTION_DISCLAIMER
    return (
        f"Illustrative static {u['plural']} projection only (approximate; not exact tokens), "
        f"computed by multiplying modeled per-task static governance {u['plural']} delta by "
        f"fresh-task count. Does NOT represent or predict exact BPE tokens, model reasoning "
        f"tokens, tool outputs, prompt-cache hit rates, or provider billing."
    )

_GIT_REF_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9._/@^~-]*$")
_WINDOWS_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")
_EXTERNAL_SCHEME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*:")
_MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
_MANDATORY_PHRASE_RE = re.compile(
    r"\b(must\s+read|always\s+read|read\s+first|required\s+reading|"
    r"mandatory\s+read|before\s+starting|before\s+making\s+any)\b",
    re.IGNORECASE,
)
_BACKTICK_PATH_RE = re.compile(r"`([A-Za-z0-9_./-]+\.(?:md|markdown|mdc|txt|json|yaml|yml))`")


class ContextEfficiencyError(Exception):
    """Base error with explicit CLI exit code."""

    exit_code: int = EXIT_RUNTIME_ERROR


class ConfigError(ContextEfficiencyError):
    """Invalid configuration, CLI usage, manifest, or tokenizer setup."""

    exit_code: int = EXIT_USAGE_ERROR


class ScopeBoundaryError(ContextEfficiencyError):
    """Path traversal, symlink escape, or restricted secret file access."""

    exit_code: int = EXIT_USAGE_ERROR


@dataclass(frozen=True)
class Tokenizer:
    """Wrapper around exact tiktoken or explicitly labeled approximate tokenizers."""

    name: str
    version: str
    encoding: str
    exact: bool
    approximate: bool
    count_kind: str
    unit: str
    unit_short: str
    display_label: str
    terminology_note: str
    note: str
    _counter: Any

    def count(self, text: str) -> int:
        if not text:
            return 0
        return int(self._counter(text))

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "encoding": self.encoding,
            "exact": self.exact,
            "approximate": self.approximate,
            "count_kind": self.count_kind,
            "unit": self.unit,
            "unit_short": self.unit_short,
            "display_label": self.display_label,
            "terminology_note": self.terminology_note,
            "note": self.note,
        }


def load_tokenizer(
    tokenizer_name: str = DEFAULT_TOKENIZER,
    encoding_name: str = DEFAULT_ENCODING,
) -> Tokenizer:
    """Load requested tokenizer without attempting network calls or installs."""
    if tokenizer_name not in VALID_TOKENIZERS:
        raise ConfigError(
            f"Unsupported tokenizer '{tokenizer_name}'. "
            f"Choose one of: {', '.join(VALID_TOKENIZERS)}."
        )

    if tokenizer_name == "whitespace":
        return Tokenizer(
            name="whitespace",
            version="builtin",
            encoding="whitespace",
            exact=False,
            approximate=True,
            count_kind="whitespace_units",
            unit="whitespace_units",
            unit_short="units",
            display_label="Measured whitespace units (approximate; not exact tokens)",
            terminology_note=(
                "Counts are measured whitespace-delimited units (approximate; not exact tokens). "
                "Numeric JSON fields retain legacy *_tokens keys for schema compatibility; "
                "do not present these values as exact tokens or compare them with tiktoken counts."
            ),
            note=(
                "Measured whitespace units (approximate; not exact tokens). "
                "Not comparable with exact tiktoken counts."
            ),
            _counter=lambda text: len(text.split()),
        )

    if tokenizer_name == "utf8-bytes":
        return Tokenizer(
            name="utf8-bytes",
            version="builtin",
            encoding="utf8-bytes",
            exact=False,
            approximate=True,
            count_kind="utf8_bytes",
            unit="bytes",
            unit_short="bytes",
            display_label="Measured UTF-8 bytes (approximate; not exact tokens)",
            terminology_note=(
                "Counts are measured UTF-8 bytes (approximate; not exact tokens). "
                "Numeric JSON fields retain legacy *_tokens keys for schema compatibility; "
                "do not present these values as exact tokens or compare them with tiktoken counts."
            ),
            note=(
                "Measured UTF-8 bytes (approximate; not exact tokens). "
                "Not comparable with exact tiktoken counts."
            ),
            _counter=lambda text: len(text.encode("utf-8")),
        )

    if not encoding_name or not encoding_name.strip():
        raise ConfigError("Encoding name must be non-empty when using --tokenizer tiktoken.")

    try:
        import tiktoken  # type: ignore[import-not-found]
    except ImportError as exc:
        raise ConfigError(
            "Required dependency 'tiktoken' is not installed in this Python environment.\n"
            "Setup options (this script never downloads or installs packages automatically):\n"
            "  1. Run with uv:   uv run --with tiktoken python skills/context-efficiency/scripts/context_efficiency.py ...\n"
            "  2. Local venv:    python3 -m venv .venv && .venv/bin/pip install 'tiktoken>=0.7.0'\n"
            "  3. Offline cache: pre-populate TIKTOKEN_CACHE_DIR with the encoding vocabulary file.\n"
            "  4. Approximate fallback (explicitly non-tiktoken): pass --tokenizer whitespace or --tokenizer utf8-bytes."
        ) from exc

    try:
        enc = tiktoken.get_encoding(encoding_name)
    except (ValueError, KeyError) as exc:
        known = sorted(getattr(tiktoken, "list_encoding_names", lambda: [])())
        known_str = ", ".join(known) if known else "o200k_base, cl100k_base, p50k_base, r50k_base"
        raise ConfigError(
            f"Unsupported tiktoken encoding '{encoding_name}'. Supported encodings: {known_str}."
        ) from exc
    except Exception as exc:
        raise ConfigError(
            f"Failed to load tiktoken encoding '{encoding_name}': {exc}. "
            "If running offline, ensure TIKTOKEN_CACHE_DIR contains the cached BPE vocabulary "
            "or explicitly use --tokenizer whitespace / utf8-bytes."
        ) from exc

    version = str(getattr(tiktoken, "__version__", "unknown"))
    return Tokenizer(
        name="tiktoken",
        version=version,
        encoding=encoding_name,
        exact=True,
        approximate=False,
        count_kind="exact_tokens",
        unit="tokens",
        unit_short="tok",
        display_label=f"Exact tokens (tiktoken {version}, {encoding_name})",
        terminology_note=(
            f"Counts are exact BPE tokens via tiktoken {version} ({encoding_name}) on raw UTF-8 text; "
            "scenario totals represent modeled static instruction context, not observed runtime consumption."
        ),
        note=(
            f"Exact BPE token counts via tiktoken {version} ({encoding_name}) "
            "on raw UTF-8 text with disallowed_special=()."
        ),
        _counter=lambda text: len(enc.encode(text, disallowed_special=())),
    )


def split_spec_preserving_windows_drives(spec: str) -> list[str]:
    """Split colon-delimited specs without splitting Windows drive letters (e.g., C:\\path or C:/path)."""
    parts: list[str] = []
    cur: list[str] = []
    i = 0
    n = len(spec)
    while i < n:
        ch = spec[i]
        if ch == ":":
            if (
                len(cur) == 1
                and cur[0].isalpha()
                and i + 1 < n
                and spec[i + 1] in ("/", "\\")
            ):
                cur.append(ch)
            else:
                parts.append("".join(cur))
                cur = []
        else:
            cur.append(ch)
        i += 1
    parts.append("".join(cur))
    return parts


def _percent_decode(text: str) -> str:
    """Decode percent-encoded UTF-8 sequences without importing urllib."""
    if "%" not in text:
        return text

    def _replace_run(match: re.Match[str]) -> str:
        hex_pairs = re.findall(r"%([0-9A-Fa-f]{2})", match.group(0))
        raw = bytes(int(h, 16) for h in hex_pairs)
        return raw.decode("utf-8", errors="replace")

    return re.sub(r"(?:%[0-9A-Fa-f]{2})+", _replace_run, text)


def validate_git_ref(ref: str) -> str:
    """Validate a Git ref before passing it to read-only git subcommands."""
    cleaned = ref.strip()
    if not cleaned:
        raise ConfigError("Git ref must be non-empty.")
    if len(cleaned) > 256:
        raise ConfigError("Git ref exceeds maximum allowed length (256).")
    if cleaned.startswith("-"):
        raise ConfigError(f"Invalid Git ref '{ref}': refs starting with '-' are rejected.")
    if ".." in cleaned or "@{" in cleaned or "//" in cleaned or "\x00" in cleaned:
        raise ConfigError(f"Invalid Git ref '{ref}': unsafe ref syntax rejected.")
    if not _GIT_REF_RE.fullmatch(cleaned):
        raise ConfigError(f"Invalid Git ref '{ref}': contains disallowed characters.")
    return cleaned


def normalize_rel_path(rel_path: str) -> str:
    """Normalize a repository-relative POSIX path and reject traversal or absolute paths."""
    raw = rel_path.strip()
    if not raw or "\x00" in raw:
        raise ScopeBoundaryError(f"Invalid relative path: {rel_path!r}")
    if _WINDOWS_DRIVE_RE.match(raw):
        raise ScopeBoundaryError(f"Absolute Windows path rejected as repo-relative path: {rel_path!r}")
    posix = raw.replace("\\", "/")
    if posix.startswith("/"):
        raise ScopeBoundaryError(f"Absolute path rejected as repo-relative path: {rel_path!r}")
    parts: list[str] = []
    for part in posix.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            raise ScopeBoundaryError(f"Path traversal ('..') rejected: {rel_path!r}")
        parts.append(part)
    if not parts:
        raise ScopeBoundaryError(f"Path resolves to empty relative path: {rel_path!r}")
    return "/".join(parts)


def is_excluded_dir_name(dirname: str) -> bool:
    return dirname in EXCLUDED_DIRS


def is_secret_path(rel_posix_path: str) -> bool:
    """Return True if a path matches default excluded secret/credential patterns."""
    parts = [p for p in rel_posix_path.replace("\\", "/").split("/") if p]
    if not parts:
        return False
    name = parts[-1].lower()
    if name in SECRET_PLAIN_NAMES:
        return True
    if name.startswith("."):
        dot_stem = name[1:]
        if dot_stem in SECRET_DOTFILE_STEMS or dot_stem.startswith("env."):
            return True
    for suffix in SECRET_SUFFIXES:
        if name.endswith(suffix):
            return True
    for prefix in SECRET_KEY_PREFIXES:
        if name == prefix or name.startswith(prefix + "."):
            return True
    if "credentials" in name or "secret" in name:
        return True
    return False


def detect_line_endings(raw: bytes) -> str:
    """Detect line-ending convention transparently without mutating content."""
    crlf = raw.count(b"\r\n")
    lf_only = raw.count(b"\n") - crlf
    if crlf > 0 and lf_only > 0:
        return "mixed"
    if crlf > 0:
        return "crlf"
    if lf_only > 0:
        return "lf"
    return "none"


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def compute_corpus_content_hash(file_entries: dict[str, dict[str, Any]]) -> str:
    """Deterministic SHA-256 over sorted relative paths and raw file hashes."""
    h = hashlib.sha256()
    for rel in sorted(file_entries):
        entry = file_entries[rel]
        h.update(rel.encode("utf-8"))
        h.update(b"\x00")
        h.update(entry["sha256"].encode("ascii"))
        h.update(b"\n")
    return h.hexdigest()


def run_git_readonly(repo_root: Path, subcommand: str, args: list[str]) -> bytes:
    """Execute strictly read-only git subcommands (rev-parse, show, ls-tree) with shell=False."""
    if subcommand not in ("rev-parse", "show", "ls-tree"):
        raise ConfigError(f"Disallowed git subcommand: {subcommand}")
    cmd = ["git", "-c", "core.quotepath=false", "-C", str(repo_root), subcommand, *args]
    try:
        proc = subprocess.run(cmd, shell=False, capture_output=True, check=False)
    except FileNotFoundError as exc:
        raise ContextEfficiencyError("Git executable not found in PATH.") from exc
    if proc.returncode != 0:
        stderr = proc.stderr.decode("utf-8", errors="replace").strip()
        raise ContextEfficiencyError(
            f"Git command failed ({subcommand}): {stderr or f'exit code {proc.returncode}'}"
        )
    return proc.stdout


@dataclass(frozen=True)
class GitScope:
    """Validated Git repository and optional subdirectory scope for a revision."""

    repo_root: Path
    subdir_prefix: str
    git_ref: str
    commit_sha: str

    @property
    def target_path(self) -> Path:
        if not self.subdir_prefix:
            return self.repo_root
        return self.repo_root.joinpath(*self.subdir_prefix.split("/"))

    def to_repo_rel_path(self, rel_posix: str) -> str:
        norm = normalize_rel_path(rel_posix)
        if not self.subdir_prefix:
            return norm
        joined = f"{self.subdir_prefix}/{norm}"
        if not joined.startswith(f"{self.subdir_prefix}/") or ".." in joined.split("/"):
            raise ScopeBoundaryError(
                f"Path escapes authorized subdirectory '{self.subdir_prefix}': {rel_posix!r}"
            )
        return joined


def derive_git_subdir_prefix(target_resolved: Path, repo_toplevel_resolved: Path) -> str:
    """Derive exact POSIX subdirectory prefix relative to repo_toplevel_resolved."""
    try:
        rel = target_resolved.relative_to(repo_toplevel_resolved)
    except ValueError as exc:
        raise ScopeBoundaryError(
            f"Target path '{target_resolved}' is outside Git repository root '{repo_toplevel_resolved}'."
        ) from exc
    posix = rel.as_posix()
    if posix in ("", "."):
        return ""
    return normalize_rel_path(posix)


def _resolve_existing_ancestor(path: Path) -> tuple[Path, Path, bool]:
    """Resolve target path even if the leaf does not exist in the current worktree.

    Returns (resolved_target, existing_ancestor_dir, target_exists).
    """
    expanded = path.expanduser()
    if expanded.exists():
        resolved = expanded.resolve()
        anc = resolved if resolved.is_dir() else resolved.parent
        return (resolved, anc, True)

    abs_path = Path(os.path.abspath(str(expanded)))
    tail_parts: list[str] = []
    cur = abs_path
    while not cur.exists():
        if cur.parent == cur:
            raise ConfigError(f"Target path not found: {path}")
        tail_parts.append(cur.name)
        cur = cur.parent
    anc_resolved = cur.resolve()
    if not anc_resolved.is_dir():
        raise ConfigError(f"Parent of target path is not a directory: {path}")
    resolved_target = anc_resolved.joinpath(*reversed(tail_parts))
    return (resolved_target, anc_resolved, False)


def resolve_git_scope(
    target: Path,
    git_ref: str,
    *,
    require_tree: bool = True,
) -> GitScope:
    """Resolve Git repo root, exact subdirectory prefix, and verified commit for target + git_ref."""
    safe_ref = validate_git_ref(git_ref)
    resolved_target, anc_dir, target_exists = _resolve_existing_ancestor(target)
    if require_tree and target_exists and not resolved_target.is_dir():
        raise ConfigError(f"Target root is not a directory: {target}")

    try:
        top_raw = run_git_readonly(anc_dir, "rev-parse", ["--show-toplevel"]).decode(
            "utf-8", errors="replace"
        ).strip()
    except ContextEfficiencyError as exc:
        if not target_exists:
            raise ConfigError(
                f"Target directory not found and not inside a Git repository: {target}"
            ) from exc
        raise ConfigError(
            f"Target '{target}' is not inside a Git repository (required for --git-ref '{safe_ref}')."
        ) from exc

    repo_toplevel = Path(top_raw).resolve()
    subdir_prefix = derive_git_subdir_prefix(resolved_target, repo_toplevel)

    commit_sha = run_git_readonly(
        repo_toplevel, "rev-parse", ["--verify", f"{safe_ref}^{{commit}}"]
    ).decode("utf-8", errors="replace").strip()

    if require_tree and subdir_prefix:
        ls_raw = run_git_readonly(
            repo_toplevel,
            "ls-tree",
            ["-d", "-z", safe_ref, "--", subdir_prefix],
        )
        entries = _parse_ls_tree_z(ls_raw)
        if not entries or entries[0][1] != "tree":
            raise ContextEfficiencyError(
                f"Directory '{subdir_prefix}' does not exist in Git revision '{safe_ref}' "
                f"(commit {commit_sha[:12]}). It may have been renamed, deleted, or not yet created in that revision."
            )

    return GitScope(
        repo_root=repo_toplevel,
        subdir_prefix=subdir_prefix,
        git_ref=safe_ref,
        commit_sha=commit_sha,
    )


def resolve_source_state(
    root: Path,
    git_ref: str | None,
    *,
    git_scope: GitScope | None = None,
) -> dict[str, Any]:
    """Resolve provenance metadata for a directory or immutable Git ref."""
    if git_ref is not None or git_scope is not None:
        scope = git_scope or resolve_git_scope(root, git_ref or "")
        return {
            "read_source": "git_ref",
            "git_ref": scope.git_ref,
            "commit_sha": scope.commit_sha,
            "git_repo_root": str(scope.repo_root),
            "git_subdir": scope.subdir_prefix or None,
        }

    commit_sha: str | None = None
    repo_root_str: str | None = None
    git_subdir: str | None = None
    try:
        top = run_git_readonly(root, "rev-parse", ["--show-toplevel"]).decode(
            "utf-8", errors="replace"
        ).strip()
        if top:
            top_resolved = Path(top).resolve()
            root_resolved = root.resolve()
            if root_resolved.is_relative_to(top_resolved):
                repo_root_str = str(top_resolved)
                subdir = derive_git_subdir_prefix(root_resolved, top_resolved)
                git_subdir = subdir or None
                try:
                    commit_sha = run_git_readonly(top_resolved, "rev-parse", ["--verify", "HEAD"]).decode(
                        "utf-8", errors="replace"
                    ).strip()
                except ContextEfficiencyError:
                    commit_sha = None
    except ContextEfficiencyError:
        commit_sha = None

    state: dict[str, Any] = {
        "read_source": "worktree",
        "git_ref": None,
        "commit_sha": commit_sha,
    }
    if repo_root_str is not None:
        state["git_repo_root"] = repo_root_str
        state["git_subdir"] = git_subdir
    return state


def _parse_ls_tree_z(raw: bytes) -> list[tuple[str, str, str, str]]:
    """Parse `git ls-tree -z` output into (mode, obj_type, obj_sha, rel_posix) tuples."""
    entries: list[tuple[str, str, str, str]] = []
    for item in raw.split(b"\x00"):
        if not item:
            continue
        meta_b, sep, path_b = item.partition(b"\t")
        if not sep:
            continue
        meta_parts = meta_b.decode("ascii", errors="replace").split(" ", 2)
        if len(meta_parts) != 3:
            continue
        mode, obj_type, obj_sha = meta_parts
        rel = path_b.decode("utf-8", errors="replace")
        entries.append((mode, obj_type, obj_sha, rel))
    return entries


def list_git_tree_entries(git_scope: GitScope) -> dict[str, Any]:
    """List regular files and symlinks strictly within git_scope.subdir_prefix."""
    tree_ish = (
        f"{git_scope.git_ref}:{git_scope.subdir_prefix}"
        if git_scope.subdir_prefix
        else f"{git_scope.git_ref}^{{tree}}"
    )
    out = run_git_readonly(git_scope.repo_root, "ls-tree", ["-r", "-z", tree_ish])

    regular_files: set[str] = set()
    symlink_paths: list[str] = []
    excluded_secrets: set[str] = set()

    for mode, obj_type, _sha, rel in _parse_ls_tree_z(out):
        parts = rel.split("/")
        if any(is_excluded_dir_name(part) for part in parts[:-1]):
            continue
        if obj_type != "blob":
            continue
        if is_secret_path(rel):
            excluded_secrets.add(rel)
            continue
        if mode == "120000":
            symlink_paths.append(rel)
        else:
            regular_files.add(rel)

    dir_prefixes: set[str] = set()
    for rf in regular_files:
        parts = rf.split("/")
        for idx in range(1, len(parts)):
            dir_prefixes.add("/".join(parts[:idx]))

    raw_symlink_targets: dict[str, str] = {}
    for sp in symlink_paths:
        target_bytes = run_git_readonly(
            git_scope.repo_root, "show", [f"{git_scope.git_ref}:{git_scope.to_repo_rel_path(sp)}"]
        )
        raw_symlink_targets[sp] = target_bytes.decode("utf-8", errors="replace").strip()

    symlinks_contained: list[dict[str, str]] = []
    symlinks_escaped: list[dict[str, str]] = []
    symlinks_broken: list[dict[str, str]] = []
    symlink_file_targets: dict[str, str] = {}
    all_candidate_paths: list[str] = list(regular_files)

    for sp in sorted(symlink_paths):
        cur = sp
        hops = 0
        escaped = False
        broken = False
        is_dir_link = False
        final_target: str | None = None

        while hops < 16:
            hops += 1
            href = raw_symlink_targets.get(cur)
            if href is None:
                broken = True
                break
            resolved, esc = resolve_relative_link_posix(cur, href)
            if esc or resolved is None:
                escaped = True
                break
            if resolved in raw_symlink_targets:
                cur = resolved
                continue
            if resolved in regular_files:
                final_target = resolved
                break
            if resolved in dir_prefixes:
                final_target = resolved
                is_dir_link = True
                break
            broken = True
            break
        else:
            broken = True

        if escaped:
            symlinks_escaped.append({"path": sp, "type": "file"})
        elif broken or final_target is None:
            symlinks_broken.append({"path": sp, "type": "file"})
        elif is_dir_link:
            symlinks_contained.append({"path": sp, "target": final_target, "type": "dir"})
        else:
            if is_secret_path(final_target):
                excluded_secrets.add(final_target)
                continue
            symlinks_contained.append({"path": sp, "target": final_target, "type": "file"})
            symlink_file_targets[sp] = final_target
            all_candidate_paths.append(sp)

    return {
        "paths": sorted(all_candidate_paths),
        "regular_files": regular_files,
        "symlink_file_targets": symlink_file_targets,
        "symlinks_contained": symlinks_contained,
        "symlinks_escaped": symlinks_escaped,
        "symlinks_broken": symlinks_broken,
        "excluded_secrets": excluded_secrets,
    }


def list_git_tree_paths(repo_root: Path, git_ref: str) -> list[str]:
    """List scoped Git tree paths relative to repo_root (which may be a repo subdirectory)."""
    scope = resolve_git_scope(repo_root, git_ref)
    return list_git_tree_entries(scope)["paths"]


def check_worktree_path(root_resolved: Path, rel_posix: str) -> tuple[str, Path | None, str | None]:
    """Validate a repo-relative path in the worktree for containment and symlinks.

    Returns (status, resolved_path, detail):
      status in {"ok", "missing", "escaped_symlink", "broken_symlink", "not_file"}
    """
    norm = normalize_rel_path(rel_posix)
    candidate = root_resolved.joinpath(*norm.split("/"))

    # Inspect symlink chain along the relative path
    cur = root_resolved
    saw_symlink = False
    for part in norm.split("/"):
        cur = cur / part
        if cur.is_symlink():
            saw_symlink = True
            try:
                target_resolved = cur.resolve(strict=True)
            except OSError:
                return ("broken_symlink", None, str(cur.relative_to(root_resolved).as_posix()))
            if not target_resolved.is_relative_to(root_resolved):
                return ("escaped_symlink", None, str(cur.relative_to(root_resolved).as_posix()))

    if not candidate.exists():
        return ("missing", None, norm)
    resolved = candidate.resolve()
    if not resolved.is_relative_to(root_resolved):
        return ("escaped_symlink", None, norm)
    if not resolved.is_file():
        return ("not_file", resolved, norm)
    detail = resolved.relative_to(root_resolved).as_posix() if saw_symlink else None
    return ("ok", resolved, detail)


def _resolve_git_path_for_read(scope: GitScope, norm_rel: str) -> str:
    """Resolve a relative path within GitScope, blocking escaped symlinks and following contained ones."""
    cur = norm_rel
    for _ in range(16):
        git_path = scope.to_repo_rel_path(cur)
        ls_out = run_git_readonly(scope.repo_root, "ls-tree", ["-z", scope.git_ref, "--", git_path])
        entries = _parse_ls_tree_z(ls_out)
        if not entries:
            raise FileNotFoundError(
                f"File '{norm_rel}' not found in {scope.target_path} at ref '{scope.git_ref}'."
            )
        mode, obj_type, _sha, _path = entries[0]
        if obj_type != "blob":
            raise FileNotFoundError(
                f"Path '{norm_rel}' is not a regular file in {scope.target_path} at ref '{scope.git_ref}'."
            )
        if mode != "120000":
            return cur
        target_str = run_git_readonly(
            scope.repo_root, "show", [f"{scope.git_ref}:{git_path}"]
        ).decode("utf-8", errors="replace").strip()
        resolved, escaped = resolve_relative_link_posix(cur, target_str)
        if escaped or resolved is None:
            raise ScopeBoundaryError(
                f"Git symlink escapes authorized scope and was blocked: {norm_rel}"
            )
        if is_secret_path(resolved):
            raise ScopeBoundaryError(
                f"Refusing to read excluded secret/credential file via symlink: {resolved}"
            )
        cur = resolved
    raise FileNotFoundError(f"Symlink loop detected in Git ref '{scope.git_ref}' at '{norm_rel}'.")


def read_scoped_file(
    root_resolved: Path,
    rel_posix: str,
    git_ref: str | None,
    *,
    git_scope: GitScope | None = None,
    git_symlink_targets: dict[str, str] | None = None,
) -> bytes:
    """Read a repo-relative file strictly within root (or immutable git_ref), refusing secrets and escapes."""
    norm = normalize_rel_path(rel_posix)
    if is_secret_path(norm):
        raise ScopeBoundaryError(f"Refusing to read excluded secret/credential file: {norm}")

    if git_ref is not None or git_scope is not None:
        scope = git_scope or resolve_git_scope(root_resolved, git_ref or "")
        if git_symlink_targets is not None:
            effective = git_symlink_targets.get(norm, norm)
            if is_secret_path(effective):
                raise ScopeBoundaryError(
                    f"Refusing to read excluded secret/credential file: {effective}"
                )
        else:
            effective = _resolve_git_path_for_read(scope, norm)
        git_path = scope.to_repo_rel_path(effective)
        try:
            return run_git_readonly(scope.repo_root, "show", [f"{scope.git_ref}:{git_path}"])
        except ContextEfficiencyError as exc:
            raise FileNotFoundError(
                f"File '{norm}' not found in {scope.target_path} at ref '{scope.git_ref}': {exc}"
            ) from exc

    status, resolved, detail = check_worktree_path(root_resolved, norm)
    if status == "escaped_symlink":
        raise ScopeBoundaryError(f"Symlink escapes authorized root and was blocked: {norm}")
    if status == "broken_symlink":
        raise FileNotFoundError(f"Broken symlink at '{norm}'")
    if status == "missing" or resolved is None:
        raise FileNotFoundError(f"File '{norm}' not found under {root_resolved}")
    if status == "not_file":
        raise FileNotFoundError(f"Path '{norm}' is not a regular file under {root_resolved}")
    return resolved.read_bytes()


def parse_skill_frontmatter(text: str, tokenizer: Tokenizer) -> dict[str, Any]:
    """Parse YAML frontmatter (name, description) from SKILL.md without external YAML deps."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return {
            "has_frontmatter": False,
            "name": None,
            "description": None,
            "frontmatter_tokens": 0,
            "description_tokens": 0,
            "body_tokens": tokenizer.count(text),
            "full_tokens": tokenizer.count(text),
        }

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() in ("---", "..."):
            end_idx = idx
            break

    if end_idx is None:
        return {
            "has_frontmatter": False,
            "name": None,
            "description": None,
            "frontmatter_tokens": 0,
            "description_tokens": 0,
            "body_tokens": tokenizer.count(text),
            "full_tokens": tokenizer.count(text),
        }

    fm_lines = lines[1:end_idx]
    fm_block_raw = "".join(lines[: end_idx + 1])
    body_text = "".join(lines[end_idx + 1 :])

    fields: dict[str, str] = {}
    i = 0
    while i < len(fm_lines):
        raw_line = fm_lines[i].rstrip("\r\n")
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+)\s*:\s*(.*)$", raw_line)
        if not m:
            i += 1
            continue
        key, val = m.group(1), m.group(2).strip()
        if val in (">", ">-", ">+", "|", "|-", "|+"):
            block_style = val[0]
            collected: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i].rstrip("\r\n")
                if nxt.strip() == "":
                    collected.append("")
                    i += 1
                    continue
                if nxt[0] in (" ", "\t"):
                    collected.append(nxt.strip() if block_style == ">" else nxt.lstrip())
                    i += 1
                    continue
                break
            if block_style == ">":
                fields[key] = re.sub(r"\s+", " ", " ".join(collected)).strip()
            else:
                fields[key] = "\n".join(collected).strip()
            continue

        # Handle simple quoted or folded multiline scalar
        if (val.startswith('"') and val.endswith('"') and len(val) >= 2) or (
            val.startswith("'") and val.endswith("'") and len(val) >= 2
        ):
            val = val[1:-1]
            fields[key] = val
            i += 1
            continue

        if val == "":
            # Possibly indented continuation lines
            collected_cont: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i].rstrip("\r\n")
                if nxt and nxt[0] in (" ", "\t"):
                    collected_cont.append(nxt.strip())
                    i += 1
                else:
                    break
            fields[key] = " ".join(collected_cont).strip()
            continue

        # Plain scalar that might continue on indented lines
        collected_plain = [val]
        i += 1
        while i < len(fm_lines):
            nxt = fm_lines[i].rstrip("\r\n")
            if nxt and nxt[0] in (" ", "\t") and not re.match(r"^[A-Za-z0-9_-]+\s*:", nxt.strip()):
                collected_plain.append(nxt.strip())
                i += 1
            else:
                break
        fields[key] = " ".join(collected_plain).strip()

    name_val = fields.get("name")
    desc_val = fields.get("description")
    return {
        "has_frontmatter": True,
        "name": name_val,
        "description": desc_val,
        "frontmatter_tokens": tokenizer.count(fm_block_raw),
        "description_tokens": tokenizer.count(desc_val) if desc_val else 0,
        "body_tokens": tokenizer.count(body_text),
        "full_tokens": tokenizer.count(text),
    }


def strip_code_from_markdown(text: str) -> str:
    """Remove fenced code blocks and inline code spans for link/heading parsing."""
    out_lines: list[str] = []
    in_fence = False
    fence_char = ""
    for line in text.splitlines():
        stripped = line.strip()
        if not in_fence and (stripped.startswith("```") or stripped.startswith("~~~")):
            in_fence = True
            fence_char = stripped[:3]
            continue
        if in_fence:
            if stripped.startswith(fence_char):
                in_fence = False
            continue
        # Remove inline backtick spans
        cleaned = re.sub(r"`[^`]*`", "", line)
        out_lines.append(cleaned)
    return "\n".join(out_lines)


def extract_relative_markdown_links(text: str) -> list[str]:
    """Extract raw relative Markdown link targets, skipping code blocks and external URLs."""
    cleaned = strip_code_from_markdown(text)
    targets: list[str] = []
    for match in _MARKDOWN_LINK_RE.finditer(cleaned):
        raw_inner = match.group(1).strip()
        if not raw_inner:
            continue
        if raw_inner.startswith("<"):
            end_gt = raw_inner.find(">")
            href = raw_inner[1:end_gt].strip() if end_gt != -1 else raw_inner[1:].strip()
        else:
            # Strip optional title: path "title" or path 'title'
            href = re.split(r'\s+(?=["\'])', raw_inner, maxsplit=1)[0].strip()
        if not href or href.startswith("#"):
            continue
        if _EXTERNAL_SCHEME_RE.match(href) and not _WINDOWS_DRIVE_RE.match(href):
            continue
        href = href.split("#", 1)[0].split("?", 1)[0].strip()
        if not href:
            continue
        targets.append(_percent_decode(href))
    return targets


def resolve_relative_link_posix(source_rel_posix: str, href: str) -> tuple[str | None, bool]:
    """Resolve a Markdown link target relative to source_rel_posix within repo root.

    Returns (normalized_rel_posix_or_None, escaped_root_bool).
    """
    raw = href.strip().replace("\\", "/")
    if not raw or "\x00" in raw or raw.startswith("/") or _WINDOWS_DRIVE_RE.match(raw):
        return (None, True)
    src_parts = source_rel_posix.split("/")[:-1]
    combined = list(src_parts)
    for part in raw.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not combined:
                return (None, True)
            combined.pop()
        else:
            combined.append(part)
    if not combined:
        return (None, True)
    return ("/".join(combined), False)


def classify_instruction_path(rel_posix: str, custom_includes: set[str]) -> dict[str, Any] | None:
    """Classify known agent instruction files, skill definitions, and custom includes."""
    parts = rel_posix.split("/")
    name = parts[-1]
    lower_name = name.lower()

    if rel_posix == "AGENTS.md":
        return {
            "kind": "root_instruction",
            "agents": ["codex", "generic"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 1,
        }
    if rel_posix == "AGENTS.override.md":
        return {
            "kind": "root_override",
            "agents": ["codex", "generic"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 0,
        }
    if name in ("AGENTS.md", "AGENTS.override.md"):
        parent = "/".join(parts[:-1])
        return {
            "kind": "nested_instruction",
            "agents": ["codex", "generic"],
            "scope": f"directory:{parent}",
            "loading": "conditional_auto_loaded",
            "precedence": 2,
        }
    if rel_posix in ("CLAUDE.md", ".claude/CLAUDE.md"):
        return {
            "kind": "root_instruction",
            "agents": ["claude-code"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 1,
        }
    if name == "CLAUDE.md" or (len(parts) >= 3 and parts[0] == ".claude" and parts[1] == "rules" and lower_name.endswith(".md")):
        parent = "/".join(parts[:-1])
        return {
            "kind": "scoped_instruction",
            "agents": ["claude-code"],
            "scope": f"directory:{parent}",
            "loading": "conditional_auto_loaded",
            "precedence": 2,
        }
    if rel_posix == "GEMINI.md":
        return {
            "kind": "root_instruction",
            "agents": ["gemini"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 1,
        }
    if name == "GEMINI.md":
        parent = "/".join(parts[:-1])
        return {
            "kind": "nested_instruction",
            "agents": ["gemini"],
            "scope": f"directory:{parent}",
            "loading": "conditional_auto_loaded",
            "precedence": 2,
        }
    if rel_posix == ".github/copilot-instructions.md":
        return {
            "kind": "root_instruction",
            "agents": ["github-copilot"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 1,
        }
    if len(parts) >= 3 and parts[0] == ".github" and parts[1] == "instructions" and lower_name.endswith(".md"):
        return {
            "kind": "scoped_instruction",
            "agents": ["github-copilot"],
            "scope": "path_scoped",
            "loading": "conditional_auto_loaded",
            "precedence": 2,
        }
    if rel_posix == ".cursorrules":
        return {
            "kind": "root_instruction",
            "agents": ["cursor"],
            "scope": "repository",
            "loading": "auto_loaded",
            "precedence": 1,
        }
    if len(parts) >= 3 and parts[0] == ".cursor" and parts[1] == "rules" and (
        lower_name.endswith(".mdc") or lower_name.endswith(".md")
    ):
        return {
            "kind": "scoped_instruction",
            "agents": ["cursor"],
            "scope": "rules",
            "loading": "conditional_auto_loaded",
            "precedence": 2,
        }
    if name == "SKILL.md":
        skill_dir = "/".join(parts[:-1]) or "."
        return {
            "kind": "skill_definition",
            "agents": ["agent-skills"],
            "scope": f"skill:{skill_dir}",
            "loading": "discovery_then_on_demand",
            "precedence": 3,
        }
    if rel_posix in custom_includes:
        return {
            "kind": "custom_include",
            "agents": ["custom"],
            "scope": "custom",
            "loading": "explicit_read",
            "precedence": 4,
        }
    return None


def measure_raw_bytes(
    tokenizer: Tokenizer,
    rel_posix: str,
    raw: bytes,
) -> dict[str, Any]:
    """Compute exact token, byte, line, hash, and optional SKILL.md metadata on raw bytes."""
    text = raw.decode("utf-8", errors="replace")
    entry: dict[str, Any] = {
        "path": rel_posix,
        "tokens": tokenizer.count(text),
        "bytes": len(raw),
        "lines": len(text.splitlines()),
        "sha256": sha256_bytes(raw),
        "line_endings": detect_line_endings(raw),
        "_text": text,
    }
    if rel_posix.split("/")[-1] == "SKILL.md":
        entry["skill"] = parse_skill_frontmatter(text, tokenizer)
    return entry


def public_file_entry(entry: dict[str, Any]) -> dict[str, Any]:
    """Strip internal text cache before emitting JSON."""
    out = {k: v for k, v in entry.items() if not k.startswith("_")}
    return out


def normalize_ws(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def analyze_redundancy(
    tokenizer: Tokenizer,
    file_entries: dict[str, dict[str, Any]],
    paths: list[str],
) -> dict[str, Any]:
    """Detect exact duplicate files, repeated paragraphs, and repeated section headings."""
    hash_groups: dict[str, list[str]] = defaultdict(list)
    para_locations: dict[str, list[str]] = defaultdict(list)
    heading_locations: dict[str, list[str]] = defaultdict(list)

    unique_paths = sorted(set(paths))
    for path in unique_paths:
        entry = file_entries[path]
        if entry["bytes"] > 0:
            hash_groups[entry["sha256"]].append(path)
        text = entry["_text"]
        in_code = False
        fence_char = ""
        cur_para: list[str] = []

        def flush_para() -> None:
            if not cur_para:
                return
            norm_p = normalize_ws("\n".join(cur_para))
            if len(norm_p) >= 80 and not norm_p.startswith("|"):
                para_locations[norm_p].append(path)
            cur_para.clear()

        for line in text.splitlines():
            stripped = line.strip()
            if not in_code and (stripped.startswith("```") or stripped.startswith("~~~")):
                flush_para()
                in_code = True
                fence_char = stripped[:3]
                continue
            if in_code:
                if stripped.startswith(fence_char):
                    in_code = False
                continue
            if stripped.startswith("#"):
                flush_para()
                norm_h = normalize_ws(stripped.lstrip("#").strip().lower())
                if len(norm_h) >= 4:
                    heading_locations[norm_h].append(path)
                continue
            if not stripped:
                flush_para()
                continue
            cur_para.append(line)
        flush_para()

    dup_files: list[dict[str, Any]] = []
    dup_file_redundant_tokens = 0
    for digest, locs in sorted(hash_groups.items()):
        if len(locs) >= 2:
            locs_sorted = sorted(locs)
            toks = file_entries[locs_sorted[0]]["tokens"]
            overhead = toks * (len(locs_sorted) - 1)
            dup_file_redundant_tokens += overhead
            dup_files.append(
                {
                    "sha256": digest,
                    "files": locs_sorted,
                    "tokens_per_file": toks,
                    "redundant_tokens": overhead,
                }
            )
    dup_files.sort(key=lambda x: (-x["redundant_tokens"], x["files"]))

    dup_paragraphs: list[dict[str, Any]] = []
    dup_para_redundant_tokens = 0
    for norm_p, locs in para_locations.items():
        if len(locs) >= 2:
            toks = tokenizer.count(norm_p)
            overhead = toks * (len(locs) - 1)
            dup_para_redundant_tokens += overhead
            dup_paragraphs.append(
                {
                    "occurrences": len(locs),
                    "distinct_files": sorted(set(locs)),
                    "tokens_per_occurrence": toks,
                    "redundant_tokens": overhead,
                    "snippet": norm_p[:140] + ("..." if len(norm_p) > 140 else ""),
                }
            )
    dup_paragraphs.sort(key=lambda x: (-x["redundant_tokens"], x["snippet"]))

    repeated_headings = [
        {
            "heading": h,
            "occurrences": len(locs),
            "distinct_files": sorted(set(locs)),
        }
        for h, locs in heading_locations.items()
        if len(set(locs)) >= 2
    ]
    repeated_headings.sort(key=lambda x: (-x["occurrences"], x["heading"]))

    return {
        "duplicate_file_groups": len(dup_files),
        "duplicate_file_redundant_tokens": dup_file_redundant_tokens,
        "duplicate_files": dup_files[:20],
        "duplicate_paragraph_blocks": len(dup_paragraphs),
        "duplicate_paragraph_redundant_tokens": dup_para_redundant_tokens,
        "repeated_section_headings_count": len(repeated_headings),
        "estimated_redundant_tokens": max(dup_file_redundant_tokens, dup_para_redundant_tokens),
        "top_duplicate_paragraphs": dup_paragraphs[:15],
        "top_repeated_section_headings": repeated_headings[:15],
    }


def analyze_reference_graph(
    entry_points: list[str],
    edges: dict[str, list[str]],
) -> tuple[int, list[list[str]]]:
    """Compute maximum simple-path reference depth from entry points and detect cycles."""
    cycles: list[list[str]] = []
    seen_cycle_keys: set[tuple[str, ...]] = set()

    all_nodes = sorted(set(entry_points) | set(edges.keys()))

    def dfs_cycles(node: str, stack: list[str], on_stack: set[str], visited_global: set[str]) -> None:
        visited_global.add(node)
        on_stack.add(node)
        stack.append(node)
        for nxt in sorted(set(edges.get(node, []))):
            if nxt in on_stack:
                start_i = stack.index(nxt)
                cyc = stack[start_i:] + [nxt]
                # Canonicalize rotation for deduplication
                core = cyc[:-1]
                min_i = core.index(min(core))
                canonical = tuple(core[min_i:] + core[:min_i])
                if canonical not in seen_cycle_keys:
                    seen_cycle_keys.add(canonical)
                    cycles.append(list(canonical) + [canonical[0]])
            elif nxt not in visited_global:
                dfs_cycles(nxt, stack, on_stack, visited_global)
        stack.pop()
        on_stack.remove(node)

    visited_all: set[str] = set()
    for node in all_nodes:
        if node not in visited_all:
            dfs_cycles(node, [], set(), visited_all)
    cycles.sort()

    max_depth = 0
    memo_limit = 2000
    steps = 0

    def dfs_depth(node: str, path_set: set[str], depth: int) -> None:
        nonlocal max_depth, steps
        if depth > max_depth:
            max_depth = depth
        if steps >= memo_limit:
            return
        for nxt in sorted(set(edges.get(node, []))):
            if nxt in path_set:
                continue
            steps += 1
            path_set.add(nxt)
            dfs_depth(nxt, path_set, depth + 1)
            path_set.remove(nxt)

    for start in sorted(set(entry_points)):
        dfs_depth(start, {start}, 0)

    return max_depth, cycles


def detect_mandatory_read_directives(
    root_entries: list[str],
    file_cache: dict[str, dict[str, Any]],
    available_files: set[str],
) -> list[dict[str, Any]]:
    """Detect mandatory-reading directives in root instruction files pointing to secondary docs."""
    directives: list[dict[str, Any]] = []
    for src in sorted(root_entries):
        if src not in file_cache:
            continue
        text = strip_code_from_markdown(file_cache[src]["_text"])
        for line_no, line in enumerate(text.splitlines(), start=1):
            if not _MANDATORY_PHRASE_RE.search(line):
                continue
            targets: list[str] = []
            for href in extract_relative_markdown_links(line):
                resolved, escaped = resolve_relative_link_posix(src, href)
                if resolved and not escaped and resolved in available_files and resolved != src:
                    targets.append(resolved)
            for match in _BACKTICK_PATH_RE.finditer(line):
                resolved, escaped = resolve_relative_link_posix(src, match.group(1))
                if resolved and not escaped and resolved in available_files and resolved != src:
                    targets.append(resolved)
            unique_targets = sorted(set(targets))
            if unique_targets:
                directives.append(
                    {
                        "source": src,
                        "line": line_no,
                        "targets": unique_targets,
                        "targets_tokens": sum(
                            file_cache[t]["tokens"] for t in unique_targets if t in file_cache
                        ),
                        "excerpt": normalize_ws(line)[:140],
                    }
                )
    return directives


def run_discover(
    root: Path,
    tokenizer: Tokenizer,
    git_ref: str | None = None,
    include_patterns: list[str] | None = None,
    max_depth: int = 6,
) -> dict[str, Any]:
    """Read-only discovery of agent instruction files, skills, links, symlinks, and redundancy."""
    if max_depth < 0:
        raise ConfigError("--max-depth must be >= 0.")

    git_scope: GitScope | None = None
    if git_ref is not None:
        git_scope = resolve_git_scope(root, git_ref, require_tree=True)
        root_resolved = git_scope.target_path
    else:
        root_resolved = root.expanduser().resolve()
        if not root_resolved.is_dir():
            raise ConfigError(f"Discovery root is not a directory: {root}")
        # Fail loudly on inaccessible root directories instead of returning 0 files.
        try:
            with os.scandir(root_resolved) as it:
                next(it, None)
        except OSError as exc:
            raise ContextEfficiencyError(
                f"Cannot read discovery directory '{root}': {exc}"
            ) from exc

    source_state = resolve_source_state(root_resolved, git_ref, git_scope=git_scope)
    includes = include_patterns or []

    symlinks_contained: list[dict[str, str]] = []
    symlinks_escaped: list[dict[str, str]] = []
    symlinks_broken: list[dict[str, str]] = []
    excluded_secrets: set[str] = set()
    all_candidate_paths: list[str] = []
    git_symlink_targets: dict[str, str] | None = None
    git_escaped_paths: set[str] = set()
    git_broken_paths: set[str] = set()

    if git_scope is not None:
        tree_info = list_git_tree_entries(git_scope)
        all_candidate_paths = tree_info["paths"]
        git_symlink_targets = tree_info["symlink_file_targets"]
        symlinks_contained = tree_info["symlinks_contained"]
        symlinks_escaped = tree_info["symlinks_escaped"]
        symlinks_broken = tree_info["symlinks_broken"]
        excluded_secrets = set(tree_info["excluded_secrets"])
        git_escaped_paths = {s["path"] for s in symlinks_escaped}
        git_broken_paths = {s["path"] for s in symlinks_broken}
    else:
        def _raise_walk_error(err: OSError) -> None:
            raise ContextEfficiencyError(
                f"Cannot read directory '{err.filename or root}': {err}"
            ) from err

        for dirpath, dirnames, filenames in os.walk(
            root_resolved, followlinks=False, onerror=_raise_walk_error
        ):
            # Prune excluded directories and symlinks to directories
            kept_dirs: list[str] = []
            for dname in sorted(dirnames):
                if is_excluded_dir_name(dname):
                    continue
                dpath = Path(dirpath) / dname
                rel_dir = dpath.relative_to(root_resolved).as_posix()
                if dpath.is_symlink():
                    try:
                        resolved_dir = dpath.resolve(strict=True)
                    except OSError:
                        symlinks_broken.append({"path": rel_dir, "type": "dir"})
                        continue
                    if not resolved_dir.is_relative_to(root_resolved):
                        symlinks_escaped.append({"path": rel_dir, "type": "dir"})
                    else:
                        symlinks_contained.append(
                            {
                                "path": rel_dir,
                                "target": resolved_dir.relative_to(root_resolved).as_posix(),
                                "type": "dir",
                            }
                        )
                    # Do not recurse into directory symlinks to prevent loops/duplication
                    continue
                kept_dirs.append(dname)
            dirnames[:] = kept_dirs

            for fname in sorted(filenames):
                fpath = Path(dirpath) / fname
                rel = fpath.relative_to(root_resolved).as_posix()
                if is_secret_path(rel):
                    excluded_secrets.add(rel)
                    continue
                if fpath.is_symlink():
                    try:
                        resolved_file = fpath.resolve(strict=True)
                    except OSError:
                        symlinks_broken.append({"path": rel, "type": "file"})
                        continue
                    if not resolved_file.is_relative_to(root_resolved):
                        symlinks_escaped.append({"path": rel, "type": "file"})
                        continue
                    symlinks_contained.append(
                        {
                            "path": rel,
                            "target": resolved_file.relative_to(root_resolved).as_posix(),
                            "type": "file",
                        }
                    )
                all_candidate_paths.append(rel)

    all_candidate_set = set(all_candidate_paths)

    # Match custom --include patterns strictly against safe candidate paths
    custom_included: set[str] = set()
    for pat in includes:
        pat_raw = pat.strip().replace("\\", "/")
        if not pat_raw:
            continue
        if (
            "\x00" in pat_raw
            or pat_raw.startswith("/")
            or ".." in pat_raw.split("/")
            or _WINDOWS_DRIVE_RE.match(pat_raw)
        ):
            raise ScopeBoundaryError(f"--include pattern must stay within root: {pat!r}")
        pat_clean = pat_raw
        while pat_clean.startswith("./"):
            pat_clean = pat_clean[2:]
        if not pat_clean:
            continue
        for rel in all_candidate_paths:
            if rel == pat_clean or fnmatch.fnmatch(rel, pat_clean):
                custom_included.add(rel)

    # Identify instruction entry points
    classifications: dict[str, dict[str, Any]] = {}
    for rel in sorted(all_candidate_paths):
        cls = classify_instruction_path(rel, custom_included)
        if cls is not None:
            classifications[rel] = cls

    file_cache: dict[str, dict[str, Any]] = {}

    def load_entry(rel: str) -> dict[str, Any]:
        if rel not in file_cache:
            raw = read_scoped_file(
                root_resolved,
                rel,
                git_ref,
                git_scope=git_scope,
                git_symlink_targets=git_symlink_targets,
            )
            file_cache[rel] = measure_raw_bytes(tokenizer, rel, raw)
        return file_cache[rel]

    for rel in sorted(classifications):
        load_entry(rel)

    # Traverse relative Markdown links within root up to max_depth
    edges: dict[str, list[str]] = defaultdict(list)
    missing_links: list[dict[str, str]] = []
    out_of_scope_links: list[dict[str, str]] = []
    excluded_secret_links: list[dict[str, str]] = []

    queue: list[tuple[str, int]] = [(rel, 0) for rel in sorted(classifications)]
    visited_links: set[str] = set(classifications.keys())

    while queue:
        src, depth = queue.pop(0)
        if depth >= max_depth:
            continue
        if src.lower().endswith(".in"):
            # Unexpanded template files (e.g., *.md.in) may contain placeholder links.
            continue
        entry = file_cache[src]
        hrefs = extract_relative_markdown_links(entry["_text"])
        for href in hrefs:
            resolved_rel, escaped = resolve_relative_link_posix(src, href)
            if escaped or resolved_rel is None:
                out_of_scope_links.append({"source": src, "href": href})
                continue
            if is_secret_path(resolved_rel):
                excluded_secret_links.append({"source": src, "href": href, "resolved": resolved_rel})
                excluded_secrets.add(resolved_rel)
                continue
            if git_scope is None:
                st, _, _ = check_worktree_path(root_resolved, resolved_rel)
                if st == "escaped_symlink":
                    out_of_scope_links.append({"source": src, "href": href})
                    if not any(s["path"] == resolved_rel for s in symlinks_escaped):
                        symlinks_escaped.append({"path": resolved_rel, "type": "file"})
                    continue
                if st in ("missing", "broken_symlink"):
                    missing_links.append({"source": src, "href": href, "resolved": resolved_rel})
                    continue
                if st != "ok":
                    continue
            else:
                if resolved_rel in git_escaped_paths:
                    out_of_scope_links.append({"source": src, "href": href})
                    continue
                if resolved_rel in git_broken_paths or resolved_rel not in all_candidate_set:
                    missing_links.append({"source": src, "href": href, "resolved": resolved_rel})
                    continue

            suffix = Path(resolved_rel).suffix.lower()
            if suffix not in DOC_LINK_SUFFIXES:
                continue

            if resolved_rel not in edges[src]:
                edges[src].append(resolved_rel)

            if resolved_rel not in file_cache:
                load_entry(resolved_rel)
                if resolved_rel not in classifications:
                    classifications[resolved_rel] = {
                        "kind": "referenced_doc",
                        "agents": ["referenced"],
                        "scope": "linked",
                        "loading": "explicit_read",
                        "precedence": 5,
                    }
            if resolved_rel not in visited_links and depth + 1 < max_depth:
                visited_links.add(resolved_rel)
                queue.append((resolved_rel, depth + 1))

    entry_point_paths = sorted(
        p for p, c in classifications.items() if c["kind"] != "referenced_doc"
    )
    root_instruction_paths = sorted(
        p for p, c in classifications.items() if c["kind"] in ("root_instruction", "root_override")
    )
    skill_paths = sorted(
        p for p, c in classifications.items() if c["kind"] == "skill_definition"
    )

    max_ref_depth, circular_links = analyze_reference_graph(entry_point_paths, edges)
    redundancy = analyze_redundancy(tokenizer, file_cache, list(file_cache.keys()))
    mandatory_directives = detect_mandatory_read_directives(
        root_instruction_paths, file_cache, set(file_cache.keys())
    )

    # Deduplicate tokens when a contained symlink points to an already measured canonical file
    canonical_seen: set[str] = set()
    symlink_map = {s["path"]: s["target"] for s in symlinks_contained if s["type"] == "file"}
    unique_corpus_paths: list[str] = []
    for p in sorted(file_cache.keys()):
        canon = symlink_map.get(p, p)
        if canon in canonical_seen:
            continue
        canonical_seen.add(canon)
        unique_corpus_paths.append(p)

    root_tokens = sum(file_cache[p]["tokens"] for p in root_instruction_paths)
    root_agents_tokens = file_cache["AGENTS.md"]["tokens"] if "AGENTS.md" in file_cache else 0
    skill_discovery_tokens = sum(
        file_cache[p]["skill"]["description_tokens"] for p in skill_paths if "skill" in file_cache[p]
    )
    skill_full_tokens = sum(file_cache[p]["tokens"] for p in skill_paths)
    unique_corpus_tokens = sum(file_cache[p]["tokens"] for p in unique_corpus_paths)

    discovered_files_out: list[dict[str, Any]] = []
    for p in sorted(file_cache.keys()):
        item = public_file_entry(file_cache[p])
        item["classification"] = classifications[p]
        item["outgoing_links"] = sorted(edges.get(p, []))
        discovered_files_out.append(item)

    skills_inventory: list[dict[str, Any]] = []
    for sp in skill_paths:
        sk = file_cache[sp].get("skill", {})
        skill_dir = "/".join(sp.split("/")[:-1])
        prefix = f"{skill_dir}/" if skill_dir else ""
        companion_docs = sorted(
            p for p in all_candidate_paths
            if p != sp and p.startswith(prefix) and Path(p).suffix.lower() in DOC_LINK_SUFFIXES
        )
        skills_inventory.append(
            {
                "path": sp,
                "name": sk.get("name"),
                "description_tokens": sk.get("description_tokens", 0),
                "frontmatter_tokens": sk.get("frontmatter_tokens", 0),
                "body_tokens": sk.get("body_tokens", 0),
                "full_tokens": file_cache[sp]["tokens"],
                "companion_doc_count": len(companion_docs),
                "companion_docs": companion_docs,
            }
        )

    tok_dict = tokenizer.to_dict()
    return {
        "schema_version": 1,
        "command": "discover",
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(root_resolved),
        "source": {
            **source_state,
            "content_sha256": compute_corpus_content_hash(file_cache),
        },
        "tokenizer": tok_dict,
        "unit": tok_dict["unit"],
        "count_kind": tok_dict["count_kind"],
        "terminology_note": tok_dict["terminology_note"],
        "measurement_type": "modeled_static_instructions",
        "line_ending_policy": "raw_utf8_preserved",
        "disclaimer": static_disclaimer(tok_dict),
        "summary": {
            "instruction_entry_points": len(entry_point_paths),
            "root_instruction_files": len(root_instruction_paths),
            "root_instruction_tokens": root_tokens,
            "root_agents_tokens": root_agents_tokens,
            "skills_count": len(skill_paths),
            "skill_discovery_tokens": skill_discovery_tokens,
            "skill_full_tokens": skill_full_tokens,
            "unique_corpus_files": len(unique_corpus_paths),
            "unique_corpus_tokens": unique_corpus_tokens,
            "max_reference_depth": max_ref_depth,
            "circular_links_count": len(circular_links),
            "missing_links_count": len(missing_links),
            "out_of_scope_links_count": len(out_of_scope_links),
            "symlinks_contained_count": len(symlinks_contained),
            "symlinks_escaped_count": len(symlinks_escaped),
            "symlinks_broken_count": len(symlinks_broken),
            "excluded_secret_files_count": len(excluded_secrets),
            "duplicate_file_groups": redundancy["duplicate_file_groups"],
            "duplicate_paragraph_blocks": redundancy["duplicate_paragraph_blocks"],
            "estimated_redundant_tokens": redundancy["estimated_redundant_tokens"],
        },
        "files": discovered_files_out,
        "skills": skills_inventory,
        "mandatory_read_directives": mandatory_directives,
        "links": {
            "max_reference_depth": max_ref_depth,
            "circular_links": circular_links,
            "missing_links": sorted(missing_links, key=lambda x: (x["source"], x["href"])),
            "out_of_scope_links": sorted(out_of_scope_links, key=lambda x: (x["source"], x["href"])),
            "excluded_secret_links": sorted(
                excluded_secret_links, key=lambda x: (x["source"], x["href"])
            ),
        },
        "symlinks": {
            "contained": sorted(symlinks_contained, key=lambda x: x["path"]),
            "escaped": sorted(symlinks_escaped, key=lambda x: x["path"]),
            "broken": sorted(symlinks_broken, key=lambda x: x["path"]),
        },
        "excluded_secret_files": sorted(excluded_secrets),
        "redundancy": redundancy,
    }


def _deduplicate_rel_paths(items: list[str], allow_duplicates: bool = False) -> list[str]:
    if allow_duplicates:
        return [normalize_rel_path(item) for item in items]
    seen: set[str] = set()
    out: list[str] = []
    for item in items:
        norm = normalize_rel_path(item)
        if norm not in seen:
            seen.add(norm)
            out.append(norm)
    return out


def validate_manifest(manifest: Any) -> dict[str, Any]:
    """Validate frozen benchmark JSON manifest schema."""
    if not isinstance(manifest, dict):
        raise ConfigError("Benchmark manifest must be a JSON object.")
    schema_version = manifest.get("schema_version", 1)
    if schema_version != 1:
        raise ConfigError(f"Unsupported manifest schema_version: {schema_version!r} (expected 1).")

    scenarios = manifest.get("scenarios")
    if not isinstance(scenarios, list) or not scenarios:
        raise ConfigError("Benchmark manifest must contain a non-empty 'scenarios' list.")

    seen_ids: set[str] = set()
    for idx, sc in enumerate(scenarios):
        if not isinstance(sc, dict):
            raise ConfigError(f"Scenario at index {idx} must be an object.")
        sid = sc.get("id")
        if not isinstance(sid, str) or not sid.strip():
            raise ConfigError(f"Scenario at index {idx} is missing a non-empty string 'id'.")
        if sid in seen_ids:
            raise ConfigError(f"Duplicate scenario id '{sid}' in manifest.")
        seen_ids.add(sid)
        cat = sc.get("category")
        if not isinstance(cat, str) or not cat.strip():
            raise ConfigError(f"Scenario '{sid}' is missing a non-empty string 'category'.")
        title = sc.get("title")
        if not isinstance(title, str) or not title.strip():
            raise ConfigError(f"Scenario '{sid}' is missing a non-empty string 'title'.")
        req = sc.get("required_docs")
        if not isinstance(req, dict):
            raise ConfigError(f"Scenario '{sid}' is missing a 'required_docs' object.")
        for list_key in ("auto_loaded", "explicit_reads"):
            val = req.get(list_key, [])
            if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
                raise ConfigError(f"Scenario '{sid}' required_docs.{list_key} must be a list of strings.")
        skills_act = sc.get("skills_activated", [])
        if not isinstance(skills_act, list) or not all(isinstance(x, str) for x in skills_act):
            raise ConfigError(f"Scenario '{sid}' skills_activated must be a list of strings.")

    ms = manifest.get("mandatory_startup", {})
    if not isinstance(ms, dict):
        raise ConfigError("Manifest 'mandatory_startup' must be an object.")
    for list_key in ("auto_loaded", "explicit_reads"):
        val = ms.get(list_key, [])
        if not isinstance(val, list) or not all(isinstance(x, str) for x in val):
            raise ConfigError(f"Manifest mandatory_startup.{list_key} must be a list of strings.")

    skills_disc = manifest.get("skills_discovered", [])
    if not isinstance(skills_disc, list) or not all(isinstance(x, str) for x in skills_disc):
        raise ConfigError("Manifest 'skills_discovered' must be a list of strings.")

    return manifest


def _compute_file_link_edges(
    file_cache: dict[str, dict[str, Any]],
    subset: list[str],
) -> dict[str, list[str]]:
    subset_set = set(subset)
    edges: dict[str, list[str]] = defaultdict(list)
    for src in subset:
        for href in extract_relative_markdown_links(file_cache[src]["_text"]):
            resolved, escaped = resolve_relative_link_posix(src, href)
            if resolved and not escaped and resolved in subset_set and resolved != src:
                if resolved not in edges[src]:
                    edges[src].append(resolved)
    return edges


def measure_manifest(
    repo_root: Path,
    manifest_path: Path,
    tokenizer: Tokenizer,
    git_ref: str | None = None,
    label: str = "snapshot",
) -> dict[str, Any]:
    """Measure static instruction context according to a frozen benchmark manifest."""
    git_scope: GitScope | None = None
    if git_ref is not None:
        git_scope = resolve_git_scope(repo_root, git_ref, require_tree=True)
        repo_resolved = git_scope.target_path
    else:
        repo_resolved = repo_root.expanduser().resolve()
        if not repo_resolved.is_dir():
            raise ConfigError(f"Repository path is not a directory: {repo_root}")
    manifest_resolved = manifest_path.expanduser().resolve()
    if not manifest_resolved.is_file():
        raise ConfigError(f"Manifest file not found: {manifest_path}")
    try:
        manifest_raw = json.loads(manifest_resolved.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Invalid JSON in manifest '{manifest_path}': {exc}") from exc

    manifest = validate_manifest(manifest_raw)
    source_state = resolve_source_state(repo_resolved, git_ref, git_scope=git_scope)
    file_cache: dict[str, dict[str, Any]] = {}

    def get_file(rel: str) -> dict[str, Any]:
        norm = normalize_rel_path(rel)
        if norm not in file_cache:
            raw = read_scoped_file(repo_resolved, norm, git_ref, git_scope=git_scope)
            file_cache[norm] = measure_raw_bytes(tokenizer, norm, raw)
        return file_cache[norm]

    root_file_rel = manifest.get("root_instruction_file") or manifest.get("root_agents_file")
    root_entry: dict[str, Any] | None = None
    if root_file_rel:
        root_entry = get_file(root_file_rel)

    ms = manifest.get("mandatory_startup", {})
    default_auto = [root_file_rel] if root_file_rel else []
    ms_auto = _deduplicate_rel_paths(ms.get("auto_loaded", default_auto))
    ms_explicit = [
        p for p in _deduplicate_rel_paths(ms.get("explicit_reads", [])) if p not in set(ms_auto)
    ]
    ms_all = ms_auto + ms_explicit
    ms_auto_entries = [get_file(p) for p in ms_auto]
    ms_explicit_entries = [get_file(p) for p in ms_explicit]

    ms_auto_tokens = sum(e["tokens"] for e in ms_auto_entries)
    ms_explicit_tokens = sum(e["tokens"] for e in ms_explicit_entries)
    ms_total_tokens = ms_auto_tokens + ms_explicit_tokens
    ms_set = set(ms_all)

    # Discovered skills metadata (frontmatter description overhead)
    skills_discovered_paths = _deduplicate_rel_paths(manifest.get("skills_discovered", []))
    skills_discovered_entries = [get_file(p) for p in skills_discovered_paths]
    skill_discovery_tokens = sum(
        e["skill"]["description_tokens"] if "skill" in e else e["tokens"]
        for e in skills_discovered_entries
    )

    # Conditional orientations
    cond_raw = manifest.get("conditional_orientations") or manifest.get(
        "conditional_mandatory_orientations", {}
    )
    conditional_orientations: dict[str, Any] = {}
    all_referenced_paths: list[str] = list(ms_all) + list(skills_discovered_paths)
    if root_entry:
        all_referenced_paths.append(root_entry["path"])

    for cond_name, cond_cfg in sorted(cond_raw.items()):
        c_auto = _deduplicate_rel_paths(ms_auto + cond_cfg.get("auto_loaded", []))
        c_explicit = [
            p
            for p in _deduplicate_rel_paths(ms_explicit + cond_cfg.get("explicit_reads", []))
            if p not in set(c_auto)
        ]
        c_auto_entries = [get_file(p) for p in c_auto]
        c_exp_entries = [get_file(p) for p in c_explicit]
        all_referenced_paths.extend(c_auto + c_explicit)
        conditional_orientations[cond_name] = {
            "trigger": cond_cfg.get("trigger", ""),
            "auto_loaded_files": c_auto,
            "explicit_read_files": c_explicit,
            "auto_loaded_count": len(c_auto),
            "explicit_read_count": len(c_explicit),
            "total_file_count": len(c_auto) + len(c_explicit),
            "auto_loaded_tokens": sum(e["tokens"] for e in c_auto_entries),
            "explicit_read_tokens": sum(e["tokens"] for e in c_exp_entries),
            "total_tokens": sum(e["tokens"] for e in c_auto_entries)
            + sum(e["tokens"] for e in c_exp_entries),
        }

    # Scenarios
    measured_scenarios: list[dict[str, Any]] = []
    max_scenario_depth = 0
    total_skill_activation_tokens_max = 0

    for sc in manifest["scenarios"]:
        req = sc["required_docs"]
        allow_dups = bool(sc.get("allow_duplicate_reads", False))
        sc_skills = _deduplicate_rel_paths(sc.get("skills_activated", []))

        sc_auto = _deduplicate_rel_paths(ms_auto + req.get("auto_loaded", []), allow_duplicates=allow_dups)
        if allow_dups:
            sc_explicit = _deduplicate_rel_paths(
                ms_explicit + req.get("explicit_reads", []) + sc_skills,
                allow_duplicates=True,
            )
        else:
            sc_explicit = [
                p
                for p in _deduplicate_rel_paths(
                    ms_explicit + req.get("explicit_reads", []) + sc_skills,
                    allow_duplicates=False,
                )
                if p not in set(sc_auto)
            ]

        sc_all = sc_auto + sc_explicit
        sc_unique = _deduplicate_rel_paths(sc_all, allow_duplicates=False)
        all_referenced_paths.extend(sc_unique)

        sc_auto_entries = [get_file(p) for p in sc_auto]
        sc_exp_entries = [get_file(p) for p in sc_explicit]
        sc_skill_entries = [get_file(p) for p in sc_skills]

        auto_toks = sum(e["tokens"] for e in sc_auto_entries)
        exp_toks = sum(e["tokens"] for e in sc_exp_entries)
        total_toks = auto_toks + exp_toks

        cond_delta_paths = [p for p in sc_all if p not in ms_set]
        cond_delta_toks = sum(file_cache[p]["tokens"] for p in cond_delta_paths)
        sc_skill_act_toks = sum(e["tokens"] for e in sc_skill_entries)
        total_skill_activation_tokens_max = max(total_skill_activation_tokens_max, sc_skill_act_toks)

        sc_edges = _compute_file_link_edges(file_cache, sc_unique)
        sc_depth, _ = analyze_reference_graph(sc_auto or sc_unique[:1], sc_edges)
        max_scenario_depth = max(max_scenario_depth, sc_depth)

        sc_redundancy = analyze_redundancy(tokenizer, file_cache, sc_unique)

        sc_record: dict[str, Any] = {
            "id": sc["id"],
            "category": sc["category"],
            "title": sc["title"],
            "auto_loaded_files": sc_auto,
            "explicit_read_files": sc_explicit,
            "unique_files": sc_unique,
            "skills_activated": sc_skills,
            "allow_duplicate_reads": allow_dups,
            "auto_loaded_file_count": len(sc_auto),
            "explicit_read_count": len(sc_explicit),
            "total_file_count": len(sc_all),
            "unique_file_count": len(sc_unique),
            "auto_loaded_tokens": auto_toks,
            "explicit_read_tokens": exp_toks,
            "conditional_task_tokens": cond_delta_toks,
            "skill_discovery_tokens": skill_discovery_tokens,
            "skill_activation_tokens": sc_skill_act_toks,
            "max_reference_depth": sc_depth,
            "total_modeled_tokens": total_toks,
            "total_tokens": total_toks,
            "per_file_tokens": {p: file_cache[p]["tokens"] for p in sc_unique},
            "redundancy_summary": {
                "duplicate_paragraph_blocks": sc_redundancy["duplicate_paragraph_blocks"],
                "estimated_redundant_tokens": sc_redundancy["estimated_redundant_tokens"],
            },
        }
        if "observed_trace" in sc and sc["observed_trace"] is not None:
            sc_record["observed_trace_context"] = {
                "measurement_type": "observed_trace",
                "data": sc["observed_trace"],
            }
        measured_scenarios.append(sc_record)

    unique_corpus_paths = sorted(set(all_referenced_paths))
    corpus_total_tokens = sum(file_cache[p]["tokens"] for p in unique_corpus_paths)
    corpus_redundancy = analyze_redundancy(tokenizer, file_cache, unique_corpus_paths)
    corpus_edges = _compute_file_link_edges(file_cache, unique_corpus_paths)
    corpus_max_depth, corpus_cycles = analyze_reference_graph(
        ms_auto or unique_corpus_paths[:1], corpus_edges
    )

    routine_scs = [s for s in measured_scenarios if s["category"] == "routine"]
    specialist_scs = [s for s in measured_scenarios if s["category"] == "specialist"]
    all_toks = [s["total_modeled_tokens"] for s in measured_scenarios]
    worst = max(measured_scenarios, key=lambda s: s["total_modeled_tokens"])

    def avg(vals: list[int | float]) -> float:
        return round(sum(vals) / len(vals), 2) if vals else 0.0

    summary = {
        "root_instruction_tokens": root_entry["tokens"] if root_entry else 0,
        "auto_loaded_tokens": ms_auto_tokens,
        "mandatory_startup_tokens": ms_total_tokens,
        "mandatory_startup_auto_loaded_files": len(ms_auto),
        "mandatory_startup_explicit_reads": len(ms_explicit),
        "mandatory_startup_explicit_read_tokens": ms_explicit_tokens,
        "mandatory_startup_total_files": len(ms_all),
        "skill_discovery_tokens": skill_discovery_tokens,
        "skill_activation_tokens_max": total_skill_activation_tokens_max,
        "routine_scenario_count": len(routine_scs),
        "routine_avg_tokens": avg([s["total_modeled_tokens"] for s in routine_scs]),
        "routine_avg_files": avg([s["total_file_count"] for s in routine_scs]),
        "routine_avg_explicit_reads": avg([s["explicit_read_count"] for s in routine_scs]),
        "specialist_scenario_count": len(specialist_scs),
        "specialist_avg_tokens": avg([s["total_modeled_tokens"] for s in specialist_scs]),
        "specialist_avg_files": avg([s["total_file_count"] for s in specialist_scs]),
        "specialist_avg_explicit_reads": avg([s["explicit_read_count"] for s in specialist_scs]),
        "all_scenario_count": len(measured_scenarios),
        "all_scenario_mean_tokens": avg(all_toks),
        "all_scenario_median_tokens": round(float(statistics.median(all_toks)), 2) if all_toks else 0.0,
        "worst_case_scenario_id": worst["id"],
        "worst_case_scenario_title": worst["title"],
        "worst_case_scenario_tokens": worst["total_modeled_tokens"],
        "worst_case_scenario_files": worst["total_file_count"],
        "worst_case_scenario_explicit_reads": worst["explicit_read_count"],
        "unique_corpus_files": len(unique_corpus_paths),
        "unique_corpus_tokens": corpus_total_tokens,
        "max_reference_depth": max(max_scenario_depth, corpus_max_depth),
        "circular_links_count": len(corpus_cycles),
        "duplicate_paragraph_blocks": corpus_redundancy["duplicate_paragraph_blocks"],
        "repeated_section_headings_count": corpus_redundancy["repeated_section_headings_count"],
        "estimated_redundant_tokens": corpus_redundancy["estimated_redundant_tokens"],
    }

    tok_dict = tokenizer.to_dict()
    return {
        "schema_version": 1,
        "command": "measure",
        "measurement_scope": "manifest",
        "label": label,
        "project_name": manifest.get("project_name") or manifest.get("repo_name") or repo_resolved.name,
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "repo_path": str(repo_resolved),
        "manifest_path": str(manifest_resolved),
        "source": {
            **source_state,
            "content_sha256": compute_corpus_content_hash(file_cache),
        },
        "tokenizer": tok_dict,
        "unit": tok_dict["unit"],
        "count_kind": tok_dict["count_kind"],
        "terminology_note": tok_dict["terminology_note"],
        "measurement_type": "modeled_static_instructions",
        "line_ending_policy": "raw_utf8_preserved",
        "assumptions": [
            static_disclaimer(tok_dict),
            "Per-scenario totals deduplicate unique files across mandatory_startup and task-specific docs unless allow_duplicate_reads is true.",
            "Observed trace metadata (when present) is reported separately under observed_trace_context.",
        ],
        "root_instruction": public_file_entry(root_entry) if root_entry else None,
        "mandatory_startup": {
            "auto_loaded": [public_file_entry(e) for e in ms_auto_entries],
            "explicit_reads": [public_file_entry(e) for e in ms_explicit_entries],
            "auto_loaded_count": len(ms_auto_entries),
            "explicit_read_count": len(ms_explicit_entries),
            "total_file_count": len(ms_auto_entries) + len(ms_explicit_entries),
            "auto_loaded_tokens": ms_auto_tokens,
            "explicit_read_tokens": ms_explicit_tokens,
            "total_tokens": ms_total_tokens,
            "notes": ms.get("notes", ""),
        },
        "conditional_orientations": conditional_orientations,
        "summary": summary,
        "scenarios": measured_scenarios,
        "unique_corpus": {
            "file_count": len(unique_corpus_paths),
            "total_tokens": corpus_total_tokens,
            "files": [public_file_entry(file_cache[p]) for p in unique_corpus_paths],
        },
        "redundancy": corpus_redundancy,
    }


def measure_single_file(
    file_path: Path,
    tokenizer: Tokenizer,
    label: str = "snapshot",
    git_ref: str | None = None,
) -> dict[str, Any]:
    """Measure a single file directly (worktree or immutable Git revision)."""
    if git_ref is not None:
        resolved, anc_dir, exists = _resolve_existing_ancestor(file_path)
        if exists and resolved.is_dir():
            raise ConfigError(f"Expected a file but got a directory: {file_path}")
        if is_secret_path(resolved.name):
            raise ScopeBoundaryError(f"Refusing to read excluded secret/credential file: {resolved.name}")
        scope = resolve_git_scope(resolved.parent, git_ref, require_tree=False)
        rel_name = resolved.name
        raw = read_scoped_file(scope.target_path, rel_name, git_ref, git_scope=scope)
        entry = measure_raw_bytes(tokenizer, rel_name, raw)
        source_info: dict[str, Any] = {
            "read_source": "git_ref",
            "git_ref": scope.git_ref,
            "commit_sha": scope.commit_sha,
            "git_repo_root": str(scope.repo_root),
            "git_subdir": scope.subdir_prefix or None,
            "content_sha256": entry["sha256"],
        }
        display_name = rel_name
    else:
        resolved = file_path.expanduser().resolve()
        if not resolved.is_file():
            raise ConfigError(f"File not found: {file_path}")
        if is_secret_path(resolved.name):
            raise ScopeBoundaryError(f"Refusing to read excluded secret/credential file: {resolved.name}")
        raw = resolved.read_bytes()
        entry = measure_raw_bytes(tokenizer, resolved.name, raw)
        source_info = {
            "read_source": "file",
            "git_ref": None,
            "commit_sha": None,
            "content_sha256": entry["sha256"],
        }
        display_name = resolved.name

    pub = public_file_entry(entry)
    skill_disc = entry["skill"]["description_tokens"] if "skill" in entry else 0
    toks = entry["tokens"]
    tok_dict = tokenizer.to_dict()
    summary = {
        "root_instruction_tokens": toks,
        "auto_loaded_tokens": toks,
        "mandatory_startup_tokens": toks,
        "mandatory_startup_auto_loaded_files": 1,
        "mandatory_startup_explicit_reads": 0,
        "mandatory_startup_explicit_read_tokens": 0,
        "mandatory_startup_total_files": 1,
        "skill_discovery_tokens": skill_disc,
        "skill_activation_tokens_max": toks if "skill" in entry else 0,
        "routine_scenario_count": 1,
        "routine_avg_tokens": float(toks),
        "routine_avg_files": 1.0,
        "routine_avg_explicit_reads": 0.0,
        "specialist_scenario_count": 0,
        "specialist_avg_tokens": 0.0,
        "specialist_avg_files": 0.0,
        "specialist_avg_explicit_reads": 0.0,
        "all_scenario_count": 1,
        "all_scenario_mean_tokens": float(toks),
        "all_scenario_median_tokens": float(toks),
        "worst_case_scenario_id": "FILE-01",
        "worst_case_scenario_title": f"Read {display_name}",
        "worst_case_scenario_tokens": toks,
        "worst_case_scenario_files": 1,
        "worst_case_scenario_explicit_reads": 0,
        "unique_corpus_files": 1,
        "unique_corpus_tokens": toks,
        "max_reference_depth": 0,
        "circular_links_count": 0,
        "duplicate_paragraph_blocks": 0,
        "repeated_section_headings_count": 0,
        "estimated_redundant_tokens": 0,
    }
    return {
        "schema_version": 1,
        "command": "measure",
        "measurement_scope": "file",
        "label": label,
        "project_name": display_name,
        "measured_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": source_info,
        "tokenizer": tok_dict,
        "unit": tok_dict["unit"],
        "count_kind": tok_dict["count_kind"],
        "terminology_note": tok_dict["terminology_note"],
        "measurement_type": "modeled_static_instructions",
        "line_ending_policy": "raw_utf8_preserved",
        "assumptions": [static_disclaimer(tok_dict)],
        "root_instruction": pub,
        "summary": summary,
        "scenarios": [
            {
                "id": "FILE-01",
                "category": "routine",
                "title": f"Read {display_name}",
                "auto_loaded_files": [display_name],
                "explicit_read_files": [],
                "unique_files": [display_name],
                "auto_loaded_file_count": 1,
                "explicit_read_count": 0,
                "total_file_count": 1,
                "unique_file_count": 1,
                "auto_loaded_tokens": toks,
                "explicit_read_tokens": 0,
                "conditional_task_tokens": 0,
                "skill_discovery_tokens": skill_disc,
                "skill_activation_tokens": toks if "skill" in entry else 0,
                "max_reference_depth": 0,
                "total_modeled_tokens": toks,
                "total_tokens": toks,
            }
        ],
        "unique_corpus": {"file_count": 1, "total_tokens": toks, "files": [pub]},
    }


def measure_directory(
    root: Path,
    tokenizer: Tokenizer,
    git_ref: str | None = None,
    label: str = "snapshot",
    include_patterns: list[str] | None = None,
) -> dict[str, Any]:
    """Measure a repository or Agent Skill directory via discovery."""
    disc = run_discover(root, tokenizer, git_ref=git_ref, include_patterns=include_patterns)
    files_by_path = {f["path"]: f for f in disc["files"]}
    is_skill_dir = "SKILL.md" in files_by_path
    scope = "skill" if is_skill_dir else "directory"

    auto_files = sorted(
        f["path"]
        for f in disc["files"]
        if f["classification"]["loading"] == "auto_loaded"
    )
    if is_skill_dir and not auto_files:
        auto_files = ["SKILL.md"]

    explicit_files = sorted(
        f["path"]
        for f in disc["files"]
        if f["path"] not in set(auto_files)
    )
    auto_tokens = sum(files_by_path[p]["tokens"] for p in auto_files)
    explicit_tokens = sum(files_by_path[p]["tokens"] for p in explicit_files)
    total_corpus = disc["summary"]["unique_corpus_tokens"]

    # Build two canonical scenarios for directory/skill comparison: startup-only & full-corpus
    scenarios = [
        {
            "id": "DIR-STARTUP",
            "category": "routine",
            "title": "Mandatory startup / core activation",
            "auto_loaded_files": auto_files,
            "explicit_read_files": [],
            "unique_files": auto_files,
            "auto_loaded_file_count": len(auto_files),
            "explicit_read_count": 0,
            "total_file_count": len(auto_files),
            "unique_file_count": len(auto_files),
            "auto_loaded_tokens": auto_tokens,
            "explicit_read_tokens": 0,
            "conditional_task_tokens": 0,
            "skill_discovery_tokens": disc["summary"]["skill_discovery_tokens"],
            "skill_activation_tokens": files_by_path["SKILL.md"]["tokens"] if is_skill_dir else 0,
            "max_reference_depth": 0,
            "total_modeled_tokens": auto_tokens,
            "total_tokens": auto_tokens,
        },
        {
            "id": "DIR-CORPUS",
            "category": "specialist",
            "title": "Full discovered instruction corpus",
            "auto_loaded_files": auto_files,
            "explicit_read_files": explicit_files,
            "unique_files": sorted(files_by_path.keys()),
            "auto_loaded_file_count": len(auto_files),
            "explicit_read_count": len(explicit_files),
            "total_file_count": len(auto_files) + len(explicit_files),
            "unique_file_count": disc["summary"]["unique_corpus_files"],
            "auto_loaded_tokens": auto_tokens,
            "explicit_read_tokens": explicit_tokens,
            "conditional_task_tokens": max(0, total_corpus - auto_tokens),
            "skill_discovery_tokens": disc["summary"]["skill_discovery_tokens"],
            "skill_activation_tokens": disc["summary"]["skill_full_tokens"],
            "max_reference_depth": disc["summary"]["max_reference_depth"],
            "total_modeled_tokens": total_corpus,
            "total_tokens": total_corpus,
        },
    ]

    all_toks = [s["total_modeled_tokens"] for s in scenarios]
    mean_toks = round(sum(all_toks) / len(all_toks), 2)
    median_toks = round(float(statistics.median(all_toks)), 2)

    root_toks = (
        files_by_path["SKILL.md"]["tokens"]
        if is_skill_dir
        else disc["summary"]["root_instruction_tokens"]
    )

    summary = {
        "root_instruction_tokens": root_toks,
        "auto_loaded_tokens": auto_tokens,
        "mandatory_startup_tokens": auto_tokens,
        "mandatory_startup_auto_loaded_files": len(auto_files),
        "mandatory_startup_explicit_reads": 0,
        "mandatory_startup_explicit_read_tokens": 0,
        "mandatory_startup_total_files": len(auto_files),
        "skill_discovery_tokens": disc["summary"]["skill_discovery_tokens"],
        "skill_activation_tokens_max": disc["summary"]["skill_full_tokens"],
        "routine_scenario_count": 1,
        "routine_avg_tokens": float(auto_tokens),
        "routine_avg_files": float(len(auto_files)),
        "routine_avg_explicit_reads": 0.0,
        "specialist_scenario_count": 1,
        "specialist_avg_tokens": float(total_corpus),
        "specialist_avg_files": float(disc["summary"]["unique_corpus_files"]),
        "specialist_avg_explicit_reads": float(len(explicit_files)),
        "all_scenario_count": len(scenarios),
        "all_scenario_mean_tokens": mean_toks,
        "all_scenario_median_tokens": median_toks,
        "worst_case_scenario_id": "DIR-CORPUS",
        "worst_case_scenario_title": "Full discovered instruction corpus",
        "worst_case_scenario_tokens": total_corpus,
        "worst_case_scenario_files": disc["summary"]["unique_corpus_files"],
        "worst_case_scenario_explicit_reads": len(explicit_files),
        "unique_corpus_files": disc["summary"]["unique_corpus_files"],
        "unique_corpus_tokens": total_corpus,
        "max_reference_depth": disc["summary"]["max_reference_depth"],
        "circular_links_count": disc["summary"]["circular_links_count"],
        "duplicate_paragraph_blocks": disc["summary"]["duplicate_paragraph_blocks"],
        "repeated_section_headings_count": disc["redundancy"]["repeated_section_headings_count"],
        "estimated_redundant_tokens": disc["summary"]["estimated_redundant_tokens"],
    }

    tok_dict = disc["tokenizer"]
    return {
        "schema_version": 1,
        "command": "measure",
        "measurement_scope": scope,
        "label": label,
        "project_name": Path(disc["root"]).name,
        "measured_at_utc": disc["measured_at_utc"],
        "repo_path": disc["root"],
        "source": disc["source"],
        "tokenizer": tok_dict,
        "unit": tok_dict["unit"],
        "count_kind": tok_dict["count_kind"],
        "terminology_note": tok_dict["terminology_note"],
        "measurement_type": "modeled_static_instructions",
        "line_ending_policy": "raw_utf8_preserved",
        "assumptions": [
            static_disclaimer(tok_dict),
            "Directory/skill mode synthesizes DIR-STARTUP (auto-loaded/core) and DIR-CORPUS (all discovered docs). Use a frozen benchmark manifest for task-specific scenario modeling.",
        ],
        "summary": summary,
        "skills": disc["skills"],
        "scenarios": scenarios,
        "unique_corpus": {
            "file_count": disc["summary"]["unique_corpus_files"],
            "total_tokens": total_corpus,
            "files": disc["files"],
        },
        "links": disc["links"],
        "symlinks": disc["symlinks"],
        "excluded_secret_files": disc["excluded_secret_files"],
        "redundancy": disc["redundancy"],
    }


def _extract_optional_str_field(
    item: dict[str, Any],
    field: str,
    rid: str,
    default: str = "",
) -> str:
    """Return stripped string value for an optional traceability field, rejecting non-strings."""
    val = item.get(field)
    if val is None:
        return default
    if not isinstance(val, str):
        raise ConfigError(
            f"Requirement '{rid}' field '{field}' must be a string (or null/omitted), "
            f"got {type(val).__name__}."
        )
    stripped = val.strip()
    return stripped if stripped else default


def validate_traceability_matrix(
    matrix: Any,
    repo_root: Path | None = None,
    *,
    git_scope: GitScope | None = None,
) -> dict[str, Any]:
    """Validate a behavioral preservation traceability matrix and flag blocking defects."""
    if not isinstance(matrix, dict):
        raise ConfigError("Traceability matrix must be a JSON object.")
    if "schema_version" in matrix:
        sv = matrix["schema_version"]
        if isinstance(sv, bool) or sv != 1:
            raise ConfigError(
                f"Unsupported traceability schema_version: {sv!r} (expected 1)."
            )
    reqs = matrix.get("requirements")
    if not isinstance(reqs, list) or not reqs:
        raise ConfigError("Traceability matrix must contain a non-empty 'requirements' list.")

    status_counts: dict[str, int] = {s: 0 for s in CANONICAL_TRACEABILITY_STATUSES}
    blocking_defects: list[dict[str, Any]] = []
    root_resolved = (
        git_scope.target_path
        if git_scope is not None
        else (repo_root.expanduser().resolve() if repo_root else None)
    )
    seen_ids: set[str] = set()

    for idx, item in enumerate(reqs):
        if not isinstance(item, dict):
            raise ConfigError(f"Traceability requirement at index {idx} must be an object.")
        raw_id = item.get("id")
        if not isinstance(raw_id, str) or not raw_id.strip():
            raise ConfigError(f"Traceability requirement at index {idx} missing non-empty string 'id'.")
        rid = raw_id.strip()
        if rid in seen_ids:
            raise ConfigError(f"Duplicate traceability requirement id '{rid}'.")
        seen_ids.add(rid)
        status = item.get("status")
        if not isinstance(status, str) or status not in CANONICAL_TRACEABILITY_STATUSES:
            raise ConfigError(
                f"Requirement '{rid}' has invalid status {status!r}. "
                f"Allowed: {', '.join(CANONICAL_TRACEABILITY_STATUSES)}."
            )
        status_counts[status] += 1
        category = _extract_optional_str_field(item, "category", rid, default="general").lower()
        is_sensitive = category in SENSITIVE_REQUIREMENT_CATEGORIES

        # Always validate companion field types when present so non-strings fail closed (exit 2).
        vpath = _extract_optional_str_field(item, "verified_discovery_path", rid)
        auth = _extract_optional_str_field(item, "authorization", rid)
        sup = _extract_optional_str_field(item, "superseded_by", rid)

        if status == "Unresolved":
            blocking_defects.append(
                {
                    "id": rid,
                    "category": category,
                    "defect_type": "lost_sensitive_requirement" if is_sensitive else "unresolved_requirement",
                    "severity": "critical" if is_sensitive else "high",
                    "message": (
                        f"Requirement '{rid}' ({category}) is Unresolved."
                    ),
                }
            )
        elif status == "Relocated with verified discovery path":
            if not vpath:
                blocking_defects.append(
                    {
                        "id": rid,
                        "category": category,
                        "defect_type": "unverified_relocation",
                        "severity": "high",
                        "message": f"Requirement '{rid}' relocated without 'verified_discovery_path'.",
                    }
                )
            elif git_scope is not None:
                st = "ok"
                try:
                    read_scoped_file(
                        git_scope.target_path,
                        vpath,
                        git_scope.git_ref,
                        git_scope=git_scope,
                    )
                except ScopeBoundaryError:
                    st = "escaped_symlink"
                except (FileNotFoundError, ContextEfficiencyError):
                    st = "missing"
                if st != "ok":
                    blocking_defects.append(
                        {
                            "id": rid,
                            "category": category,
                            "defect_type": "missing_relocation_target",
                            "severity": "high",
                            "message": (
                                f"Requirement '{rid}' discovery path '{vpath}' is not a valid in-scope file "
                                f"at ref '{git_scope.git_ref}' ({st})."
                            ),
                        }
                    )
            elif root_resolved is not None:
                try:
                    st, _, _ = check_worktree_path(root_resolved, vpath)
                except ScopeBoundaryError:
                    st = "escaped_symlink"
                if st != "ok":
                    blocking_defects.append(
                        {
                            "id": rid,
                            "category": category,
                            "defect_type": "missing_relocation_target",
                            "severity": "high",
                            "message": (
                                f"Requirement '{rid}' discovery path '{vpath}' is not a valid in-repo file ({st})."
                            ),
                        }
                    )
        elif status == "Intentionally retired with authorization":
            if not auth:
                blocking_defects.append(
                    {
                        "id": rid,
                        "category": category,
                        "defect_type": "unauthorized_retirement",
                        "severity": "critical" if is_sensitive else "high",
                        "message": f"Requirement '{rid}' retired without explicit 'authorization' record.",
                    }
                )
        elif status == "Explicitly superseded":
            if not sup:
                blocking_defects.append(
                    {
                        "id": rid,
                        "category": category,
                        "defect_type": "unreferenced_supersession",
                        "severity": "high",
                        "message": f"Requirement '{rid}' superseded without 'superseded_by' reference.",
                    }
                )

    return {
        "schema_version": 1,
        "valid": len(blocking_defects) == 0,
        "total_requirements": len(reqs),
        "status_counts": status_counts,
        "blocking_defects_count": len(blocking_defects),
        "blocking_defects": blocking_defects,
    }


def pct_change(before: float, after: float) -> float | None:
    """Safe percentage change returning None on zero baseline."""
    if before == 0:
        return None
    return round(((after - before) / before) * 100.0, 2)


def fmt_delta(before: float, after: float) -> str:
    delta = after - before
    pct = pct_change(before, after)
    sign = "+" if delta > 0 else ""
    pct_str = f" ({sign}{pct:.1f}%)" if pct is not None else " (N/A)"
    if float(delta).is_integer():
        return f"{sign}{int(delta):,}{pct_str}"
    return f"{sign}{delta:,.1f}{pct_str}"


def compare_reports(
    base: dict[str, Any],
    cand: dict[str, Any],
    routine_weight: float = 0.70,
    specialist_weight: float = 0.30,
    traceability_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compare two measure reports with safe zero handling and displacement detection."""
    for name, rep in (("baseline", base), ("candidate", cand)):
        if not isinstance(rep, dict) or "summary" not in rep or "tokenizer" not in rep:
            raise ConfigError(f"Invalid {name} report: missing required 'summary' or 'tokenizer' fields.")

    b_tok = base["tokenizer"]
    c_tok = cand["tokenizer"]
    if b_tok.get("name") != c_tok.get("name") or b_tok.get("encoding") != c_tok.get("encoding"):
        raise ConfigError(
            f"Incompatible tokenizers/encodings: baseline={b_tok.get('name')}/{b_tok.get('encoding')} "
            f"vs candidate={c_tok.get('name')}/{c_tok.get('encoding')}."
        )

    w_sum = routine_weight + specialist_weight
    if w_sum <= 0 or routine_weight < 0 or specialist_weight < 0:
        raise ConfigError("Routine and specialist weights must be non-negative and sum to > 0.")
    w_routine = routine_weight / w_sum
    w_specialist = specialist_weight / w_sum

    bs = base["summary"]
    cs = cand["summary"]

    def weighted(s: dict[str, Any]) -> float:
        r_cnt = s.get("routine_scenario_count", 0)
        sp_cnt = s.get("specialist_scenario_count", 0)
        if r_cnt > 0 and sp_cnt > 0:
            return round(w_routine * s["routine_avg_tokens"] + w_specialist * s["specialist_avg_tokens"], 2)
        if r_cnt > 0:
            return round(float(s["routine_avg_tokens"]), 2)
        if sp_cnt > 0:
            return round(float(s["specialist_avg_tokens"]), 2)
        return round(float(s.get("all_scenario_mean_tokens", 0.0)), 2)

    b_weighted = weighted(bs)
    c_weighted = weighted(cs)

    metric_keys = (
        "root_instruction_tokens",
        "auto_loaded_tokens",
        "mandatory_startup_tokens",
        "mandatory_startup_explicit_read_tokens",
        "mandatory_startup_explicit_reads",
        "routine_avg_tokens",
        "specialist_avg_tokens",
        "all_scenario_mean_tokens",
        "all_scenario_median_tokens",
        "worst_case_scenario_tokens",
        "unique_corpus_tokens",
        "skill_discovery_tokens",
        "max_reference_depth",
        "routine_avg_explicit_reads",
        "specialist_avg_explicit_reads",
    )

    metrics: dict[str, Any] = {}
    for key in metric_keys:
        bv = float(bs.get(key, 0))
        cv = float(cs.get(key, 0))
        metrics[key] = {
            "baseline": bv,
            "candidate": cv,
            "delta": round(cv - bv, 2),
            "pct_change": pct_change(bv, cv),
        }

    metrics["weighted_avg_tokens"] = {
        "baseline": b_weighted,
        "candidate": c_weighted,
        "delta": round(c_weighted - b_weighted, 2),
        "pct_change": pct_change(b_weighted, c_weighted),
    }

    # Compare matching scenarios
    b_scs = {s["id"]: s for s in base.get("scenarios", [])}
    c_scs = {s["id"]: s for s in cand.get("scenarios", [])}
    common_ids = [sid for sid in b_scs if sid in c_scs]
    missing_in_cand = sorted(set(b_scs) - set(c_scs))
    added_in_cand = sorted(set(c_scs) - set(b_scs))

    scenario_comparisons: list[dict[str, Any]] = []
    regression_ids: list[str] = []
    for sid in common_ids:
        bsc = b_scs[sid]
        csc = c_scs[sid]
        b_t = int(bsc["total_modeled_tokens"])
        c_t = int(csc["total_modeled_tokens"])
        delta = c_t - b_t
        regressed = delta > 0
        if regressed:
            regression_ids.append(sid)
        scenario_comparisons.append(
            {
                "scenario_id": sid,
                "category": bsc["category"],
                "title": bsc["title"],
                "baseline_tokens": b_t,
                "candidate_tokens": c_t,
                "token_delta": delta,
                "token_pct_change": pct_change(b_t, c_t),
                "baseline_total_files": int(bsc["total_file_count"]),
                "candidate_total_files": int(csc["total_file_count"]),
                "file_delta": int(csc["total_file_count"]) - int(bsc["total_file_count"]),
                "baseline_explicit_reads": int(bsc["explicit_read_count"]),
                "candidate_explicit_reads": int(csc["explicit_read_count"]),
                "explicit_read_delta": int(csc["explicit_read_count"]) - int(bsc["explicit_read_count"]),
                "token_regression": regressed,
            }
        )

    # Context displacement & root-vs-total diagnostics
    root_delta = metrics["root_instruction_tokens"]["delta"]
    ms_delta = metrics["mandatory_startup_tokens"]["delta"]
    ms_exp_tok_delta = metrics["mandatory_startup_explicit_read_tokens"]["delta"]
    mean_delta = metrics["all_scenario_mean_tokens"]["delta"]
    weighted_delta = metrics["weighted_avg_tokens"]["delta"]

    smaller_root_higher_task = root_delta < 0 and (
        mean_delta > 0 or weighted_delta > 0 or bool(regression_ids)
    )
    displaced_into_secondary_mandatory = root_delta < 0 and (
        ms_exp_tok_delta > 0 or ms_delta > 0
    )
    context_displacement_detected = smaller_root_higher_task or displaced_into_secondary_mandatory

    larger_root_lower_task = (
        root_delta > 0
        and (mean_delta < 0 or weighted_delta < 0)
        and len(regression_ids) == 0
    )

    u = _unit_info(c_tok)
    displacement_reasons: list[str] = []
    if displaced_into_secondary_mandatory:
        displacement_reasons.append(
            f"Root instruction {u['plural']} changed by {root_delta:+.1f} while mandatory startup "
            f"changed by {ms_delta:+.1f} (mandatory explicit reads changed by {ms_exp_tok_delta:+.1f})."
        )
    if smaller_root_higher_task:
        displacement_reasons.append(
            f"Root instruction {u['plural']} shrank by {root_delta:+.1f} while task context increased "
            f"(mean delta {mean_delta:+.1f}, regressed scenarios: {regression_ids or 'none'})."
        )

    # Illustrative static instruction projections
    weighted_saved = round(b_weighted - c_weighted, 2)
    b_unweighted = float(bs.get("all_scenario_mean_tokens", 0.0))
    c_unweighted = float(cs.get("all_scenario_mean_tokens", 0.0))
    unweighted_saved = round(b_unweighted - c_unweighted, 2)
    scales = (10, 100, 500, 1000)

    projections = {
        "disclaimer": projection_disclaimer(c_tok),
        "unit": u["unit"],
        "count_kind": u["count_kind"],
        "weighted_model": {
            "routine_weight": round(w_routine, 4),
            "specialist_weight": round(w_specialist, 4),
            "baseline_tokens_per_task": b_weighted,
            "candidate_tokens_per_task": c_weighted,
            "saved_tokens_per_task": weighted_saved,
            "pct_change": pct_change(b_weighted, c_weighted),
            "by_fresh_task_count": {str(n): round(weighted_saved * n) for n in scales},
        },
        "unweighted_equal_scenario_mean": {
            "scenario_count": len(common_ids),
            "baseline_tokens_per_task": b_unweighted,
            "candidate_tokens_per_task": c_unweighted,
            "saved_tokens_per_task": unweighted_saved,
            "pct_change": pct_change(b_unweighted, c_unweighted),
            "by_fresh_task_count": {str(n): round(unweighted_saved * n) for n in scales},
        },
    }

    diagnostics: dict[str, Any] = {
        "identical_summary_tokens": (
            root_delta == 0
            and ms_delta == 0
            and mean_delta == 0
            and metrics["unique_corpus_tokens"]["delta"] == 0
            and len(regression_ids) == 0
        ),
        "context_displacement_detected": context_displacement_detected,
        "displaced_into_secondary_mandatory": displaced_into_secondary_mandatory,
        "smaller_root_higher_task_context": smaller_root_higher_task,
        "larger_root_lower_task_context": larger_root_lower_task,
        "displacement_reasons": displacement_reasons,
        "token_regressions_count": len(regression_ids),
        "regression_scenarios": regression_ids,
        "missing_scenarios_in_candidate": missing_in_cand,
        "added_scenarios_in_candidate": added_in_cand,
    }

    terminology_note = c_tok.get("terminology_note") or (
        f"Counts are {u['display']}; scenario totals represent modeled static instruction context."
    )
    result: dict[str, Any] = {
        "schema_version": 1,
        "command": "compare",
        "compared_at_utc": datetime.now(timezone.utc).isoformat(),
        "project_name": cand.get("project_name") or base.get("project_name") or "comparison",
        "baseline_label": base.get("label", "baseline"),
        "candidate_label": cand.get("label", "candidate"),
        "baseline_source": base.get("source", {}),
        "candidate_source": cand.get("source", {}),
        "tokenizer": c_tok,
        "unit": u["unit"],
        "count_kind": u["count_kind"],
        "terminology_note": terminology_note,
        "measurement_type": "modeled_static_instructions",
        "disclaimer": static_disclaimer(c_tok),
        "weighting_method": {
            "routine_weight": round(w_routine, 4),
            "specialist_weight": round(w_specialist, 4),
            "formula": "routine_weight * routine_avg_tokens + specialist_weight * specialist_avg_tokens",
        },
        "metrics": metrics,
        "scenarios": scenario_comparisons,
        "diagnostics": diagnostics,
        "projections": projections,
    }
    if traceability_result is not None:
        result["traceability"] = traceability_result
    return result


def run_audit(
    root: Path,
    tokenizer: Tokenizer,
    git_ref: str | None = None,
    include_patterns: list[str] | None = None,
    max_depth: int = 6,
    root_token_threshold: int = 1500,
    skill_desc_token_threshold: int = 120,
    depth_threshold: int = 2,
) -> dict[str, Any]:
    """Read-only audit combining discovery with ranked evidence-backed findings."""
    disc = run_discover(
        root,
        tokenizer,
        git_ref=git_ref,
        include_patterns=include_patterns,
        max_depth=max_depth,
    )
    findings: list[dict[str, Any]] = []
    files_by_path = {f["path"]: f for f in disc["files"]}

    if disc["symlinks"]["escaped"]:
        findings.append(
            {
                "id": "AUD-SYMLINK-ESCAPE",
                "severity": "high",
                "category": "security_boundary",
                "finding_type": "structural_defect",
                "title": "Symlink(s) pointing outside authorized root were blocked",
                "measured_evidence": {
                    "count": len(disc["symlinks"]["escaped"]),
                    "paths": [s["path"] for s in disc["symlinks"]["escaped"]],
                },
                "recommendation": (
                    "Remove or replace external symlinks with contained repository files so agents "
                    "cannot escape repository boundaries."
                ),
            }
        )

    if disc["links"]["circular_links"]:
        findings.append(
            {
                "id": "AUD-CIRCULAR-LINKS",
                "severity": "high",
                "category": "reference_graph",
                "finding_type": "structural_defect",
                "title": "Circular relative Markdown links detected",
                "measured_evidence": {
                    "count": len(disc["links"]["circular_links"]),
                    "cycles": disc["links"]["circular_links"],
                },
                "recommendation": (
                    "Break circular instruction links by designating one canonical source and "
                    "pointing downward in a shallow DAG."
                ),
            }
        )

    if disc["links"]["missing_links"]:
        findings.append(
            {
                "id": "AUD-MISSING-LINKS",
                "severity": "medium",
                "category": "reference_graph",
                "finding_type": "structural_defect",
                "title": "Broken relative Markdown links detected",
                "measured_evidence": {
                    "count": len(disc["links"]["missing_links"]),
                    "links": disc["links"]["missing_links"][:20],
                },
                "recommendation": "Fix or remove broken relative links so agents do not waste turns on missing files.",
            }
        )

    if disc["links"]["out_of_scope_links"]:
        findings.append(
            {
                "id": "AUD-OUT-OF-SCOPE-LINKS",
                "severity": "medium",
                "category": "security_boundary",
                "finding_type": "structural_defect",
                "title": "Relative links attempting to escape root directory",
                "measured_evidence": {
                    "count": len(disc["links"]["out_of_scope_links"]),
                    "links": disc["links"]["out_of_scope_links"][:20],
                },
                "recommendation": "Keep all instruction and skill references self-contained within the authorized root.",
            }
        )

    # Large root entry points
    tok_dict = disc["tokenizer"]
    u = _unit_info(tok_dict)
    threshold_finding_type = "approximate_threshold" if tok_dict["approximate"] else "measured_threshold"
    approx_title_suffix = (
        f" (approximate {u['plural']}; threshold calibrated for tokens)"
        if tok_dict["approximate"]
        else ""
    )
    root_files = [
        f for f in disc["files"]
        if f["classification"]["kind"] in ("root_instruction", "root_override")
    ]
    for rf in root_files:
        if rf["tokens"] > root_token_threshold:
            sev = "high" if rf["tokens"] > root_token_threshold * 2 else "medium"
            findings.append(
                {
                    "id": f"AUD-LARGE-ROOT:{rf['path']}",
                    "severity": sev,
                    "category": "startup_overhead",
                    "finding_type": threshold_finding_type,
                    "title": f"Large root instruction entry point: {rf['path']}{approx_title_suffix}",
                    "measured_evidence": {
                        "path": rf["path"],
                        "tokens": rf["tokens"],
                        "unit": u["unit"],
                        "count_kind": u["count_kind"],
                        "lines": rf["lines"],
                        "threshold_tokens": root_token_threshold,
                    },
                    "recommendation": (
                        "Keep universal boundaries and compact routing in the root file; move "
                        "task-specific checklists to conditionally loaded references without "
                        "creating new mandatory startup reads."
                    ),
                }
            )

    # Overly broad mandatory reading chains
    if disc["mandatory_read_directives"]:
        all_targets = sorted(
            {t for d in disc["mandatory_read_directives"] for t in d["targets"]}
        )
        mandatory_target_tokens = sum(
            files_by_path[t]["tokens"] for t in all_targets if t in files_by_path
        )
        if len(all_targets) >= 2 or mandatory_target_tokens >= 1000:
            findings.append(
                {
                    "id": "AUD-MANDATORY-CHAIN",
                    "severity": "high" if mandatory_target_tokens >= 2500 else "medium",
                    "category": "mandatory_chain",
                    "finding_type": threshold_finding_type,
                    "title": (
                        f"Root instruction file mandates reading large or multiple secondary files"
                        f"{approx_title_suffix}"
                    ),
                    "measured_evidence": {
                        "directive_count": len(disc["mandatory_read_directives"]),
                        "target_files": all_targets,
                        "target_tokens": mandatory_target_tokens,
                        "unit": u["unit"],
                        "count_kind": u["count_kind"],
                    },
                    "recommendation": (
                        "Convert unconditionally mandatory secondary reads into task-triggered "
                        "conditional reads, preserving essential safety rules in the root file."
                    ),
                }
            )

    # Deep reference chains
    if disc["summary"]["max_reference_depth"] > depth_threshold:
        findings.append(
            {
                "id": "AUD-DEEP-REFERENCES",
                "severity": "medium",
                "category": "progressive_disclosure",
                "finding_type": "measured_threshold",
                "title": "Instruction reference chain exceeds recommended depth",
                "measured_evidence": {
                    "max_reference_depth": disc["summary"]["max_reference_depth"],
                    "threshold": depth_threshold,
                },
                "recommendation": (
                    "Link directly from the entry point to task-specific references (target depth <= 2) "
                    "instead of chaining through intermediate hub documents."
                ),
            }
        )

    # Duplicated blocks / files
    red = disc["redundancy"]
    if red["duplicate_file_groups"] > 0 or red["duplicate_paragraph_blocks"] > 0:
        findings.append(
            {
                "id": "AUD-DUPLICATION",
                "severity": "medium" if red["estimated_redundant_tokens"] >= 300 else "low",
                "category": "redundancy",
                "finding_type": threshold_finding_type,
                "title": f"Duplicated instruction files or paragraphs detected{approx_title_suffix}",
                "measured_evidence": {
                    "duplicate_file_groups": red["duplicate_file_groups"],
                    "duplicate_paragraph_blocks": red["duplicate_paragraph_blocks"],
                    "estimated_redundant_tokens": red["estimated_redundant_tokens"],
                    "unit": u["unit"],
                    "count_kind": u["count_kind"],
                    "top_duplicate_paragraphs": red["top_duplicate_paragraphs"][:5],
                },
                "recommendation": (
                    "Consolidate repeated rules into one authoritative location and link to it "
                    "rather than copying paragraphs across instruction files."
                ),
            }
        )

    # Oversized skill core files & discovery descriptions
    for sk in disc["skills"]:
        if sk["full_tokens"] > root_token_threshold:
            sev = "high" if sk["full_tokens"] > root_token_threshold * 2 else "medium"
            findings.append(
                {
                    "id": f"AUD-LARGE-SKILL:{sk['path']}",
                    "severity": sev,
                    "category": "startup_overhead",
                    "finding_type": threshold_finding_type,
                    "title": f"Large core skill definition: {sk['path']}{approx_title_suffix}",
                    "measured_evidence": {
                        "path": sk["path"],
                        "full_tokens": sk["full_tokens"],
                        "body_tokens": sk["body_tokens"],
                        "unit": u["unit"],
                        "count_kind": u["count_kind"],
                        "threshold_tokens": root_token_threshold,
                    },
                    "recommendation": (
                        "Keep SKILL.md focused on core workflow and routing; move detailed "
                        "examples and edge-case tables into optional references/ files."
                    ),
                }
            )
        if sk["description_tokens"] > skill_desc_token_threshold:
            findings.append(
                {
                    "id": f"AUD-SKILL-DESC:{sk['path']}",
                    "severity": "medium" if sk["description_tokens"] > skill_desc_token_threshold * 2 else "low",
                    "category": "skill_discovery",
                    "finding_type": threshold_finding_type,
                    "title": f"Oversized skill discovery description: {sk['path']}{approx_title_suffix}",
                    "measured_evidence": {
                        "path": sk["path"],
                        "description_tokens": sk["description_tokens"],
                        "unit": u["unit"],
                        "count_kind": u["count_kind"],
                        "threshold_tokens": skill_desc_token_threshold,
                    },
                    "recommendation": (
                        "Tighten the frontmatter description to crisp trigger conditions and exclusions "
                        "since it is loaded into skill discovery catalogs on every session."
                    ),
                }
            )

    # Multi-agent root duplication
    if len(root_files) >= 2 and (
        red["duplicate_file_groups"] > 0 or red["duplicate_paragraph_blocks"] > 0
    ):
        root_paths = sorted(f["path"] for f in root_files)
        findings.append(
            {
                "id": "AUD-MULTI-AGENT-PARITY",
                "severity": "medium",
                "category": "multi_agent_parity",
                "finding_type": "qualitative_recommendation",
                "title": "Multiple agent root entry points coexist with duplicated content",
                "measured_evidence": {
                    "root_entry_points": root_paths,
                    "combined_root_tokens": sum(f["tokens"] for f in root_files),
                    "unit": u["unit"],
                    "count_kind": u["count_kind"],
                },
                "recommendation": (
                    "Maintain one canonical root instruction file (e.g., AGENTS.md) and keep "
                    "agent-specific adapters thin with only agent-specific deltas."
                ),
            }
        )

    sev_rank = {"high": 0, "medium": 1, "low": 2}
    findings.sort(key=lambda f: (sev_rank.get(f["severity"], 9), f["id"]))

    return {
        "schema_version": 1,
        "command": "audit",
        "measured_at_utc": disc["measured_at_utc"],
        "root": disc["root"],
        "source": disc["source"],
        "tokenizer": tok_dict,
        "unit": tok_dict["unit"],
        "count_kind": tok_dict["count_kind"],
        "terminology_note": tok_dict["terminology_note"],
        "measurement_type": "modeled_static_instructions",
        "disclaimer": static_disclaimer(tok_dict),
        "thresholds": {
            "root_token_threshold": root_token_threshold,
            "skill_desc_token_threshold": skill_desc_token_threshold,
            "depth_threshold": depth_threshold,
        },
        "measured_metrics": disc["summary"],
        "findings_count": len(findings),
        "findings": findings,
        "discovery": disc,
    }


def _render_discover(data: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tok = data["tokenizer"]
    u = _unit_info(tok)
    if fmt == "csv":
        buf = io.StringIO()
        count_col = (
            "tokens"
            if u["count_kind"] == "exact_tokens"
            else ("whitespace_units" if u["count_kind"] == "whitespace_units" else "utf8_bytes")
        )
        fields = [
            "path",
            "kind",
            "agents",
            "scope",
            "loading",
            "count_kind",
            "unit",
            count_col,
            "bytes",
            "lines",
            "line_endings",
            "sha256",
            "outgoing_link_count",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for f in data["files"]:
            c = f["classification"]
            writer.writerow(
                {
                    "path": f["path"],
                    "kind": c["kind"],
                    "agents": ";".join(c["agents"]),
                    "scope": c["scope"],
                    "loading": c["loading"],
                    "count_kind": u["count_kind"],
                    "unit": u["unit"],
                    count_col: f["tokens"],
                    "bytes": f["bytes"],
                    "lines": f["lines"],
                    "line_endings": f["line_endings"],
                    "sha256": f["sha256"],
                    "outgoing_link_count": len(f["outgoing_links"]),
                }
            )
        return buf.getvalue()

    s = data["summary"]
    src = data["source"]
    subdir_note = f" | Subdir: `{src['git_subdir']}`" if src.get("git_subdir") else ""
    if fmt == "markdown":
        lines = [
            f"# Context Efficiency Discovery (`{Path(data['root']).name}`)",
            "",
            f"- Measurement: **{u['display']}**",
            f"- Source: `{src['read_source']}`{subdir_note} | Content SHA-256: `{src['content_sha256'][:12]}`",
            f"- {data['disclaimer']}",
            "",
            "| Metric | Value |",
            "| --- | ---: |",
            f"| Instruction entry points | {s['instruction_entry_points']} |",
            f"| Root instruction {u['plural']} | {s['root_instruction_tokens']:,} |",
            f"| Skills discovered | {s['skills_count']} |",
            f"| Skill discovery {u['plural']} (descriptions) | {s['skill_discovery_tokens']:,} |",
            f"| Unique corpus files | {s['unique_corpus_files']} |",
            f"| Unique corpus {u['plural']} | {s['unique_corpus_tokens']:,} |",
            f"| Max reference depth | {s['max_reference_depth']} |",
            f"| Circular / Missing / Out-of-scope links | {s['circular_links_count']} / {s['missing_links_count']} / {s['out_of_scope_links_count']} |",
            f"| Symlinks (contained / escaped / broken) | {s['symlinks_contained_count']} / {s['symlinks_escaped_count']} / {s['symlinks_broken_count']} |",
            f"| Excluded secret files | {s['excluded_secret_files_count']} |",
            f"| Estimated redundant {u['plural']} | {s['estimated_redundant_tokens']:,} |",
            "",
            "## Discovered Files",
            "",
            f"| Path | Kind | Loading | {u['col_header']} | Lines |",
            "| --- | --- | --- | ---: | ---: |",
        ]
        for f in data["files"]:
            c = f["classification"]
            lines.append(
                f"| `{f['path']}` | {c['kind']} | {c['loading']} | {f['tokens']:,} | {f['lines']} |"
            )
        return "\n".join(lines) + "\n"

    # summary
    unit_s = u["short"]
    lines = [
        f"Context Discovery | {data['root']}",
        f"Measurement: {u['display']}",
        f"Source: {src['read_source']} (sha256: {src['content_sha256'][:12]})",
        f"  Entry points:            {s['instruction_entry_points']} (root: {s['root_instruction_files']}, skills: {s['skills_count']})",
        f"  Root instruction:        {s['root_instruction_tokens']:,} {unit_s}",
        f"  Skill discovery:         {s['skill_discovery_tokens']:,} {unit_s} (full SKILL.md: {s['skill_full_tokens']:,} {unit_s})",
        f"  Unique corpus:           {s['unique_corpus_tokens']:,} {unit_s} across {s['unique_corpus_files']} files",
        f"  Max reference depth:     {s['max_reference_depth']}",
        f"  Links (circ/miss/oob):   {s['circular_links_count']} / {s['missing_links_count']} / {s['out_of_scope_links_count']}",
        f"  Symlinks (ok/esc/brk):   {s['symlinks_contained_count']} / {s['symlinks_escaped_count']} / {s['symlinks_broken_count']}",
        f"  Excluded secret files:   {s['excluded_secret_files_count']}",
        f"  Estimated redundancy:    {s['estimated_redundant_tokens']:,} {unit_s} ({s['duplicate_paragraph_blocks']} dup paragraphs)",
    ]
    return "\n".join(lines) + "\n"


def _render_measure(data: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tok = data["tokenizer"]
    u = _unit_info(tok)
    if fmt == "csv":
        buf = io.StringIO()
        sfx = (
            "tokens"
            if u["count_kind"] == "exact_tokens"
            else ("whitespace_units" if u["count_kind"] == "whitespace_units" else "utf8_bytes")
        )
        fields = [
            "label",
            "project_name",
            "measurement_scope",
            "read_source",
            "commit_sha",
            "tokenizer",
            "encoding",
            "count_kind",
            "unit",
            "scenario_id",
            "category",
            "title",
            "auto_loaded_file_count",
            "explicit_read_count",
            "total_file_count",
            f"auto_loaded_{sfx}",
            f"explicit_read_{sfx}",
            f"conditional_task_{sfx}",
            f"skill_discovery_{sfx}",
            f"skill_activation_{sfx}",
            "max_reference_depth",
            f"total_modeled_{sfx}",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sc in data.get("scenarios", []):
            writer.writerow(
                {
                    "label": data["label"],
                    "project_name": data["project_name"],
                    "measurement_scope": data["measurement_scope"],
                    "read_source": data["source"]["read_source"],
                    "commit_sha": data["source"].get("commit_sha") or "",
                    "tokenizer": tok["name"],
                    "encoding": tok["encoding"],
                    "count_kind": u["count_kind"],
                    "unit": u["unit"],
                    "scenario_id": sc["id"],
                    "category": sc["category"],
                    "title": sc["title"],
                    "auto_loaded_file_count": sc["auto_loaded_file_count"],
                    "explicit_read_count": sc["explicit_read_count"],
                    "total_file_count": sc["total_file_count"],
                    f"auto_loaded_{sfx}": sc["auto_loaded_tokens"],
                    f"explicit_read_{sfx}": sc["explicit_read_tokens"],
                    f"conditional_task_{sfx}": sc["conditional_task_tokens"],
                    f"skill_discovery_{sfx}": sc["skill_discovery_tokens"],
                    f"skill_activation_{sfx}": sc["skill_activation_tokens"],
                    "max_reference_depth": sc["max_reference_depth"],
                    f"total_modeled_{sfx}": sc["total_modeled_tokens"],
                }
            )
        return buf.getvalue()

    s = data["summary"]
    unit_s = u["short"]
    if fmt == "markdown":
        lines = [
            f"# Context Measurement: `{data['project_name']}` ({data['label']})",
            "",
            f"- Scope: `{data['measurement_scope']}` | Measurement: **{u['display']}**",
            f"- Source: `{data['source']['read_source']}` | Commit: `{data['source'].get('commit_sha') or 'N/A'}` | Content SHA-256: `{data['source']['content_sha256'][:12]}`",
            f"- {static_disclaimer(tok)}",
            "",
            "| Metric | Value |",
            "| --- | ---: |",
            f"| Root instruction {u['plural']} | {s['root_instruction_tokens']:,} |",
            f"| Auto-loaded {u['plural']} | {s['auto_loaded_tokens']:,} |",
            f"| Mandatory startup {u['plural']} | {s['mandatory_startup_tokens']:,} |",
            f"| Skill discovery {u['plural']} | {s['skill_discovery_tokens']:,} |",
            f"| Modeled routine scenario avg ({s['routine_scenario_count']}) | {s['routine_avg_tokens']:,.1f} |",
            f"| Modeled specialist scenario avg ({s['specialist_scenario_count']}) | {s['specialist_avg_tokens']:,.1f} |",
            f"| Modeled all-scenario mean / median | {s['all_scenario_mean_tokens']:,.1f} / {s['all_scenario_median_tokens']:,.1f} |",
            f"| Worst-case scenario (`{s['worst_case_scenario_id']}`) | {s['worst_case_scenario_tokens']:,} |",
            f"| Unique applicable corpus ({s['unique_corpus_files']} files) | {s['unique_corpus_tokens']:,} |",
            f"| Max reference depth | {s['max_reference_depth']} |",
            f"| Estimated redundant {u['plural']} | {s['estimated_redundant_tokens']:,} |",
            "",
            "## Modeled Scenarios",
            "",
            f"| ID | Category | Title | Total ({unit_s}) | Auto / Explicit ({unit_s}) | Reads (tot/exp) | Depth |",
            "| --- | --- | --- | ---: | ---: | :---: | ---: |",
        ]
        for sc in data.get("scenarios", []):
            lines.append(
                f"| {sc['id']} | {sc['category']} | {sc['title']} | {sc['total_modeled_tokens']:,} | "
                f"{sc['auto_loaded_tokens']:,} / {sc['explicit_read_tokens']:,} | "
                f"{sc['total_file_count']}/{sc['explicit_read_count']} | {sc['max_reference_depth']} |"
            )
        return "\n".join(lines) + "\n"

    lines = [
        f"Context Measurement [{data['label']}] | {data['project_name']} ({data['measurement_scope']})",
        f"Measurement: {u['display']}",
        f"Source: {data['source']['read_source']} | Commit: {data['source'].get('commit_sha') or 'N/A'} | Hash: {data['source']['content_sha256'][:12]}",
        f"  Root instruction:      {s['root_instruction_tokens']:,} {unit_s}",
        f"  Auto-loaded:           {s['auto_loaded_tokens']:,} {unit_s} ({s['mandatory_startup_auto_loaded_files']} files)",
        f"  Mandatory startup:     {s['mandatory_startup_tokens']:,} {unit_s} ({s['mandatory_startup_total_files']} files, {s['mandatory_startup_explicit_reads']} explicit)",
        f"  Skill discovery:       {s['skill_discovery_tokens']:,} {unit_s}",
        f"  Routine avg ({s['routine_scenario_count']}):       {s['routine_avg_tokens']:,.1f} {unit_s} (modeled)",
        f"  Specialist avg ({s['specialist_scenario_count']}):    {s['specialist_avg_tokens']:,.1f} {unit_s} (modeled)",
        f"  Mean / Median:         {s['all_scenario_mean_tokens']:,.1f} / {s['all_scenario_median_tokens']:,.1f} {unit_s} (modeled)",
        f"  Worst-case:            {s['worst_case_scenario_id']} ({s['worst_case_scenario_tokens']:,} {unit_s})",
        f"  Unique corpus:         {s['unique_corpus_tokens']:,} {unit_s} ({s['unique_corpus_files']} files, depth {s['max_reference_depth']})",
        f"  Estimated redundancy:  {s['estimated_redundant_tokens']:,} {unit_s}",
    ]
    return "\n".join(lines) + "\n"


def _render_compare(data: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tok = data["tokenizer"]
    u = _unit_info(tok)
    if fmt == "csv":
        buf = io.StringIO()
        if u["count_kind"] == "exact_tokens":
            base_c, cand_c, delta_c, pct_c, reg_c = (
                "baseline_tokens",
                "candidate_tokens",
                "token_delta",
                "token_pct_change",
                "token_regression",
            )
        elif u["count_kind"] == "whitespace_units":
            base_c, cand_c, delta_c, pct_c, reg_c = (
                "baseline_whitespace_units",
                "candidate_whitespace_units",
                "whitespace_unit_delta",
                "whitespace_unit_pct_change",
                "unit_regression",
            )
        else:
            base_c, cand_c, delta_c, pct_c, reg_c = (
                "baseline_utf8_bytes",
                "candidate_utf8_bytes",
                "utf8_byte_delta",
                "utf8_byte_pct_change",
                "byte_regression",
            )
        fields = [
            "scenario_id",
            "category",
            "title",
            "count_kind",
            "unit",
            base_c,
            cand_c,
            delta_c,
            pct_c,
            "baseline_total_files",
            "candidate_total_files",
            "file_delta",
            "baseline_explicit_reads",
            "candidate_explicit_reads",
            "explicit_read_delta",
            reg_c,
        ]
        writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for sc in data["scenarios"]:
            pct_val = "N/A" if sc["token_pct_change"] is None else sc["token_pct_change"]
            writer.writerow(
                {
                    "scenario_id": sc["scenario_id"],
                    "category": sc["category"],
                    "title": sc["title"],
                    "count_kind": u["count_kind"],
                    "unit": u["unit"],
                    base_c: sc["baseline_tokens"],
                    cand_c: sc["candidate_tokens"],
                    delta_c: sc["token_delta"],
                    pct_c: pct_val,
                    "baseline_total_files": sc["baseline_total_files"],
                    "candidate_total_files": sc["candidate_total_files"],
                    "file_delta": sc["file_delta"],
                    "baseline_explicit_reads": sc["baseline_explicit_reads"],
                    "candidate_explicit_reads": sc["candidate_explicit_reads"],
                    "explicit_read_delta": sc["explicit_read_delta"],
                    reg_c: sc["token_regression"],
                }
            )
        return buf.getvalue()

    w = data["weighting_method"]
    diag = data["diagnostics"]
    proj = data["projections"]
    wm = proj["weighted_model"]
    um = proj["unweighted_equal_scenario_mean"]
    unit_s = u["short"]
    w_r = int(round(w["routine_weight"] * 100))
    w_s = int(round(w["specialist_weight"] * 100))

    metric_labels = [
        ("root_instruction_tokens", f"Root instruction ({unit_s})"),
        ("auto_loaded_tokens", f"Auto-loaded ({unit_s})"),
        ("mandatory_startup_tokens", f"Mandatory startup ({unit_s})"),
        ("routine_avg_tokens", f"Routine avg ({unit_s})"),
        ("specialist_avg_tokens", f"Specialist avg ({unit_s})"),
        ("weighted_avg_tokens", f"Weighted avg ({w_r}/{w_s}) ({unit_s})"),
        ("all_scenario_mean_tokens", f"Unweighted scenario mean ({unit_s})"),
        ("all_scenario_median_tokens", f"Scenario median ({unit_s})"),
        ("worst_case_scenario_tokens", f"Worst-case scenario ({unit_s})"),
        ("unique_corpus_tokens", f"Unique corpus ({unit_s})"),
        ("skill_discovery_tokens", f"Skill discovery ({unit_s})"),
        ("max_reference_depth", "Max reference depth"),
    ]

    if fmt == "markdown":
        lines = [
            f"# Context Efficiency Comparison (`{data['project_name']}`: `{data['baseline_label']}` vs `{data['candidate_label']}`)",
            "",
            f"- Measurement: **{u['display']}**",
            f"- {data['disclaimer']}",
            "",
            "## Summary Metrics",
            "",
            "| Metric | Baseline | Candidate | Delta |",
            "| --- | ---: | ---: | ---: |",
        ]
        for key, label in metric_labels:
            m = data["metrics"][key]
            lines.append(
                f"| {label} | {m['baseline']:,.1f} | {m['candidate']:,.1f} | "
                f"{fmt_delta(m['baseline'], m['candidate'])} |"
            )
        lines.extend(
            [
                "",
                "## Diagnostics",
                "",
                f"- Context displacement detected: `{'YES' if diag['context_displacement_detected'] else 'no'}`",
                f"- Smaller root with higher task context: `{'YES' if diag['smaller_root_higher_task_context'] else 'no'}`",
                f"- Larger root legitimately reducing task context: `{'YES' if diag['larger_root_lower_task_context'] else 'no'}`",
                f"- Regressed scenarios: `{diag['token_regressions_count']}`",
            ]
        )
        for reason in diag["displacement_reasons"]:
            lines.append(f"  - {reason}")
        if "traceability" in data:
            tr = data["traceability"]
            lines.append(
                f"- Traceability blocking defects: `{tr['blocking_defects_count']}` (valid: `{tr['valid']}`)"
            )
        lines.extend(
            [
                "",
                "## Per-Scenario Comparison",
                "",
                f"| ID | Category | Title | Base ({unit_s}) | Cand ({unit_s}) | Delta | Reads (tot/exp) | Reg? |",
                "| --- | --- | --- | ---: | ---: | ---: | :---: | :---: |",
            ]
        )
        for sc in data["scenarios"]:
            lines.append(
                f"| {sc['scenario_id']} | {sc['category']} | {sc['title']} | "
                f"{sc['baseline_tokens']:,} | {sc['candidate_tokens']:,} | "
                f"{fmt_delta(sc['baseline_tokens'], sc['candidate_tokens'])} | "
                f"{sc['baseline_total_files']}/{sc['baseline_explicit_reads']} -> "
                f"{sc['candidate_total_files']}/{sc['candidate_explicit_reads']} | "
                f"{'YES' if sc['token_regression'] else 'no'} |"
            )
        lines.extend(
            [
                "",
                f"## {u['projection_heading']}",
                "",
                f"> {proj['disclaimer']}",
                "",
                f"| Weighting Model | Saved ({unit_s}) / task | 10 tasks | 100 tasks | 500 tasks | 1,000 tasks |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
                f"| Weighted ({w_r}/{w_s}) | "
                f"{wm['saved_tokens_per_task']:,.1f} | {wm['by_fresh_task_count']['10']:,} | "
                f"{wm['by_fresh_task_count']['100']:,} | {wm['by_fresh_task_count']['500']:,} | "
                f"{wm['by_fresh_task_count']['1000']:,} |",
                f"| Unweighted equal-scenario mean ({um['scenario_count']}) | "
                f"{um['saved_tokens_per_task']:,.1f} | {um['by_fresh_task_count']['10']:,} | "
                f"{um['by_fresh_task_count']['100']:,} | {um['by_fresh_task_count']['500']:,} | "
                f"{um['by_fresh_task_count']['1000']:,} |",
            ]
        )
        return "\n".join(lines) + "\n"

    lines = [
        f"Context Comparison | {data['project_name']}: {data['baseline_label']} -> {data['candidate_label']}",
        f"Measurement: {u['display']}",
    ]
    for key, label in metric_labels:
        m = data["metrics"][key]
        lines.append(
            f"  {label:<34} {m['baseline']:>9,.1f} -> {m['candidate']:>9,.1f}  {fmt_delta(m['baseline'], m['candidate'])}"
        )
    lines.append(
        f"  Displacement detected:             {'YES' if diag['context_displacement_detected'] else 'no'} "
        f"(regressions: {diag['token_regressions_count']})"
    )
    if diag["larger_root_lower_task_context"]:
        lines.append("  Positive signal:                   Larger root legitimately reduced total task context")
    lines.append(
        f"  Illustrative saved/task ({w_r}/{w_s}):   {wm['saved_tokens_per_task']:,.1f} {unit_s} "
        f"(100 tasks: {wm['by_fresh_task_count']['100']:,}, 1,000 tasks: {wm['by_fresh_task_count']['1000']:,})"
    )
    lines.append(f"  Note: {proj['disclaimer']}")
    return "\n".join(lines) + "\n"


def _render_audit(data: dict[str, Any], fmt: str) -> str:
    if fmt == "json":
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    tok = data["tokenizer"]
    u = _unit_info(tok)
    if fmt == "csv":
        buf = io.StringIO()
        fields = [
            "id",
            "severity",
            "category",
            "finding_type",
            "count_kind",
            "unit",
            "title",
            "recommendation",
        ]
        writer = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for f in data["findings"]:
            row = {k: f[k] for k in ("id", "severity", "category", "finding_type", "title", "recommendation")}
            row["count_kind"] = u["count_kind"]
            row["unit"] = u["unit"]
            writer.writerow(row)
        return buf.getvalue()

    m = data["measured_metrics"]
    unit_s = u["short"]
    if fmt == "markdown":
        lines = [
            f"# Context Efficiency Audit (`{Path(data['root']).name}`)",
            "",
            f"- Measurement: **{u['display']}**",
            f"- {data['disclaimer']}",
            "",
            f"## {u['audit_heading']}",
            "",
            f"- Root instruction {u['plural']}: **{m['root_instruction_tokens']:,}**",
            f"- Skill discovery {u['plural']}: **{m['skill_discovery_tokens']:,}** ({m['skills_count']} skills)",
            f"- Unique instruction corpus: **{m['unique_corpus_tokens']:,}** {unit_s} across {m['unique_corpus_files']} files",
            f"- Max reference depth: **{m['max_reference_depth']}**",
            f"- Estimated redundant {u['plural']}: **{m['estimated_redundant_tokens']:,}**",
            "",
            f"## Ranked Findings ({data['findings_count']})",
            "",
        ]
        if not data["findings"]:
            lines.append("No structural defects or threshold findings detected.")
        else:
            lines.append("| Severity | Type | ID | Finding | Recommendation |")
            lines.append("| --- | --- | --- | --- | --- |")
            for f in data["findings"]:
                lines.append(
                    f"| `{f['severity']}` | `{f['finding_type']}` | `{f['id']}` | "
                    f"{f['title']} | {f['recommendation']} |"
                )
        return "\n".join(lines) + "\n"

    skill_seg = (
        f" | skill_core={m['skill_full_tokens']:,} {unit_s} | skill_discovery={m['skill_discovery_tokens']:,} {unit_s}"
        if m["skills_count"] > 0
        else ""
    )
    summary_prefix = (
        "Exact tokens"
        if u["count_kind"] == "exact_tokens"
        else f"Measured {u['plural']}"
    )
    lines = [
        f"Context Efficiency Audit | {data['root']}",
        f"Measurement: {u['display']}",
        f"{summary_prefix}: root={m['root_instruction_tokens']:,} {unit_s}{skill_seg} | "
        f"corpus={m['unique_corpus_tokens']:,} {unit_s} ({m['unique_corpus_files']} files) | depth={m['max_reference_depth']}",
        f"Findings ({data['findings_count']}):",
    ]
    if not data["findings"]:
        lines.append("  (none)")
    else:
        for f in data["findings"]:
            lines.append(f"  [{f['severity'].upper()}] ({f['finding_type']}) {f['id']}: {f['title']}")
            lines.append(f"         Recommendation: {f['recommendation']}")
    return "\n".join(lines) + "\n"


def write_output(text: str, out_path: str | None) -> None:
    if out_path:
        dest = Path(out_path).expanduser().resolve()
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(text)


def _load_or_measure_input(
    path_str: str,
    tokenizer: Tokenizer,
    label: str,
) -> dict[str, Any]:
    """Load an existing measure JSON report OR measure a file/directory directly."""
    p = Path(path_str).expanduser().resolve()
    if not p.exists():
        raise ConfigError(f"Input path not found: {path_str}")
    if p.is_file() and p.suffix.lower() == ".json":
        try:
            payload = json.loads(p.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"Invalid JSON file '{path_str}': {exc}") from exc
        if isinstance(payload, dict) and payload.get("command") == "measure" and "summary" in payload:
            return payload
        raise ConfigError(
            f"JSON file '{path_str}' is not a 'measure' report. "
            "Pass a measure JSON report, or use --repo with --base/--head and --manifest."
        )
    if p.is_file():
        return measure_single_file(p, tokenizer, label=label)
    return measure_directory(p, tokenizer, label=label)


def _apply_subdir(base: Path, subdir: str | None) -> Path:
    if not subdir:
        return base
    norm = normalize_rel_path(subdir)
    return base.expanduser() / Path(*norm.split("/"))


def cmd_discover(args: argparse.Namespace) -> int:
    tokenizer = load_tokenizer(args.tokenizer, args.encoding)
    data = run_discover(
        Path(args.root),
        tokenizer,
        git_ref=args.git_ref,
        include_patterns=args.include,
        max_depth=args.max_depth,
    )
    write_output(_render_discover(data, args.format), args.out)
    return EXIT_OK


def cmd_measure(args: argparse.Namespace) -> int:
    tokenizer = load_tokenizer(args.tokenizer, args.encoding)
    if args.manifest:
        repo_path = Path(args.repo) if args.repo else (Path(args.target) if args.target else None)
        if repo_path is None:
            raise ConfigError("When using --manifest, provide --repo <path> (or positional repo path).")
        effective_repo = _apply_subdir(repo_path, args.subdir)
        data = measure_manifest(
            effective_repo,
            Path(args.manifest),
            tokenizer,
            git_ref=args.git_ref,
            label=args.label,
        )
    elif args.repo:
        effective_repo = _apply_subdir(Path(args.repo), args.subdir)
        data = measure_directory(
            effective_repo,
            tokenizer,
            git_ref=args.git_ref,
            label=args.label,
            include_patterns=args.include,
        )
    elif args.target:
        raw_target = _apply_subdir(Path(args.target), args.subdir)
        expanded = raw_target.expanduser()
        if args.git_ref and not expanded.exists():
            # Allow measuring a directory deleted in worktree at an older Git ref.
            data = measure_directory(
                raw_target,
                tokenizer,
                git_ref=args.git_ref,
                label=args.label,
                include_patterns=args.include,
            )
        else:
            target_p = expanded.resolve()
            if not target_p.exists():
                raise ConfigError(f"Target path not found: {args.target}")
            if target_p.is_dir():
                data = measure_directory(
                    target_p,
                    tokenizer,
                    git_ref=args.git_ref,
                    label=args.label,
                    include_patterns=args.include,
                )
            elif target_p.suffix.lower() == ".json":
                try:
                    parsed = json.loads(target_p.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    raise ConfigError(f"Invalid JSON in '{args.target}': {exc}") from exc
                if isinstance(parsed, dict) and "scenarios" in parsed:
                    data = measure_manifest(
                        target_p.parent,
                        target_p,
                        tokenizer,
                        git_ref=args.git_ref,
                        label=args.label,
                    )
                else:
                    data = measure_single_file(
                        target_p, tokenizer, label=args.label, git_ref=args.git_ref
                    )
            else:
                data = measure_single_file(
                    target_p, tokenizer, label=args.label, git_ref=args.git_ref
                )
    else:
        raise ConfigError("Specify a target path, --repo, or --repo + --manifest.")

    write_output(_render_measure(data, args.format), args.out)
    return EXIT_OK


def cmd_compare(args: argparse.Namespace) -> int:
    has_git_mode = bool(args.repo or args.base or args.head)
    has_pair_mode = bool(args.baseline or args.candidate)
    if has_git_mode and has_pair_mode:
        raise ConfigError("Use either --baseline/--candidate OR --repo/--base/--head, not both.")
    if args.subdir and not args.repo:
        raise ConfigError("--subdir requires --repo.")

    repo_root_for_trace: Path | None = None
    trace_git_scope: GitScope | None = None
    if has_git_mode:
        if not (args.repo and args.base and args.head):
            raise ConfigError("Git ref comparison requires --repo, --base, and --head.")
        tokenizer = load_tokenizer(args.tokenizer, args.encoding)
        effective_repo = _apply_subdir(Path(args.repo), args.subdir)
        repo_root_for_trace = effective_repo
        if args.manifest:
            head_manifest = Path(args.head_manifest) if args.head_manifest else Path(args.manifest)
            base_report = measure_manifest(
                effective_repo, Path(args.manifest), tokenizer, git_ref=args.base, label=args.base
            )
            cand_report = measure_manifest(
                effective_repo, head_manifest, tokenizer, git_ref=args.head, label=args.head
            )
        else:
            base_report = measure_directory(
                effective_repo, tokenizer, git_ref=args.base, label=args.base
            )
            cand_report = measure_directory(
                effective_repo, tokenizer, git_ref=args.head, label=args.head
            )
        if args.traceability:
            trace_git_scope = resolve_git_scope(effective_repo, args.head, require_tree=True)
    elif has_pair_mode:
        if not (args.baseline and args.candidate):
            raise ConfigError("Comparison requires both --baseline and --candidate.")
        # Only load tokenizer if either input is not already a JSON measure report
        b_p = Path(args.baseline).expanduser().resolve()
        c_p = Path(args.candidate).expanduser().resolve()
        need_tok = not (
            b_p.is_file()
            and c_p.is_file()
            and b_p.suffix.lower() == ".json"
            and c_p.suffix.lower() == ".json"
        )
        tokenizer = load_tokenizer(args.tokenizer, args.encoding) if need_tok else None  # type: ignore[assignment]
        base_report = _load_or_measure_input(args.baseline, tokenizer, label="baseline")
        cand_report = _load_or_measure_input(args.candidate, tokenizer, label="candidate")
        if cand_report.get("repo_path"):
            repo_root_for_trace = Path(cand_report["repo_path"])
    else:
        raise ConfigError("Provide --baseline & --candidate, or --repo & --base & --head.")

    trace_result: dict[str, Any] | None = None
    if args.traceability:
        tr_path = Path(args.traceability).expanduser().resolve()
        if not tr_path.is_file():
            raise ConfigError(f"Traceability matrix file not found: {args.traceability}")
        try:
            tr_raw = json.loads(tr_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"Invalid JSON in traceability file '{args.traceability}': {exc}") from exc
        trace_result = validate_traceability_matrix(
            tr_raw, repo_root=repo_root_for_trace, git_scope=trace_git_scope
        )

    comparison = compare_reports(
        base_report,
        cand_report,
        routine_weight=args.routine_weight,
        specialist_weight=args.specialist_weight,
        traceability_result=trace_result,
    )
    write_output(_render_compare(comparison, args.format), args.out)

    if args.fail_on_regression:
        diag = comparison["diagnostics"]
        trace_bad = bool(trace_result and not trace_result["valid"])
        if diag["token_regressions_count"] > 0 or diag["context_displacement_detected"] or trace_bad:
            return EXIT_RUNTIME_ERROR
    return EXIT_OK


def cmd_audit(args: argparse.Namespace) -> int:
    tokenizer = load_tokenizer(args.tokenizer, args.encoding)
    data = run_audit(
        Path(args.root),
        tokenizer,
        git_ref=args.git_ref,
        include_patterns=args.include,
        max_depth=args.max_depth,
        root_token_threshold=args.root_token_threshold,
        skill_desc_token_threshold=args.skill_desc_token_threshold,
        depth_threshold=args.depth_threshold,
    )
    write_output(_render_audit(data, args.format), args.out)
    return EXIT_OK


def _add_common_flags(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--tokenizer",
        default=DEFAULT_TOKENIZER,
        choices=VALID_TOKENIZERS,
        help="Measurement backend: tiktoken (exact tokens, default), whitespace (whitespace units), or utf8-bytes (UTF-8 bytes).",
    )
    p.add_argument(
        "--encoding",
        default=DEFAULT_ENCODING,
        help="tiktoken encoding name (default: o200k_base).",
    )
    p.add_argument(
        "--format",
        default="summary",
        choices=VALID_FORMATS,
        help="Output format (default: summary).",
    )
    p.add_argument("--out", help="Write formatted output to this path instead of stdout.")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="context_efficiency.py",
        description="Read-only static instruction-context discovery, measurement, audit, and comparison CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_disc = sub.add_parser("discover", help="Discover instruction files, skills, links, and redundancy.")
    p_disc.add_argument("root", help="Repository root or subdirectory to inspect.")
    p_disc.add_argument(
        "--git-ref",
        help="Optional immutable Git ref/commit SHA (scoped strictly to the target directory).",
    )
    p_disc.add_argument("--include", action="append", default=[], help="Extra root-relative path or glob to include.")
    p_disc.add_argument("--max-depth", type=int, default=6, help="Max relative link traversal depth (default: 6).")
    _add_common_flags(p_disc)
    p_disc.set_defaults(func=cmd_discover)

    p_meas = sub.add_parser("measure", help="Measure a file, directory, skill, or benchmark manifest.")
    p_meas.add_argument("target", nargs="?", help="File, repository root, subdirectory, skill dir, or manifest JSON path.")
    p_meas.add_argument("--repo", help="Repository root or subdirectory path (used with --manifest or standalone).")
    p_meas.add_argument("--subdir", help="Optional relative subdirectory inside --repo or target to scope measurements to.")
    p_meas.add_argument("--manifest", help="Frozen JSON benchmark manifest path.")
    p_meas.add_argument(
        "--git-ref",
        help="Optional immutable Git ref/commit SHA (scoped strictly to the target directory).",
    )
    p_meas.add_argument("--label", default="snapshot", help="Measurement snapshot label (default: snapshot).")
    p_meas.add_argument("--include", action="append", default=[], help="Extra root-relative path or glob (dir mode).")
    _add_common_flags(p_meas)
    p_meas.set_defaults(func=cmd_measure)

    p_cmp = sub.add_parser("compare", help="Compare two measure JSON reports, paths, or Git refs.")
    p_cmp.add_argument("--baseline", help="Baseline measure JSON report or file/directory path.")
    p_cmp.add_argument("--candidate", help="Candidate measure JSON report or file/directory path.")
    p_cmp.add_argument("--repo", help="Repository root or subdirectory path for Git ref comparison.")
    p_cmp.add_argument("--subdir", help="Optional relative subdirectory inside --repo to scope Git ref comparison.")
    p_cmp.add_argument("--base", help="Base Git ref/commit SHA (requires --repo).")
    p_cmp.add_argument("--head", help="Head Git ref/commit SHA (requires --repo).")
    p_cmp.add_argument("--manifest", help="Optional benchmark manifest for Git ref comparison.")
    p_cmp.add_argument("--head-manifest", help="Optional separate manifest for --head revision.")
    p_cmp.add_argument("--routine-weight", type=float, default=0.70, help="Routine weight (default: 0.70).")
    p_cmp.add_argument("--specialist-weight", type=float, default=0.30, help="Specialist weight (default: 0.30).")
    p_cmp.add_argument("--traceability", help="Optional traceability matrix JSON to check for blocking defects.")
    p_cmp.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="Exit with code 1 if regressions, context displacement, or traceability defects are found.",
    )
    _add_common_flags(p_cmp)
    p_cmp.set_defaults(func=cmd_compare)

    p_aud = sub.add_parser("audit", help="Run discovery plus ranked evidence-backed efficiency findings.")
    p_aud.add_argument("root", help="Repository root or skill subdirectory to audit.")
    p_aud.add_argument(
        "--git-ref",
        help="Optional immutable Git ref/commit SHA (scoped strictly to the target directory).",
    )
    p_aud.add_argument("--include", action="append", default=[], help="Extra root-relative path or glob to include.")
    p_aud.add_argument("--max-depth", type=int, default=6, help="Max relative link traversal depth (default: 6).")
    p_aud.add_argument("--root-token-threshold", type=int, default=1500, help="Large root file threshold (default: 1500).")
    p_aud.add_argument("--skill-desc-token-threshold", type=int, default=120, help="Oversized skill description threshold (default: 120).")
    p_aud.add_argument("--depth-threshold", type=int, default=2, help="Deep reference chain threshold (default: 2).")
    _add_common_flags(p_aud)
    p_aud.set_defaults(func=cmd_audit)

    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except ContextEfficiencyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return exc.exit_code
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return EXIT_RUNTIME_ERROR
    except OSError as exc:
        print(f"I/O Error: {exc}", file=sys.stderr)
        return EXIT_RUNTIME_ERROR


if __name__ == "__main__":
    raise SystemExit(main())
