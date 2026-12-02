# Retired skills (1 Dec 2026)

Moved out of `.agents/skills` so they no longer load or trigger. They overlapped the
shared `build-interview`, `long-loop` and the build-team API (`POST /api/loops`), and
their triggers collided. Restore one with
`git mv .agents/skills-retired/<name> .agents/skills/<name>`.
