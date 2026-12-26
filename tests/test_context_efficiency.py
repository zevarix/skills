"""Automated tests for the Context Efficiency skill CLI, templates, and activation quality."""

from __future__ import annotations

import csv
import io
import json
import os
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


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    """Run context_efficiency.py in a subprocess with the active interpreter."""
    return subprocess.run(
        [sys.executable, str(SCRIPT_PATH), *args],
        shell=False,
        capture_output=True,
        text=True,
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


def git_run(repo: Path, *args: str) -> str:
    env = os.environ.copy()
    env.setdefault("GIT_AUTHOR_NAME", "Example Author")
    env.setdefault("GIT_AUTHOR_EMAIL", "author@example.invalid")
    env.setdefault("GIT_COMMITTER_NAME", "Example Author")
    env.setdefault("GIT_COMMITTER_EMAIL", "author@example.invalid")
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        shell=False,
        capture_output=True,
        text=True,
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


if __name__ == "__main__":
    unittest.main()
