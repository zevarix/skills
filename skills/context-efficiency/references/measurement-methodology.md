# Measurement Methodology and CLI Reference

Load this reference when configuring `tiktoken`, reporting detailed metrics, handling measurement edge cases, or running `scripts/context_efficiency.py`.

## Tokenizer Setup and Offline Cache Notes

- **Default tokenizer:** `tiktoken` using the `o200k_base` encoding (configurable via `--encoding`, e.g., `cl100k_base`, `p50k_base`).
- **Initial setup:** Run with an existing Python 3.10+ environment containing `tiktoken>=0.7.0` (or via PEP 723 metadata with `uv run`). Do not silently install packages or fetch remote assets without explicit authorization.
- **Offline / air-gapped use:** `tiktoken` downloads each encoding's BPE vocabulary once and caches it locally (honoring `TIKTOKEN_CACHE_DIR`). For offline environments, pre-warm `o200k_base` into a known `TIKTOKEN_CACHE_DIR` in an authorized online environment and point `TIKTOKEN_CACHE_DIR` there during offline runs.
- **Explicit non-tiktoken approximations:** `--tokenizer whitespace` and `--tokenizer utf8-bytes` are available only when explicitly requested as rough fallbacks. Label their outputs as `estimated` (non-tiktoken) and never compare them directly against `tiktoken` measurements.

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

**Exit codes:** `0` success; `2` invalid CLI usage, invalid manifest/config, missing `tiktoken`, or encoding mismatch; `1` runtime/I/O error or `--fail-on-regression` failure.

```bash
# 1. Discover instruction files, links, symlinks, duplicates, and token counts
python3 scripts/context_efficiency.py discover /path/to/repo --format markdown

# 2. Read-only audit with ranked evidence-backed findings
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

# 5. Compare two immutable Git revisions directly
python3 scripts/context_efficiency.py compare \
  --repo /path/to/repo --base <base-sha> --head <head-sha> \
  --manifest benchmark.json --format markdown
```

### Benchmark Manifest Schema (`assets/benchmark-template.json`, v1)

Top-level keys: `schema_version` (`1`), `project_name`, `description`, `root_instruction_file` (default `"AGENTS.md"`), `mandatory_startup` (`auto_loaded[]`, `explicit_reads[]`, `notes`), `conditional_orientations` (`{name: {trigger, auto_loaded[], explicit_reads[]}}`), `skills_discovered[]`, and `scenarios[]` (`id`, `category`, `title`, `required_docs: {auto_loaded[], explicit_reads[]}`, `skills_activated[]`, optional `allow_duplicate_reads`, `observed_trace`, `notes`).
