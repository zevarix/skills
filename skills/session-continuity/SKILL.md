---
name: session-continuity
description: Save or resume unfinished work across a fresh session, interruption, context limit, or handoff. Use when local changes or temporary state are needed for recovery, or when an operation may have completed without confirmation.
license: MIT
---

# Session Continuity

Use the task's existing issue, pull request, or approved handoff location. If the current records already show what changed, what remains, and how to continue, point the next session there. Write a separate checkpoint when the user asks for a handoff or when important recovery details would otherwise be lost.

## Save the handoff

1. Stop starting unrelated work when an interruption is imminent. Locate the owning task and inspect the current revision, working tree, and any in-flight effects that matter.
2. Preserve local-only changes before ending the session. Use the project's normal Git workflow when authorized. Otherwise record where the exact working copy is and what must be kept. Keep secrets and unrelated private material out of handoff records.
3. Write the minimum checkpoint to the approved location. Read it back before saying it was saved. If it cannot be saved there, give the user the minimum they need to carry forward.

Record only what a fresh session needs:

- Objective and owning issue, PR, or equivalent task reference.
- Last verified action, its result, and the exact revision or evidence location.
- Local-only changes or temporary runtime state that must survive, with placement details only when needed.
- Any action attempted without confirmation, its exact target, and the evidence that would resolve it.
- Remaining work and the next safe action. Point to relevant current project instructions or skills when needed.

## Resume in a fresh session

1. Match the checkpoint to the user's request using the task, repo or workspace, and relevant revision. If several checkpoints still fit and the difference matters, resolve the ambiguity before changing anything.
2. Read the current task and project instructions. Inspect the current revision and any named local state. Use the checkpoint to find evidence. Resolve disagreements using current records and direct observations.
3. For an attempted action with an uncertain result, query the exact destination before retrying. If the result is still uncertain, avoid replaying that action and continue work that does not depend on it.
4. Continue the next safe action within the user's current authorization. Verify the result. If the project tracks checkpoint status, record what was reconciled and what remains open.

## Example

A push timed out after a fix passed its tests. The handoff records the task, local commit, tested command and result, remote branch, and the missing push confirmation.

The fresh session reads the current task and checks the remote branch. If it already points to the tested commit, the session can continue with review. If the branch has moved, the session inspects the difference before deciding whether any push is needed.
