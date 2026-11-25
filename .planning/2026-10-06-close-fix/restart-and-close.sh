#!/bin/bash
# One-shot: wait for this thread's turn to end, restart EBI on the close fix,
# close the six idle threads, prove they stay closed, report in the thread.
set -u
REPO=/home/drewp/main-projects/ebi-agent-chat-relay
LOG=$REPO/.planning/2026-10-06-close-fix/restart.log
HERE_THREAD=1556770505971990698
THREADS="1556757699688013889 1556889855508750346 1556887775377358888 1554618657278001174 1554732553653461032 1554689142837870644"
H=(-H "Authorization: Bearer $CCDB_API_SECRET" -H "Content-Type: application/json")
say() { echo "[$(date '+%F %T')] $*" >> "$LOG"; }
lounge() { curl -s -m 5 -X POST "$CCDB_API_URL/api/lounge" "${H[@]}" \
    -d "{\"label\":\"thread cleanup\",\"thread_id\":\"$HERE_THREAD\",\"message\":\"$1\"}" >/dev/null; }

say "armed"; sleep 45
for _ in $(seq 1 40); do
    running=$(curl -s -m 5 "${H[@]}" "$CCDB_API_URL/api/jester/sessions" | python3 -c 'import json,sys
try: d=json.load(sys.stdin)
except Exception: print("?"); raise SystemExit
print(sum(1 for x in d["sessions"] if x.get("state")=="running"))' 2>/dev/null)
    say "in-flight sessions: $running"; [ "$running" = "0" ] && break; sleep 15
done
lounge "Restarting EBI now to switch on the fix that keeps closed threads closed. Back in about a minute."
want=$(git -C "$REPO" rev-parse HEAD)
systemctl --user restart ebi-agent-chat-relay.service; say "restart returned $?"
ok=0
for _ in $(seq 1 90); do
    if curl -s -m 3 "${H[@]}" "$CCDB_API_URL/api/health" | python3 -c 'import json,sys; h=json.load(sys.stdin); sys.exit(0 if h["runtime"]["commit"]==sys.argv[1] and h["running_matches_disk"] else 1)' "$want" 2>/dev/null; then ok=1; break; fi
    sleep 2
done
say "health on $want: $ok"; sleep 20   # let the startup sweep and thread re-joins settle
for t in $THREADS; do
    r=$(curl -s -m 20 -X POST "$CCDB_API_URL/api/threads/$t/close" "${H[@]}" -d '{"actor":"488763953397235712"}')
    say "close $t: $r"
done
sleep 30
summary=$(curl -s -m 10 "${H[@]}" "$CCDB_API_URL/api/sessions" | python3 -c 'import json,sys
want=set(sys.argv[1].split()); rows=json.load(sys.stdin)["sessions"]
still=[r for r in rows if str(r["thread_id"]) in want and not r["closed"]]
print(f"{len(want)-len(still)} of {len(want)} stayed closed" + ("" if not still else "; still open: " + ", ".join(str(r.get("voice_label")) for r in still)))' "$THREADS")
reopened=$(journalctl --user -u ebi-agent-chat-relay.service --since "-2min" --no-pager -o cat | grep -c 'brought back in Discord')
say "result: $summary; reopen events: $reopened"
msg="Restart done (running $(echo $want | cut -c1-7), health ok=$ok). Thread cleanup: $summary. Reopen events since: $reopened."
curl -s -m 10 -X POST "$CCDB_API_URL/api/notify" "${H[@]}" \
    -d "$(python3 -c 'import json,sys; print(json.dumps({"channel_id": int(sys.argv[1]), "message": sys.argv[2], "format": "text"}))' "$HERE_THREAD" "$msg")" >> "$LOG"
lounge "EBI back on the close fix. $summary."
say "done"
