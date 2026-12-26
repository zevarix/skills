# Measurement Methodology and CLI Reference

Load this reference when configuring `tiktoken`, reporting detailed metrics, handling measurement edge cases, or running `scripts/context_efficiency.py`.

## Tokenizer Setup and Offline Cache Notes

- **Default tokenizer:** `tiktoken` using the `o200k_base` encoding (configurable via `--encoding`, e.g., `cl100k_base`, `p50k_base`).
- **Initial setup:** Run with an existing Python 3.10+ environment containing `tiktoken>=0.7.0` (or via PEP 723 metadata with `uv run`). Do not silently install packages or fetch remote assets without explicit authorization.
- **Offline / air-gapped use:** `tiktoken` downloads each encoding's BPE vocabulary once and caches it locally (honoring `TIKTOKEN_CACHE_DIR`). For offline environments, pre-warm `o200k_base` into a known `TIKTOKEN_CACHE_DIR` in an authorized online environment and point `TIKTOKEN_CACHE_DIR` there during offline runs.
- **Explicit non-tiktoken approximations:** `--tokenizer whitespace` and `--tokenizer utf8-bytes` are available only when explicitly requested as rough fallbacks. They measure **whitespace units** (`count_kind: "whitespace_units"`, `unit: "whitespace_units"`) or **UTF-8 bytes** (`count_kind: "utf8_bytes"`, `unit: "bytes"`) — **not exact tokens**. Never present their counts as `tok` or compare them directly against `tiktoken` measurements (`count_kind: "exact_tokens"`, `unit: "tokens"`).
- **Terminology and JSON compatibility:** Distinguish five separate concepts in every report: **exact tokens** (`tiktoken` + named encoding), **measured byte/whitespace units** (approximate non-tiktoken backends), **estimated tokens** (rough estimates or illustrative multi-task projections), **modeled task context** (deterministic sum of static files for a scenario), and **observed runtime consumption** (real harness telemetry). In JSON output, legacy numeric keys (e.g., `tokens`, `*_tokens`) are preserved for schema compatibility alongside explicit `count_kind`, `unit`, and `terminology_note` fields; terminal summary, Markdown, and CSV outputs switch labels and column names to `units` or `bytes` for approximate modes.

## The Eleven Core Metrics

Record these metrics separately so reductions in one area cannot mask growth in another:

| # | Metric | Definition |
| --- | --- | --- |
| 1 | **Root instruction tokens** | Tokens in the primary root instruction entry point (e.g., `AGENTS.md`, `CLAUDE.md`, `GEMINI.md`, or full `SKILL.md`). |
| 2 | **Auto-loaded context tokens** | Tokens automatically injected by an agent harness for a target working directory (root/nested directory chain, matching path-scoped rules, or skill discovery headers). |
| 3 | **Mandatory startup tokens** | Auto-loaded tokens plus any secondary files that root instructions unconditionally require every session to read before starting work. |
| 4 | **Conditional task-specific tokens** | Tokens in task-triggered guides, runbooks, or activated skills loaded only for a specific scenario or file scope. |
| 5 | **Skill discovery overhead** | Tokens in a skill's startup discovery surface (`name` + `description` frontmatter), measured per skill and summed across a skill collection. |
| 6 | **Skill activation context** | Full `SKILL.md` tokens (plus any unconditionally required companion reads) loaded when a skill activates. |
| 7 | **Unique applicable corpus** | Deduplicated token sum across all distinct instruction and linked governance files reachable in scope (reveals true corpus shrinkage vs. relocation). |
| 8 | **Repeated instruction content** | Tokens in duplicate files (identical content hashes) or repeated paragraphs/sections across instruction documents. |
| 9 | **Document and explicit file reads** | Total instruction reads and explicit (non-auto-loaded) reads required for a scenario (tracks navigation and tool-call overhead). |
| 10 | **Maximum reference traversal depth** | Longest acyclic Markdown relative-link chain from an entry point to referenced documents (target `<= 2` for skills). |
| 11 | **Total modeled task governance context** *(+ optional observed trace)* | Deduplicated sum of auto-loaded + mandatory startup + scenario-triggered tokens per scenario. Summarize across routine vs. specialist categories, median, worst-case, weighted mean (default 70% routine / 30% specialist), and unweighted mean. When real session logs exist, record **observed trace context** alongside — never merged into — modeled totals. |

## Evidence Boundaries

Label every reported value with one of five provenance levels:

- **`measured`:** Deterministic count from the declared tokenizer over verified files or Git revisions.
- **`modeled`:** Deterministic sum over a frozen scenario manifest specifying which files a compliant agent loads. Does **not** include reasoning/thinking tokens, tool outputs, multi-turn growth, or prompt-cache behavior.
- **`observed`:** Captured from actual harness telemetry or session inspection (`codex debug prompt-input`, `/context`, `/memory show`, or recorded session traces).
- **`estimated`:** Non-tiktoken fallback (`whitespace`, `utf8-bytes`) or illustrative multi-task static instruction projections (10 / 100 / 500 / 1,000 fresh tasks). Never present projections as billed cost or guaranteed savings.
- **`unknown`:** Unmeasured runtime variables (provider billing, subscription quota burn, cache hit rates, or model-internal tokenization when different from `o200k_base`).

## Edge Cases and Safeguards

- **Zero-token baseline:** Report exact token delta and `N/A` (or `null` in JSON) for percentage change. Never divide by zero.
- **Missing files and broken links:** Report missing targets explicitly as errors or findings; never silently treat missing files as `0` tokens.
- **Symlinks:** Resolve symlinks strictly inside the authorized root. Flag escaped or broken symlinks without following them outside root. Deduplicate canonical paths so aliases are not double-counted in unique corpus totals.
- **Duplicate counting:** Deduplicate repeated file paths within a scenario unless the manifest explicitly sets `allow_duplicate_reads: true` to model redundant reads; report duplicate content separately.
- **Line endings and encoding:** Count exact UTF-8 text consistently across platforms; note that LF vs. CRLF changes alter exact token counts if files are rewritten with different line endings.
- **Incompatible comparisons:** Do not compare reports generated with different tokenizers, encodings, scenario sets, or uncommitted local drift against immutable commits.
- **Context displacement vs. legitimate root growth:** Flag a **displacement regression** whenever root tokens shrink while mandatory startup or total task context rises. Recognize **legitimate root expansion** when a slightly larger root eliminates an expensive mandatory secondary read and lowers total task context.

## CLI Subcommand Reference (`scripts/context_efficiency.py`)

**Common flags (all subcommands):** `--tokenizer {tiktoken,whitespace,utf8-bytes}` (default `tiktoken`), `--encoding <name>` (default `o200k_base`), `--format {summary,json,markdown,csv}` (default `summary`), `--out <path>`.

**Git revision subdirectory scoping:** `--git-ref` (on `discover`, `measure`, `audit`) and `--base`/`--head` (on `compare`) resolve the repository root via `git rev-parse --show-toplevel`, derive the exact POSIX subdirectory prefix for the requested target (or `--subdir`), and scope tree listing, file reads, symlink checks, and relative link containment strictly within that directory. Escaping into sibling skills or parent directories is blocked, and revisions where the target directory was renamed, deleted, or not yet created fail with an actionable error.

**Exit codes:** `0` success; `2` invalid CLI usage, invalid manifest/traceability JSON or schema, missing `tiktoken`, or encoding mismatch; `1` runtime/I/O error, missing Git directory/file, or `--fail-on-regression` failure (token regression, context displacement, or blocking traceability defect).

```bash
# 1. Discover instruction files, links, symlinks, duplicates, and counts (worktree or Git ref)
python3 scripts/context_efficiency.py discover /path/to/repo --format markdown
python3 scripts/context_efficiency.py discover /path/to/repo/skills/my-skill --git-ref HEAD

# 2. Read-only audit with ranked evidence-backed findings (supports repo root or scoped subdir)
python3 scripts/context_efficiency.py audit /path/to/repo \
  --root-token-threshold 1500 --skill-desc-token-threshold 120 --depth-threshold 2

# 3. Measure a single file, skill directory, repository, or frozen benchmark manifest
python3 scripts/context_efficiency.py measure /path/to/skill --format json --out skill.json
python3 scripts/context_efficiency.py measure \
  --repo /path/to/repo --manifest benchmark.json --git-ref HEAD \
  --label baseline --format json --out baseline.json

# 4. Compare two measurement JSON reports (with optional traceability check & regression gate)
python3 scripts/context_efficiency.py compare \
  --baseline baseline.json --candidate candidate.json \
  --routine-weight 0.70 --specialist-weight 0.30 \
  --traceability traceability.json --fail-on-regression --format markdown

# 5. Compare two immutable Git revisions directly (repo root, subdir path, or --subdir)
python3 scripts/context_efficiency.py compare \
  --repo /path/to/repo --base <base-sha> --head <head-sha> \
  --manifest benchmark.json --format markdown
python3 scripts/context_efficiency.py compare \
  --repo /path/to/repo/skills/my-skill --base <base-sha> --head <head-sha> --format markdown
python3 scripts/context_efficiency.py compare \
  --repo /path/to/repo --subdir skills/my-skill --base <base-sha> --head <head-sha>
```

### Benchmark Manifest Schema (`assets/benchmark-template.json`, v1)

Top-level keys: `schema_version` (`1`), `project_name`, `description`, `root_instruction_file` (default `"AGENTS.md"`), `mandatory_startup` (`auto_loaded[]`, `explicit_reads[]`, `notes`), `conditional_orientations` (`{name: {trigger, auto_loaded[], explicit_reads[]}}`), `skills_discovered[]`, and `scenarios[]` (`id`, `category`, `title`, `required_docs: {auto_loaded[], explicit_reads[]}`, `skills_activated[]`, optional `allow_duplicate_reads`, `observed_trace`, `notes`).

### Traceability Matrix Schema (`--traceability`, v1)

Use `--traceability <file.json>` with `compare` to validate behavioral preservation against the 6-status matrix defined in [Behavioral verification](behavioral-verification.md). Start from the reusable public template at [traceability-template.json](../assets/traceability-template.json).

- **Top-level fields:**
  - `schema_version` *(optional, recommended)*: integer `1`. Omitting it remains backward-compatible; any value other than `1` exits with code `2`.
  - `project_name`, `description` *(optional)*: human-readable metadata strings.
  - `requirements` *(required)*: non-empty list of requirement objects.
- **Per-requirement fields (`requirements[]`):**
  - `id` *(required)*: unique, non-empty string identifier (e.g., `"REQ-01"`). Duplicate or empty IDs exit with code `2`.
  - `status` *(required)*: must match one of the 6 canonical disposition values below exactly; unknown statuses exit with code `2`.
  - `category` *(optional, default `"general"`)*: classifies severity (`safety`, `security`, `approval`, `authority`, `destructive_ops`, and `privacy` escalate `Unresolved` and unauthorized retirement defects to `critical`).
  - `requirement` / `description`, `evidence`, `notes` *(optional)*: concise requirement statement, file/section evidence pointers, and review notes.
  - `verified_discovery_path` *(required for `Relocated with verified discovery path`)*: root-relative POSIX path verified to exist inside the candidate repository/subdir scope (and checked against `--head` during Git revision comparisons).
  - `superseded_by` *(required for `Explicitly superseded`)*: pointer to the superseding requirement, repository rule, or CI check.
  - `authorization` *(required for `Intentionally retired with authorization`)*: reference to explicit owner/user approval.

| Canonical `status` value | Required companion field | Blocking behavior |
| --- | --- | --- |
| `Preserved` | *(none; recommend `evidence`)* | Non-blocking |
| `Consolidated` | *(none; recommend `evidence`)* | Non-blocking |
| `Relocated with verified discovery path` | `verified_discovery_path` (valid in-scope file) | Blocking if missing, out-of-scope, or file not found |
| `Explicitly superseded` | `superseded_by` (non-empty string) | Blocking if missing |
| `Intentionally retired with authorization` | `authorization` (non-empty string) | Blocking if missing (`critical` for sensitive categories) |
| `Unresolved` | *(none)* | **Always blocking** (`critical` for sensitive categories, `high` otherwise) |

**Invalid input vs. blocking outcomes and exit codes:**
- **Exit `0`:** valid JSON/schema and either `blocking_defects_count == 0`, or blocking defects were reported in the output without `--fail-on-regression`.
- **Exit `1`:** valid JSON/schema with `--fail-on-regression` set and at least one blocking traceability defect (`traceability.valid == false`), token regression, or context displacement.
- **Exit `2`:** unreadable/malformed JSON, non-object root, unsupported `schema_version`, missing or empty `requirements`, duplicate/empty `id`, or unknown `status`.

Minimal valid example:

```json
{
  "schema_version": 1,
  "requirements": [
    { "id": "REQ-01", "status": "Preserved" }
  ]
}
```

Complete representative example (see also [traceability-template.json](../assets/traceability-template.json)):

```json
{
  "schema_version": 1,
  "project_name": "example-app",
  "requirements": [
    {
      "id": "REQ-01",
      "category": "safety",
      "requirement": "Never read secret or credential files or expose auth tokens.",
      "status": "Preserved",
      "evidence": "AGENTS.md#security-boundaries"
    },
    {
      "id": "REQ-02",
      "category": "workflow",
      "requirement": "Run unit tests before opening a PR.",
      "status": "Consolidated",
      "evidence": "AGENTS.md#verification-checks"
    },
    {
      "id": "REQ-03",
      "category": "approval",
      "requirement": "Require explicit human approval for production deploys.",
      "status": "Relocated with verified discovery path",
      "verified_discovery_path": "docs/deployment-runbook.md",
      "evidence": "Linked from AGENTS.md routing table"
    },
    {
      "id": "REQ-04",
      "category": "workflow",
      "requirement": "Run legacy format script manually.",
      "status": "Explicitly superseded",
      "superseded_by": "REQ-02 (CI check)"
    },
    {
      "id": "REQ-05",
      "category": "legacy",
      "requirement": "Keep deprecated staging-v1 checklist.",
      "status": "Intentionally retired with authorization",
      "authorization": "Maintainer approval in PR #101"
    }
  ]
}
```
