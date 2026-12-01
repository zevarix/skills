# Verification

Match evidence to the PR head and base or to a verified integration tree. Read the relevant CI job and step conclusions. GitHub Actions can report a skipped job as successful for merge eligibility. Check whether the work that validates the changed dependency actually ran. An intentionally skipped publication job can be expected for a PR that only needs validation. [GitHub Actions job conditions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions)

For an authorized rollout, record the merged revision, the deployed artifact or revision, the observed running identity, and the result of an affected functional check. Record each outcome as pending when its evidence is still outstanding.

## Worked example

RCS PR #85 changed the resolved npm dependency `cross-spawn` from 7.0.6 to 7.1.2 in the MCP package lockfile. For the archived PR head `fe20441`, the MCP validation job ran its tests, loopback protocol smoke test, and packaged installation check. The deploy job was intentionally skipped on the PR. The evidence supports reporting those validation checks as passed on that revision. The merged revision and running environment each require their own readback. [PR #85](https://github.com/zevarix/rust-coding-standards/pull/85) · [PR check run](https://github.com/zevarix/rust-coding-standards/actions/runs/46663956790)

If the MCP validation job were skipped instead, report validation as outstanding even with a green summary. Inspect its job condition and run or obtain the missing check for the exact candidate before recommending integration. Continue reviewing independent PRs.
