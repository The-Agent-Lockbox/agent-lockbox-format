#!/bin/bash
set -euo pipefail
mkdir -p /logs/verifier
sha256sum /work/answer.txt | cut -d " " -f 1 > /logs/verifier/graded-output.sha256
printf "%s" 'SHIPPED; STANDARD' > /tmp/expected-answer.txt
if cmp -s /work/answer.txt /tmp/expected-answer.txt; then
  score=1
else
  score=0
fi
printf '{"answer_exact_match":%s}\n' "$score" > /logs/verifier/reward.json
printf 'Exact match score: %s\n' "$score"
