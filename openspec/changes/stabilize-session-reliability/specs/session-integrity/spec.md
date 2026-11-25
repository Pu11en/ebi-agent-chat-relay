## Purpose

Preserve conversation continuity and consistent user-visible session state across provider
switches, Discord, internal workers, and voice addressing, including partial failures.

## ADDED Requirements

### Requirement: Native conversation identity remains provider-bound
The system SHALL preserve the association between a native conversation ID and the backend
that issued it. A backend switch SHALL use the existing bounded transcript handoff rather
than pass the old backend's ID to the new backend. A subsequent turn or restart MUST NOT
revert a verified new binding to an older binding from a stale operation.

#### Scenario: Switch followed by another reply and restart
- **WHEN** a conversation switches providers and the new provider establishes a conversation
- **THEN** the next reply and a reply after restart resume the new provider's conversation
- **AND** the original transcript and bound working folder remain preserved

#### Scenario: Failure echoes an unusable ID
- **WHEN** a backend rejects a resume ID and echoes it in an error response
- **THEN** the system does not treat that error as evidence that the backend owns the ID
- **AND** it reports the failed resume without silently clearing the conversation history

#### Scenario: A stale operation completes after a new binding
- **WHEN** an operation from an older conversation binding finishes after a new binding exists
- **THEN** its result cannot overwrite the current binding
- **AND** the conflict is observable without exposing prompt bodies or credentials

### Requirement: Discord visibility is the session's open state
A session SHALL be open exactly while its Discord thread is visible. A thread archived in
Discord (by hand, by EBI, or by Discord's 7-day auto-archive) or deleted SHALL close its
session with the `discord_archived` authority and release its spoken tag, observed by
Discord thread listeners plus a 5-minute sweep. Closing SHALL stop any running agent turn
first and SHALL NOT delete the conversation or working files. An archive-driven close SHALL
post nothing, rename nothing, lock nothing, and record a deterministic wrap-up without a
model call. Un-archiving the thread, or a new typed or spoken user message to it, SHALL
reopen the session with its stored native session ID and backend. An EBI-authorized close
SHALL still converge when Discord archival fails, remaining visible and retryable. Following
Discord SHALL be on by default, with `CCDB_FOLLOW_DISCORD_THREADS=false` as the opt-out.
EBI SHALL raise a hand-made thread's auto-archive window to 7 days when it first sees it.

#### Scenario: Discord archival fails during close
- **WHEN** the close is authorized but Discord cannot archive the thread
- **THEN** the session remains closed to new turns and its tag is released
- **AND** the incomplete archival is reported and retried without another model turn

#### Scenario: A person archives a thread while its agent is working
- **WHEN** a thread is archived in Discord while an agent turn is still running in it
- **THEN** the run is stopped at once and the session closes with the `discord_archived` authority
- **AND** nothing is posted into the archived thread

#### Scenario: Discord auto-archives a quiet session
- **WHEN** Discord auto-archives a session after seven quiet days
- **THEN** the session closes, its tag is released, and continuity (native ID, backend,
  transcript, folder) is kept for a later reopen

#### Scenario: A user returns to an archived thread
- **WHEN** the thread is un-archived, or a user types or speaks a message to it
- **THEN** the session reopens with its stored native session ID and backend before the turn
- **AND** the thread receives a spoken tag again

#### Scenario: Nothing but a user reopens an archived thread
- **WHEN** a restart, reminder, report, follow-up or notification targets an archived thread
- **THEN** nothing is posted there and the session stays closed

#### Scenario: An instance opts out of following Discord
- **WHEN** `CCDB_FOLLOW_DISCORD_THREADS=false` is set
- **THEN** Discord archive state neither closes nor reopens sessions on that instance

### Requirement: The owner's sessions hold spoken tags first
Internal build workers and reviewers SHALL be explicitly ineligible for spoken tags before
allocation can observe them. Helper threads made by workflows (Go Work workers, build
threads, handoff and lookup workers) SHALL receive tags only from words no owner thread
needs; when the pool is empty and the owner opens a thread, a helper SHALL give up its word
and lose its title tag. Existing owner-session tags SHALL remain stable when workers start,
finish, or restart. Closing a tag holder SHALL release the tag without requiring that record
to appear in a limited recent-session page.

#### Scenario: Worker creation races with session listing
- **WHEN** a worker is created while a session list or creation event triggers allocation
- **THEN** the worker receives no spoken tag and existing user tags are unchanged

#### Scenario: Closed holder lies outside the recent page
- **WHEN** a closed session holds a tag but is absent from a limited recent-session response
- **THEN** its tag is still eligible for release without stealing any open user's tag

#### Scenario: The owner opens a thread while helpers hold every word
- **WHEN** the pool is empty and some words are held by helper threads
- **THEN** a helper gives up its word to the owner's new thread and its title loses the tag

#### Scenario: Eligible owner sessions exhaust the pool
- **WHEN** all tags are legitimately held by the owner's open sessions
- **THEN** the system reports that no tag is available without silently reassigning one
