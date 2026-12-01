#!/usr/bin/env bash
# Switch Jester to fix/usable-product-20260929: back up its state, merge, restart, wait for ready.
set -euo pipefail
REPO=/home/drewp/main-projects/jester-voice
BRANCH=fix/usable-product-20260929
BK="$HOME/.local/state/ccdb/activation-backup-$(date +%Y%m%d-%H%M%S)/jester"

if [ -n "$(git -C "$REPO" status --porcelain --untracked-files=no)" ]; then
    echo "jester-voice main checkout has tracked changes; not merging" >&2
    exit 1
fi
mkdir -p "$BK"
cp -a "$HOME"/.local/share/jester-voice/*.json "$BK/"
git -C "$REPO" rev-parse HEAD >"$BK/previous-main-commit"
echo "backup: $BK"

git -C "$REPO" merge --ff-only "$BRANCH" 2>/dev/null || git -C "$REPO" merge --no-ff --no-edit "$BRANCH"
since="$(date '+%Y-%m-%d %H:%M:%S')"
systemctl --user restart jester-voice.service

for _ in $(seq 1 90); do
    if journalctl --user -u jester-voice.service --since "$since" --no-pager 2>/dev/null |
        grep -q '\[jester\] ready'; then
        echo "Jester ready on $(git -C "$REPO" rev-parse --short HEAD)"
        exit 0
    fi
    sleep 1
done
echo "Jester did not report ready within 90 s; last log lines:" >&2
journalctl --user -u jester-voice.service --since "$since" -n 40 --no-pager >&2
exit 1
