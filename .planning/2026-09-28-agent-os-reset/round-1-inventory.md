# DrewAI harness reset — v4.2.0

Ready for normal use: the reset is live on main, commit 4e0178e, with tag v4.2.0.
PR #31: https://github.com/Pu11en/ebi-agent-chat-relay/pull/31
Final restart: September 28, 2026, 12:46 CDT; Discord connected and registered
all 16 commands. No Claude review or paid model-generation tests were run.

This is the inventory of the audited Linux/DrewAI harness, including disabled
customizations—not every application on every computer or every other bot.
The first cleanup round is complete; it is not a claim that every historical
problem is fixed.

## What changed

- One short shared AGENTS.md rulebook; the global Claude import shim is archived.
  Claude 2.1.283 supports AGENTS directly through its built-in reader.
- Removed the PropertyStack/CraneSignal project instructions from global Claude
  settings and stopped inherited shared-memory loading.
- Empty optional global skill collection; optional plugin bundles disabled.
- Claude, Codex and GLM are the normal /switch choices; GLM uses Claude Code
  with isolated Z.ai credentials, not a separate DeepSeek harness.
- Model choices are interleaved so a large Claude catalog cannot hide Codex/GLM.
  GLM subscription metadata is cached; lookup failure has a short fallback list.
- Modern Codex transcript handoff reading fixed, retaining the older format too.
- Lounge rules reduced from 1,030 to 330 words; file-delivery instructions shortened.
  These are word counts, not measured billing or cache savings.
- Sixteen loose files moved to recovery, not deleted; no project folders moved.
  New working copies use the state directory outside the project list, and
  verified linked worktrees no longer clutter normal project discovery.
- Old personal automatic cogs disabled; only the manual-restart custom cog loads.
  Jester Voice code was not changed; its owner cleared the shared restart window.
- Main and v4.2.0 match; the development-worktree override is no longer active.
  The old main branch, other branches, worktrees, session history and auth survive.

## AIs and defaults

- Claude Code: 2.1.283; ordinary Claude route, existing authentication preserved.
- Codex: 0.157.1; native and Discord homes share behavioral settings.
- GLM: Claude Code against Z.ai Coding Plan; default glm-5.3, with discovered choices.
  The credential/model-list endpoint answered successfully; generated answers
  were not paid-tested.
- Normal bot default remains Claude/opus; existing per-thread selections remain.
- Native Codex default: gpt-5.6-sol, high reasoning; existing bot-wide Codex model
  override is gpt-5.5 and still takes precedence when no thread override exists.
- DSH/local support remains installed for compatibility with old sessions, but
  is not offered in normal switching; no destructive old-session migration.

## Active skills

Optional global skills: **0**.

Codex's six built-in skills remain vendor-provided, not added bundles:

```text
imagegen
openai-docs
plugin-creator
review-agent
skill-creator
skill-installer
```

These 16 project skills remain only for working on the Discord relay repository:

```text
add-cog
lockin-feature-workflow
openspec-apply-change
openspec-archive-change
openspec-explore
openspec-propose
openspec-sync-specs
openspec-update-change
parallel-feature-development
python-quality
release
security-audit
task-coordination-strategies
tdd
test-guide
verify
```

Claude sees the same project skill files through its existing links.
The project also retains its two older Claude command wrappers: new-cog and verify.
Other projects may have their own project-local skills; those were not erased.
Both Codex homes were checked through metadata-only skills/list: 16 repo skills,
six system skills, zero user/plugin skills and zero discovery errors.

## Active MCP and plugins

One MCP connection: **all-git v0.1.2**, with these four tools:

```text
search_repos
get_repo
get_catalog_status
update_catalog
```

Its read-only status check succeeded: 4,221 repositories cataloged.
No update_catalog operation was run for this release.

Claude's sole enabled plugin setting is its built-in **agents-md@builtin** reader.
There are no optional enabled plugin bundles in the verified Codex CLI setup.
Native CLI capabilities—terminal, file operations, search, web/image support,
planning and interactions—remain provider-managed; they are not extra MCP installs,
and Claude/Codex need not have identical native tools.

The former MCP entries context-awesome, context7, kie-ai, node_repl, wix and
cua_repl are absent from the active Codex configurations and recoverable in backup.

## Disabled plugin inventory

All 26 of these Codex plugin IDs are explicitly disabled, not uninstalled:

```text
app-69949aa62bf48191be5e57a01202beca@openai-curated-remote
astra-advisor@astra-advisor
better-harness@better-harness
channel-brains@channel-brains
codex-app-tools@openai-bundled
codex-security@openai-curated-remote
computer-use@openai-bundled
creative-production@openai-curated-remote
documents@openai-primary-runtime
github@openai-curated-remote
gomer@gomer-local
hyperframes@openai-curated-remote
openai-templates@openai-curated-remote
pdf@openai-primary-runtime
plugin-creator@openai-curated-remote
plugin-management@openai-curated-remote
portable-planner@portable-planner
presentations@openai-primary-runtime
product-design@openai-curated-remote
sites@openai-bundled
spreadsheets@openai-primary-runtime
template-creator@openai-primary-runtime
unified-computer-use@openai-bundled
vercel@openai-curated-remote
visualize@openai-bundled
wix@openai-curated-remote
```

Claude's **cowork-plugin-management@synced** is also disabled.
Plugin caches remain recoverable. No ECC, Happy, Ruler, Hindsight or replacement
agent framework was installed.

## Archived global skill inventory

All 64 previous standalone skill entries are archived, including linked and
nested entries; none is automatically offered as a global skill now:

```text
100m-leads, 100m-offers, allwork, archify, ask-matt, blue-ocean-strategy,
clone-site, crossing-the-chasm, diagnose, discord-computer-setup,
docs, docx, dom-clone, domain-modeling, first-audit, four-steps,
graphic-logo-design, grill-me, grilling, handoff, import-memory, influence,
landing-page-design, lean-startup,
linkedin-comment-drafter, linkedin-content-planner, linkedin-employee-advocacy,
linkedin-engager-analytics, linkedin-hook-extractor, linkedin-humanizer,
linkedin-interviewer, linkedin-post-writer, linkedin-profile-optimizer,
linkedin-reply-handler, linkedin-repurposer, linkedin-thread-monitor,
logo-designer, made-to-stick, mom-test, monetizing-innovation, money-models,
morning, no-ai-slop, obviously-awesome, one-question, pdf,
planning-with-files, pptx, prototype, redesign-existing-projects,
remix-site, repo-finder, research, shader-extract, skill-creator,
spin-selling, storybrand, the-humanizer, to-spec, to-tickets,
traction, wayfinder, web-shader-extractor, xlsx
```

The archived skill-creator is a separate copy from Codex's built-in skill-creator,
which remains active.

## Discord components and commands

Registered core components remain:

- ClaudeChatCog — messages and agent runs.
- SurfaceCommandsCog — the main command interface.
- TaskLoopCog — existing /gowork builds, not redesigned by this reset.
- CollisionWatchCog — detects overlapping work.
- SessionManageCog — sessions and history.
- ProjectLauncherCog — folders, projects and session launch.
- SkillCommandCog — the global skill command; its global collection is now empty.
- MyAISetupCog — read-only setup inventory.
- SchedulerCog — scheduling infrastructure; all eight stored jobs were disabled.
- ContextLinksCog — registered but no active configuration found.
- BackendCommandCog — AI/model selection.
- OllamaCommandCog — retained compatibility code; local-model commands are retired
  from the normal command surface.
- NotificationDispatchCog — stored notifications and delivery.

One personal custom cog: **restart.py**, reusing AutoUpgradeCog for /restart with
webhook triggers disabled.
The old alert_responder, docs_sync, job_failure_triage, reminder, thread_completion,
voice_recorder and watchdog custom cogs are no longer loaded; automatic webhook
upgrade behavior is off too.
This does not shut down the separately managed Jester Voice system.

All 16 registered Discord commands:

```text
/help       /stop       /sessions   /search
/usage      /skill      /gowork     /stopwork
/switch     /new        /settings   /session
/close      /cd         /cdnew      /restart
```

Server metadata visible to this bot: integrations named drewai, david and
I mac codex; incoming webhooks named crane and Captain Hook.
They were not changed, and their other computers/runtime configurations were
not audited. Guild member enumeration returned 403, so this is not a complete
census of every bot account.

## Automation and global configuration

- Full local permissions remain intentional: Codex approval_policy=never and
  sandbox_mode=danger-full-access; Claude defaultMode=bypassPermissions.
- Automatic shared memory and optional global hooks are off.
- Claude cloud-skill sync and bundled skills are disabled; doctor is explicitly off.
- Codex memory generation/use and default app connectors are disabled.
- Project facts belong in project notes, not the shared preference file.
- The extra instance APPEND_SYSTEM_PROMPT is empty; automatic AI thread naming is off.
- Normal selectable backends: claude,codex,glm.
- New worktree base: /home/drewp/.local/state/ccdb/worktrees.
- Custom-cog directory: /home/drewp/.local/state/ccdb/drewai-cogs.
- Local control API: 127.0.0.1:9876; existing owner/session controls preserved.
- Codex trusts the project root and ccdb state root; its Discord home has also
  recorded the EBI and Jester project roots automatically. Trust bookkeeping may
  differ between homes without different behavioral instructions.
- Codex retains CLAUDE.md as a fallback for untouched legacy projects; EBI itself
  and the global setup no longer require a CLAUDE.md file.
- Authentication files/keys were preserved; credential values are not printed here.
- Existing systemd timers remain: EBI health recovery (~2 minutes),
  codex-invited-admin (previously authorized one-account grant polling), and
  launchpadlib-cache-clean. No new scheduled optimizer or evaluator was installed.
- Repository workflows remain: CI, CodeQL, release, auto-approve, auto-version-bump,
  docs-sync, docs-sync-notify, docs-translate and cleanup-branches.
  Owner auto-merge/version-bump variables were not enabled; CodeRabbit was paused
  for this release PR. Existing daily CI/weekly scans and branch-cleanup schedules
  were not redesigned.

Complete current Claude global settings:

```json
{
  "permissions": {
    "defaultMode": "bypassPermissions",
    "allow": ["mcp__all-git__*"]
  },
  "skipDangerousModePermissionPrompt": true,
  "autoMemoryEnabled": false,
  "syncClaudeAiSkills": false,
  "disableBundledSkills": true,
  "skillOverrides": {"doctor": "off"},
  "enabledPlugins": {
    "agents-md@builtin": true,
    "cowork-plugin-management@synced": false
  },
  "pluginConfigs": {
    "agents-md@builtin": {
      "options": {"instructionFiles": "claude-md-and-agents-md"}
    }
  }
}
```

Codex's shared behavioral settings, in addition to the disabled plugin list above:

```toml
model = "gpt-5.6-sol"
model_reasoning_effort = "high"
approval_policy = "never"
sandbox_mode = "danger-full-access"
project_doc_fallback_filenames = ["CLAUDE.md"]

[memories]
generate_memories = false
use_memories = false

[apps._default]
enabled = false

[mcp_servers.all-git]
command = "uvx"
args = ["--from", "git+https://github.com/Pu11en/all-git@v0.1.2", "all-git-mcp"]
```

## Full global instructions

The exact active /home/drewp/AGENTS.md follows.
Codex homes and ~/.agents/AGENTS.md point to this one file; Claude/GLM read it
through Claude's native AGENTS support.

```markdown
# Drew's shared working preferences

This is the canonical rulebook for Claude Code, Codex and GLM via Claude Code.
Keep it short; project facts belong in that project's AGENTS.md, not here.

## Communication

- Use plain English, lead with the outcome, and keep ordinary replies under five
  sentences. Give full detail when Drew asks for it.
- Explain results in the chat itself; do not assume Drew has opened your files.
- Make the technical recommendation yourself. Ask one simple question only when
  a real missing choice blocks progress; use multiple choice when it helps.
- Do not end every update with a question or require Drew to manage your workflow.
- A requested handoff includes the full briefing and a short next-session prompt.

## Work and permissions

- Fast, correct and simple: use existing tools and the smallest maintainable change.
- For a change request, implement and run relevant cheap checks, then report the
  actual result. For advice or diagnosis, do not silently implement changes.
- Full local permissions are intentional. Do not repeatedly ask for routine tool,
  edit, test or local-commit approval within the requested task.
- Publishing is allowed when requested or part of the approved task; do not treat
  read-only advice as permission to push, deploy, delete data or spend money.
- Ask before new paid agent work, paid model tests or expanding the task.
- Preserve others' work and secrets. Use recoverable changes, never blind cleanup.
- Before a shared bot restart or shared-file change, check the lounge and active
  sessions through the bot API and coordinate; do not interrupt other work.
- Break large jobs into 15–30-minute checked outcomes and keep their short progress
  record in the project. Use /gowork or Swarm only when explicitly requested.
- Don't claim completion, testing, savings or deployment without evidence.

## Project organization and continuity

- Confirm the session's working directory. Keep code, reports, plans and generated
  files inside that project unless Drew explicitly chooses another destination.
- General Control Center chat may use /home/drewp/main-projects; create a named
  project folder before saving substantial new work there, not loose root files.
- Temporary worktrees belong under /home/drewp/.local/state/ccdb, not as sibling
  projects. Don't move or delete existing copies that another session may use.
- Save project decisions and unfinished work locally in the project, with a short
  pointer in its AGENTS.md when useful. Read only relevant notes, not all history.
- Personal preferences belong here. Do not put client/project facts in shared
  memory or copy provider-specific rulebooks. Preserve existing session history.

## Keep the setup lean

- No automatic global memory imports, self-improvement loops or new hooks.
- No optional global skills/plugins by default; choose additions deliberately and
  explain their purpose, cost and removal path before enabling them.
- Shared skills live once in ~/.agents/skills; project skills stay in the project.
- Keep provider credentials private and isolated; switching GLM must not redirect
  ordinary Claude or Codex sessions.
- The reset's archived settings and skills are under
  /home/drewp/.local/state/ccdb/harness-reset-20260928.bRR5G9; consult only on request.
```

## Checks, recovery and next round

- Local full run: 6,121 tests passed, with 18 warnings; the final shared-API
  integration then passed 135 focused tests. Lint, formatting and type checks pass.
- Protected PR checks and final-main CI/CodeQL pass.
- Live checks: 24/24 configuration/health assertions, Discord login and command
  registration, package 4.2.0, main source path, matching remote main/tag.
- No paid generated-answer tests, extra review agents, voice tests or token-cost
  benchmark were run. Existing async-mock warnings in the test suite remain.
- Recovery: /home/drewp/.local/state/ccdb/harness-reset-20260928.bRR5G9.
  It contains original settings, skills, memory, root files and old runtime
  pointers; credential-bearing backups remain private. No project/history/account
  data was deleted. One-off verification scripts live only in that recovery folder.

Remaining limits: full session-history review is not complete (339 metadata rows
and 24 transcript files were sampled); Hindsight is deferred; /gowork redesign,
Docker/WSL, Jester Voice and other computers remain separate work.
Four legacy projects still have differing AGENTS/CLAUDE rule pairs, and two are
CLAUDE-only; they were not blindly rewritten.
The existing moderate PyNaCl/libsodium dependency alert remains open, as does an
unrelated failed Dependabot update job; neither is presented as fixed.

Start a fresh project thread for the cleanest baseline; existing threads keep
their history. Use the bot normally for several days, then review a bounded sample
of real work in a fresh session in this repository before adding more components.
