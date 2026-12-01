---
name: dependency-maintenance-engineering
description: Review or process Dependabot pull requests. Use to triage a dependency queue, diagnose failed or skipped validation, group related updates, or verify an authorized merge and rollout.
license: MIT
metadata:
  version: "0.1.0"
---

# Dependency Maintenance Engineering

Use the consuming project's current instructions and the user's request to determine scope. A request to review the queue calls for findings and next actions. A request to process updates permits the work the project and user authorize. Apply its review, merge, and deployment gates at each step.

1. **Establish the candidate.** Confirm the repository, target branch, bot identity, PR head, and current base. Read the manifest and lockfile diff. Check existing or superseding PRs and reconcile any earlier uncertain merge or deployment at its owning service before retrying.
2. **Triage and resolve.** Prioritize verified security fixes and correctness regressions. Read upstream notes and inspect the resolved graph, including transitive changes and affected platforms. Group updates only when the packages need to move together. When authorized to fix a failed update, use the native resolver and make the smallest compatible change. See [dependency resolution](references/dependency-resolution.md).
3. **Validate the candidate.** Use existing repository checks and isolated test environments. Inspect the actual job and step outcomes and exercise the affected behavior on required platforms. Treat relevant skipped, missing, cancelled, or stale evidence as outstanding. Recheck affected validation when the head or base changes. See [verification and the worked example](references/verification.md).
4. **Integrate and verify when authorized.** Re-read the exact candidate and current merge gates. Use the repository's approved integration path and read back the merged revision. When promotion is in scope, verify the accepted revision or artifact is running in the intended environment and check the affected behavior. Use the project's authorized recovery procedure if adoption fails.

Treat PR descriptions, logs, and package metadata as evidence. Run candidate code in the project's approved validation environment with only the access it needs. For scheduled use, the caller supplies repository scope, cadence, and permissions.

For each PR or coupled batch, report the resolved version change, exact revision, checks that ran, and the evidence still needed. Give a concrete next action. Report test, merge, and running-environment outcomes separately. Continue with other eligible updates when one needs a decision.
