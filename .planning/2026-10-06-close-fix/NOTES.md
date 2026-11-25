# Closed threads reopened themselves (2026-10-06)

Bug: closing a session renames the thread (drops the spoken tag), then archives it.
Discord echoes the rename as THREAD_UPDATE archived=false; ThreadFollowCog handled it
after the row was closed and reopened + unarchived the session. Every EBI close was undone
(log: "Closed session ... archived=True" then "brought back in Discord; session reopened").

Fix: commit eeee4fb (merged 70fdeaa). reopen_from_discord(changed_at=archive_timestamp)
ignores an unarchive whose archive state changed before closed_at.
Test: tests/test_thread_follow.py::test_ebi_s_own_close_is_not_undone_by_the_echo_of_its_rename
make verify: all pass except test_working_dir_defaults_to_the_checkout_the_cog_ships_in,
which only fails when run from a worktree (same without the change).

Rollout: restart-and-close.sh (systemd-run unit ebi-close-fix-restart) waits for idle,
restarts, closes the 6 idle threads, checks they stay closed; result in restart.log.
Also by design: no idle auto-close; Discord auto-archives after 7 days without messages.
Cleanup 2026-10-06 01:15: 6 EBI threads closed (stayed closed), 7 other-bot threads archived, this thread closed last.
