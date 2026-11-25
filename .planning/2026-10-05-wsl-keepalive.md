# WSL keep-alive (2026-10-05)

Cause of EBI outages: WSL powered itself off when no terminal was attached
(journal: "The system will power off now!" at 15:08, bot down until 15:49).
Linger is on, but WSL still stops the distro without a wsl.exe client.
The existing `OpenFang-Autostart` task runs `wsl -d U` (no such distro) and fails.

Fix: Windows scheduled task `WSL-KeepAlive` (at logon, current user, no time limit,
restarts on failure) runs:
`conhost.exe --headless wsl.exe -d Ubuntu --exec sleep infinity`

Verify: `ps -eo pid,etime,args | grep '[s]leep infinity'`
Remove: PowerShell `Unregister-ScheduledTask WSL-KeepAlive -Confirm:$false`
Not covered: Windows restarts, sleep, `wsl --shutdown` (task re-runs at next logon).
