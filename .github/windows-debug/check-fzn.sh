#!/usr/bin/env bash
# Solve each fixture with the given fzn-gecode; diff against macOS output.
set -u
fzn=$1
dir=$(dirname "$0")
status=0
for f in "$dir"/*.fzn; do
    name=$(basename "$f" .fzn)
    echo "== $name"
    if "$fzn" "$f" | diff --strip-trailing-cr "$dir/$name.expected" -; then
        echo "ok"
    else
        status=1
    fi
done
exit $status
