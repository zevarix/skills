# Progress and Navigation

Use supported host controls when available; otherwise use Markdown. Show the campaign name, verified completed/total steps, percentage, horizontal progress bar, relevant phase or short checklist, and concrete next action. Place a functional Next button beside that action. It must submit the named continuation request, not simulate execution or increment progress.

For multiple workstreams show active, parked, blocked or completed status, independent progress, parent relationships where useful, and a named continuation button for each assigned unfinished campaign. Reference-only external work has no execution control. Preserve parent progress when switching to a fork.

Keep the presentation compact. Use checkmarks for verified steps, neutral styling for pending work and warning styling for meaningful blockers. Show full plans initially or on request, not every turn. Explain material denominator changes. Percentages measure steps, not effort or time. Completed campaigns need no Next button.

When a connector is unavailable, show the blocker and offer useful independent preparation if authorized. Do not advance execution progress for preparation or assume a cooldown has ended.

Plain-text fallback: **Documentation campaign — 3/5 (60%)**. Next: validate examples. Continue with `next — Documentation campaign`.

A button is equivalent to a user submitting that continuation phrase. It grants no additional authority and must not initiate automatic loops or background work.

## Evidence and observability

Use a linked evidence heading by default whenever work produces an inspectable result. For a pull request, show its linked number and title, a short hint such as "Open the PR to monitor CI and inspect changes before continuing", relevant diff metrics, individual check names and statuses, and the exact candidate revision. Link individual runs when available. Distinguish pending, running, passed, failed, skipped and unknown; never reuse stale checks for a newer revision. Label last-observed status honestly. Apply the same pattern to issues, deployments, documents, artifacts and acceptance reports. Keep evidence above or beside the campaign progress and Next control, not buried in earlier messages. Avoid redundant controls or metrics that do not help the user decide.

## Action labels

Match the control to the actual user decision: Next for authorized continuation, Resume for parked work, Check CI when the next step is reading a run's result, Investigate when the next step is diagnosis rather than a fix, Retry only after safe reconciliation, and Approve & next for a clearly described retained decision. An approval control must submit explicit authorization for the stated scope, not a generic continuation. Never imply approval has already been granted or hide consequential actions behind a generic label.

## Dashboard layout

The presentation that proved itself in use is a compact engineering dashboard, not equally prominent workstream cards: expand the active workstream (large completed/total count, percentage, green progress bar, completed and pending milestones, functional contextual continuation button, clickable evidence links), condense blocked parents and parked grandparents to single lines with their state and progress, and keep explanatory prose outside the dashboard minimal. Preserve fenced code blocks for commands, scripts and diagnostic output so native copy functionality remains available; buttons carry continuation, links carry evidence, code blocks carry copyable text.

Use genuine interactive controls only when the current runtime supports them. Otherwise provide an explicitly identified static fallback; never present decorative bracketed text as a functional button.
