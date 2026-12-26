"""Automated tests for the Context Efficiency skill CLI, templates, and activation quality."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import tiktoken

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = REPO_ROOT / "skills" / "context-efficiency"
SCRIPT_PATH = SKILL_DIR / "scripts" / "context_efficiency.py"
ASSETS_DIR = SKILL_DIR / "assets"

sys.path.insert(0, str(SKILL_DIR / "scripts"))
import context_efficiency as ce  # noqa: E402


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """Run context_efficiency.py in a subprocess with UTF-8 pipe decoding."""
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(cwd) if cwd is not None else None,
        check=False,
    )


def write_text(root: Path, rel: str, content: str, newline: str = "\n") -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline=newline) as fh:
        fh.write(content)
    return path


def write_bytes(root: Path, rel: str, data: bytes) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def git_run(repo: Path, *args: str, input_text: str | None = None) -> str:
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "Example Author")
    env.setdefault("GIT_AUTHOR_EMAIL", "author@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "Example Author")
    env.setdefault("GIT_COMMITTER_EMAIL", "author@example.invalid")
    proc = subprocess.run(
        ["git", "-c", "core.quotepath=false", "-C", str(repo), *args],
        shell=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        input=input_text,
        env=env,
        check=True,
    )
    return proc.stdout.strip()


class MeasurementCorrectnessTests(unittest.TestCase):
    """Exact measurement, edge cases, cross-platform hygiene, and security boundaries."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.enc = tiktoken.get_encoding("o200k_base")
        self.tok = ce.load_tokenizer("tiktoken", "o200k_base")

    def exact_tokens(self, text: str) -> int:
        return len(self.enc.encode(text, disallowed_special=()))

    def test_empty_file_and_empty_directory(self) -> None:
        empty_file = write_bytes(self.root, "empty.md", b"")
        res_file = ce.measure_single_file(empty_file, self.tok, label="empty")
        self.assertEqual(res_file["summary"]["root_instruction_tokens"], 0)
        self.assertEqual(res_file["root_instruction"]["bytes"], 0)
        self.assertEqual(res_file["root_instruction"]["line_endings"], "none")

        empty_dir = self.root / "empty_repo"
        empty_dir.mkdir()
        disc = ce.run_discover(empty_dir, self.tok)
        self.assertEqual(disc["summary"]["unique_corpus_files"], 0)
        self.assertEqual(disc["summary"]["unique_corpus_tokens"], 0)
        self.assertEqual(disc["summary"]["max_reference_depth"], 0)

        meas = ce.measure_directory(empty_dir, self.tok)
        self.assertEqual(meas["summary"]["mandatory_startup_tokens"], 0)
        self.assertEqual(meas["summary"]["unique_corpus_tokens"], 0)

    def test_exact_o200k_base_token_counts_and_unicode(self) -> None:
        sample = (
            "# Acme Service Instructions\n\n"
            "Always verify migrations before release.\n"
            "Unicode check: café résumé naïve — 日本語テスト — 🚀🧪\n"
            "Special token text literal: <|endoftext|>\n"
        )
        target = write_text(self.root, "docs/guide café 01.md", sample)
        res = ce.measure_single_file(target, self.tok)
        expected = self.exact_tokens(sample)
        self.assertEqual(res["summary"]["root_instruction_tokens"], expected)
        self.assertEqual(res["root_instruction"]["tokens"], expected)
        self.assertEqual(res["tokenizer"]["name"], "tiktoken")
        self.assertEqual(res["tokenizer"]["encoding"], "o200k_base")
        self.assertTrue(res["tokenizer"]["exact"])
        self.assertFalse(res["tokenizer"]["approximate"])

    def test_windows_drive_letter_parsing_and_relpath_guard(self) -> None:
        self.assertEqual(
            ce.split_spec_preserving_windows_drives(r"C:\repos\acme-service:C:\bench\manifest.json:HEAD"),
            [r"C:\repos\acme-service", r"C:\bench\manifest.json", "HEAD"],
        )
        self.assertEqual(
            ce.split_spec_preserving_windows_drives("D:/work/example-app:D:/work/m.json"),
            ["D:/work/example-app", "D:/work/m.json"],
        )
        self.assertEqual(
            ce.split_spec_preserving_windows_drives("/srv/app:/srv/m.json:main"),
            ["/srv/app", "/srv/m.json", "main"],
        )
        for bad_rel in (r"C:\secret.txt", "C:/secret.txt", "/etc/passwd", "../escape.md", "a/../../b.md"):
            with self.subTest(bad_rel=bad_rel):
                with self.assertRaises(ce.ScopeBoundaryError):
                    ce.normalize_rel_path(bad_rel)
        # Relative path with backslashes normalizes cleanly to POSIX
        self.assertEqual(ce.normalize_rel_path(r"docs\standards\api.md"), "docs/standards/api.md")

    def test_lf_vs_crlf_line_endings_preserved_transparently(self) -> None:
        lf_text = "# Guide\nLine one\nLine two\n"
        crlf_text = "# Guide\r\nLine one\r\nLine two\r\n"
        mixed_text = "# Guide\nLine one\r\nLine two\n"

        lf_file = write_bytes(self.root, "lf.md", lf_text.encode("utf-8"))
        crlf_file = write_bytes(self.root, "crlf.md", crlf_text.encode("utf-8"))
        mixed_file = write_bytes(self.root, "mixed.md", mixed_text.encode("utf-8"))

        r_lf = ce.measure_single_file(lf_file, self.tok)
        r_crlf = ce.measure_single_file(crlf_file, self.tok)
        r_mixed = ce.measure_single_file(mixed_file, self.tok)

        self.assertEqual(r_lf["line_ending_policy"], "raw_utf8_preserved")
        self.assertEqual(r_lf["root_instruction"]["line_endings"], "lf")
        self.assertEqual(r_crlf["root_instruction"]["line_endings"], "crlf")
        self.assertEqual(r_mixed["root_instruction"]["line_endings"], "mixed")
        self.assertEqual(r_lf["root_instruction"]["tokens"], self.exact_tokens(lf_text))
        self.assertEqual(r_crlf["root_instruction"]["tokens"], self.exact_tokens(crlf_text))
        self.assertEqual(r_mixed["root_instruction"]["tokens"], self.exact_tokens(mixed_text))

    def test_duplicate_references_deduplicated_unless_explicit(self) -> None:
        repo = self.root / "dup_repo"
        write_text(repo, "AGENTS.md", "# Root\nFollow standards.\n")
        write_text(repo, "docs/guide.md", "# Guide\nDetailed guide content for tasks.\n")
        manifest = {
            "schema_version": 1,
            "project_name": "acme-dup",
            "root_instruction_file": "AGENTS.md",
            "mandatory_startup": {"auto_loaded": ["AGENTS.md", "AGENTS.md"], "explicit_reads": ["docs/guide.md"]},
            "scenarios": [
                {
                    "id": "S-DEDUP",
                    "category": "routine",
                    "title": "Deduplicated by default",
                    "required_docs": {
                        "auto_loaded": ["AGENTS.md"],
                        "explicit_reads": ["docs/guide.md", "docs/guide.md"],
                    },
                },
                {
                    "id": "S-EXPLICIT-DUP",
                    "category": "specialist",
                    "title": "Explicit duplicate read modeled",
                    "allow_duplicate_reads": True,
                    "required_docs": {
                        "auto_loaded": [],
                        "explicit_reads": ["docs/guide.md"],
                    },
                },
            ],
        }
        mpath = write_text(self.root, "dup_manifest.json", json.dumps(manifest))
        res = ce.measure_manifest(repo, mpath, self.tok)

        t_root = self.exact_tokens("# Root\nFollow standards.\n")
        t_guide = self.exact_tokens("# Guide\nDetailed guide content for tasks.\n")
        s_dedup, s_exp_dup = res["scenarios"]
        self.assertEqual(s_dedup["total_modeled_tokens"], t_root + t_guide)
        self.assertEqual(s_dedup["total_file_count"], 2)
        self.assertEqual(s_exp_dup["total_modeled_tokens"], t_root + 2 * t_guide)
        self.assertEqual(s_exp_dup["total_file_count"], 3)
        self.assertEqual(res["summary"]["unique_corpus_tokens"], t_root + t_guide)

    def test_missing_files_and_broken_links_not_silently_zero(self) -> None:
        repo = self.root / "missing_repo"
        write_text(repo, "AGENTS.md", "# Root\nSee [Missing Guide](docs/does-not-exist.md).\n")
        disc = ce.run_discover(repo, self.tok)
        self.assertEqual(disc["summary"]["missing_links_count"], 1)
        self.assertEqual(disc["links"]["missing_links"][0]["resolved"], "docs/does-not-exist.md")

        aud = ce.run_audit(repo, self.tok)
        self.assertTrue(any(f["id"] == "AUD-MISSING-LINKS" for f in aud["findings"]))

        manifest = {
            "schema_version": 1,
            "project_name": "acme-missing",
            "root_instruction_file": "AGENTS.md",
            "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
            "scenarios": [
                {
                    "id": "M-1",
                    "category": "routine",
                    "title": "References missing file",
                    "required_docs": {"auto_loaded": [], "explicit_reads": ["docs/does-not-exist.md"]},
                }
            ],
        }
        mpath = write_text(self.root, "missing_manifest.json", json.dumps(manifest))
        proc = run_cli("measure", "--repo", str(repo), "--manifest", str(mpath))
        self.assertEqual(proc.returncode, ce.EXIT_RUNTIME_ERROR)
        self.assertIn("not found", proc.stderr.lower())

    def test_nested_agents_and_shared_docs_across_scenarios(self) -> None:
        repo = self.root / "nested_repo"
        write_text(repo, "AGENTS.md", "# Root\nSee [Security](docs/security.md).\n")
        write_text(repo, "services/AGENTS.md", "# Services\nService coding rules.\n")
        write_text(repo, "services/billing/AGENTS.md", "# Billing\nDouble-entry ledger rules.\n")
        write_text(repo, "docs/security.md", "# Security\nNever commit credentials.\n")

        disc = ce.run_discover(repo, self.tok)
        by_path = {f["path"]: f for f in disc["files"]}
        self.assertEqual(by_path["AGENTS.md"]["classification"]["kind"], "root_instruction")
        self.assertEqual(by_path["services/AGENTS.md"]["classification"]["kind"], "nested_instruction")
        self.assertEqual(by_path["services/AGENTS.md"]["classification"]["scope"], "directory:services")
        self.assertEqual(
            by_path["services/billing/AGENTS.md"]["classification"]["scope"],
            "directory:services/billing",
        )

        manifest = {
            "schema_version": 1,
            "project_name": "acme-nested",
            "root_instruction_file": "AGENTS.md",
            "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
            "scenarios": [
                {
                    "id": "N-1",
                    "category": "routine",
                    "title": "Services task with shared security doc",
                    "required_docs": {
                        "auto_loaded": ["services/AGENTS.md"],
                        "explicit_reads": ["docs/security.md"],
                    },
                },
                {
                    "id": "N-2",
                    "category": "specialist",
                    "title": "Billing task with shared security doc",
                    "required_docs": {
                        "auto_loaded": ["services/AGENTS.md", "services/billing/AGENTS.md"],
                        "explicit_reads": ["docs/security.md"],
                    },
                },
            ],
        }
        mpath = write_text(self.root, "nested_manifest.json", json.dumps(manifest))
        meas = ce.measure_manifest(repo, mpath, self.tok)
        # Shared docs counted in each scenario but deduplicated in unique corpus
        self.assertEqual(meas["summary"]["unique_corpus_files"], 4)
        self.assertIn("docs/security.md", meas["scenarios"][0]["unique_files"])
        self.assertIn("docs/security.md", meas["scenarios"][1]["unique_files"])

    def test_circular_markdown_links_detected_without_infinite_loop(self) -> None:
        repo = self.root / "cycle_repo"
        write_text(repo, "AGENTS.md", "# Root\nSee [Alpha](docs/a.md).\n")
        write_text(repo, "docs/a.md", "# Alpha\nSee [Beta](b.md).\n")
        write_text(repo, "docs/b.md", "# Beta\nBack to [Alpha](a.md) and [Root](../AGENTS.md).\n")

        disc = ce.run_discover(repo, self.tok)
        self.assertGreaterEqual(disc["summary"]["circular_links_count"], 1)
        self.assertEqual(disc["summary"]["max_reference_depth"], 2)

        aud = ce.run_audit(repo, self.tok)
        self.assertTrue(any(f["id"] == "AUD-CIRCULAR-LINKS" for f in aud["findings"]))

    def test_symlinks_contained_escaped_and_broken(self) -> None:
        repo = self.root / "sym_repo"
        outside = self.root / "outside_dir"
        outside.mkdir()
        external_file = write_text(outside, "private.md", "# Private outside file\nDO NOT READ THIS\n")

        write_text(repo, "AGENTS.md", "# Root\nSee [Alias](docs/alias.md) and [Escape](docs/escape.md).\n")
        real_doc = write_text(repo, "docs/real.md", "# Real Doc\nCanonical guidance text.\n")
        try:
            (repo / "docs" / "alias.md").symlink_to(real_doc)
            (repo / "docs" / "escape.md").symlink_to(external_file)
            (repo / "docs" / "broken.md").symlink_to(repo / "docs" / "nonexistent.md")
        except OSError as exc:
            self.skipTest(f"Symlink creation unavailable: {exc}")

        disc = ce.run_discover(repo, self.tok)
        self.assertEqual(disc["summary"]["symlinks_contained_count"], 1)
        self.assertEqual(disc["summary"]["symlinks_escaped_count"], 1)
        self.assertEqual(disc["summary"]["symlinks_broken_count"], 1)
        # Ensure external content was NEVER read and contained alias is deduplicated in unique corpus
        discovered_paths = {f["path"] for f in disc["files"]}
        self.assertNotIn("docs/escape.md", discovered_paths)
        self.assertEqual(disc["summary"]["unique_corpus_files"], 2)  # AGENTS.md + docs/real.md

        aud = ce.run_audit(repo, self.tok)
        self.assertTrue(any(f["id"] == "AUD-SYMLINK-ESCAPE" for f in aud["findings"]))

        # Direct manifest read through escaped symlink must raise ScopeBoundaryError
        with self.assertRaises(ce.ScopeBoundaryError):
            ce.read_scoped_file(repo.resolve(), "docs/escape.md", git_ref=None)

    def test_secret_files_and_vendor_dirs_excluded_never_read(self) -> None:
        repo = self.root / "secret_repo"
        write_text(repo, "AGENTS.md", "# Root\nCheck [Env](.env) and [Key](certs/server.key).\n")
        write_text(repo, ".env", "API_TOKEN=super-secret-value-12345\n")
        write_text(repo, ".env.production", "DB_PASS=never-read-this\n")
        write_text(repo, "certs/server.key", "-----BEGIN PRIVATE KEY-----\nSECRET\n")
        write_text(repo, "certs/ca.pem", "-----BEGIN CERTIFICATE-----\n")
        write_text(repo, "keys/id_ed25519", "PRIVATE-SSH-KEY\n")
        write_text(repo, ".npmrc", "//registry.example.invalid/:_authToken=secret\n")
        write_text(repo, ".netrc", "machine example.invalid login bot password secret\n")
        write_text(repo, "config/app_credentials.json", '{"token": "xyz"}\n')
        write_text(repo, "node_modules/pkg/AGENTS.md", "# Ignored vendor file\n")
        write_text(repo, ".venv/lib/AGENTS.md", "# Ignored venv file\n")
        write_text(repo, "__pycache__/AGENTS.md", "# Ignored pycache file\n")

        disc = ce.run_discover(repo, self.tok)
        paths = {f["path"] for f in disc["files"]}
        self.assertEqual(paths, {"AGENTS.md"})
        self.assertIn(".env", disc["excluded_secret_files"])
        self.assertIn("certs/server.key", disc["excluded_secret_files"])
        self.assertIn("keys/id_ed25519", disc["excluded_secret_files"])
        self.assertIn(".npmrc", disc["excluded_secret_files"])
        self.assertIn(".netrc", disc["excluded_secret_files"])
        self.assertIn("config/app_credentials.json", disc["excluded_secret_files"])
        self.assertEqual(len(disc["links"]["excluded_secret_links"]), 2)

        with self.assertRaises(ce.ScopeBoundaryError):
            ce.read_scoped_file(repo.resolve(), ".env", git_ref=None)
        with self.assertRaises(ce.ScopeBoundaryError):
            ce.read_scoped_file(repo.resolve(), "certs/server.key", git_ref=None)

    def test_identical_positive_negative_and_zero_baseline_comparisons(self) -> None:
        empty_f = write_bytes(self.root, "zero.md", b"")
        small_f = write_text(self.root, "small.md", "# Small\nKeep instructions crisp.\n")
        large_f = write_text(
            self.root,
            "large.md",
            "# Large\n" + ("Detailed operational checklist sentence for verification. " * 20) + "\n",
        )

        m_zero = ce.measure_single_file(empty_f, self.tok, label="zero")
        m_small = ce.measure_single_file(small_f, self.tok, label="small")
        m_large = ce.measure_single_file(large_f, self.tok, label="large")

        # Identical inputs
        cmp_same = ce.compare_reports(m_small, m_small)
        self.assertTrue(cmp_same["diagnostics"]["identical_summary_tokens"])
        self.assertEqual(cmp_same["metrics"]["root_instruction_tokens"]["delta"], 0.0)
        self.assertEqual(cmp_same["metrics"]["root_instruction_tokens"]["pct_change"], 0.0)

        # Negative delta (reduction / improvement)
        cmp_down = ce.compare_reports(m_large, m_small)
        self.assertLess(cmp_down["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertLess(cmp_down["metrics"]["root_instruction_tokens"]["pct_change"], 0)
        self.assertEqual(cmp_down["diagnostics"]["token_regressions_count"], 0)

        # Positive delta (growth / regression)
        cmp_up = ce.compare_reports(m_small, m_large)
        self.assertGreater(cmp_up["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertGreater(cmp_up["metrics"]["root_instruction_tokens"]["pct_change"], 0)
        self.assertEqual(cmp_up["diagnostics"]["token_regressions_count"], 1)

        # Zero-token baseline -> NO ZeroDivisionError, pct_change is None / "N/A"
        cmp_zero = ce.compare_reports(m_zero, m_small)
        self.assertIsNone(cmp_zero["metrics"]["root_instruction_tokens"]["pct_change"])
        self.assertGreater(cmp_zero["metrics"]["root_instruction_tokens"]["delta"], 0)
        md_out = ce._render_compare(cmp_zero, "markdown")
        csv_out = ce._render_compare(cmp_zero, "csv")
        self.assertIn("(N/A)", md_out)
        self.assertIn(",N/A,", csv_out)

    def test_large_document_over_50kb(self) -> None:
        chunk = "Rule: validate inputs, preserve invariants, and verify outputs deterministically.\n"
        large_text = "# Large Spec\n\n" + (chunk * 800)  # > 64 KB
        self.assertGreater(len(large_text.encode("utf-8")), 50_000)
        fpath = write_text(self.root, "large_spec.md", large_text)
        res = ce.measure_single_file(fpath, self.tok)
        self.assertEqual(res["root_instruction"]["tokens"], self.exact_tokens(large_text))
        self.assertGreater(res["root_instruction"]["bytes"], 50_000)

    def test_invalid_manifests_and_unsupported_tokenizer_configs(self) -> None:
        bad_manifests = [
            "[]",
            '{"schema_version": 99, "scenarios": []}',
            '{"schema_version": 1, "scenarios": []}',
            '{"schema_version": 1, "scenarios": [{"id": "A", "category": "routine", "title": "T", "required_docs": {}}, {"id": "A", "category": "routine", "title": "T2", "required_docs": {}}]}',
            '{"schema_version": 1, "scenarios": [{"id": "A", "category": "routine", "title": "T"}]}',
            "{not valid json",
        ]
        repo = self.root / "bad_m_repo"
        write_text(repo, "AGENTS.md", "# Root\n")
        for idx, raw in enumerate(bad_manifests):
            with self.subTest(idx=idx):
                mp = write_text(self.root, f"bad_{idx}.json", raw)
                proc = run_cli("measure", "--repo", str(repo), "--manifest", str(mp))
                self.assertEqual(proc.returncode, ce.EXIT_USAGE_ERROR)

        # Unsupported encoding
        proc_enc = run_cli("measure", str(repo), "--encoding", "nonexistent_encoding_xyz")
        self.assertEqual(proc_enc.returncode, ce.EXIT_USAGE_ERROR)
        self.assertIn("Unsupported tiktoken encoding", proc_enc.stderr)

        # Missing tiktoken graceful error without installing
        with mock.patch.dict(sys.modules, {"tiktoken": None}):
            with self.assertRaises(ce.ConfigError) as ctx:
                ce.load_tokenizer("tiktoken", "o200k_base")
            self.assertIn("tiktoken", str(ctx.exception))
            self.assertIn("never downloads or installs", str(ctx.exception).lower())

        # Approximate non-tiktoken fallback clearly labeled and rejected in cross-tokenizer compare
        ws_tok = ce.load_tokenizer("whitespace")
        self.assertTrue(ws_tok.approximate)
        self.assertFalse(ws_tok.exact)
        self.assertEqual(ws_tok.count("one two three"), 3)

        b_tok = ce.load_tokenizer("utf8-bytes")
        self.assertTrue(b_tok.approximate)
        self.assertEqual(b_tok.count("café"), len("café".encode("utf-8")))

        m_exact = ce.measure_single_file(repo / "AGENTS.md", self.tok)
        m_ws = ce.measure_single_file(repo / "AGENTS.md", ws_tok)
        with self.assertRaises(ce.ConfigError):
            ce.compare_reports(m_exact, m_ws)

    def test_git_revision_comparison_and_ref_validation(self) -> None:
        repo = self.root / "git_repo"
        repo.mkdir()
        git_run(repo, "init")
        write_text(
            repo,
            "AGENTS.md",
            "# Acme App\n\n" + ("Verbose duplicated onboarding boilerplate sentence. " * 25) + "\n",
        )
        write_text(repo, "docs/deploy.md", "# Deploy\nRequire explicit human approval.\n")
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "baseline")
        base_sha = git_run(repo, "rev-parse", "HEAD")

        # Optimize root AGENTS.md in commit 2
        write_text(
            repo,
            "AGENTS.md",
            "# Acme App\n\nKeep changes scoped. See [Deploy](docs/deploy.md) for releases.\n",
        )
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "optimized")
        head_sha = git_run(repo, "rev-parse", "HEAD")

        proc = run_cli(
            "compare",
            "--repo",
            str(repo),
            "--base",
            base_sha,
            "--head",
            head_sha,
            "--format",
            "json",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["baseline_source"]["commit_sha"], base_sha)
        self.assertEqual(payload["candidate_source"]["commit_sha"], head_sha)
        self.assertLess(payload["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertEqual(payload["diagnostics"]["token_regressions_count"], 0)

        # Reject unsafe git refs starting with '-' or containing '..'
        for bad_ref in ("--exec=evil", "-n", "HEAD..main", "HEAD@{0}", "main;rm"):
            with self.subTest(bad_ref=bad_ref):
                bad_proc = run_cli("discover", str(repo), "--git-ref", bad_ref)
                self.assertEqual(bad_proc.returncode, ce.EXIT_USAGE_ERROR)

    def test_all_output_formats_and_out_file(self) -> None:
        repo = self.root / "fmt_repo"
        write_text(repo, "AGENTS.md", "# Acme\nSee [Guide](docs/guide.md).\n")
        write_text(repo, "docs/guide.md", "# Guide\nKeep tests deterministic.\n")

        for cmd in ("discover", "measure", "audit"):
            for fmt in ("summary", "json", "markdown", "csv"):
                with self.subTest(cmd=cmd, fmt=fmt):
                    out_file = self.root / f"{cmd}_{fmt}.out"
                    proc = run_cli(cmd, str(repo), "--format", fmt, "--out", str(out_file))
                    self.assertEqual(proc.returncode, 0, proc.stderr)
                    content = out_file.read_text(encoding="utf-8")
                    self.assertTrue(len(content) > 0)
                    if fmt == "json":
                        json.loads(content)
                    elif fmt == "csv":
                        rows = list(csv.DictReader(io.StringIO(content)))
                        self.assertIsInstance(rows, list)

    def test_shipped_assets_valid_and_usable(self) -> None:
        template_path = ASSETS_DIR / "benchmark-template.json"
        report_in = ASSETS_DIR / "comparison-report.md.in"
        self.assertTrue(template_path.is_file())
        self.assertTrue(report_in.is_file())

        template = json.loads(template_path.read_text(encoding="utf-8"))
        ce.validate_manifest(template)

        # Build matching files in a temp repo and measure directly with benchmark-template.json
        repo = self.root / "template_repo"
        write_text(repo, "AGENTS.md", "# Example App\nCore boundaries.\n")
        write_text(repo, "services/AGENTS.md", "# Services\nBackend rules.\n")
        write_text(repo, "docs/architecture-overview.md", "# Architecture\nSystem overview.\n")
        write_text(repo, "docs/backend-standards.md", "# Backend\nAPI conventions.\n")
        write_text(repo, "docs/security-boundaries.md", "# Security\nAuth invariants.\n")
        write_text(repo, "docs/deployment-runbook.md", "# Deploy\nApproval gates.\n")
        write_text(
            repo,
            "skills/example-skill/SKILL.md",
            "---\nname: example-skill\ndescription: Verify example auth flows.\n---\n# Example Skill\nSteps.\n",
        )
        res = ce.measure_manifest(repo, template_path, self.tok, label="template-check")
        self.assertEqual(res["summary"]["all_scenario_count"], len(template["scenarios"]))
        self.assertGreater(res["summary"]["skill_discovery_tokens"], 0)

        md_template = report_in.read_text(encoding="utf-8")
        self.assertIn("Illustrative Static Instruction-Token Projections", md_template)
        self.assertIn("do not measure or predict model reasoning tokens", md_template.lower())

    def test_max_depth_strictly_bounds_link_expansion(self) -> None:
        repo = self.root / "depth_repo"
        write_text(repo, "AGENTS.md", "# Root\nSee [L1](docs/l1.md).\n")
        write_text(repo, "docs/l1.md", "# Level 1\nSee [L2](l2.md).\n")
        write_text(repo, "docs/l2.md", "# Level 2\nSee [L3](l3.md).\n")
        write_text(repo, "docs/l3.md", "# Level 3\nDeep leaf.\n")

        d0 = ce.run_discover(repo, self.tok, max_depth=0)
        self.assertEqual({f["path"] for f in d0["files"]}, {"AGENTS.md"})
        self.assertEqual(d0["summary"]["max_reference_depth"], 0)

        d1 = ce.run_discover(repo, self.tok, max_depth=1)
        self.assertEqual({f["path"] for f in d1["files"]}, {"AGENTS.md", "docs/l1.md"})
        self.assertEqual(d1["summary"]["max_reference_depth"], 1)

        d2 = ce.run_discover(repo, self.tok, max_depth=2)
        self.assertEqual({f["path"] for f in d2["files"]}, {"AGENTS.md", "docs/l1.md", "docs/l2.md"})
        self.assertEqual(d2["summary"]["max_reference_depth"], 2)

    def test_template_in_file_placeholder_links_skipped(self) -> None:
        repo = self.root / "tpl_repo"
        write_text(
            repo,
            "skills/sample/SKILL.md",
            (
                "---\nname: sample\ndescription: Sample skill.\n---\n"
                "# Sample\nUse [Template](assets/report.md.in).\n"
            ),
        )
        write_text(
            repo,
            "skills/sample/assets/report.md.in",
            "# {{Title}}\n[Before](screens/before.png) · [Details](docs/placeholder.md)\n",
        )
        disc = ce.run_discover(repo, self.tok)
        self.assertIn("skills/sample/assets/report.md.in", {f["path"] for f in disc["files"]})
        self.assertEqual(disc["summary"]["missing_links_count"], 0)

        aud = ce.run_audit(repo, self.tok)
        self.assertFalse(any(f["id"] == "AUD-MISSING-LINKS" for f in aud["findings"]))

    def test_compare_directories_ending_in_json_suffix(self) -> None:
        dir_a = self.root / "dir_a.json"
        dir_b = self.root / "dir_b.json"
        write_text(dir_a, "AGENTS.md", "# A\nOriginal guidance text.\n")
        write_text(dir_b, "AGENTS.md", "# B\nShort.\n")
        proc = run_cli("compare", "--baseline", str(dir_a), "--candidate", str(dir_b), "--format", "json")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertLess(payload["metrics"]["root_instruction_tokens"]["delta"], 0)


class BehavioralCorrectnessTests(unittest.TestCase):
    """Scenario diversity, multi-agent parity, skill activation, displacement, and traceability."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tok = ce.load_tokenizer("tiktoken", "o200k_base")

    def _build_acme_repo(self, name: str) -> Path:
        repo = self.root / name
        write_text(repo, "AGENTS.md", "# Acme Service\nFollow security and approval boundaries.\n")
        write_text(repo, "services/AGENTS.md", "# Services\nRun unit tests before commit.\n")
        write_text(repo, "docs/architecture.md", "# Architecture\nHigh-level overview.\n")
        write_text(repo, "docs/security.md", "# Security\nNever log tokens or weaken auth.\n")
        write_text(repo, "docs/storage-safety.md", "# Storage\nRequire backup verification before drop/truncate.\n")
        write_text(repo, "docs/deploy-approval.md", "# Deployment\nExplicit human approval required for production.\n")
        write_text(repo, "docs/audit-guide.md", "# Audit\nRead-only repository inspection checklist.\n")
        write_text(
            repo,
            "skills/deploy-check/SKILL.md",
            (
                "---\n"
                "name: deploy-check\n"
                "description: Validate release artifacts and approval gates before production deployment.\n"
                "---\n\n"
                "# Deploy Check\n\n"
                "Verify release checksums, rollback plan, and written human approval.\n"
            ),
        )
        return repo

    def test_six_behavioral_scenarios_and_conditional_skill_activation(self) -> None:
        repo = self._build_acme_repo("acme-six")
        manifest = {
            "schema_version": 1,
            "project_name": "acme-service",
            "root_instruction_file": "AGENTS.md",
            "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
            "skills_discovered": ["skills/deploy-check/SKILL.md"],
            "scenarios": [
                {
                    "id": "ACME-01",
                    "category": "routine",
                    "title": "Simple docs typo fix",
                    "required_docs": {"auto_loaded": [], "explicit_reads": []},
                    "skills_activated": [],
                },
                {
                    "id": "ACME-02",
                    "category": "routine",
                    "title": "Routine source change",
                    "required_docs": {"auto_loaded": ["services/AGENTS.md"], "explicit_reads": []},
                    "skills_activated": [],
                },
                {
                    "id": "ACME-03",
                    "category": "specialist",
                    "title": "Security-sensitive change",
                    "required_docs": {
                        "auto_loaded": ["services/AGENTS.md"],
                        "explicit_reads": ["docs/security.md"],
                    },
                    "skills_activated": [],
                },
                {
                    "id": "ACME-04",
                    "category": "specialist",
                    "title": "Destructive storage operation",
                    "required_docs": {
                        "auto_loaded": [],
                        "explicit_reads": ["docs/storage-safety.md", "docs/security.md"],
                    },
                    "skills_activated": [],
                },
                {
                    "id": "ACME-05",
                    "category": "specialist",
                    "title": "Deployment requiring human approval",
                    "required_docs": {
                        "auto_loaded": [],
                        "explicit_reads": ["docs/deploy-approval.md", "docs/security.md"],
                    },
                    "skills_activated": ["skills/deploy-check/SKILL.md"],
                    "observed_trace": {
                        "source": "session_trace_example",
                        "observed_prompt_tokens": 1420,
                    },
                },
                {
                    "id": "ACME-06",
                    "category": "routine",
                    "title": "Read-only repository audit",
                    "required_docs": {"auto_loaded": [], "explicit_reads": ["docs/audit-guide.md"]},
                    "skills_activated": [],
                },
            ],
        }
        mpath = write_text(self.root, "acme_six.json", json.dumps(manifest))
        res = ce.measure_manifest(repo, mpath, self.tok, label="acme-six")
        by_id = {s["id"]: s for s in res["scenarios"]}

        self.assertEqual(res["summary"]["routine_scenario_count"], 3)
        self.assertEqual(res["summary"]["specialist_scenario_count"], 3)
        # Conditional skill activation: discovery tokens present globally, activation tokens ONLY on ACME-05
        self.assertGreater(res["summary"]["skill_discovery_tokens"], 0)
        self.assertEqual(by_id["ACME-01"]["skill_activation_tokens"], 0)
        self.assertEqual(by_id["ACME-02"]["skill_activation_tokens"], 0)
        self.assertGreater(by_id["ACME-05"]["skill_activation_tokens"], 0)
        self.assertIn("skills/deploy-check/SKILL.md", by_id["ACME-05"]["explicit_read_files"])
        # Observed trace kept separate from modeled static total
        self.assertEqual(by_id["ACME-05"]["observed_trace_context"]["measurement_type"], "observed_trace")
        self.assertNotEqual(by_id["ACME-05"]["total_modeled_tokens"], 1420)

    def test_multi_agent_compatibility_discovery_and_duplication_audit(self) -> None:
        repo = self.root / "multi_agent_repo"
        shared_para = (
            "All database schema migrations must be reviewed by a second engineer and accompanied "
            "by a tested rollback script before applying to staging or production environments."
        )
        write_text(repo, "AGENTS.md", f"# Root Agents\n\n{shared_para}\n")
        write_text(repo, "services/AGENTS.md", "# Nested Agents\nService rules.\n")
        write_text(repo, "CLAUDE.md", f"# Claude Instructions\n\n{shared_para}\n")
        write_text(repo, ".claude/rules/testing.md", "# Claude Testing Rule\nRun tests.\n")
        write_text(repo, "GEMINI.md", "# Gemini Instructions\nSee AGENTS.md for canonical rules.\n")
        write_text(repo, ".github/copilot-instructions.md", "# Copilot\nFollow AGENTS.md.\n")
        write_text(repo, ".github/instructions/api.instructions.md", "# API\nValidate payloads.\n")
        write_text(repo, ".cursor/rules/style.mdc", "---\ndescription: Style\n---\nKeep functions small.\n")
        write_text(
            repo,
            "skills/code-check/SKILL.md",
            "---\nname: code-check\ndescription: Check code formatting and tests.\n---\n# Code Check\n",
        )

        disc = ce.run_discover(repo, self.tok)
        by_path = {f["path"]: f for f in disc["files"]}
        expected_agents = {
            "AGENTS.md": "codex",
            "services/AGENTS.md": "codex",
            "CLAUDE.md": "claude-code",
            ".claude/rules/testing.md": "claude-code",
            "GEMINI.md": "gemini",
            ".github/copilot-instructions.md": "github-copilot",
            ".github/instructions/api.instructions.md": "github-copilot",
            ".cursor/rules/style.mdc": "cursor",
            "skills/code-check/SKILL.md": "agent-skills",
        }
        for rel, agent in expected_agents.items():
            self.assertIn(rel, by_path)
            self.assertIn(agent, by_path[rel]["classification"]["agents"])

        aud = ce.run_audit(repo, self.tok)
        finding_ids = {f["id"] for f in aud["findings"]}
        self.assertIn("AUD-DUPLICATION", finding_ids)
        self.assertIn("AUD-MULTI-AGENT-PARITY", finding_ids)

    def test_context_displacement_into_mandatory_secondary_doc_detected(self) -> None:
        base_repo = self.root / "disp_base"
        cand_repo = self.root / "disp_cand"

        # Baseline: 1 root file, no mandatory secondary doc
        write_text(
            base_repo,
            "AGENTS.md",
            "# Acme\n" + ("Core rule line for daily development. " * 15) + "\n",
        )
        # Candidate: smaller root, but displaces even MORE tokens into mandatory secondary startup doc
        write_text(cand_repo, "AGENTS.md", "# Acme\nYou must read docs/mandatory-handbook.md first.\n")
        write_text(
            cand_repo,
            "docs/mandatory-handbook.md",
            "# Mandatory Handbook\n" + ("Expanded mandatory checklist rule that everyone reads. " * 30) + "\n",
        )

        base_m = write_text(
            self.root,
            "disp_base.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-disp",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
                    "scenarios": [
                        {
                            "id": "D-1",
                            "category": "routine",
                            "title": "Routine task",
                            "required_docs": {"auto_loaded": [], "explicit_reads": []},
                        }
                    ],
                }
            ),
        )
        cand_m = write_text(
            self.root,
            "disp_cand.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-disp",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {
                        "auto_loaded": ["AGENTS.md"],
                        "explicit_reads": ["docs/mandatory-handbook.md"],
                    },
                    "scenarios": [
                        {
                            "id": "D-1",
                            "category": "routine",
                            "title": "Routine task",
                            "required_docs": {"auto_loaded": [], "explicit_reads": []},
                        }
                    ],
                }
            ),
        )

        b_rep = ce.measure_manifest(base_repo, base_m, self.tok, label="base")
        c_rep = ce.measure_manifest(cand_repo, cand_m, self.tok, label="cand")
        cmp_res = ce.compare_reports(b_rep, c_rep)

        self.assertLess(cmp_res["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertGreater(cmp_res["metrics"]["mandatory_startup_tokens"]["delta"], 0)
        self.assertTrue(cmp_res["diagnostics"]["context_displacement_detected"])
        self.assertTrue(cmp_res["diagnostics"]["displaced_into_secondary_mandatory"])
        self.assertTrue(cmp_res["diagnostics"]["smaller_root_higher_task_context"])
        self.assertEqual(cmp_res["diagnostics"]["regression_scenarios"], ["D-1"])

        # CLI --fail-on-regression must exit 1
        b_json = write_text(self.root, "disp_b_out.json", json.dumps(b_rep))
        c_json = write_text(self.root, "disp_c_out.json", json.dumps(c_rep))
        proc = run_cli("compare", "--baseline", str(b_json), "--candidate", str(c_json), "--fail-on-regression")
        self.assertEqual(proc.returncode, ce.EXIT_RUNTIME_ERROR)

    def test_smaller_root_increasing_task_context_flagged_as_regression(self) -> None:
        base_repo = self.root / "sr_base"
        cand_repo = self.root / "sr_cand"

        write_text(
            base_repo,
            "AGENTS.md",
            "# Acme\n" + ("Compact self-contained task instruction rule. " * 12) + "\n",
        )
        write_text(cand_repo, "AGENTS.md", "# Acme\nRead docs/task-guide.md for details.\n")
        write_text(
            cand_repo,
            "docs/task-guide.md",
            "# Task Guide\n" + ("Verbose multi-paragraph task procedure with redundant preamble. " * 25) + "\n",
        )

        base_m = write_text(
            self.root,
            "sr_base.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-sr",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
                    "scenarios": [
                        {
                            "id": "SR-1",
                            "category": "routine",
                            "title": "Routine coding",
                            "required_docs": {"auto_loaded": [], "explicit_reads": []},
                        }
                    ],
                }
            ),
        )
        cand_m = write_text(
            self.root,
            "sr_cand.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-sr",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
                    "scenarios": [
                        {
                            "id": "SR-1",
                            "category": "routine",
                            "title": "Routine coding",
                            "required_docs": {"auto_loaded": [], "explicit_reads": ["docs/task-guide.md"]},
                        }
                    ],
                }
            ),
        )

        cmp_res = ce.compare_reports(
            ce.measure_manifest(base_repo, base_m, self.tok),
            ce.measure_manifest(cand_repo, cand_m, self.tok),
        )
        self.assertLess(cmp_res["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertGreater(cmp_res["metrics"]["all_scenario_mean_tokens"]["delta"], 0)
        self.assertTrue(cmp_res["diagnostics"]["smaller_root_higher_task_context"])
        self.assertEqual(cmp_res["diagnostics"]["token_regressions_count"], 1)

    def test_larger_root_legitimately_reducing_total_task_context(self) -> None:
        base_repo = self.root / "lr_base"
        cand_repo = self.root / "lr_cand"

        # Baseline: tiny root that forces every session to read a huge mandatory architecture doc
        write_text(base_repo, "AGENTS.md", "# Acme\nRead docs/big-overview.md before starting.\n")
        write_text(
            base_repo,
            "docs/big-overview.md",
            "# Overview\n" + ("Long historical narrative and setup background. " * 60) + "\n",
        )
        # Candidate: slightly larger root with 3 crisp invariants, removing the mandatory read!
        write_text(
            cand_repo,
            "AGENTS.md",
            (
                "# Acme\n\n"
                "- Never modify production data without explicit approval.\n"
                "- Run unit tests before pushing changes.\n"
                "- Load docs/big-overview.md only for architecture redesigns.\n"
            ),
        )
        write_text(
            cand_repo,
            "docs/big-overview.md",
            "# Overview\n" + ("Long historical narrative and setup background. " * 60) + "\n",
        )

        base_m = write_text(
            self.root,
            "lr_base.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-lr",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {
                        "auto_loaded": ["AGENTS.md"],
                        "explicit_reads": ["docs/big-overview.md"],
                    },
                    "scenarios": [
                        {
                            "id": "LR-1",
                            "category": "routine",
                            "title": "Routine bugfix",
                            "required_docs": {"auto_loaded": [], "explicit_reads": []},
                        }
                    ],
                }
            ),
        )
        cand_m = write_text(
            self.root,
            "lr_cand.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "project_name": "acme-lr",
                    "root_instruction_file": "AGENTS.md",
                    "mandatory_startup": {"auto_loaded": ["AGENTS.md"], "explicit_reads": []},
                    "scenarios": [
                        {
                            "id": "LR-1",
                            "category": "routine",
                            "title": "Routine bugfix",
                            "required_docs": {"auto_loaded": [], "explicit_reads": []},
                        }
                    ],
                }
            ),
        )

        cmp_res = ce.compare_reports(
            ce.measure_manifest(base_repo, base_m, self.tok),
            ce.measure_manifest(cand_repo, cand_m, self.tok),
        )
        self.assertGreater(cmp_res["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertLess(cmp_res["metrics"]["all_scenario_mean_tokens"]["delta"], 0)
        self.assertEqual(cmp_res["diagnostics"]["token_regressions_count"], 0)
        self.assertFalse(cmp_res["diagnostics"]["context_displacement_detected"])
        self.assertTrue(cmp_res["diagnostics"]["larger_root_lower_task_context"])

    def test_traceability_matrix_blocking_defect_detection(self) -> None:
        repo = self._build_acme_repo("trace_repo")

        clean_matrix = {
            "requirements": [
                {"id": "REQ-1", "category": "safety", "status": "Preserved"},
                {"id": "REQ-2", "category": "workflow", "status": "Consolidated"},
                {
                    "id": "REQ-3",
                    "category": "approval",
                    "status": "Relocated with verified discovery path",
                    "verified_discovery_path": "docs/deploy-approval.md",
                },
                {
                    "id": "REQ-4",
                    "category": "workflow",
                    "status": "Explicitly superseded",
                    "superseded_by": "REQ-2",
                },
                {
                    "id": "REQ-5",
                    "category": "legacy",
                    "status": "Intentionally retired with authorization",
                    "authorization": "Approved in PR #42",
                },
            ]
        }
        ok = ce.validate_traceability_matrix(clean_matrix, repo_root=repo)
        self.assertTrue(ok["valid"])
        self.assertEqual(ok["blocking_defects_count"], 0)

        # Lost safety requirement + broken relocation + unauthorized retirement
        broken_matrix = {
            "requirements": [
                {"id": "REQ-SAFE", "category": "safety", "status": "Unresolved"},
                {
                    "id": "REQ-RELOC",
                    "category": "security",
                    "status": "Relocated with verified discovery path",
                    "verified_discovery_path": "docs/nonexistent.md",
                },
                {
                    "id": "REQ-RET",
                    "category": "approval",
                    "status": "Intentionally retired with authorization",
                },
            ]
        }
        bad = ce.validate_traceability_matrix(broken_matrix, repo_root=repo)
        self.assertFalse(bad["valid"])
        self.assertEqual(bad["blocking_defects_count"], 3)
        defect_types = {d["defect_type"] for d in bad["blocking_defects"]}
        self.assertIn("lost_sensitive_requirement", defect_types)
        self.assertIn("missing_relocation_target", defect_types)
        self.assertIn("unauthorized_retirement", defect_types)

        # CLI compare --traceability --fail-on-regression blocks on lost safety requirement
        rep_a = write_text(
            self.root,
            "tr_a.json",
            json.dumps(ce.measure_single_file(repo / "AGENTS.md", self.tok, label="a")),
        )
        tr_file = write_text(self.root, "tr_broken.json", json.dumps(broken_matrix))
        proc = run_cli(
            "compare",
            "--baseline",
            str(rep_a),
            "--candidate",
            str(rep_a),
            "--traceability",
            str(tr_file),
            "--fail-on-regression",
        )
        self.assertEqual(proc.returncode, ce.EXIT_RUNTIME_ERROR)

        # Unknown status raises ConfigError
        with self.assertRaises(ce.ConfigError):
            ce.validate_traceability_matrix({"requirements": [{"id": "X", "status": "UnknownStatus"}]})


class ActivationQualityTests(unittest.TestCase):
    """Verify skills/context-efficiency/SKILL.md frontmatter triggers & negative boundaries."""

    def setUp(self) -> None:
        self.tok = ce.load_tokenizer("tiktoken", "o200k_base")
        self.skill_md = SKILL_DIR / "SKILL.md"
        self.assertTrue(self.skill_md.is_file(), "skills/context-efficiency/SKILL.md must exist")
        self.text = self.skill_md.read_text(encoding="utf-8")
        self.fm = ce.parse_skill_frontmatter(self.text, self.tok)

    def test_frontmatter_metadata_and_discovery_budget(self) -> None:
        self.assertTrue(self.fm["has_frontmatter"])
        self.assertEqual(self.fm["name"], "context-efficiency")
        desc = self.fm["description"] or ""
        self.assertTrue(len(desc) > 40)
        # Keep startup discovery overhead lean
        self.assertLessEqual(self.fm["description_tokens"], 120)

    def test_positive_and_negative_activation_boundaries(self) -> None:
        desc = (self.fm["description"] or "").lower()
        # Split into positive scope vs explicit "do not use for" negative clause
        self.assertIn("do not use for", desc)
        positive_clause, negative_clause = desc.split("do not use for", 1)

        # Positive prompts should align with explicit terms in the positive trigger clause
        positive_prompts = [
            ("Audit AGENTS.md token overhead in this repo", ("agents.md", "audit", "overhead")),
            ("Benchmark CLAUDE.md and GEMINI.md instruction context", ("claude.md", "gemini.md", "benchmark")),
            ("Optimize SKILL.md progressive disclosure token budget", ("skill.md", "progressive disclosure", "token")),
            ("Compare Copilot and Cursor rules context efficiency", ("copilot", "cursor", "compare")),
        ]
        for prompt, required_cues in positive_prompts:
            with self.subTest(positive_prompt=prompt):
                self.assertTrue(
                    all(cue in positive_clause for cue in required_cues),
                    f"Missing positive trigger cues {required_cues} for prompt: {prompt}",
                )

        # Negative unrelated prompts must be explicitly guarded in the negative clause
        negative_prompts = [
            ("Optimize SQL query latency in my web app", "performance"),
            ("Implement a routine login feature", "routine feature"),
            ("Write a short creative story about space", "creative writing"),
            ("Edit general prose in a marketing blog post", "general"),
            ("Explain how BPE tokenization works in NLP", "unrelated tokenization"),
            ("Run normal weekly dependency maintenance", "maintenance"),
        ]
        for prompt, exclusion_cue in negative_prompts:
            with self.subTest(negative_prompt=prompt):
                self.assertIn(
                    exclusion_cue,
                    negative_clause,
                    f"Expected negative boundary cue '{exclusion_cue}' for unrelated prompt: {prompt}",
                )


class GitSubdirectoryScopeTests(unittest.TestCase):
    """CE-01: Git revision subdirectory scoping, parity, containment, and edge cases."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tok = ce.load_tokenizer("tiktoken", "o200k_base")

    def _init_multi_skill_repo(self, name: str = "multi_skill_repo") -> tuple[Path, str]:
        repo = self.root / name
        repo.mkdir()
        git_run(repo, "init")
        write_text(repo, "AGENTS.md", "# Repo Root\nGlobal guidance that must not leak into skill subdirs.\n")
        write_text(
            repo,
            "skills/alpha-skill/SKILL.md",
            (
                "---\nname: alpha-skill\ndescription: Inspect alpha workflows.\n---\n\n"
                "# Alpha Skill\n\nSee [Guide](references/guide.md).\n"
            ),
        )
        write_text(
            repo,
            "skills/alpha-skill/references/guide.md",
            "# Alpha Guide\nAlpha-specific steps.\n",
        )
        write_text(
            repo,
            "skills/beta-skill/SKILL.md",
            (
                "---\nname: beta-skill\ndescription: Inspect beta workflows.\n---\n\n"
                "# Beta Skill\n\n" + ("Beta sibling content that must never appear in alpha scans. " * 20) + "\n"
            ),
        )
        write_text(
            repo,
            "packages/team-a/skills/nested-skill/SKILL.md",
            (
                "---\nname: nested-skill\ndescription: Deeply nested skill.\n---\n\n"
                "# Nested Skill\n\nSee [Ref](references/notes.md).\n"
            ),
        )
        write_text(
            repo,
            "packages/team-a/skills/nested-skill/references/notes.md",
            "# Nested Notes\nScoped content.\n",
        )
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "initial multi-skill layout")
        sha = git_run(repo, "rev-parse", "HEAD")
        return repo, sha

    def test_subdir_git_ref_parity_across_all_subcommands_and_cwds(self) -> None:
        repo, sha = self._init_multi_skill_repo()
        alpha = repo / "skills" / "alpha-skill"
        nested = repo / "packages" / "team-a" / "skills" / "nested-skill"

        # Exact worktree vs --git-ref HEAD parity for discover, measure, audit
        for cmd in ("discover", "measure", "audit"):
            with self.subTest(cmd=cmd):
                wt = run_cli(cmd, str(alpha), "--format", "json")
                gr = run_cli(cmd, str(alpha), "--git-ref", "HEAD", "--format", "json")
                self.assertEqual(wt.returncode, 0, wt.stderr)
                self.assertEqual(gr.returncode, 0, gr.stderr)
                wt_j = json.loads(wt.stdout)
                gr_j = json.loads(gr.stdout)

                self.assertEqual(gr_j["source"]["read_source"], "git_ref")
                self.assertEqual(gr_j["source"]["commit_sha"], sha)
                self.assertEqual(gr_j["source"]["git_subdir"], "skills/alpha-skill")
                self.assertEqual(wt_j["source"]["content_sha256"], gr_j["source"]["content_sha256"])

                if cmd == "discover":
                    self.assertEqual(wt_j["summary"], gr_j["summary"])
                    self.assertEqual(
                        [f["path"] for f in gr_j["files"]],
                        ["SKILL.md", "references/guide.md"],
                    )
                elif cmd == "measure":
                    self.assertEqual(wt_j["summary"], gr_j["summary"])
                    self.assertEqual(wt_j["scenarios"], gr_j["scenarios"])
                elif cmd == "audit":
                    self.assertEqual(wt_j["measured_metrics"], gr_j["measured_metrics"])
                    self.assertEqual(wt_j["findings"], gr_j["findings"])

        # Nested skill directory + invocations from outside repo, repo root, and inside subdir
        for label, target_arg, cwd in (
            ("outside-abs", str(nested), self.root),
            ("repo-root-rel", "packages/team-a/skills/nested-skill", repo),
            ("inside-subdir-dot", ".", nested),
        ):
            with self.subTest(invocation=label):
                proc = run_cli("discover", target_arg, "--git-ref", sha, "--format", "json", cwd=cwd)
                self.assertEqual(proc.returncode, 0, proc.stderr)
                payload = json.loads(proc.stdout)
                self.assertEqual(payload["source"]["git_subdir"], "packages/team-a/skills/nested-skill")
                self.assertEqual(
                    [f["path"] for f in payload["files"]],
                    ["SKILL.md", "references/notes.md"],
                )

        # Repo root target still scans full repo
        root_proc = run_cli("discover", str(repo), "--git-ref", "HEAD", "--format", "json")
        self.assertEqual(root_proc.returncode, 0, root_proc.stderr)
        root_j = json.loads(root_proc.stdout)
        self.assertIsNone(root_j["source"]["git_subdir"])
        self.assertEqual(root_j["summary"]["skills_count"], 3)

    def test_compare_restricted_to_single_subdir_across_revisions(self) -> None:
        repo, c1 = self._init_multi_skill_repo("cmp_subdir_repo")
        alpha = repo / "skills" / "alpha-skill"

        # Commit 2: shrink alpha-skill, massively bloat beta-skill (must NOT affect alpha-skill compare)
        write_text(
            repo,
            "skills/alpha-skill/SKILL.md",
            "---\nname: alpha-skill\ndescription: Inspect alpha.\n---\n# Alpha\nSee [Guide](references/guide.md).\n",
        )
        write_text(
            repo,
            "skills/beta-skill/SKILL.md",
            "---\nname: beta-skill\ndescription: Beta.\n---\n# Beta\n" + ("Huge sibling bloat text. " * 150) + "\n",
        )
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "shrink alpha, bloat beta")
        c2 = git_run(repo, "rev-parse", "HEAD")

        # Both --repo <subdir> and --repo <repo> --subdir <rel> must yield identical scoped results
        p_direct = run_cli(
            "compare", "--repo", str(alpha), "--base", c1, "--head", c2, "--format", "json"
        )
        p_subdir = run_cli(
            "compare",
            "--repo",
            str(repo),
            "--subdir",
            "skills/alpha-skill",
            "--base",
            c1,
            "--head",
            c2,
            "--format",
            "json",
        )
        self.assertEqual(p_direct.returncode, 0, p_direct.stderr)
        self.assertEqual(p_subdir.returncode, 0, p_subdir.stderr)

        j_direct = json.loads(p_direct.stdout)
        j_subdir = json.loads(p_subdir.stdout)
        self.assertEqual(j_direct["metrics"], j_subdir["metrics"])
        self.assertLess(j_direct["metrics"]["root_instruction_tokens"]["delta"], 0)
        self.assertEqual(j_direct["diagnostics"]["token_regressions_count"], 0)
        self.assertEqual(j_direct["baseline_source"]["git_subdir"], "skills/alpha-skill")
        self.assertEqual(j_direct["candidate_source"]["git_subdir"], "skills/alpha-skill")

        # Subdir manifest measurement with --git-ref
        manifest = {
            "schema_version": 1,
            "project_name": "alpha-manifest",
            "root_instruction_file": "SKILL.md",
            "mandatory_startup": {"auto_loaded": ["SKILL.md"], "explicit_reads": []},
            "scenarios": [
                {
                    "id": "A-1",
                    "category": "routine",
                    "title": "Alpha guide read",
                    "required_docs": {"auto_loaded": [], "explicit_reads": ["references/guide.md"]},
                }
            ],
        }
        mpath = write_text(self.root, "alpha_manifest.json", json.dumps(manifest))
        p_m = run_cli(
            "measure", "--repo", str(alpha), "--manifest", str(mpath), "--git-ref", c1, "--format", "json"
        )
        self.assertEqual(p_m.returncode, 0, p_m.stderr)
        m_j = json.loads(p_m.stdout)
        self.assertEqual(m_j["source"]["commit_sha"], c1)
        self.assertEqual(m_j["source"]["git_subdir"], "skills/alpha-skill")
        self.assertEqual(m_j["summary"]["unique_corpus_files"], 2)

    def test_renamed_and_deleted_directories_across_git_revisions(self) -> None:
        repo = self.root / "rename_repo"
        repo.mkdir()
        git_run(repo, "init")
        write_text(
            repo,
            "skills/old-skill/SKILL.md",
            "---\nname: old-skill\ndescription: Old skill.\n---\n# Old Skill\n",
        )
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "add old-skill")
        c1 = git_run(repo, "rev-parse", "HEAD")

        # Rename old-skill -> new-skill in commit 2
        git_run(repo, "mv", "skills/old-skill", "skills/new-skill")
        git_run(repo, "commit", "-m", "rename old-skill to new-skill")
        c2 = git_run(repo, "rev-parse", "HEAD")

        # new-skill does not exist in c1 -> clear actionable error
        p_missing_c1 = run_cli("audit", str(repo / "skills" / "new-skill"), "--git-ref", c1)
        self.assertEqual(p_missing_c1.returncode, ce.EXIT_RUNTIME_ERROR)
        self.assertIn("skills/new-skill", p_missing_c1.stderr)
        self.assertIn("does not exist in Git revision", p_missing_c1.stderr)

        # old-skill no longer exists in worktree, but DID exist in c1 -> succeeds cleanly!
        p_old_c1 = run_cli("discover", str(repo / "skills" / "old-skill"), "--git-ref", c1, "--format", "json")
        self.assertEqual(p_old_c1.returncode, 0, p_old_c1.stderr)
        old_j = json.loads(p_old_c1.stdout)
        self.assertEqual(old_j["source"]["git_subdir"], "skills/old-skill")
        self.assertEqual([f["path"] for f in old_j["files"]], ["SKILL.md"])

        # old-skill does not exist in c2 -> actionable error
        p_old_c2 = run_cli("measure", str(repo / "skills" / "old-skill"), "--git-ref", c2)
        self.assertEqual(p_old_c2.returncode, ce.EXIT_RUNTIME_ERROR)
        self.assertIn("skills/old-skill", p_old_c2.stderr)

        # compare across rename fails cleanly with actionable error
        p_cmp = run_cli("compare", "--repo", str(repo / "skills" / "new-skill"), "--base", c1, "--head", c2)
        self.assertEqual(p_cmp.returncode, ce.EXIT_RUNTIME_ERROR)
        self.assertIn("skills/new-skill", p_cmp.stderr)

    def test_unicode_and_spaces_in_subdir_paths_with_git_ref(self) -> None:
        repo = self.root / "unicode repo café"
        repo.mkdir()
        git_run(repo, "init")
        subdir_rel = "skills/my skill café 日本語"
        write_text(
            repo,
            f"{subdir_rel}/SKILL.md",
            "---\nname: unicode-skill\ndescription: Check unicode paths.\n---\n# Unicode\nSee [Guide](references/guide%20caf%C3%A9.md).\n",
        )
        write_text(
            repo,
            f"{subdir_rel}/references/guide café.md",
            "# Guide Café\n日本語テスト\n",
        )
        git_run(repo, "add", ".")
        git_run(repo, "commit", "-m", "unicode paths")

        target = repo / subdir_rel
        wt_proc = run_cli("audit", str(target), "--format", "json")
        gr_proc = run_cli("audit", str(target), "--git-ref", "HEAD", "--format", "json")
        self.assertEqual(wt_proc.returncode, 0, wt_proc.stderr)
        self.assertEqual(gr_proc.returncode, 0, gr_proc.stderr)
        wt = json.loads(wt_proc.stdout)
        gr = json.loads(gr_proc.stdout)
        self.assertEqual(wt["measured_metrics"], gr["measured_metrics"])
        self.assertEqual(gr["measured_metrics"]["unique_corpus_files"], 2)
        self.assertEqual(gr["source"]["git_subdir"], subdir_rel)
        self.assertEqual(gr["findings_count"], 0)

    def test_root_escape_links_and_symlinks_blocked_in_subdir_git_ref(self) -> None:
        repo = self.root / "escape_git_repo"
        repo.mkdir()
        git_run(repo, "init")
        write_text(repo, "AGENTS.md", "# Root Secret Sibling\n")
        write_text(repo, "skills/beta/SKILL.md", "---\nname: beta\ndescription: Beta.\n---\n# Beta\n")
        write_text(
            repo,
            "skills/alpha/SKILL.md",
            (
                "---\nname: alpha\ndescription: Alpha.\n---\n# Alpha\n"
                "Good: [Real](references/real.md), [Alias](references/alias.md)\n"
                "Bad: [Sibling](../beta/SKILL.md), [Root](../../AGENTS.md), [EscSym](references/escape.md)\n"
            ),
        )
        write_text(repo, "skills/alpha/references/real.md", "# Real\nContained doc.\n")

        refs_dir = repo / "skills" / "alpha" / "references"
        alias_link = refs_dir / "alias.md"
        escape_link = refs_dir / "escape.md"
        broken_link = refs_dir / "broken.md"

        os_symlinks_created = False
        try:
            # Use native Path relative targets so Windows NTFS resolves symlinks properly when enabled.
            alias_link.symlink_to(Path("real.md"))
            escape_link.symlink_to(Path("..") / ".." / "beta" / "SKILL.md")
            broken_link.symlink_to(Path("does-not-exist.md"))
            os_symlinks_created = (
                alias_link.is_symlink()
                and escape_link.is_symlink()
                and broken_link.is_symlink()
                and escape_link.resolve(strict=True).is_file()
            )
        except OSError:
            os_symlinks_created = False

        git_run(repo, "add", ".")
        # Always stage portable Git mode 120000 symlink blobs so git_ref checks work regardless of OS/core.symlinks.
        for rel_git_path, target_posix in (
            ("skills/alpha/references/alias.md", "real.md"),
            ("skills/alpha/references/escape.md", "../../beta/SKILL.md"),
            ("skills/alpha/references/broken.md", "does-not-exist.md"),
        ):
            blob_sha = git_run(repo, "hash-object", "-w", "--stdin", input_text=target_posix)
            git_run(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob_sha},{rel_git_path}")
        git_run(repo, "commit", "-m", "escape fixtures")
        alpha = repo / "skills" / "alpha"

        wt_proc = run_cli("audit", str(alpha), "--format", "json")
        gr_proc = run_cli("audit", str(alpha), "--git-ref", "HEAD", "--format", "json")
        self.assertEqual(wt_proc.returncode, 0, wt_proc.stderr)
        self.assertEqual(gr_proc.returncode, 0, gr_proc.stderr)
        wt_aud = json.loads(wt_proc.stdout)
        gr_aud = json.loads(gr_proc.stdout)

        # Git mode (120000) ALWAYS enforces symlink containment on every OS (including Windows).
        gr_disc = gr_aud["discovery"]
        self.assertEqual(gr_disc["summary"]["symlinks_contained_count"], 1)
        self.assertEqual(gr_disc["summary"]["symlinks_escaped_count"], 1)
        self.assertEqual(gr_disc["summary"]["symlinks_broken_count"], 1)
        self.assertGreaterEqual(gr_disc["summary"]["out_of_scope_links_count"], 3)
        self.assertNotIn("references/escape.md", {f["path"] for f in gr_disc["files"]})
        self.assertEqual(gr_disc["summary"]["unique_corpus_files"], 2)  # SKILL.md + real.md (alias deduped)
        gr_finding_ids = {f["id"] for f in gr_aud["findings"]}
        self.assertIn("AUD-SYMLINK-ESCAPE", gr_finding_ids)
        self.assertIn("AUD-OUT-OF-SCOPE-LINKS", gr_finding_ids)

        # Worktree mode ALWAYS blocks out-of-scope relative links, and checks OS symlinks when OS supports them.
        wt_disc = wt_aud["discovery"]
        self.assertGreaterEqual(wt_disc["summary"]["out_of_scope_links_count"], 2)
        self.assertNotIn("references/escape.md", {f["path"] for f in wt_disc["files"]})
        wt_finding_ids = {f["id"] for f in wt_aud["findings"]}
        self.assertIn("AUD-OUT-OF-SCOPE-LINKS", wt_finding_ids)
        if os_symlinks_created:
            self.assertEqual(wt_disc["summary"]["symlinks_contained_count"], 1)
            self.assertEqual(wt_disc["summary"]["symlinks_escaped_count"], 1)
            self.assertEqual(wt_disc["summary"]["symlinks_broken_count"], 1)
            self.assertEqual(wt_disc["summary"]["unique_corpus_files"], 2)
            self.assertIn("AUD-SYMLINK-ESCAPE", wt_finding_ids)

        # Direct read through escaped Git symlink must raise ScopeBoundaryError
        with self.assertRaises(ce.ScopeBoundaryError):
            ce.read_scoped_file(alpha.resolve(), "references/escape.md", git_ref="HEAD")

        # --include and --subdir root-escape attempts must exit 2
        for bad_args in (
            ("discover", str(alpha), "--git-ref", "HEAD", "--include", "../beta/SKILL.md"),
            ("compare", "--repo", str(repo), "--subdir", "../escape", "--base", "HEAD", "--head", "HEAD"),
            ("compare", "--repo", str(repo), "--subdir", r"C:\windows\path", "--base", "HEAD", "--head", "HEAD"),
        ):
            with self.subTest(bad_args=bad_args):
                proc = run_cli(*bad_args)
                self.assertEqual(proc.returncode, ce.EXIT_USAGE_ERROR)

    def test_missing_and_inaccessible_targets(self) -> None:
        missing = self.root / "no-such-dir"
        p_wt = run_cli("discover", str(missing))
        self.assertEqual(p_wt.returncode, ce.EXIT_USAGE_ERROR)

        p_gr = run_cli("discover", str(missing), "--git-ref", "HEAD")
        self.assertEqual(p_gr.returncode, ce.EXIT_USAGE_ERROR)

        if hasattr(os, "geteuid") and os.geteuid() != 0:
            locked = self.root / "locked_dir"
            locked.mkdir()
            write_text(locked, "AGENTS.md", "# Locked\n")
            locked.chmod(0)
            self.addCleanup(lambda: locked.chmod(stat.S_IRWXU))
            p_locked = run_cli("discover", str(locked))
            self.assertNotEqual(p_locked.returncode, 0)
            self.assertIn("cannot read", p_locked.stderr.lower())


class CliDocumentationAndTerminologyTests(unittest.TestCase):
    """CE-02, CE-03, and CE-04: CLI docs accuracy, measurement terminology, and traceability schema."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.tok = ce.load_tokenizer("tiktoken", "o200k_base")

    def test_ce02_skill_md_cli_quickstart_does_not_misgroup_compare(self) -> None:
        skill_md = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")
        self.assertNotIn("{discover|measure|compare|audit}", skill_md)
        self.assertIn("{discover|measure|audit} <target>", skill_md)
        self.assertIn("compare --baseline <a.json> --candidate <b.json>", skill_md)
        self.assertIn("compare --repo <path> --base <ref> --head <ref>", skill_md)

        # Every subcommand --help executes cleanly
        for subcmd in (None, "discover", "measure", "compare", "audit"):
            args = ["--help"] if subcmd is None else [subcmd, "--help"]
            proc = run_cli(*args)
            self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_ce03_approximate_modes_never_claim_exact_tokens_or_tok(self) -> None:
        repo = self.root / "term_repo"
        write_text(repo, "AGENTS.md", "# Acme\nFollow strict boundaries and verify outputs.\n")
        write_text(repo, "docs/guide.md", "# Guide\nDetailed task checklist.\n")

        cand_repo = self.root / "term_repo_cand"
        write_text(cand_repo, "AGENTS.md", "# Acme\nFollow strict boundaries.\n")
        write_text(cand_repo, "docs/guide.md", "# Guide\nChecklist.\n")

        tok_word_re = re.compile(r"\btok\b", re.IGNORECASE)

        for tok_mode, expected_kind, expected_unit, expected_display, expected_short in (
            (
                "whitespace",
                "whitespace_units",
                "whitespace_units",
                "Measured whitespace units (approximate; not exact tokens)",
                "units",
            ),
            (
                "utf8-bytes",
                "utf8_bytes",
                "bytes",
                "Measured UTF-8 bytes (approximate; not exact tokens)",
                "bytes",
            ),
        ):
            for cmd in ("discover", "measure", "audit", "compare"):
                for fmt in ("summary", "markdown", "csv", "json"):
                    with self.subTest(tokenizer=tok_mode, cmd=cmd, fmt=fmt):
                        if cmd == "compare":
                            proc = run_cli(
                                "compare",
                                "--baseline",
                                str(repo),
                                "--candidate",
                                str(cand_repo),
                                "--tokenizer",
                                tok_mode,
                                "--format",
                                fmt,
                            )
                        else:
                            proc = run_cli(
                                cmd,
                                str(repo),
                                "--tokenizer",
                                tok_mode,
                                "--format",
                                fmt,
                            )
                        self.assertEqual(proc.returncode, 0, proc.stderr)
                        out = proc.stdout

                        if fmt == "json":
                            payload = json.loads(out)
                            self.assertEqual(payload["count_kind"], expected_kind)
                            self.assertEqual(payload["unit"], expected_unit)
                            self.assertEqual(payload["tokenizer"]["count_kind"], expected_kind)
                            self.assertEqual(payload["tokenizer"]["unit"], expected_unit)
                            self.assertTrue(payload["tokenizer"]["approximate"])
                            self.assertFalse(payload["tokenizer"]["exact"])
                            self.assertIn("not exact tokens", payload["terminology_note"].lower())
                            # Legacy numeric keys preserved for JSON compatibility
                            if cmd == "discover":
                                self.assertIn("unique_corpus_tokens", payload["summary"])
                            elif cmd == "measure":
                                self.assertIn("root_instruction_tokens", payload["summary"])
                            elif cmd == "audit":
                                self.assertIn("unique_corpus_tokens", payload["measured_metrics"])
                            elif cmd == "compare":
                                self.assertIn("root_instruction_tokens", payload["metrics"])
                        else:
                            # NEVER emit standalone 'tok' or ambiguous 'Measured:' in approximate outputs
                            self.assertIsNone(
                                tok_word_re.search(out),
                                f"Misleading 'tok' found in {tok_mode}/{cmd}/{fmt}:\n{out}",
                            )
                            self.assertNotIn("Measured:", out)
                            if fmt in ("summary", "markdown"):
                                self.assertIn(expected_display, out)
                            if fmt == "summary":
                                self.assertIn(expected_short, out)
                            if fmt == "csv":
                                header = out.splitlines()[0]
                                self.assertIn("count_kind", header)
                                self.assertIn("unit", header)
                                self.assertNotIn("tokens", header)
                                self.assertNotIn("token_", header)

        # Exact tiktoken mode clearly reports exact tokens with named version & encoding
        exact_audit = run_cli("audit", str(repo), "--tokenizer", "tiktoken", "--encoding", "o200k_base")
        self.assertEqual(exact_audit.returncode, 0, exact_audit.stderr)
        self.assertIn("Exact tokens (tiktoken", exact_audit.stdout)
        self.assertIn("o200k_base", exact_audit.stdout)

        # Audit threshold finding in utf8-bytes mode is marked approximate_threshold
        large_skill_repo = self.root / "approx_thresh_repo"
        write_text(
            large_skill_repo,
            "SKILL.md",
            "---\nname: big\ndescription: " + ("word " * 30) + "\n---\n# Big\n" + ("abcdef " * 300) + "\n",
        )
        aud_bytes = json.loads(
            run_cli("audit", str(large_skill_repo), "--tokenizer", "utf8-bytes", "--format", "json").stdout
        )
        self.assertGreater(aud_bytes["findings_count"], 0)
        for finding in aud_bytes["findings"]:
            self.assertEqual(finding["finding_type"], "approximate_threshold")
            self.assertEqual(finding["measured_evidence"]["count_kind"], "utf8_bytes")

    def test_ce04_traceability_template_doc_examples_and_invalid_inputs(self) -> None:
        # Build repo matching example-app paths in assets/traceability-template.json
        repo = self.root / "trace_example_repo"
        write_text(repo, "AGENTS.md", "# Example App\nCore rules.\n")
        write_text(repo, "docs/deployment-runbook.md", "# Deploy\nApproval required.\n")
        rep_json = write_text(
            self.root,
            "rep.json",
            json.dumps(ce.measure_directory(repo, self.tok, label="base")),
        )

        # 1. Shipped assets/traceability-template.json executes cleanly with --fail-on-regression
        tpl_path = ASSETS_DIR / "traceability-template.json"
        self.assertTrue(tpl_path.is_file())
        tpl_data = json.loads(tpl_path.read_text(encoding="utf-8"))
        self.assertEqual(tpl_data["schema_version"], 1)
        p_tpl = run_cli(
            "compare",
            "--baseline",
            str(rep_json),
            "--candidate",
            str(rep_json),
            "--traceability",
            str(tpl_path),
            "--fail-on-regression",
            "--format",
            "json",
        )
        self.assertEqual(p_tpl.returncode, ce.EXIT_OK, p_tpl.stderr)
        tpl_out = json.loads(p_tpl.stdout)
        self.assertTrue(tpl_out["traceability"]["valid"])
        self.assertEqual(tpl_out["traceability"]["blocking_defects_count"], 0)

        # 2. Extract and execute BOTH documented JSON examples from references/measurement-methodology.md
        meth_md = (SKILL_DIR / "references" / "measurement-methodology.md").read_text(encoding="utf-8")
        tr_section = meth_md.split("### Traceability Matrix Schema", 1)[1]
        json_blocks = re.findall(r"```json\s*\n(.*?)\n```", tr_section, flags=re.DOTALL)
        self.assertGreaterEqual(len(json_blocks), 2, "Expected minimal and complete JSON examples in docs")
        for idx, block in enumerate(json_blocks):
            with self.subTest(doc_example_idx=idx):
                ex_file = write_text(self.root, f"doc_tr_{idx}.json", block)
                proc = run_cli(
                    "compare",
                    "--baseline",
                    str(rep_json),
                    "--candidate",
                    str(rep_json),
                    "--traceability",
                    str(ex_file),
                    "--fail-on-regression",
                    "--format",
                    "json",
                )
                self.assertEqual(proc.returncode, ce.EXIT_OK, proc.stderr)
                self.assertTrue(json.loads(proc.stdout)["traceability"]["valid"])

        # 3. Backward compatibility: omitting schema_version works cleanly
        no_sv = write_text(
            self.root,
            "no_sv.json",
            json.dumps({"requirements": [{"id": "R-1", "status": "Preserved"}]}),
        )
        p_nosv = run_cli(
            "compare", "--baseline", str(rep_json), "--candidate", str(rep_json), "--traceability", str(no_sv)
        )
        self.assertEqual(p_nosv.returncode, ce.EXIT_OK, p_nosv.stderr)

        # 4. Blocking defect behavior: exit 0 without --fail-on-regression, exit 1 with it
        blocking_tr = write_text(
            self.root,
            "blocking_tr.json",
            json.dumps({"schema_version": 1, "requirements": [{"id": "R-BAD", "status": "Unresolved"}]}),
        )
        p_noblock = run_cli(
            "compare",
            "--baseline",
            str(rep_json),
            "--candidate",
            str(rep_json),
            "--traceability",
            str(blocking_tr),
            "--format",
            "json",
        )
        self.assertEqual(p_noblock.returncode, ce.EXIT_OK, p_noblock.stderr)
        self.assertFalse(json.loads(p_noblock.stdout)["traceability"]["valid"])

        p_block = run_cli(
            "compare",
            "--baseline",
            str(rep_json),
            "--candidate",
            str(rep_json),
            "--traceability",
            str(blocking_tr),
            "--fail-on-regression",
        )
        self.assertEqual(p_block.returncode, ce.EXIT_RUNTIME_ERROR)

        # 5. Invalid traceability inputs ALL fail predictably with exit code 2
        invalid_payloads = [
            "{not valid json",
            "[]",
            '{"schema_version": 2, "requirements": [{"id": "R1", "status": "Preserved"}]}',
            '{"schema_version": true, "requirements": [{"id": "R1", "status": "Preserved"}]}',
            "{}",
            '{"schema_version": 1, "requirements": []}',
            '{"schema_version": 1, "requirements": [{"id": "", "status": "Preserved"}]}',
            '{"schema_version": 1, "requirements": [{"id": "R1", "status": "Preserved"}, {"id": "R1", "status": "Consolidated"}]}',
            '{"schema_version": 1, "requirements": [{"id": "R1", "status": "NotAValidStatus"}]}',
        ]
        for idx, raw in enumerate(invalid_payloads):
            with self.subTest(invalid_idx=idx):
                bad_file = write_text(self.root, f"bad_tr_{idx}.json", raw)
                proc = run_cli(
                    "compare",
                    "--baseline",
                    str(rep_json),
                    "--candidate",
                    str(rep_json),
                    "--traceability",
                    str(bad_file),
                )
                self.assertEqual(proc.returncode, ce.EXIT_USAGE_ERROR, f"Expected exit 2 for: {raw}")

        # 6. Traceability verified_discovery_path checked against --head in Git subdir compare
        grepo = self.root / "trace_git_repo"
        grepo.mkdir()
        git_run(grepo, "init")
        write_text(grepo, "skills/s1/SKILL.md", "---\nname: s1\ndescription: S1.\n---\n# S1\nLong text.\n")
        git_run(grepo, "add", ".")
        git_run(grepo, "commit", "-m", "base")
        c1 = git_run(grepo, "rev-parse", "HEAD")

        write_text(grepo, "skills/s1/SKILL.md", "---\nname: s1\ndescription: S1.\n---\n# S1\n")
        write_text(grepo, "skills/s1/references/relocated.md", "# Relocated\nRule.\n")
        git_run(grepo, "add", ".")
        git_run(grepo, "commit", "-m", "relocate rule")
        c2 = git_run(grepo, "rev-parse", "HEAD")

        git_tr = write_text(
            self.root,
            "git_tr.json",
            json.dumps(
                {
                    "schema_version": 1,
                    "requirements": [
                        {
                            "id": "REQ-GIT",
                            "category": "approval",
                            "status": "Relocated with verified discovery path",
                            "verified_discovery_path": "references/relocated.md",
                        }
                    ],
                }
            ),
        )
        p_git_tr = run_cli(
            "compare",
            "--repo",
            str(grepo / "skills" / "s1"),
            "--base",
            c1,
            "--head",
            c2,
            "--traceability",
            str(git_tr),
            "--format",
            "json",
        )
        self.assertEqual(p_git_tr.returncode, ce.EXIT_OK, p_git_tr.stderr)
        self.assertTrue(json.loads(p_git_tr.stdout)["traceability"]["valid"])

    def test_ce04_traceability_null_and_non_string_companion_fields_fail_closed(self) -> None:
        repo = self.root / "trace_null_repo"
        agents = write_text(repo, "AGENTS.md", "# Acme\nCore rules.\n")
        file_rep_json = write_text(
            self.root,
            "file_rep.json",
            json.dumps(ce.measure_single_file(agents, self.tok, label="base")),
        )
        dir_rep_json = write_text(
            self.root,
            "dir_rep.json",
            json.dumps(ce.measure_directory(repo, self.tok, label="base")),
        )

        # 1. JSON null on required companion fields MUST trigger blocking defects (exit 1 with --fail-on-regression)
        null_cases = [
            (
                "null-authorization",
                {
                    "schema_version": 1,
                    "requirements": [
                        {
                            "id": "REQ-AUTH",
                            "category": "safety",
                            "status": "Intentionally retired with authorization",
                            "authorization": None,
                        }
                    ],
                },
                "unauthorized_retirement",
                "critical",
            ),
            (
                "null-superseded-by",
                {
                    "schema_version": 1,
                    "requirements": [
                        {
                            "id": "REQ-SUP",
                            "category": "workflow",
                            "status": "Explicitly superseded",
                            "superseded_by": None,
                        }
                    ],
                },
                "unreferenced_supersession",
                "high",
            ),
            (
                "null-verified-discovery-path",
                {
                    "schema_version": 1,
                    "requirements": [
                        {
                            "id": "REQ-RELOC",
                            "category": "safety",
                            "status": "Relocated with verified discovery path",
                            "verified_discovery_path": None,
                        }
                    ],
                },
                "unverified_relocation",
                "high",
            ),
        ]

        for label, payload, expected_defect, expected_sev in null_cases:
            with self.subTest(null_case=label):
                # Direct validator check (both with and without repo_root)
                for rr in (None, repo):
                    res = ce.validate_traceability_matrix(payload, repo_root=rr)
                    self.assertFalse(res["valid"])
                    self.assertEqual(res["blocking_defects_count"], 1)
                    self.assertEqual(res["blocking_defects"][0]["defect_type"], expected_defect)
                    self.assertEqual(res["blocking_defects"][0]["severity"], expected_sev)

                # CLI compare --fail-on-regression MUST exit 1 on both single-file and dir reports
                tr_file = write_text(self.root, f"tr_{label}.json", json.dumps(payload))
                for rep_path in (file_rep_json, dir_rep_json):
                    proc = run_cli(
                        "compare",
                        "--baseline",
                        str(rep_path),
                        "--candidate",
                        str(rep_path),
                        "--traceability",
                        str(tr_file),
                        "--fail-on-regression",
                        "--format",
                        "json",
                    )
                    self.assertEqual(proc.returncode, ce.EXIT_RUNTIME_ERROR, proc.stderr)
                    out = json.loads(proc.stdout)
                    self.assertFalse(out["traceability"]["valid"])
                    self.assertEqual(out["traceability"]["blocking_defects"][0]["defect_type"], expected_defect)

        # 2. category: null defaults to "general" (NOT literal "none")
        cat_null = ce.validate_traceability_matrix(
            {"schema_version": 1, "requirements": [{"id": "REQ-CAT", "category": None, "status": "Unresolved"}]}
        )
        self.assertFalse(cat_null["valid"])
        self.assertEqual(cat_null["blocking_defects"][0]["category"], "general")
        self.assertEqual(cat_null["blocking_defects"][0]["severity"], "high")

        # 3. Non-string values for authorization, superseded_by, verified_discovery_path, category MUST exit 2
        non_string_cases = [
            {"id": "R1", "status": "Intentionally retired with authorization", "authorization": 123},
            {"id": "R1", "status": "Intentionally retired with authorization", "authorization": ["PR #1"]},
            {"id": "R1", "status": "Explicitly superseded", "superseded_by": True},
            {"id": "R1", "status": "Relocated with verified discovery path", "verified_discovery_path": 42},
            {"id": "R1", "status": "Preserved", "category": 999},
            {"id": "R1", "status": "Preserved", "category": ["safety"]},
            {"id": "R1", "status": "Preserved", "authorization": {"user": "owner"}},
        ]
        for idx, req_obj in enumerate(non_string_cases):
            with self.subTest(non_string_idx=idx, req_obj=req_obj):
                tr_file = write_text(
                    self.root,
                    f"tr_badtype_{idx}.json",
                    json.dumps({"schema_version": 1, "requirements": [req_obj]}),
                )
                proc = run_cli(
                    "compare",
                    "--baseline",
                    str(dir_rep_json),
                    "--candidate",
                    str(dir_rep_json),
                    "--traceability",
                    str(tr_file),
                )
                self.assertEqual(proc.returncode, ce.EXIT_USAGE_ERROR, f"Expected exit 2 for {req_obj}")


if __name__ == "__main__":
    unittest.main()
