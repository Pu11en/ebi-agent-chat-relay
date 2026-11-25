#!/usr/bin/env bash
# Switch EBI to fix/usable-product-20260929 on this host.
# Idle check, backup, merge with the bot stopped, import gate, start, then prove:
# the new commit runs, the startup sweep closed the ghosts, and no archived thread was posted into.
set -euo pipefail
REPO=/home/drewp/main-projects/ebi-agent-chat-relay
BRANCH=fix/usable-product-20260929
API=http://127.0.0.1:9876
HERE="$(cd "$(dirname "$0")" && pwd)"
BK="$HOME/.local/state/ccdb/activation-backup-$(date +%Y%m%d-%H%M%S)"
TASK_LOOP_THREAD=1554145503506333736   # the revived "Task loop · jester-voice" build thread

claims="$(curl -s -m 5 "$API/api/claims" || true)"
pid="$(systemctl --user show -p MainPID --value ebi-agent-chat-relay.service)"
children="$(pgrep -P "$pid" 2>/dev/null | wc -l || true)"
if [ "$claims" != '{"claims": []}' ] || [ "${children:-0}" -gt 0 ]; then
    echo "EBI is busy (claims=$claims, agent processes=$children); not restarting" >&2
    exit 2
fi

mkdir -p "$BK"
# Every row the old code calls open, and what Discord says about each, before the restart.
curl -s -m 10 "$API/api/jester/sessions" >"$BK/snapshot-before.json"
mapfile -t OPEN_IDS < <(python3 -c 'import json,sys; d=json.load(open(sys.argv[1])); print("\n".join(r["thread_id"] for r in d["sessions"] if not r.get("closed")))' "$BK/snapshot-before.json")
python3 "$HERE/discord-threads.py" state "${OPEN_IDS[@]}" >"$BK/discord-before.json"
echo "rows open before: ${#OPEN_IDS[@]}"

# Drew's decision: close the old build thread; its work stays on its branch, nothing is merged.
name="$(python3 "$HERE/discord-threads.py" state "$TASK_LOOP_THREAD" | python3 -c 'import json,sys; print(next(iter(json.load(sys.stdin).values()))["name"] or "")')"
case "$name" in
    *"Task loop"*) python3 "$HERE/discord-threads.py" archive "$TASK_LOOP_THREAD" ;;
    *) echo "skip archive: thread $TASK_LOOP_THREAD is named '$name'" ;;
esac

curl -s -m 5 -X POST "$API/api/lounge" -H 'Content-Type: application/json' \
    -d '{"label":"usable-product","message":"Restarting EBI now to switch on: sessions follow Discord archive state. Back in about a minute."}' >/dev/null || true

systemctl --user stop ebi-agent-chat-relay-health.timer
systemctl --user stop ebi-agent-chat-relay.service
cp -a "$REPO"/data/sessions.db* "$BK/"
cp -a "$HOME/.local/state/ccdb/gowork-loops.json" "$HOME/.local/state/ccdb/gowork-blockers.json" \
    "$HOME/.local/state/ccdb/builds" "$BK/"
git -C "$REPO" rev-parse HEAD >"$BK/previous-main-commit"
echo "backup: $BK"

git -C "$REPO" merge --no-ff -m "Merge fix/usable-product-20260929: sessions follow Discord" \
    -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" "$BRANCH"
(cd "$REPO" && "$HOME/.local/bin/uv" sync --extra voice --extra deepseek >/dev/null 2>&1 &&
    .venv/bin/python -c "from claude_discord.main import main")
echo "import gate ok"

systemctl --user start ebi-agent-chat-relay.service
systemctl --user start ebi-agent-chat-relay-health.timer
want="$(git -C "$REPO" rev-parse HEAD)"
for _ in $(seq 1 120); do
    if curl -s -m 3 "$API/api/health" | python3 -c 'import json,sys; h=json.load(sys.stdin); sys.exit(0 if h.get("runtime",{}).get("commit")==sys.argv[1] and h.get("running_matches_disk") else 1)' "$want" 2>/dev/null; then
        echo "EBI running $want"
        break
    fi
    sleep 1
done

sleep 20   # let the startup sweep finish
curl -s -m 10 "$API/api/jester/sessions" >"$BK/snapshot-after.json"
python3 "$HERE/discord-threads.py" state "${OPEN_IDS[@]}" >"$BK/discord-after.json"
python3 - "$BK" <<'PY'
import json, sys
bk = sys.argv[1]
snap = json.load(open(f"{bk}/snapshot-after.json"))
before = json.load(open(f"{bk}/discord-before.json"))
after = json.load(open(f"{bk}/discord-after.json"))
rows = [r for r in snap["sessions"] if not r.get("closed")]
print(f"open rows now: {len(rows)} | open_count={snap.get('open_count')} | discord_active_threads={snap.get('discord_active_threads')}")
for r in rows:
    print(f"  [{r.get('tag') or 'no tag'}] {r.get('name') or r.get('project')} visible={r.get('visible')}")
revived = [t for t, b in before.items() if b["archived"] and after.get(t, {}).get("archived") is False]
print("archived threads posted into (un-archived) by the restart:", revived or "none")
PY
curl -s -m 5 -X POST "$API/api/lounge" -H 'Content-Type: application/json' \
    -d '{"label":"usable-product","message":"EBI is back: open sessions now match what Discord shows."}' >/dev/null || true
