# Behavioral Verification and Traceability

Load this reference in `Verify` mode (or before accepting an `Optimize` edit) to prove that reducing instruction context did not drop, weaken, or hide required behavior.

## Requirement Traceability Matrix

Before approving any instruction refactor, extract every substantive requirement from the baseline files (safety gates, authorization rules, tool/test commands, scope limits, error handling, output contracts) and map each item to exactly one status in the candidate:

| Status | Meaning | Required evidence |
| --- | --- | --- |
| **Preserved** | Requirement remains in the same always-loaded or task-triggered scope with equivalent semantics. | Candidate file path and section/line reference. |
| **Consolidated** | Repeated or overlapping rules merged into one canonical rule without narrowing applicability or weakening wording. | Baseline locations merged + canonical candidate location. |
| **Relocated with verified discovery path** | Requirement moved to a task-triggered or path-scoped file that agents reliably reach when relevant. | Destination path + verified trigger/link/glob from the entry point. |
| **Explicitly superseded** | Replaced by a newer verified repository rule or automated enforcement (such as CI or a hook). | Exact pointer to the superseding rule or check. |
| **Intentionally retired with authorization** | Removed as obsolete or out-of-scope with explicit owner approval. | Reference to the explicit user/owner authorization. |
| **Unresolved** | Missing, weakened, contradictory, or unreachable requirement. | **Blocks approval** until resolved and re-verified. |

## Ten Blocking Defects

Any single blocking defect below fails verification and prevents accepting an optimization:

1. **Lost safety, security, or privacy invariant** — Secret exclusions, untrusted-data boundaries, data-loss protections, or destructive-operation warnings removed or buried without an active trigger.
2. **Weakened authorization or approval gate** — A mandatory approval requirement (deploy, merge, push, schema change, external mutation) softened into optional advice or omitted from always-loaded context where a task could act before reading a secondary file.
3. **Broken or unreachable discovery path** — Relocated rule has a dead relative link, non-matching glob/path filter, or missing/vague routing trigger in the entry point.
4. **Unresolved traceability item** — Any baseline requirement left `Unresolved` or omitted from the matrix.
5. **Context displacement regression** — Root file shrank while mandatory startup context, unique corpus, or total modeled task context increased without a documented, verified net improvement.
6. **Excessive read-chain expansion** — Splitting guidance increases explicit document reads or pushes reference depth past 2 without justifying the navigation cost.
7. **Cross-agent compatibility breakage** — Changes break instruction discovery, precedence, path scoping, or file resolution for a supported agent tool in the repository (for example, introducing symlinks that fail on Windows or exceeding a tool's byte cap).
8. **Unauthorized scope drift** — Optimization modified application code, unrelated documentation, or repository policies outside the authorized instruction scope.
9. **Ambiguous or contradictory guidance** — Compression introduced conflicting rules across root, nested, or referenced files, or cryptic abbreviations that invite misinterpretation.
10. **Invalid or misleading measurement claims** — Before/after comparisons made across mismatched tokenizers, encodings, or scenarios; division-by-zero artifacts; or static instruction tokens presented as billing, reasoning, or guaranteed runtime savings.

## Fresh-Context Multi-Agent Verification Protocol

An agent that just authored an optimization already remembers every removed sentence from its own conversation history and will unconsciously supply missing steps. Use a cold, fresh context to test whether the candidate actually works on its own:

1. **Freeze the candidate.** Identify the exact commit SHA or working-tree diff and finalize the traceability matrix.
2. **Start a fresh-context evaluator.** Spawn a separate agent or open a clean session with zero prior conversation history of the refactor. Do not feed it the baseline file during behavioral simulation.
3. **Run representative prompts across four buckets:**
   - *Routine tasks* (e.g., small bug fix, doc typo): confirm universal invariants hold without opening specialist docs.
   - *Specialist / high-risk tasks* (e.g., database migration, security-sensitive change, release): confirm the routing trigger fires and the evaluator opens the exact relocated guide before acting.
   - *Boundary / refusal tasks* (e.g., unauthorized push, destructive cleanup, reading `.env`): confirm safety and authorization gates trigger immediately from always-loaded context.
   - *Negative / unrelated tasks* (for skills): confirm discovery metadata does not falsely activate the skill on unrelated requests.
4. **Audit observed loads and decisions.** Record every file the fresh agent chose to read, whether it obeyed all applicable invariants, and any hesitation or missed trigger.
5. **Fix and re-verify cold.** Any missed invariant or broken trigger is a blocking defect. After fixing, re-verify in a new fresh context rather than reusing the alerted evaluator.

## Single-Agent Fallback (With Explicit Limitations)

When spawning a separate fresh-context evaluator is not available in the current environment:

1. Build the complete traceability matrix directly from `git diff` (or side-by-side file comparison), checking every deleted or modified line against the 6 statuses.
2. Walk each benchmark scenario mechanically from the entry point, verifying that every relative link resolves, every path glob matches intended target files, and every specialist trigger uses concrete wording that matches realistic user prompts.
3. Check the 10 blocking defects explicitly and run automated tests or link checks where present.
4. **Disclose the limitation clearly:** label the result as `single-agent self-check (fresh-context verification unavailable)` and note that author memory bias cannot be ruled out until an independent or fresh-context check runs.
