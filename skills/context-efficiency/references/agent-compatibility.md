# Agent Instruction Compatibility and Discovery

Load this reference when auditing or refactoring repositories used with multiple coding agents, mapping instruction precedence, or checking why an instruction file does or does not load.

> **Version sensitivity:** Agent harnesses evolve quickly. Treat the rules below as verified baseline behavior, and confirm with each tool's native context inspector whenever an exact precedence or size limit matters.

## Discovery and Precedence Matrix

| Agent / Standard | Project & Scoped Instruction Paths | Loading & Precedence Behavior | Native Inspection |
| --- | --- | --- | --- |
| **OpenAI Codex** (`AGENTS.md`) | Root & nested `AGENTS.md` and `AGENTS.override.md` (plus configured `project_doc_fallback_filenames`); global `~/.codex/AGENTS{.override,}.md` | Walks from project/Git root down to session CWD; loads **at most one file per directory** (`AGENTS.override.md` replaces `AGENTS.md` for that directory) and concatenates root-to-leaf. Stops adding files once `project_doc_max_bytes` (default **32 KiB**) is reached — an oversized root can silently starve nested files. | `codex debug prompt-input` |
| **Claude Code** (`CLAUDE.md`) | `./CLAUDE.md`, `./.claude/CLAUDE.md`, `./CLAUDE.local.md` (personal, gitignored), `.claude/rules/*.md`; user `~/.claude/CLAUDE.md` and managed policy | Loads managed -> user -> project -> local at session start; `@imports` load recursively. In `.claude/rules/`, files **without** `paths:` frontmatter load every session; files **with** `paths:` globs load dynamically only when matching files are accessed. Markdown rules are guidance, not hard enforcement (hooks enforce hard blocks). | `/context`, `/memory`, `/doctor` |
| **Gemini CLI** (`GEMINI.md`) | `GEMINI.md` (configurable via `context.fileName`) in CWD, ancestor directories up to boundary markers (default `.git`), and subdirectories; global `~/.gemini/GEMINI.md` | Loads global, ancestor-to-CWD hierarchy, and subdirectory/just-in-time `GEMINI.md` files (respecting `.gitignore` and `.geminiignore`), concatenating them into active context. | `/memory list`, `/memory show` |
| **GitHub Copilot** | `.github/copilot-instructions.md` (repo-wide); `.github/instructions/**/*.instructions.md` (path-specific) | Repo-wide file attaches broadly across requests. Files under `.github/instructions/` use YAML frontmatter `applyTo:` glob patterns to load conditionally when matching files are in scope. | Copilot chat references / loaded instructions UI |
| **Cursor** | `.cursor/rules/*.mdc` (project rules); root `AGENTS.md` | In `.cursor/rules/`, only `.mdc` files are read (plain `.md` is ignored). YAML frontmatter controls loading: `alwaysApply: true` (always loaded), `globs:` (path-triggered), and `description:` (agent-selected). Root `AGENTS.md` is also recognized as general guidance. | Cursor Rules / active context panel |
| **Agent Skills** (`SKILL.md`) | `skills/<name>/SKILL.md`, `.agents/skills/<name>/SKILL.md`, or tool-specific skill dirs | Three-tier progressive disclosure: (1) **Discovery** indexes only `name` + `description` frontmatter at startup; (2) **Activation** loads full `SKILL.md` when matched; (3) **Execution** loads `references/`, `scripts/`, and `assets/` only when invoked. | Harness skill list / prompt debug output |
| **Custom paths** | Repo-linked docs (`CONTRIBUTING.md`, `docs/*.md`), configured fallbacks, or CLI `--include` paths | Not auto-loaded unless configured in the harness or explicitly referenced by an auto-loaded file. Count as mandatory startup only if an auto-loaded file unconditionally instructs every session to read them. | Audit manifest / link graph |

## Cross-Cutting Mechanics and Failure Modes

- **Directory scope and launch location:** Directory-chained loaders (Codex, Gemini CLI) depend on the session's working directory and project root marker (usually `.git`). Launching from repository root loads only root instructions; launching inside `services/billing/` loads root plus `services/billing/`. Model both root-launched and package-launched scenarios when auditing monorepos.
- **Auto-loaded vs. explicit vs. path-scoped:** Track these three tiers separately in audits:
  1. *Auto-loaded:* Injected automatically by the harness before the first turn.
  2. *Mandatory explicit:* An auto-loaded file unconditionally commands the agent to open another file before starting work (counts toward mandatory startup overhead).
  3. *Conditional / path-scoped:* Loaded only when a glob matches or a task trigger fires.
- **Symlinks and repository boundaries:**
  - Keep instruction targets inside the repository root; reject or flag symlinks escaping the repository boundary.
  - On Windows without Developer Mode or symlink privileges, Git checkouts can materialize symlinked files (such as `CLAUDE.md -> AGENTS.md`) as plain-text files containing only the path string, silently breaking instructions for Windows contributors.
  - Deduplicate canonical paths during measurement so a symlink alias is not double-counted as separate unique corpus unless a tool actually injects both files into the same session.
- **Size caps and silent truncation:** Tools with cumulative byte limits (such as Codex's 32 KiB default) silently drop later files in the chain. Keeping root instructions lean protects nested rules from starvation.

## Multi-Agent Parity Without Duplication

When a repository supports multiple agent tools, avoid copying full instruction bodies into separate files (which drifts rapidly and can double token cost in tools that read both `AGENTS.md` and a tool-specific file):

1. **Pick one canonical root file** (commonly `AGENTS.md`, which Codex, Cursor, and several other harnesses read directly).
2. **Use short pointer stubs only where needed:** If a supported tool requires its own filename (for example `CLAUDE.md`, `GEMINI.md`, or `.github/copilot-instructions.md`) and does not read `AGENTS.md` natively, keep the tool-specific file to a brief pointer or native import (such as `@AGENTS.md` in `CLAUDE.md`) plus only the few directives unique to that tool. Verify that the tool does not load both files redundantly.
3. **Prefer native path-scoping for subsystem rules:** Place directory-specific conventions in nested `AGENTS.md` / `GEMINI.md`, `.claude/rules/*.md` (`paths:`), `.github/instructions/*.instructions.md` (`applyTo:`), or `.cursor/rules/*.mdc` (`globs:`) rather than bloating the repository root.
4. **Verify parity on real changes:** Whenever modifying root or pointer files, check that every supported agent still receives all safety invariants and discovers relocated task guides.
