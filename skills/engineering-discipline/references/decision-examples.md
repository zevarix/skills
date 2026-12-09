# Decision examples

These examples illustrate judgment. Their specific tools and architectures are
not requirements for other projects.

## A Drupal and Playwright learning lab

**Need:** Run one understandable smoke test against an existing local Drupal
site on macOS and Windows/WSL. The project already uses Lando and Playwright.

Start with the existing Playwright configuration, one test using the built-in
`page` fixture, and the ordinary test command. Keep the established base URL and
an environment override if the current environments need one. Document the few
manual prerequisites and how to recognize an unavailable site or missing browser.

A Docker-discovery launcher, YAML environment registry, wrapper runner, future
plugin interface, and automatic database reset each add behavior to maintain.
Add one only when an actual requirement and evidence justify it. Reuse Lando's
existing lifecycle commands. A smoke test should not acquire authority to reset
data or rebuild services merely because doing so might hide a setup failure.

For a learning lab, readable standard commands and exposed concepts are part of
the outcome. Automation that hides the lesson may make the lab less useful.
When repeatable seeded-state tests later become required, add the narrow fixture
or setup mechanism that meets that requirement and respects data ownership.

## Simplifying Rust that handles files

**Need:** Save verified output safely on the project's supported platforms.
The project adopts RCS and has meaningful IDs, native path types, structured
errors, and a destination-identity check immediately before an overwrite.

Replacing these with strings and a blind write reduces visible code while
removing guarantees. Keep them when they represent actual invariants. An atomic
replacement strategy can protect against partial writes without establishing
that the destination is still the object the user approved; evaluate both needs.

Likewise, platform-specific chooser adapters can be the smallest complete
implementation of the promised user experience. Hard-coding one destination
would change that experience. Simplify redundant conversion or repeated policy
inside the affected path while preserving required behavior. Consult the
project's current RCS rules rather than inventing a universal ban on traits,
generics, reference counting, or adapters.

## Similar code with different responsibilities

**Need:** Check an upload quota and a purchasing budget. Both currently compare
an amount with a limit.

Leave two small checks when they represent different policies, errors, units,
and reasons to change. A generic policy engine can force unrelated changes
through shared abstractions. Extract shared knowledge when there is a real
common contract, such as one currency conversion rule used by several budget
calculations. Count responsibilities and consistency risks, not duplicate lines.

## A dependency can reduce complexity

**Need:** Parse an archive format with documented compatibility and malformed
input requirements.

Compare a suitable maintained parser with the implementation, security, testing,
and maintenance work of a custom parser. Reusing the dependency can be the simpler
complete choice. Check its supported targets, license, maintenance, and behavior
against the actual project. Conversely, adding a package for one ordinary
standard-library operation can add more upkeep than it removes.

## Leave a clear implementation alone

**Need:** Fix one incorrect validation branch in an otherwise readable function.

Fix the branch and verify the affected valid and invalid cases. A functional
pipeline, strategy hierarchy, new configuration format, or broad module split
needs its own current justification. A plain loop or match is often clear;
neither construct is mandatory. Stop after the complete fix and required checks.

## Apply discipline to the process

**Need:** Correct a small documentation link in a repository with established CI.

Read the affected context, fix the target, verify that it exists, and satisfy
the repository's actual checks and review rules. There is no inherent need for
a new issue taxonomy, evidence directory, orchestration service, or permanent
test harness. A risky persistence migration, in contrast, can justify rehearsal,
recovery evidence, and broader testing. Choose the checks that resolve the real
uncertainty; do not remove required gates in the name of simplicity.
