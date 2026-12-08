#!/bin/sh
# Prepare an isolated candidate configuration; do not run inference automatically.
set -eu
fixture=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
[ "$#" -eq 1 ] && [ -f "$1/SKILL.md" ] && [ -f "$1/LICENSE" ] || {
    echo 'Usage: sh prepare-skill-up.sh /path/to/session-continuity' >&2; exit 2;
}
skill=$(CDPATH= cd -- "$1" && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/zevarix-skill-up.XXXXXX")
mkdir -p "$work/skill-under-test"
cp "$skill/SKILL.md" "$skill/LICENSE" "$work/skill-under-test/"
cp -R "$fixture/evals" "$work/evals"
{
cat <<'YAML'
schema_version: v1alpha1
environment:
  type: none
  setup_steps:
    - run: |
YAML
sed 's/^/        /' "$fixture/setup.sh"
cat <<'YAML'
skills:
  - source: local_path
    path: skill-under-test
engine:
  name: codex
cases:
  files:
    - evals/cases/already-pushed.yaml
  parallelism: 1
benchmark:
  enabled: true
report:
  formats: [json, junit, html]
  artifacts: [transcript]
YAML
} > "$work/evals/eval.yaml"
printf '%s\n' "$work/evals/eval.yaml"
