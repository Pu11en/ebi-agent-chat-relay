## Purpose

Provide trustworthy evidence of session consistency and release readiness, distinguishing
observed production behavior from offline checks and explicitly unverified capabilities.

## ADDED Requirements

### Requirement: Coverage accounts for the whole current voice product
The reliability review SHALL account for every current Jester owner-V1 requirement,
including presence, attention, speech interruption, command authority, session actions,
receipts, privacy, transcripts, requested watches, recovery, and performance. Each
requirement SHALL link its source to implementation and evidence or an explicit gap.
Deferred product features MUST remain distinguishable from untested current features.

#### Scenario: Relay tests pass but voice behavior remains unobserved
- **WHEN** EBI tests or text simulations pass without real microphone or playback evidence
- **THEN** the coverage ledger records only the boundaries actually exercised
- **AND** actual audio, mute, interruption and latency checks remain unverified

#### Scenario: An older incident appears in planning notes
- **WHEN** an earlier voice failure has not been reproduced on the current candidate
- **THEN** it is recorded as historical or unconfirmed rather than a current proven defect
- **AND** a newly reproduced defect receives a regression before its repair

#### Scenario: Guest conversation is outside current V1
- **WHEN** coverage is evaluated for owner-only conversation and control
- **THEN** guest conversation and control are explicitly deferred
- **AND** required guest recording notices and pause controls remain in the checked scope

### Requirement: Consistency diagnostics are read-only and complete about scope
Diagnostics SHALL report logical session state, observable Discord state, worker status,
tag eligibility, native-binding evidence, and any disagreements without mutating them.
They SHALL name the observation time, coverage limits, and inaccessible evidence. They MUST
NOT launch model work, allocate tags, reopen threads, or export transcript bodies by default.

#### Scenario: Snapshot is smaller than the stored session population
- **WHEN** a diagnostic uses a limited or paginated source
- **THEN** it enumerates all relevant records or explicitly labels the result as partial
- **AND** it does not present a page count as the total number of sessions

#### Scenario: Discord or native-store evidence is unavailable
- **WHEN** the diagnostic cannot inspect an external state or conversation store
- **THEN** it reports that check as unknown or unavailable rather than consistent
- **AND** it leaves live state unchanged

### Requirement: Status identifies running code separately from disk code
The health/status surface SHALL expose the running release identity and process start time
without replacing them with newer on-disk values. An unknown identity SHALL be explicit.

#### Scenario: Code changes after the service starts
- **WHEN** the on-disk revision differs from the revision loaded at boot
- **THEN** status distinguishes the two rather than implying the new code is deployed

### Requirement: Verification cannot silently pass background failures
The release gate SHALL treat unexpected unhandled asynchronous task exceptions and relevant
unawaited-coroutine warnings as failures. Any deliberately accepted unrelated warning SHALL
have a narrow documented exception rather than blanket suppression. Compatibility checks
SHALL target the configured integration and its current session/tag contract.

#### Scenario: Assertions pass but a background task crashes
- **WHEN** every test assertion passes while an unexpected background task raises
- **THEN** the verification gate fails and identifies the test-harness or application cause

#### Scenario: Different voice integrations are configured
- **WHEN** the deployment uses Jester or another supported optional voice integration
- **THEN** verification checks that configured integration without assuming an obsolete service
- **AND** intentionally tag-ineligible internal workers do not fail user-addressability checks

### Requirement: Release and reconciliation evidence remains bounded and recoverable
Release reporting SHALL distinguish implemented, offline-verified, live-verified, failed,
and unverified outcomes. Live repair SHALL require an explicit target list, captured previous
values, current idle/ownership checks, and separate authorization. A thread confirmed
archived or deleted in Discord is already closed under the session-integrity rule; a
working-directory prefix, or unknown or unreachable Discord state, alone MUST NOT establish
that a session is safe to close.

#### Scenario: Offline checks pass without a microphone trial
- **WHEN** simulations pass but no real microphone round trip has been observed
- **THEN** the report marks the microphone path unverified rather than fully ready

#### Scenario: Repair dry run discovers ambiguous or active records
- **WHEN** a proposed stale-record repair includes an active record or uncertain authority
- **THEN** that record is excluded and the ambiguity is reported before any mutation
- **AND** approved repairs remain reversible without deleting conversation or work history
