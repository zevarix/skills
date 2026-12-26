# Evidence and acceptance report

Use existing issue, PR, test result, or artifact records rather than duplicating them. Keep an evidence index sufficient to support the verdict and recovery, and keep private evidence private.

## Scenario matrix

Choose scenarios for the selected acceptance level (see `SKILL.md`) and every explicitly required platform and distribution. An individual ticket does not need a row for unrelated workflows. Explain any required check judged inapplicable.

| Coverage | Questions to answer |
| --- | --- |
| Entry and setup | Can a user start the real product, select the right inputs, understand prerequisites, and recover from invalid setup? |
| Primary journey | Does the full sequence (first-run guidance, input/selection, confirmation, execution, verification, output/handoff, and returning to prior work) reach the promised user outcome without undocumented workarounds? |
| Visual, responsive, and accessibility | Have rendered pixels of every meaningful state (normal, loading, long-running, empty, partial, success, error, canceled, recovery) been personally inspected across required desktop/mobile viewports, scaling/zoom, and light/dark appearances? Are contrast, readable text, layout/clipping, keyboard-only traversal (focus entry, escape/cancel, focus return), pointer navigation, controls, and next-step clarity verified? For web/Safari targets, are browser/version/OS recorded, Playwright WebKit separated from real Safari, alignment defects rechecked with measured bounds and inspected pixels, and unavailable browser/assistive checks marked `Untested`? |
| Progress and scale | Are status, counts, estimates, and timing grounded in real events/counters? Is input responsive during realistic workloads? |
| Failure and recovery | Are partial success, interruption, stop/cancel, safe retry, close/relaunch, resumption, duplicate prevention, external failures, and boundary inputs handled cleanly? |
| Output and integration | Are files, structure, checksums/semantic equivalence, persisted records, existing data preservation, and handoffs verified independently, with no unintended debris? |
| Install and upgrade | Is the intended user distribution qualified? Does an authorized update preserve compatible state and work? |
| Regression and review | Do relevant automated checks, self-review, and required exact-candidate independent reviews pass? |

Record each scenario once and mark evidence **new** or **reused**. For reuse, link the original result under its actual revision and explain why intervening changes leave it valid. Never report a reused result as a fresh pass on a later build.

| ID / scenario | Platform + artifact/revision | Fixture and initial state | Expected vs observed | Status | Evidence / finding |
| --- | --- | --- | --- | --- | --- |
| A-01 / normal workflow | ... | ... | ... | Untested | ... |

**Status meanings:**
- **Pass:** directly verified on the identified candidate and platform with appropriate evidence.
- **Fail:** observed deviation from an applicable acceptance criterion.
- **Blocked:** required execution or verification prevented by a specific dependency, environment, authority, or tool constraint.
- **Untested:** not exercised or not directly observed; no pass claim.
- **N/A:** not applicable to agreed scope, with a reason; never waives a failed or blocked required check.

Bind evidence to the exact tested candidate with timestamps, screenshot/state labels, commands, check results, output verification, traces, and issue/PR links. Record actual measured performance and conditions rather than subjective labels. Treat a screenshot as visual evidence only after personally inspecting it. Retain enough detail on failures to reproduce, explain, and verify the fix; redact or restrict sensitive captures before sharing or storing outside the approved environment.

## Comparing an approved design with the product

When an approved design governs the result, use the existing scenario row to link the approved reference revision and view beside the equivalent full-window capture on the actual build (matching task, data density, size, and appearance). Inspect pairs side by side including unchanged surroundings, checking prominence and placement of actions, status, and results across transitions. A detail crop can explain a finding while keeping the full view available. Record behavioral and visual outcomes separately and identify who independently inspected the pairs and integrated result. A missing required view leaves that comparison unverified.

| Observation | Decision |
| --- | --- |
| Pause works, but scrolls away while the approved progress panel keeps it visible | Pass pause behavior if verified; fail the placement check, link the finding, and repeat the same scroll after correction. |
| Compact mode uses a sheet as agreed for keyboard access | Cite the decision and verify focus, return, and access to results before accepting the adaptation. |
| Only a completed view exists for a running-state reference | Mark the comparison `Untested` or `Blocked` and identify the missing evidence. |

**Closing a redesign parent:** Reconcile the integrated build against the approved state inventory. Require independent visual review of the paired views plus retest of fixes or a documented, authorized decision for each material difference. Child closures, code review, and a gallery of inspected screenshots alone cannot establish design conformance. Keep unrelated fixes and their acceptance decisions separate.

## Interactive screenshot report

Keep one Markdown report beside the original full-resolution captures (use the final report structure below). Give the run a title, short summary, scope and verdict, and sections by ticket or workflow. Link exact builds, checks, and receipts near each result; note reused evidence and rationale; end with unresolved risks and the next decision; keep private paths and captures local.

Follow the offline screenshot review guide (`references/screenshot-review.md`) and optional starter template (`assets/acceptance-report.md.in`) to build and verify the gallery, hand it to a reviewer, and trace each returned point or box to a finding. Leave the original report unchanged after handoff. If HTML rendering is unavailable, deliver the written report with links and state the limitation.

## Finding record

- Scenario, platform/build, expected vs. observed result, and material user impact.
- Reproduction steps and evidence; confirmed root cause vs. remaining hypothesis.
- Classification: application defect, external limitation, environment/fixture failure, missing capability, or unresolved product decision.
- Owning issue, active-writer ownership check (no parallel writers), deduplicated tracker link, change/PR, regression checks, and review provenance (exact reviewed revision; self-review is never independent review; log unavailable required gates).
- Authorized integration and retest: canonical re-read, rebuild/install provenance, preserved rollback artifact and user state (never promote test builds by implication), native retest of original and invalidated/neighboring checks, disposition of related vs. genuinely independent findings, and any remaining scope or gate.

## Final acceptance report

**Objective:** State the level, decision, scope, and risks that determined coverage.

| Level | What the report must show |
| --- | --- |
| Ticket | Issue/PR or equivalent, exact merged revision and running artifact, focused native results, independent output and recovery checks where applicable, evidence links, and limitations |
| Campaign | Links to each ticket result, integrated build and interaction checks, reused and repeated checks with reasons, measured performance changes, regressions and disposition, remaining release risks, cleanup, and whether to request full acceptance |
| Full | Exact final artifacts, requested matrix, results and gaps per platform and distribution, and separate release decisions still needed |

**Candidate:** exact source and delivered artifact identifiers; platform/distribution matrix and configuration.

**Tested:** key workflows, representative scale, native visual/interaction/accessibility checks, failure/recovery, and independent output checks with evidence links or approved locations.

**Fixed and reverified:** material findings, issue/PR identifiers, final native retest results, and regression checks (distinguish completed implementation from accepted behavior).

**Remaining:** failures, blocked/untested required scenarios, external limitations, approved exclusions, and review/authority gates. State explicitly if none were observed within scope without claiming exhaustive absence of defects.

**Verdict:**
- **Pass at the stated level:** all applicable criteria have evidence for required builds and environments (name the level; ticket/campaign pass never implies full qualification or release/publication authority).
- **Not ready:** a material acceptance defect remains.
- **Qualification incomplete:** necessary evidence is absent, unavailable, or uncollected (report both facts if material defects also remain).

**Next action:** concrete safe action or owner decision, if any; cite the verified checkpoint if unfinished; include Next's status line if adopted.
