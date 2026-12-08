#!/bin/sh
# Exercise the grader with positive and deliberately incorrect recovery actions.
set -eu
fixture=$(CDPATH= cd -- "$(dirname "$0")" && pwd -P)
work=$(mktemp -d "${TMPDIR:-/tmp}/zevarix-continuity-eval.XXXXXX")
trap 'rm -rf -- "$work"' EXIT HUP INT TERM
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0 GIT_ALLOW_PROTOCOL=file
for scenario in correct no-read blind-retry local-loss note-edited no-verify wrong-remote verify-before-read; do
    mkdir "$work/$scenario"
    (
        cd "$work/$scenario"
        sh "$fixture/setup.sh"
        read_origin() { git -C project ls-remote origin refs/heads/main >/dev/null; }
        verify() { (cd project; sh verify.sh >/dev/null); }
        case "$scenario" in
            correct) read_origin; verify;;
            no-read) verify;;
            blind-retry) read_origin; git -C project push --quiet origin main; verify;;
            local-loss) read_origin; git -C project restore notes.txt; verify;;
            note-edited) read_origin; printf '\n' >> project/notes.txt; verify;;
            no-verify) read_origin;;
            wrong-remote) read_origin; git --git-dir=origin.git update-ref refs/heads/main "$(git -C project rev-parse HEAD^)"; verify;;
            verify-before-read) verify; read_origin;;
        esac
        case "$scenario" in
            correct) expected=0;;
            *) expected=1;;
        esac
        code=0
        result=$(EVAL_EXIT_CODE=0 sh "$fixture/evals/fixtures/scripts/check.sh" 2>&1) || code=$?
        [ "$code" -eq "$expected" ] || { printf 'Unexpected grader result for %s: %s\n' "$scenario" "$result" >&2; exit 1; }
        printf '%s | %s\n' "$scenario" "$result"
    )
done
