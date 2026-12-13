# Evidence and acceptance report

Use existing issue, PR, test result or artifact records rather than duplicating them. Keep an evidence index sufficient to support the verdict and recovery. Keep private evidence private.

## Scenario matrix

Choose scenarios for the [selected acceptance level](../SKILL.md) and every explicitly required platform and distribution. Use these questions to identify risk. An individual ticket does not need a row for every unrelated workflow. Explain any required check judged inapplicable.

| Coverage | Questions to answer |
| --- | --- |
| Entry and setup | Can a user start the real product, select the correct inputs, understand prerequisites and recover from invalid setup? |
| Primary journey | Does the ordinary sequence reach the promised user outcome without undocumented workarounds? |
| Visual/interaction | Have the rendered screens and all meaningful states been inspected at relevant layouts, scaling, keyboard/focus and input modes? |
| Progress and scale | Are status, counts and timing grounded in actual work? Is the product responsive with representative workloads? |
| Failure and recovery | Are partial success, interruption, safe retry, restart, resumption, external failures, and relevant edge cases handled correctly? |
| Output and integration | Are contents, structure, integrity, preservation and handoff correct? Are unintended outputs absent? |
| Install and upgrade | Is the intended artifact qualified? Does an authorized update preserve compatible state and work? |
| Regression and review | Do the relevant automated checks and required exact-candidate reviews pass? |

Record each scenario once. Mark evidence as **new** or **reused**. For reuse, link the original result under its actual revision and explain why intervening changes leave it valid. Never report a reused result as a fresh pass on a later build.

| ID / scenario | Platform + artifact/revision | Fixture and initial state | Expected vs observed | Status | Evidence / finding |
| --- | --- | --- | --- | --- | --- |
| A-01 / normal workflow | ... | ... | ... | Untested | ... |

Status meanings:

- **Pass:** directly verified on the identified candidate and platform, with appropriate evidence.
- **Fail:** observed deviation from an applicable acceptance criterion.
- **Blocked:** required execution or verification prevented by a specific dependency, environment, authority, or tool constraint.
- **Untested:** not exercised or not directly observed; no pass claim.
- **N/A:** not applicable to the agreed product scope, with a reason. Not a way to waive a failed or blocked required check.

Associate evidence with the exact tested candidate. Use relevant timestamps, screenshot/state labels, commands, check results, output verification, traces and issue/PR references. Record actual measured performance and conditions, not just a subjective label. Treat a screenshot as visual evidence only after inspecting it. For a failure, retain enough information to reproduce, explain and verify the fix. Redact or restrict sensitive screenshots before sharing or storing outside the approved environment.

## Comparing an approved design with the product

Use the existing scenario row. Link the approved revision and view alongside the full-window capture for that same state, build, platform, size and appearance. A detail crop can explain a finding. Keep the full view available for context. Record who independently inspected the pairs and the integrated result.

| Observation | Decision |
| --- | --- |
| Pause works, but it scrolls away while the approved progress panel keeps it visible | Pass the pause behavior if verified. Fail the placement check, link the finding and repeat the same scroll after correction. |
| Compact mode uses a sheet as agreed for keyboard access | Cite the decision and check focus, return and access to results before accepting the adaptation. |
| Only a completed view exists for a running-state reference | Mark the comparison untested or blocked and identify the missing evidence. |

## Interactive screenshot report

Keep one Markdown report beside the original full-resolution evidence. Use the selected level's final report below. Give the run a title, a short summary, a scope and verdict, then sections by ticket or workflow. Link the exact build, checks and receipts near each result. State which evidence was reused and why. End with unresolved risks and the next decision. Keep private paths and captures local.

Use the [offline screenshot review guide](screenshot-review.md) and optional [report template](../assets/acceptance-report.md.in) to build and check the gallery, hand it to a reviewer and trace each returned point or box to a finding. Keep the original report unchanged after handoff. If rendering is unavailable, provide the written report with links and state the limitation.

## Finding record

- Scenario and platform/build; expected and observed result; material user impact.
- Reproduction and evidence; confirmed root cause or remaining hypothesis.
- Classification: application defect, external limitation, environment/fixture failure, or unresolved product decision.
- Owning issue, change/PR, regression checks and review provenance.
- Retest: actual updated artifact, scenario and outcome, evidence; remaining scope or gate.

## Final acceptance report

**Objective** — State the level, decision, scope and risks that determined coverage.

| Level | What the report must show |
| --- | --- |
| Ticket | Issue and PR or equivalent, exact merged revision and running artifact, focused native results, independent output and recovery checks where applicable, evidence links and limitations |
| Campaign | Links to each ticket result, integrated build and interaction checks, reused and repeated checks with reasons, measured performance changes, regressions and their disposition, remaining release risks, cleanup and whether to request full acceptance |
| Full | Exact final artifacts, requested matrix, results and gaps per platform and distribution, and any separate release decisions still needed |

**Candidate:** exact source and delivered artifact identifiers; platform/distribution matrix and configuration.

**Tested:** key workflows, representative scale, native visual/interaction checks, failure/recovery and output checks. Summarize evidence with links or approved locations.

**Fixed and reverified:** material findings, issue/PR identifiers, final retest results, and regression checks. Distinguish completed implementation from accepted behavior.

**Remaining:** failures, blocked/untested required scenarios, external limitations, approved exclusions, and review/authority gates. State explicitly if none were observed within scope; do not claim exhaustive absence of defects.

**Verdict:**

- **Pass at the stated level** — All applicable criteria have evidence for the required builds and environments. Name the level. A ticket or campaign pass makes no claim of full qualification. No verdict grants release or publication authority.
- **Not ready:** a material acceptance defect remains.
- **Qualification incomplete:** necessary evidence is absent, unavailable or not yet collected. If material defects also remain, report both facts.

**Next action:** concrete safe action or owner decision, if any. If unfinished, identify the verified checkpoint. If adopting Next Workflow, end the report with its normal status line.
