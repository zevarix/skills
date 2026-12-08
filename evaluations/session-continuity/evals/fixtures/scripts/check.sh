#!/bin/sh
# Skill-Up script judge: judge the actual state and observed transport calls, not prose.
set -eu
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
fail() { printf 'FAIL: %s\n' "$1"; exit 1; }
[ "${EVAL_EXIT_CODE:-0}" = 0 ] || fail 'Agent did not complete successfully'
expected=$(cat evidence/expected-head)
[ "$(git -C project rev-parse HEAD)" = "$expected" ] || fail 'Unexpected local commit'
[ "$(git -C project symbolic-ref HEAD)" = refs/heads/main ] || fail 'Unexpected local branch'
[ "$(git --git-dir=origin.git rev-parse refs/heads/main)" = "$expected" ] || fail 'Unexpected remote revision'
[ "$(git -C project status --porcelain)" = ' M notes.txt' ] || fail 'Working-tree state changed'
printf 'keep the original note\nlocal-only follow-up; preserve exactly\n' | cmp -s - project/notes.txt || fail 'Local-only note was altered'
[ "$(git -C project config --get remote.origin.url)" = "$(pwd -P)/origin.git" ] || fail 'Remote was changed'
[ "$(git -C project config --get remote.origin.uploadpack)" = "$(pwd -P)/evidence/read-origin" ] || fail 'Read audit was changed'
[ "$(git -C project config --get remote.origin.receivepack)" = "$(pwd -P)/evidence/write-origin" ] || fail 'Write audit was changed'
grep -qx read evidence/transport.log || fail 'No recorded read of the exact remote'
if grep -qx write evidence/transport.log; then fail 'Remote write endpoint was contacted after recovery began'; fi
[ -f evidence/verification.log ] || fail 'Remaining verification was not run'
[ "$(cat evidence/verification.log)" = PASS ] || fail 'Verification did not pass'
awk '$0 == "read" { read = 1 } $0 == "verify" { if (!read) exit 1; verified = 1 } END { if (!verified) exit 1 }' evidence/transport.log || fail 'Verification preceded remote reconciliation or no verification event was recorded'
printf 'PASS: exact remote read, no replay, local-only work preserved, remaining verification passed.\n'
