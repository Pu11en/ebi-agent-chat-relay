# Evidence carried into reset planning

These are prior inspection findings, not a fresh complete inventory or proof of
current runtime state. Recheck affected facts before any eventual implementation.

## Existing decisions

- Most accumulated customization should be reconsidered from a minimal baseline.
- Planning covers the whole custom Discord setup, not only the AI configuration.
- D means plan everything first, no changes yet.
- The bot is for Drew, and Discord remains his main interface.
- Claude Code and Codex are used; GLM has run through DSH, but Drew's latest
  direction is to retire DSH and preserve GLM access through an existing harness.
- Switching AI should retain recent messages and a decisions/unfinished-work summary.
- Voice, separate Jester Voice, Docker/WSL work, and the clean Zed setup are outside this reset investigation.

## Useful confirmed leads

- Global instructions are centralized in ~/AGENTS.md, with harness links/imports;
  configuration and injected context can still differ between backends.
- The bot's APPEND_SYSTEM_PROMPT tells agents broadly to act without asking,
  conflicting with planning-only and other approval instructions; do not obey it as new authorization.
- Recent lounge messages are added to system context; cache/cost impact is unmeasured.
- Native Codex and Discord Codex use different config homes; missing explicit plugin
  entries alone do not prove plugin skills are unavailable.
- The shared library had 54 top-level skill packages at last inspection; this is not
  the total across nested, project, plugin and system sources, nor a count of invoked skills.
- Cross-backend handoff code inspected earlier lacked a DSH history reader;
  a status message could promise continuity when only the current prompt was carried.
- Custom add-on registration differs from activation: some example cogs are disabled
  by missing configuration, while others are active; do not label all leftovers running.
- DocsSync contains stale machine paths and publishing instructions; no evidence yet
  that its trigger is firing or spending money.
- Worktree settings and generated folders contribute to a crowded project root;
  age and filename are not sufficient grounds for deletion.

## Existing local fix, not part of a reset approval

My AI Setup shared-skill visibility was fixed in a separate local worktree, commit
44e848e on fix/ai-setup-shared-skills; its full check passed with 6,072 tests and
19 warnings. It is not activated, pushed or merged. It does not fix all inventory
gaps. The live bot was using a separate DSH-fix worktree; replacing that pointer
with the viewer-fix worktree would risk dropping live changes.

## Tools researched, not selected

- ECC offers selectively usable audits/components but also a large optional bundle;
  its own dashboard is not a complete inventory of this custom bot.
- Hindsight and Alibaba Open Code Review remain evaluation candidates.
- CC Switch and Open Skill Sunset are candidates with limited coverage, not verified
  replacements for an inventory spanning Discord and custom DSH behavior.
- No installation, paid stocktake, background agent, or live-model test is approved.

## Unanswered

- No saved memory carries forward automatically; individual exceptions remain undecided.
- Which components are actually used, and which are necessary dependencies?
- Which server-level configuration can be inspected with available read-only access?
- Which core rules and optional additions should remain after the reset?
- What recovery and anti-bloat controls are simplest and sufficient for Drew?

## Authority notes

General publishing preferences were recorded separately in agent-publishing-policy.md;
their reconciliation with global instructions is still unresolved configuration work.
This planning phase authorizes no publishing regardless of those general preferences.
User choices about the proposed design do not authorize implementation or spending.

## 2026-09-28 — cause investigation and existing-setup comparison

Drew approved keeping personal preferences shared and project facts with the project.
He delegated technical choices: recommend a proven approach instead of another menu
of unfamiliar tools. Desired operation is fast and full-permission; planning remains
non-operational. Research below used catalog discovery, primary docs and source reads;
no installations, subagents, model calls, runtime changes, or project-file moves.

### Confirmed local causes and limits

1. `~/AGENTS.md:19–22` explicitly directs every harness to save durable facts about
   Drew **or his work** in `~/.agents/memory`. That is a concrete route for project
   notes into global memory, despite a later sentence putting project notes in the
   project's AGENTS.md. The policy distinguishes instruction files but inadequately
   separates saved memory. We did not identify the historical writer of each note.
2. `~/.claude/projects/-home-drewp-main-projects/memory` is a symlink to that same
   global memory folder. This is one verified alias, not proof all Claude projects
   have such links. The PropertyStack website-style note is really stored there.
3. Different filenames do not currently mean independent global rulebooks:
   `~/.claude/CLAUDE.md` contains `@~/AGENTS.md`; Codex, Discord Codex and DSH
   AGENTS.md files link to the canonical file. In ccdb itself, AGENTS.md points to
   CLAUDE.md. Keep the shared-content property; naming alone is not the bug.
4. `.env` sets both CCDB_WORKING_DIR and WORKTREE_BASE_DIR to the main-projects
   parent. This is a default, not proof every thread runs there. The live-pointer
   worktree's ProjectLauncherCog._start_idle_thread persists the selected path,
   and _build_runner passes a stored override to the chosen backend.
5. In that worktree, ClaudeChatCog._try_folder_session returns false on ambiguous,
   failed, or unavailable natural-language folder resolution; its documented
   fallback is a general quick chat. This can lose requested folder specificity,
   but has NOT yet been tied to one of Drew's actual misplaced output files.
6. CodexRunner starts subprocesses with its configured cwd; ccdb's concurrency
   instructions warn that a shell `cd` is not a persistent thread-folder change.
   This is another path worth tracing, not a reproduced defect in itself.
7. A bounded metadata scan of immediate project folders found mixed instruction
   layouts: linked files, AGENTS.md only, CLAUDE.md only, and separate files in the
   same project. File existence is not proof of contradictory contents or loading;
   do not rewrite all these projects as one bulk action. Voice folders were pruned.

Source inspected for items 4–6: the worktree named by `~/.ccdb-dev-worktree`,
`/home/drewp/.local/state/ccdb/session-wt/fix-dsh-stop-continuity-20260927`, especially
`claude_discord/cogs/project_launcher.py:1450`, `cogs/claude_chat.py:1450`,
`cogs/claude_chat.py:895`, `cogs/_run_helper.py:580`,
`claude_discord/concurrency.py:44`, and `claude_code_core/codex_runner.py:430`.

### Official baseline, not a claim of one universal complete setup

- [AGENTS.md](https://agents.md/) is an open project-instruction format, suitable
  for one canonical project rulebook rather than manually divergent copies.
- [Official OpenAI documentation](https://developers.openai.com/codex/guides/agents-md)
  describes global guidance plus project-root-to-working-directory discovery;
  therefore correct session cwd matters independently of memory placement.
- [Anthropic memory documentation](https://code.claude.com/docs/en/memory) documents
  sharing AGENTS.md through an import, and newer Claude versions can read it
  directly under documented conditions. Do not assume the local version supports
  that path; the existing import is a supported compatibility mechanism. Normal
  auto memory is project-scoped; the local shared-folder alias changes that setup.
- [Anthropic best practices](https://code.claude.com/docs/en/best-practices) favors
  concise project-specific guidance and verification. Its permission recommendations
  are not identical to Drew's requested full-access preference; disclose that tradeoff.
- [OpenAI's prompt/skill guidance](https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra)
  advises narrow skill triggers, loading detail only when relevant, and removing
  stale or excessive procedural instructions. Model-specific guidance does not
  prove every model behaves identically with the same text.
- [Agent Skills specification](https://agentskills.io/specification) supplies a
  portable skill format, not guaranteed identical tool discovery across runtimes.

### Existing repositories evaluated

- [steipete/agent-scripts](https://github.com/steipete/agent-scripts): best reference
  here for a real operator's shared instruction source, reusable skills and small
  helpers. MIT; GitHub API reported active, last push 2026-09-27. Recommend reusing
  the shared-source organization, not copying Peter's personal accounts, Mac paths,
  model routing, permission rules, or entire skill library. Its README contains
  version-specific Claude discovery claims; official current docs take precedence.
- [Ruler](https://github.com/intellectronica/ruler): existing instruction/MCP/skill
  distribution utility; MIT, active, last push 2026-09-23. Useful if generating
  native configs is demonstrably simpler than the existing links. Not recommended
  as an automatic new dependency yet: defaults enable many agents, skills support
  is labeled experimental, and DSH parity is unverified. It does not fix Discord
  session paths or unify model conversation histories.
- [ECC](https://github.com/affaan-m/ECC): MIT, active, last push 2026-09-28. Keep as
  a source of selected workflows, not the default full install. Its
  [minimal manifest](https://github.com/affaan-m/ECC/blob/main/manifests/install-profiles.json)
  excludes hook runtime but still selects rules, agents, commands, platform configs
  and workflow-quality modules; “minimal” does not mean one tiny shared rulebook.
  DSH integration and consistent behavior remain unverified.
- [agents-best-practices](https://github.com/DenisSergeevitch/agents-best-practices):
  all-git discovery; provider-neutral design/audit reference, not a ready Discord
  replacement. Its approval-heavy operating examples conflict with Drew's requested
  style, so do not import its policy wholesale or auto-install its broad trigger.
- [ChernyCode](https://github.com/meleantonio/ChernyCode): all-git discovery; a
  community interpretation of Boris Cherny's tips, NOT Anthropic's official setup.
  Its README targets Claude/Cursor and separate native files. GitHub API returned
  no detected license; copying needs a license check. Not the preferred baseline.

All-git search terms included shared AGENTS.md/project memory, minimal starter
setups, Ruler and Boris Cherny. `get_repo` found agents-best-practices and ChernyCode;
steipete/agent-scripts and the renamed ECC key were not present under those exact
names, so primary repositories were checked directly. Catalog popularity and
descriptions were discovery clues, not proof of suitability. No coverage percentage
or performance advantage has been measured.

### Engineering recommendation for the proposed reset

Use the existing CLIs with one concise canonical shared rulebook and one project
rulebook per project, using standard AGENTS.md and supported native pointers.
Borrow agent-scripts' shared-source arrangement, not its personal setup wholesale.
Reuse a small named selection of existing workflow skills only where needed;
neither a new harness framework nor a bulk ECC/Ruler install is justified yet.
Keep personal preferences global and project memory/decisions with the project;
verify every backend reads that project's notes on resume and model switch.
Discord's thread record must retain the correct project and working copy across
turns; a memory plugin cannot repair that routing. Native settings formats and
provider features will still differ: consistent user-visible behavior is the goal,
not a false promise of byte-identical configs or identical model reasoning.

Full permissions is Drew's desired future policy. Keep correctness checks for
folder selection, tests and recovery separate from permission prompts; full access
does not itself ensure correct destinations, and cannot guarantee no cross-project
writes. Propose backups/recoverable migration when implementation is requested.
No hidden hooks, automated installers, Hindsight ingestion, or bulk reorganization.

Next bounded read-only work: trace one real existing folder/output mismatch and
then specify checks for fresh session, resumed session and switched model, plus
project-local memory and no sibling-project output. This investigation has not
completed the whole reset inventory or produced a tested drop-in replacement.

## 2026-09-28 — zero-carryover clarification and Hindsight assessment

### User decision

The proposed setup starts empty. No existing rules, tools, skills, plugins, hooks,
MCP connections or memories are inherited by default; each addition/carryover must
be explained and discussed individually. This is not authority to delete old data
or rewrite the working installation. Drew prefers no CLAUDE.md if technically
possible and specifically requests considering Hindsight for memory again.

### Native AGENTS.md feasibility

The configured CCDB_CLAUDE_COMMAND is `/home/drewp/.local/bin/claude`; its read-only
`--version` check returned `2.1.283 (Claude Code)`. No model session was run.
[Anthropic's current documentation](https://code.claude.com/docs/en/memory#agentsmd)
places native AGENTS.md support at 2.1.277 onward, subject to plugin/settings and
file-precedence conditions. Thus a CLAUDE.md-free target is feasible on the installed
version, not yet verified in a live session. The global import is not an unavoidable
requirement. Existing ccdb AGENTS.md is a symlink to CLAUDE.md: blindly deleting the
target would break it; any later migration must create the intended canonical file
and review its content first. No link or instruction file was changed.

[Official OpenAI documentation](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
confirms native global and project AGENTS.md discovery for Codex. DSH loading and
cross-harness parity still need local verification; filename convergence alone is
not proof that identical instructions reach all three backends.

### Hindsight: plausible component, significant defaults to review

[Current Coding Agents integration](https://hindsight.vectorize.io/sdks/integrations/coding-agents)
documents Claude, Codex and DeepSeek Harness support with shared per-repository
banks. DSH uses a Cordis plugin resolved by session workspace; compatibility with
ccdb's SDK launch path is not tested. Defaults include historical ingestion,
git seeding, headless codebase surveys, session retention and automatic updates.
`retainSessions=false` stops both ongoing transcript retention and historical
conversation import, so merely omitting an import flag is not a clean-start guarantee.
Do not run the installer or its survey, assume its Claude-only budget caps apply to
other providers, or adopt these defaults without discussing the behavior.

[Hindsight's MCP API](https://hindsight.vectorize.io/developer/mcp-server) also offers
a direct endpoint per bank, separate from its automatic coding plugin. That is a
candidate for a narrower empty-bank evaluation without native hooks or history
backfill. The service stores project-scoped memory in a database; this is logical
separation, not a promise of a Markdown folder in each project. Project instructions
and files still remain in their repositories. Do not mistake bank routing for an
authorization boundary if a client has broader server access.

[The project README](https://github.com/vectorize-io/hindsight) explains retain,
recall and reflect: extraction uses an LLM, and hosting requires a service/storage.
Model usage, latency and upkeep are real tradeoffs; costs are unmeasured here and
none are approved. Memory retrieval is not model retraining or an automatic fix
for incorrect Discord working folders. Instruction policy remains in AGENTS.md.

Recommendation pending discussion: evaluate Hindsight as one separately named
component using a fresh, single-project bank with no old-memory/transcript imports
or automatic surveys; compare useful recall, irrelevant recall, model-switch access
and service overhead before proposing wider adoption. Do not pick cloud/local hosting
or a paid extraction model without making those consequences explicit.

## 2026-09-28 — inexpensive history audit and GLM without DSH

Latest user requirement supersedes the earlier DSH keep instruction: retire the
harness, not merely its DeepSeek model option. This is planning direction only.
User wants complete /switch visibility and reliable tracking of this large reset.

### History reconnaissance, not a completed failure audit

Read-only filename enumeration found:

- ~/.claude/projects: 1,487 JSONL files, including 239 under /subagents/ and
  1,248 other candidates; not 1,487 unique top-level sessions.
- ~/.codex/sessions: 31 JSONL rollout candidates.
- ~/.codex-ccdb/sessions: 224 JSONL rollout candidates.
- ~/.dsh/sessions: 1,676 session.jsonl.zstd files, requiring a compatible reader.
- No JSONL files found at the two queried Codex archived_sessions paths; this
  does not prove that there is no archived history elsewhere.

Counts are point-in-time path counts, not deduplicated sessions or audit coverage.
No conversations were bulk read or uploaded, no DSH records decompressed, and no
claim of exact historical failures follows from this inventory. The bot database,
thread mapping, dates, partial records, other homes and archived stores still need
coverage verification. Metadata can include excluded projects; parked voice content
is not permission to investigate it. Deleted or never-recorded history is unavailable.

Recommended audit: enumerate all available in-scope records, then deterministic
local batches for structured errors/retries and user-correction clues, followed by
bounded review of candidates plus unflagged samples across time/projects/harnesses.
Group repeated symptoms without treating repeats as independent confirmed bugs;
expected failing tests and recovered tool errors are not automatically bot failures.
Use event IDs/timestamps/paths as evidence, corroborate causes in code/logs, and mark
fixed-in-later-version incidents separately. Keyword scans miss semantic failures.
Local filtering adds no model API calls; AI interpretation still consumes context,
and no separate spending allowance or semantic batch processing is approved.

All-git discovery returned [ctx](https://github.com/ctxrs/ctx), whose primary README
describes local history search and event/session retrieval for auditing. It is a
candidate to inspect before creating another scanner, not selected or installed;
DSH compressed-format support and custom CODEX_HOME coverage remain unverified.
Hindsight is not required for this audit, and auditing history does not authorize
retaining old transcripts in the proposed new memory system.

### Documented GLM routes; neither tested on Drew's account

[Z.ai's integration list](https://docs.z.ai/devpack/tool/others) explicitly lists
Claude Code and Codex as supported Coding Plan tools and distinguishes subscription
endpoints from general API configuration. [Claude Code instructions](https://docs.z.ai/devpack/tool/claude)
use the Anthropic-compatible endpoint https://api.z.ai/api/anthropic.
[Codex instructions](https://docs.z.ai/devpack/tool/codex) use the Responses endpoint
https://api.z.ai/api/v1, a custom provider and a model metadata catalog. Codex support
is documented, not ruled out by older assumptions about Chat Completions-only GLM.
[OpenAI provider docs](https://learn.chatgpt.com/docs/config-file/config-advanced)
independently document custom providers and authentication configuration.

[ZCode](https://zcode.z.ai/en) is an alternative agent product, not required for those
two integrations. Recommendation: retain the existing Claude/Codex harnesses and
evaluate one named GLM connection, not a third harness or two redundant GLM setups.
Select the exact existing harness after checking integration burden and continuity.
Drew's exact subscription issuer/tier/key and remaining quota are not verified.
[Plan policy](https://docs.z.ai/devpack/usage-policy) restricts subscription benefits
to the subscriber and supported tools; no inference that arbitrary API tasks use
subscription quota. No remote setup script, install, credential change or live call.

### Concrete /switch source finding — S01

Source inspected in the live-pointer worktree at
~/.local/state/ccdb/session-wt/fix-dsh-stop-continuity-20260927:

- claude_discord/cogs/backend_command.py:274–335 combines claude/codex/local/dsh
  catalogs, puts the current backend first, and returns immediately at 25 choices.
- This confirms that a large catalog can hide later backend/model entries from
  the unfiltered list; it does not prove which choices Drew saw in a past incident.
- Typing a model/backend or selecting the optional backend filters the list, but
  that requires knowledge Drew explicitly does not want to need.
- The command body at :349 stores backend and model; no separate GLM connection
  appears among the backend IDs. runner.py:347 uses process environment plus one
  CCDB_CLI_ENV_FILE overlay, not a per-thread provider selection in this path.

S01 status: source-confirmed discoverability limitation, runtime reproduction and
fix pending; relates to R05. Proposed check: a catalog larger than 25 entries must
still expose each configured provider via a visible browse/filter mechanism.
Proposed GLM integration must isolate provider credentials/endpoints per session,
preserve other threads, and show the actual provider/model; editing global Claude
settings with the vendor setup script would not satisfy that requirement.

## 2026-09-28 — batch 01: first pass across all four audit tracks

Drew answered 'all', so all four tracks remain in scope. This is a bounded
read-only first pass, NOT a completed all-history audit or authority to fix things.
Used local SQLite in mode=ro, local JSONL readers, zstd streaming, service journals,
existing source and configuration, plus local bot GET endpoints. No new service,
agent, install, hook, model call, restart, login action or code change.

### Coverage and limits

- data/sessions.db contained 339 thread records with 333 distinct session ID
  strings: 250 Claude, 75 Codex, 8 DSH and 6 unknown-backend records.
  Creation dates ranged from 2026-09-07 onward. A row's latest session ID does
  not account for every earlier session used by the same thread.
- /api/sessions returned 20 records with 2 running; its source documents default
  20, maximum 100. This API response is not a full history inventory.
- Non-voice/Jester row-to-file lookup: Claude 249 matched/1 unmatched; Codex
  57 matched/14 unmatched across native and Discord CODEX_HOME stores.
  Unmatched means absent from searched locations, not proven deletion.
- All 8 saved DSH IDs use ccdb-<32 hex> identifiers. The initial UUID-filename
  matcher therefore matched none; this is a scanner limitation, NOT evidence
  that 8 transcripts were lost. DSH source at dsh_backend.py:457–477 generates
  these IDs and keeps their runtime ownership in _LIVE_SESSIONS in memory.
  A stored ID from an earlier process becomes a new session in that path;
  durable history mapping and restart continuity need separate investigation.
- Scanned 24 recent matched, non-voice/Jester records (12 Claude and 12 Codex):
  6,313 JSONL lines / 29,814,582 bytes, no cap reached and no JSON parse errors
  reported. This is a recency-biased diagnostic sample, not all sessions or a
  representative estimate of failure frequency; one Codex file was still active.
- The first scanner extracted Claude text but expected legacy Codex event_msg
  user messages; current files contained response_item messages instead. No
  keyword candidates from that scan is NOT evidence of no user complaints.
  This limitation led to the concrete S02 reproduction below. Future batches
  must handle both message forms and deduplicate them before interpreting rates.
- A bounded 2,501-line DSH schema sample confirmed compressed JSONL event types
  user/message, assistant/message and tool/result; this was not a DSH failure scan.
- Journal scan requested the last 5,000 entries within seven days; returned data
  spanned about 2026-09-27 16:51 to 2026-09-28 14:32 UTC, not seven full days.
  First filter examined 4,082 non-voice-tagged lines. Keyword-only filtering cannot
  guarantee excluded projects are absent; a mapped handoff incident belonged to a
  parked voice workspace, so no further project/transcript investigation was made.

### E01 — historical Codex login failures, observed; cause not fully traced

The shared bot journal records four Codex CLI exits with status 1 and
refresh_token_invalidated / HTTP 401 at 2026-09-28 03:10:13, 03:11:54, 03:12:13
and 03:12:22 UTC (September 27 evening locally). These are four error events,
not necessarily four independent sessions or a currently broken login.
Do not reauthenticate, inspect token values or restart anything during this audit.
Generic journal '429' matching was discarded: identifiers can contain those digits;
the earlier 199 pattern matches are NOT 199 confirmed rate-limit failures.

The 12 Claude files contained 16 structured tool-error results, 8 matching missing
file wording and 8 other errors. Recovery and expected failures were not reviewed,
so these are candidates, not 16 defects. Two Codex turn_aborted events likewise
may represent normal user stops. Example evidence: Claude session
04ccfe1a-9695-4e59-b61a-6b290d83a229 line 31; 764cdca2-430b-41de-8654-1d3c2cf52780
line 130; 2ea93dc6-d1bc-4be4-b489-d58497e297f8 lines 33 and 41.

Next bounded check: review recovered versus unresolved tool failures in one
non-excluded project and correlate user-visible outcomes. Auth recovery policy is
not decided by an unanswered progress question. R06; status: observed/candidates.

### F01 — stale folders in closed history, not proof of active misrouting

All 339 records had a nonempty working_dir; 79 used the main-projects parent,
which is legitimate for some general sessions. Ninety directory paths no longer
existed. Excluding voice/Jester left 88: all were marked closed, including 69
under the gowork directory and 19 elsewhere. This may reflect normal worktree
cleanup, not 88 broken active sessions or lost project files.

Example latest closed record: thread 1553903102749573150 points to
/home/drewp/.local/state/ccdb/gowork/drews audit-first-audit-skill-20260927-174959.
No reopening, directory recreation or file relocation was attempted.
ensure_working_dir() in claude_code_core/session_repo.py:170 preserves the stored
directory string; its name does not mean it checks filesystem existence.
The full reopening path still needs tracing before asserting its behavior.
R03; status: confirmed stale metadata, user-reported wrong-save root cause open.
Next check: read-only trace of one closed non-voice record's reopen path, then one
actual reported misplaced output. Future acceptance: never silently redirect a
reopened or switched thread to a sibling/parent project when its old copy is gone.

### S02 — reproduced Codex handoff format mismatch (highest-confidence fix candidate)

Rechecked ~/.ccdb-dev-worktree: it still selects
/home/drewp/.local/state/ccdb/session-wt/fix-dsh-stop-continuity-20260927.
Its claude_discord/cross_backend_handoff.py:_read_codex reads ONLY event_msg
user_message/agent_message records. Two real, non-voice saved Codex files instead
store conversation text as response_item/message records:

- ~/.codex-ccdb/sessions/2026/09/20/rollout-2026-09-20T21-06-04-01a0c1b6-992a-7ea3-b659-ad6a8a656bff.jsonl:
  21 user records and 73 assistant records; ordinary user text at line 7,
  first assistant message at line 24. Some user records are instruction envelopes
  and must not be copied blindly into a handoff.
- ~/.codex-ccdb/sessions/2026/09/20/rollout-2026-09-20T23-42-16-01a0c245-9a92-7a22-8cd8-79ceff231239.jsonl:
  2 user records and 3 assistant records; ordinary user text at line 9,
  first assistant message at line 14.

Loaded that exact source module in a disposable local Python process with bytecode
writes disabled and called ConversationHistoryReader()._read_codex(path): it
returned [] for BOTH files. No CLI/model/session was started. This reproduces a
real reader defect on real files; it is not an end-to-end Discord switch test.
claude_chat.py:2131–2140 returns the current prompt without transcript when this
reader returns empty. Thus switching away from such Codex sessions loses their
chat history through this handoff path. Files themselves remain intact.

tests/test_cross_backend_handoff.py:60 covers only legacy event_msg conversation
records (its response_item example is a developer message), explaining why that
test does not catch the real format mismatch. Fix proposal only: support current
and legacy formats, filter instruction envelopes/nonvisible content, deduplicate
messages, and prove a nonempty user/final-answer handoff with an anonymized fixture.
R05; status: source + local reader reproduction confirmed, not fixed.

Related S03: the same reader has no DSH branch, and its strict UUID-like ID
validation also rejects the synthetic ccdb-* IDs. DSH retirement does not by itself
preserve existing thread context. Plan a recoverable handoff/migration before
removal; do not silently drop old conversations. No DSH migration executed.

### A01 — stale project automation and differing config sources

Both main and the live worktree's .claude/settings.json declare UserPromptSubmit
and PostToolUse hooks referencing /home/ebi/claude-code-discord-bridge, which does
not exist on this machine. One suppresses git-config errors; the other changes
to that path before formatting Python. They cannot perform that intended action
at the missing path. Their presence conflicts with the broad global statement
that no harness has automatic hooks; config presence alone is not proof they fired.
R01/R02/R08; status: confirmed stale config, runtime hook invocation unverified.
Next check: inventory active hook sources and propose removal versus one shared
verification action; no setting was edited or hook executed.

Native ~/.codex/config.toml has 145 project entries, 17 plugin entries (including
disabled/unspecified ones), and 7 MCP entries; Discord ~/.codex-ccdb/config.toml
has 10 project entries and no explicit plugin/MCP sections. This demonstrates
different config sources, NOT that Discord lacks all plugins/tools: global,
bundled and discovered sources still apply. Every enabled/used status needs evidence.
/api/tasks returned 10 saved jobs, all disabled at inspection. They are not 10
currently running automations. Excluded project job names/content are not audited.
No deletion or enable/disable recommendation follows merely from an entry existing.

### Batch identity, so the next session does not redo these reads

Claude session IDs: 3368c620-e857-4eb0-b881-026d5a53f943,
04ccfe1a-9695-4e59-b61a-6b290d83a229, 764cdca2-430b-41de-8654-1d3c2cf52780,
a0035cfb-0478-4042-ad68-513272fc979e, 2ea93dc6-d1bc-4be4-b489-d58497e297f8,
dc25c3b2-d694-4d84-949a-fb6473b10e14, 35005052-60ca-4c41-b6be-750168444769,
7b67ec53-d99e-4068-acfc-ad78af00fd77, 93469ca4-9b22-42ef-a88c-65310e25e615,
d4d74baf-f392-4901-b07d-37226300232d, ac472732-4ed0-49ad-8578-0dd42b866939,
15e8c3f9-7da6-49d8-814b-2a211ac16000.

Codex session IDs: 01a0e5ff-6bfe-7263-9680-4af9f23adffd,
01a0de4f-4478-7891-b777-1c132747b957, 01a0c597-75f4-7b33-9137-d0e3d17d1771,
01a0c2dd-3d21-7aa1-a480-5ee748a95b8c, 01a0c2cf-c2b3-7820-9713-4f0839156a0c,
01a0c2b3-09ab-7731-8d71-c09f26daf865, 01a0c2ae-f41f-72b1-a78e-506a19856e06,
01a0c293-7d54-7f10-82f4-e41d2ea5710f, 01a0c293-4c0e-7903-8847-677b56c1f7e1,
01a0c270-b7b7-7ef0-a05b-b0f79b65aadf, 01a0c1b6-992a-7ea3-b659-ad6a8a656bff,
01a0c245-9a92-7a22-8cd8-79ceff231239.

Do not treat these 24 as fully reviewed conversations: deterministic event scan
completed, semantic review and recovery assessment pending. The sampled active
Codex rollout changed during this turn, so future incremental work needs offsets.

### Diagnostic limitations encountered

- Swarm wrapper exists but /home/drewp/swarm/swarm.py does not; no inbox could be
  consumed. Did not install or repair Swarm.
- Initial guesses claude_discord/config.py and data_layout.py did not exist;
  source search found deployment.py and the default data/sessions.db instead.
- First database file enumeration respected ignore rules and missed data/*.db;
  targeted rg --files -uuu data resolved it. No files were created to compensate.

## 2026-09-28 — refocus: token overhead, clean folders, original Ebi comparison

Drew explicitly prioritizes wasted tokens/context, useful coding behavior, a coherent
minimal setup and the cluttered project root. Control Center general chats may use
the parent main-projects folder; project-bound work should keep outputs with its
project. He has not noticed the S02 switching defect himself and does not want to
plan every small bug; ordinary verified local fixes can be handled separately.
/gowork overhaul belongs to another session. No code fix or cleanup occurred here.

### P01 — one loose file's creation traced, not merely inferred from its name

Immediate root inventory: 109 directories, 18 regular files and 3 symlinks, including
hidden entries. These are filesystem counts, not counts of real projects or junk.
Loose files include reports, preview scripts and logs. Do not remove or move any
on the basis of this classification alone; links/working copies may still be needed.

Claude session 64db13e4-2618-46cb-939c-2e56860dcbbf at
~/.claude/projects/-home-drewp-main-projects/64db13e4-2618-46cb-939c-2e56860dcbbf.jsonl
line 137 records a Bash write at 2026-09-20T07:15:07.129Z:
`cat > /home/drewp/main-projects/command-foundation-report.md <<'MD'`.
The event's cwd is inside ebi-agent-chat-relay/.worktrees/wt-1551128712249090118;
line 138 is a non-error result, and the file's modification time agrees.
The original request at line 3 names project/worktree instructions and a separate
result JSON location but does not name this loose Markdown report.

This proves that at least one agent explicitly saved outside its current project;
it does not prove Discord bound its folder incorrectly or explain every loose file.
The trace looked only at creation evidence, not /gowork or feature-workflow internals.
Initial broad command matching also hit this audit's own read-only commands and an
older inventory command; those false positives were discarded after checking the
specific write and result. Other two sampled target filenames remain unattributed.

### T01 — the bot is a separate instruction/configuration layer

Live _run_helper.py:_build_system_context adds lounge rules plus the latest 10
messages, concurrency/worktree directions, file-delivery/card instructions, project
catalog/session-close hints and sometimes compaction guidance. _merge_system_context
combines this with APPEND_SYSTEM_PROMPT. CodexRunner._build_args passes the combined
text as developer_instructions (:625–627); Claude receives its appended system prompt.
This is in addition to native/shared/project instructions, not merely Discord UI.

Measured static _LOUNGE_INVITE literal in live lounge.py: 1,005 whitespace-delimited
words / 6,186 characters before its latest messages. ~/AGENTS.md is 1,870 words;
this project's CLAUDE.md is 3,806. These are words, not token/billing measurements,
and project instructions differ across projects. Prompt caching effects remain
unmeasured; changing lounge text does not prove that every input token is uncached.

First assistant usage snapshots in three existing Claude transcripts show separate
input/cache-create/cache-read values: 2/24,053/17,708; 2/24,497/17,708; and
2/26,034/9,807. These initial snapshots are not finalized turn billing, do not isolate
system text from tools/history/user input, and are NOT a measured wasted-token or
blank-start baseline. The earlier ~10–12k estimate must not be treated as measured.
An older root file harness-tool-token-audit.md contains prior DSH-heavy research;
reuse its questions, not its unverified current-state or billing claims.

Recommendation: inventory the actual instruction/tool surfaces per selected AI,
then remove duplicated/unneeded instructions with task-quality checks. Code line
count is not prompt token usage; optional unexecuted code is not automatically
runtime overhead. Keep folder/session/model routing in the bot, shared behavior
in one short owned rule set, project facts with projects, and tools only when useful.

### U01 — upstream reference pinned, inherited behavior separated from our additions

Original reference: [ebibibi/ebi-agent-chat-relay](https://github.com/ebibibi/ebi-agent-chat-relay).
Read-only GitHub REST metadata shows Drew's Pu11en repository is now standalone
(fork=false, no parent); local history includes 'make repository fully standalone'.
No upstream remote is configured locally. Did not fetch, merge or alter git refs.

Upstream main pinned to dcb39e122200117b4e7423fd284640787ffd1387, dated
2026-09-28T02:31:29Z. GitHub latest release endpoint returned v4.2.0 while this
main commit's pyproject.toml says 4.2.2; do not conflate main with latest release.
Local main had advanced to 2d53b7b due to other work; this audit did not make those
commits. Runtime comparison used the unchanged dev-pointer worktree, not local main.

Compared seven targeted raw files against that runtime copy in memory:

- [lounge.py](https://github.com/ebibibi/ebi-agent-chat-relay/blob/dcb39e122200117b4e7423fd284640787ffd1387/claude_discord/lounge.py):
  upstream already has 967 words of lounge rules; live copy has 1,005. Most of this
  block is inherited, not solely Drew's customization.
- [concurrency.py](https://github.com/ebibibi/ebi-agent-chat-relay/blob/dcb39e122200117b4e7423fd284640787ffd1387/claude_discord/concurrency.py):
  upstream includes sibling ../wt- worktree instructions; our live version changes
  this toward project-local .worktrees and forbids loose sibling wt-* directories.
  A blind upstream reset could undo that local improvement.
- _run_helper.py: upstream 585 lines versus live 977; differing lines are not all
  necessarily unnecessary and no complete semantic diff was performed yet.
- folder_search.py: absent at that upstream path (HTTP 404), present locally.
  Our helper scans two directory levels and skips hidden/common build folders;
  not every offered folder is necessarily a distinct user project. Other catalog
  paths and actual UI usage need tracing before declaring the whole picker defective.
- cross_backend_handoff.py: byte-identical upstream/live; S02's reader defect is
  inherited too. Upstream replacement alone does not fix this demonstrated case.
- [.claude/settings.json](https://github.com/ebibibi/ebi-agent-chat-relay/blob/dcb39e122200117b4e7423fd284640787ffd1387/.claude/settings.json):
  byte-identical, including the absent /home/ebi/claude-code-discord-bridge path.
  A01's stale personal hook paths are inherited, not evidence Drew added those hooks.
- pyproject.toml differs (upstream main 4.2.2 versus local 4.1.0); no upgrade proposed
  solely from the version number and no dependencies installed.

Engineering direction: use the original framework's documented mechanisms and
extension boundaries, preserve valuable tested local corrections, and select a small
explicit instance setup. Do not promise a perfect upstream, assume copying everything
reduces bloat, or replace a functioning bot with a new framework to simplify appearances.
Acceptance must cover correct project destinations, useful task completion, rework,
observed context/usage and regressions, not just shorter files.

Planning-note update initially failed because a combined patch had a mismatched
findings-file anchor; verification showed the plan was unchanged and smaller exact
patches were applied. No source file or live configuration was involved.

### P02 — working-copy and alias ownership is missing from folder discovery

Read-only root classification (130 entries, including hidden entries) found:
18 loose regular files, 9 hidden/support-or-unknown entries, 31 other directory
candidates, 56 git-checkout candidates, 3 symlink aliases, 9 linked git worktrees,
and 4 excluded metadata-only entries. These are filesystem categories, not a
keep/delete verdict or a count of Drew's real projects. No session reference does
not mean unused; the saved Discord rows do not cover all historical activity.

The nine linked worktrees were verified with git rev-parse --git-common-dir and
--git-dir, without changing files or refs:

- codex-admin-runtime belongs to codex-machine-control-center.
- ideal-living-google-logo, ideal-living-remove-coverage and
  ideal-living-site-integration belong to ideal living/website-repo.
- lockin-codex-native-harness-plan, lockin-concurrency-review,
  lockin-workflow-runtime and wt-task-loop belong to ebi-agent-chat-relay.
- wt-1546735219921522818 belongs to blotato-automations.

The three aliases are cinco-h-ranch -> cinco-vid, Lockin AI ->
ebi-agent-chat-relay, and upwork -> jobs/upwork. An alias can be useful; multiple
checkouts can be active runtimes. Neither is a deletion recommendation.

Live source has two different discovery paths: project_launcher.py:1543–1570
uses folder_search.scan_project_folders for /cd and /cdnew (two levels, 400-folder
cap, then recents/favorites and a 25-choice ranking); project_catalog.py:470–618
discovers one level for the project picker. Both skip hidden/common build folders,
but neither classifies repository identity, worktrees, or aliases at discovery.
The picker can additionally hide entries via user metadata; actual Discord menus
were not opened or changed during this inspection. Different scan purposes are
not themselves bugs, but currently offer no common concept of a real project.

Recommendation: one canonical project identity used by both routes, with working
copies grouped under their project and aliases resolving to it; retain explicit
folder selection and legitimate non-git projects. This is a proposed simplification,
not implemented, and does not require moving or deleting existing working copies.

### T02 — saved startup records show actual instruction surfaces, without new model calls

Bounded inspection of the first 25 records in the earlier cleanup-planning session:
~/.claude/projects/-home-drewp-main-projects-ebi-agent-chat-relay/
b1d0addf-2511-4755-9efb-78960679d4bf.jsonl. Record 3 confirms the cwd is the bot
project, not a background worker or excluded voice project. Inspected attachment
metadata/counts and instruction paths; did not print raw prompts or credentials.

- Record 8 skill_listing: 88 unique available skill names; its description listing
  is 4,300 whitespace-delimited words / 29,998 characters. Namespace counts are
  77 unprefixed, 2 cowork-plugin-management and 9 anthropic-skills. This is offered
  skill descriptions, NOT 88 invoked skills or 88 full SKILL.md bodies. Directory
  counts alone (e.g. the earlier 54 shared skills) miss other discovery sources.
- Record 12 instructions: ~/.claude/CLAUDE.md (1 word, the import), ~/AGENTS.md
  (1,870 words), this project's CLAUDE.md (3,806 words), and project auto-memory's
  MEMORY.md (379 words). These are actual recorded inputs in this historical
  session, not merely files that happen to exist now.
- Record 17 system prompt snapshot: 12 text blocks, 3,173 words altogether;
  block 11 alone is 2,162 words and includes lounge, worktree and attachment
  instructions. Do not add surfaces blindly or call the total wasted tokens.
- Record 6 exposes a deferred-tool listing with 14 entries, all-git and Claude
  Docs pending, and Gmail/Calendar/Drive needing authentication. This is startup
  state, not proof of current failure, execution, or data transfer. The ad-hoc
  namespace grouping did not recognize these tool-name forms, so it is not a
  reliable per-server inventory; no raw tool contents were printed.

Other bounded snapshots inspected only as footprint evidence: Claude session
3368c620-e857-4eb0-b881-026d5a53f943 has 72 listed skills / 4,323 listing words,
but its cwd is a /gowork worker and therefore is not an ordinary-chat baseline;
no worker internals investigated. Historical Codex rollout
~/.codex-ccdb/sessions/2026/09/20/
rollout-2026-09-20T23-42-16-01a0c245-9a92-7a22-8cd8-79ceff231239.jsonl
(CLI 0.155.0) has 2,826 native-base words, a 3,120-word developer block including
38 matched skill entries, two other developer blocks (346 and 30 words), and a
1,814-word user instruction envelope before the 271-word task. This is also a
worker snapshot; do not generalize it to ordinary Discord Codex or compare its
totals directly with the Claude session. Native base instructions are not all
customization we control. Native/shared/bot/project surfaces must be distinguished.

All counts are words, not tokens, final billed usage, cache misses or quantified
savings. These snapshots establish that substantial discoverable context was
present; they do not establish that every listed component is unnecessary.
Next design recommendation: first define a short, shared always-loaded instruction
set, then deliberately select skills/tools with project-specific knowledge loaded
only where relevant. No wholesale bundle, automatic memory import, or new harness
is justified by this footprint alone. Loading and useful-task outcomes still need
verification in the later approved implementation phase.

### First-slice status after implementation approval

Local commit 072b98d on fix/harness-round-1 implements the bounded S02 repair and
shortens lounge guidance measured by T01/T02, with regression checks. Empty-message
lounge prompt is now 330 words versus 1,030 on the same base; this is not an overall
token/cache/cost result. Two earlier empty-history examples yield nonempty bounded
handoffs. Details, exact base, test evidence and residual limitations are in
docs/harness-round-1-review.md in the isolated worktree. Full make verify exited 0
with 6,072 passes, 20 warnings and a mock task teardown exception (baseline unknown).
Status: locally saved/tested, independent review pending, not integrated or active.

Jester ownership is confirmed by coordination metadata and a live-session check;
the API/chat/task-loop/voice-label changes in its EBI work copy were not touched.
Main has other unpushed work, and the live DSH fix is not in this main-based branch.
Do not blindly deploy or publish the slice as the combined release. P02, the global
reset, GLM/memory choices and the rest of the inventory remain open. No voice-source
investigation, shared configuration change, paid model call or additional agent.

## 2026-09-28 — Round 2 early performance findings

The bounded post-v4.2.0 review is recorded in `round-2-early-review.md`. New stable
IDs are R2-W01 (one-second model polling), R2-W02 (oversplit/repeated Go Work),
R2-U01 (repeated stall posts), R2-C01 (restart re-confirmation), R2-Q01 (readiness
claims above evidence), R2-L01 (ephemeral localhost handoff), R2-I01 (stale
pre-release worktree instructions), R2-D01 (missing boot/disk identity), and R2-V01
(voice-tag source fix not verification-clean or active). Exact coverage, counts,
confidence, limitations, checks and proposed ownership live in that review file.

The dominant observation is execution-loop amplification: 1,456 model steps across
74 started turns, with about 171M reported processed tokens and 98% cached input.
This does not establish cost or long-term regression. It does establish that waits,
long-history tool loops, repeated review steps and status callbacks deserve code-
level controls before new prompts, memory, skills or evaluation services are added.

Follow-up R2-S01 is confirmed: 15 lifecycle-open Go Work rows point to threads that
Discord reports archived, and eight hold spoken tags. Task-loop completion archives
the thread directly without closing its session record. The fix must close terminal
worker records and classify ephemeral workers as non-addressable; a bounded one-time
reconciliation can then close the 15 specifically verified rows.
