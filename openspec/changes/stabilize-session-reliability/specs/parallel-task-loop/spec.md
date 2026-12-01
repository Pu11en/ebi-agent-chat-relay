## MODIFIED Requirements

### Requirement: Recover idempotently after interruption
The loop SHALL persist approval, dispatch intent, worker identity, foundation, results,
verification, integration, and user-visible state durably. Restarting after a crash or ambiguous
network response MUST NOT dispatch a duplicate worker or lose a completed result. Waiting for
user input or verdict SHALL survive restart without another worker or model-based recheck.
An explicitly closed build MUST NOT resume solely because its saved loop record still exists.

#### Scenario: Restart after dispatch intent
- **WHEN** the process restarts after recording spawn intent but before learning the thread ID
- **THEN** the task is marked ambiguous for reconciliation and is not submitted again automatically

#### Scenario: Restart after verified result
- **WHEN** the process restarts after a worker result was verified
- **THEN** the same result remains available for integration and the task is not rebuilt

#### Scenario: Worktree was cleaned after completion
- **WHEN** a verified result's clean worktree no longer exists but its exact session branch and commit remain
- **THEN** recovery validates the durable Git evidence without treating the task as lost

#### Scenario: Restart while awaiting the user
- **WHEN** a build is waiting for input or a verdict and the relay restarts
- **THEN** it restores that wait with zero model or worker invocations until authorized continuation

#### Scenario: Explicitly closed build has a saved loop record
- **WHEN** startup encounters a saved loop whose session was explicitly closed
- **THEN** it does not launch work or post messages that reactivate the conversation
- **AND** it preserves the build's files, results, and history

#### Scenario: Legacy record has uncertain continuation state
- **WHEN** an older loop record lacks enough evidence to distinguish running from waiting
- **THEN** recovery reports the ambiguity without spending a model turn to guess
- **AND** a fully evidenced authorized running record can still recover normally

### Requirement: Archive only successfully integrated worker threads
After the integration owner records a worker's commit as integrated and its combined plan check
passes, the system SHALL post the final outcome, close the worker's EBI session under the
workflow's close-on-done authority, release any spoken tag, and archive that worker's Discord
thread. It MUST NOT delete or lock the thread, MUST preserve its parent-visible deep-link, and MUST
leave failed, blocked, conflicted, ambiguous, and verified-but-not-integrated worker threads open.
The closure and archive operation SHALL be idempotent and recoverable after interruption.
Archival SHALL count as complete only when both the logical closure and Discord archival succeed.

#### Scenario: Worker is verified and integrated
- **WHEN** the worker commit is present in the recorded integration foundation and the combined check passes
- **THEN** the final outcome is posted, its session is closed, and its thread is archived without being locked or deleted
- **AND** the worker no longer holds a spoken tag

#### Scenario: Worker needs attention
- **WHEN** a worker is failed, blocked, conflicted, ambiguous, or not yet integrated
- **THEN** its thread remains open and its attention-needed state stays visible in the parent

#### Scenario: Restart after integration but before archival
- **WHEN** recovery finds an integrated successful task whose closure or archival is incomplete
- **THEN** it retries the incomplete action without duplicating the result notification
- **AND** an already archived thread counts as complete only when its session is also closed

#### Scenario: Database closure or Discord archive fails
- **WHEN** either part of worker closure fails
- **THEN** the unfinished action stays retryable and is not recorded as successfully completed
- **AND** retrying it cannot dispatch another worker or invoke a model
