# Synchronize standalone ChatGPT skills

Use this procedure when an existing standalone ChatGPT skill should track a
canonical directory in this repository. Synchronization is a deployment task:
copy the approved source without rewriting it. A Codex installation, plugin,
downloadable archive or successful package validation is not proof that the
ChatGPT account installation has changed.

## 1. Preflight and identify the target

- Resolve the current `main` commit, the exact skill directory and any
  user-specified revision. If the revision differs from current main, resolve
  that conflict before changing the installation.
- Invoke the host's `skill-creator` workflow when available. Confirm that the
  current session also exposes a supported way to inspect and edit the
  existing standalone account skill, including its bundled files. The
  [upstream Skill Creator](https://github.com/openai/skills/tree/main/skills/.system/skill-creator)
  describes package authoring and validation; merely reading it does not
  confer account-management access.
- Resolve the installed skill's exact identity and current revision or
  content. Capture its file inventory, existing account metadata, display
  name, icons, access and installation identity. Do not guess an identity
  from a similar name.
- If account inspection or in-place editing is unavailable, do not create
  another skill or substitute Plugin Creator or a local Codex install. A
  fresh ChatGPT session with the standalone skill-management capability, or
  the supported Skills page if it offers an in-place update, may be used.
  Check the actual capabilities before proceeding; a model change alone
  does not prove access.

## 2. Prepare and validate the complete package

Retrieve every file recursively from the pinned commit, including
`SKILL.md`, LICENSE, scripts, assets, templates, references and examples.
Keep binary files and UTF-8 text byte-for-byte, including line endings and
trailing newlines. Do not substitute a rendered copy or a summary.

Build a manifest of relative paths, byte sizes and SHA-256 digests. Compare
the source package with the installed inventory. Classify extra files as
ChatGPT-specific presentation or metadata, previously managed files no
longer in the source, or unknown files. Preserve host-specific material;
remove obsolete canonical files only when their ownership and the requested
synchronization scope are established. Stop on an unexplained conflict.

Validate the staged package with Skill Creator's
[`quick_validate.py`](https://github.com/openai/skills/blob/main/skills/.system/skill-creator/scripts/quick_validate.py)
and the repository's applicable validation and regression checks.
The quick validator checks skill metadata, not functional behavior or
account installation. Record the exact source revision, checks run and
results separately from installation verification.

## 3. Apply in place

With explicit authorization for the target, update its existing account
installation through the supported skill-management surface. Do not create,
rename, share or publish a skill, change permissions, or alter unrelated
skills. Preserve the installed identity and host-specific presentation
metadata and icons. Do not regenerate or normalize canonical files.

If the editor cannot preserve required bytes or metadata, report the exact
limitation. Do not silently accept a changed license, stripped newline,
rewritten asset or replacement installation. If the result of a save is
uncertain, inspect the target before retrying.

## 4. Independently verify the actual installation

Reload the installed skill, preferably through an independent read or a new
session that can access its persisted files. Recheck its identity, access,
metadata and icons; check that the skill remains discoverable and that no
duplicate was created.

Read the persisted bytes, not the candidate package or the response that
submitted it. Compare every canonical relative path and SHA-256 digest
against the pinned source manifest. Report missing files, changed bytes,
unreadable binary files and unexpected extras; explicitly identify retained
ChatGPT-only files. Check affected capabilities using the installed
resources where feasible.

An interface that returns normalized text, omits binary resources or lacks
readback cannot establish complete byte parity. A successful save without
readback is **submitted, unverified**, not an independently verified install.
Never infer account verification from CI, local filesystem parity, skill
discovery alone, or an upload receipt.

## Reusable request

> Use skill-creator to synchronize the existing standalone ChatGPT skill
> `<skill-name>` in place from `zevarix/skills/skills/<skill-name>` on current
> main. Resolve the exact revision and inspect the installed identity and
> full file inventory first. Copy every canonical file byte-for-byte,
> preserving existing ChatGPT-specific metadata, icons and access. Validate
> the complete candidate, update only that existing installation, reload it,
> and independently compare every persisted canonical file by SHA-256.
> Report the source revision, package validation, installation result,
> readback hashes and exceptions separately. Do not create duplicates or
> publish private evidence. If the standalone editor or raw readback is
> unavailable, report that boundary without substituting another install.

## Result format

Record these separately: canonical revision and file count; package
validation and functional checks; account update status; persisted identity
and file parity; preserved extras; exceptions and remaining blockers.
Keep any real acceptance evidence, reviewer exports and private account
details outside public repositories.
