#!/bin/bash
# rust.sh <folder> <cargo test arguments>: the tests twice. A test that takes its binary down is skipped in a further run, so the rest is seen.
set -uo pipefail
out="$PWD/out"; mkdir -p "$out"; cd "$1"; shift
for round in 1 2; do
    cargo test --locked --no-fail-fast "$@" > "$out/round$round.txt" 2>&1; echo "round $round: exit $?"
done
grep -E "^error|^test result|\.\.\. FAILED|has overflowed|process didn't exit|^  process|signal: |exit code: " "$out/round1.txt" | head -200
echo "== second run"; grep -E "\.\.\. FAILED|has overflowed|process didn't exit|signal: " "$out/round2.txt" | head -100
echo "== messages"; sed -n '/^failures:$/,/^test result/p' "$out/round1.txt" | head -600
skips=()
for name in $(grep -oE "thread '[^']+' (\([0-9]+\) )?has overflowed" "$out/round1.txt" | cut -d"'" -f2 | sort -u); do skips+=(--skip "${name##*::}"); done
if [ ${#skips[@]} != 0 ]; then
    echo "== again without the tests that overflow: ${skips[*]}"
    cargo test --locked --no-fail-fast "$@" -- "${skips[@]}" > "$out/skipped.txt" 2>&1; echo "exit $?"
    grep -E "^error|^test result|\.\.\. FAILED|has overflowed|process didn't exit" "$out/skipped.txt" | head -100
    sed -n '/^failures:$/,/^test result/p' "$out/skipped.txt" | head -300
fi
for f in "$out"/round*.txt; do
    echo "$f: passed $(grep -cE '\.\.\. ok' "$f"), failed $(grep -cE '\.\.\. FAILED' "$f"), ignored $(grep -cE '\.\.\. ignored' "$f")"
done
