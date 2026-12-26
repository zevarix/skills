# Standalone ChatGPT updates

Use this checklist for an existing personal skill. Installing a project copy does not update ChatGPT.

1. **Check capabilities.** Follow the host's current Skill Creator instructions. Confirm this session supports inspecting, updating in place, and independently reading back the installed package. If a capability is unavailable, identify what remains unverified. Never substitute a plugin, a second installation, or a different account.
2. **Freeze a baseline.** Pin the approved source revision. Map each exact skill name to one installation. Save the pre-update inventory privately, including display metadata, access where visible, icon files, scripts, nested references, licenses and binary examples. Preserve disabled status.
3. **Preview differences.** Compare raw bytes and SHA-256 per relative path. A matching main instruction file can hide stale references. Conversely, an account may add icon paths and policy fields to `agents/openai.yaml`. Compare overlapping values semantically, preserve account additions and flag conflicting fields. Do not overwrite a user's customized prompt or regenerate presentation metadata.
4. **Validate and save.** Keep generated test files outside the package. Check the actual destination package with the supported validator and inspect relevant references. A passing metadata check cannot establish behavior. Save just the requested installation, retaining its identity. For an explicitly requested new install, locate the host-assigned identity after saving.
5. **Read back independently.** An interrupted save can still have succeeded. Allow processing to settle, reload the authoritative installation, and check the *entire* file set before retrying. Verify the old identity remains unique. Recheck icons even if they were never edited. Reconcile host-generated changes separately, preserve the original when supported, and report any differences. Avoid repeated writes when a host regenerates a file.
6. **Test and report.** Check changed behavior with a representative task when feasible. A fresh read-only comparison should show no outstanding managed updates. Distinguish verified bytes, retained metadata exceptions, untested behavior, and unavailable checks. A cached picker alone is inconclusive. If saved content is confirmed but the list lags, refresh the Skills page.

## Examples

- “Compare my existing Technical Instructor installation to the approved release. Show what differs without saving.”
- “Update the existing skill in place, preserve my settings, and check every saved file.”
- “Verify the previous save after a timeout. Do not create a duplicate.”
