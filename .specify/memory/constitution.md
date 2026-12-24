<!--
Sync Impact Report
- Version change: 3.0.0 -> 3.1.0
- Added distribution without source files and future cloud deployment boundaries.
- Modified principles: IV. Security, Privacy, and Server Recording Responsibility.
- Modified sections: Security and Privacy Requirements.
- Rationale: The owner approved one server-wide acceptance by its owner or any administrator,
  inside Discord after bot addition and before recording, with the record stored in Discord.
- Impact: Active specifications, plans, tasks, contracts and tests must replace the previous
  pre-installation, locally stored acceptance flow. User audio and session archives remain local.
- Follow-up TODOs: Align and approve feature artifacts before implementing the new flow.
-->
# D4 bot Constitution

## Core Principles

### I. Modular Architecture and Clear Responsibilities
The D4 bot MUST be organized into modules with explicit, limited responsibilities and stable
interfaces. Discord integration, command handling, domain behavior, persistence, recording, and
external adapters MUST remain separated. A module MUST NOT rely on another module's internal
implementation. This keeps changes contained and allows behavior to be tested independently.

### II. Readability and Maintainability
Production code MUST be readable, consistently organized, and named for its domain purpose.
Functions and modules MUST remain focused; duplication, hidden side effects, and unnecessary
abstraction MUST be removed or justified in the plan. Public interfaces and non-obvious decisions
MUST be documented near their use. This makes the bot safe to evolve by contributors other than
its original author.

### III. Local-First and Incremental Delivery
Processing and storage MUST occur locally by default. A paid or remote dependency MUST NOT be
introduced unless its need, cost, privacy impact, local alternatives, and approval are documented
in an approved plan. Work MUST be delivered in small, usable increments and MUST avoid features,
abstractions, and infrastructure not required by an approved requirement. This preserves user
control and prevents premature complexity.

### IV. Security, Privacy, and Server Recording Responsibility
Credentials, tokens, and secrets MUST NOT be committed, logged, or exposed to users. They MUST be
provided through a secure local configuration mechanism and constrained to the minimum permissions
needed. User session data and recordings MUST remain local and access MUST be limited to authorized
local operators. After the bot is added to a server, it MUST present a term within Discord stating
that the server is responsible for obtaining any participant permissions required for recording
and processing. The server owner or any server administrator MAY accept the term on behalf of
the server; other operators and participants MUST NOT be required to accept it individually.
The server-wide acceptance MUST be recorded in Discord with the server, accepting user, date/time,
and term version. Recording MUST remain blocked until a valid acceptance is available. Missing,
inaccessible, deleted, or invalid acceptance MUST block new recordings until reaccepted. Acceptance
MUST NOT be requested when an operator signs in to the local application. Recordings MAY then be
stored locally without automatic deletion; deletion and
retention changes require an approved plan. This protects credentials, user data, and participant
expectations while assigning consent management to the server.

### V. Verified Reliability and Resource Discipline
Critical behavior MUST have automated tests: unit tests for domain rules and integration tests for
Discord boundaries, persistence, recording consent, and failure paths when applicable. Code that
opens connections, files, streams, or background tasks MUST release or stop them deterministically.
Expected failures MUST be handled with actionable, non-sensitive messages and structured local
logs; errors MUST NOT expose secrets or private content. This protects reliability while allowing
the bot to recover cleanly from operational faults.

## Security and Privacy Requirements

End-user releases MUST be packaged as compiled artifacts without editable project source files
or embedded secrets, respecting third-party licenses. Compilation, obfuscation and encryption
cannot guarantee secrecy on a user's machine; public repositories remain publicly readable.
Module boundaries MUST allow future local or remote adapters without coupling domain logic to
cloud infrastructure. Remote processing or storage requires a separately approved plan covering
data flows, costs and privacy; local operation remains the default.

Local storage is the default and no automatic deletion policy is imposed. Storage formats,
locations, access controls, and backup behavior for user data or recordings MUST be specified in
the feature plan before they are introduced. The server-wide acceptance record in Discord MUST
identify the server, accepting owner or administrator, acceptance time, and term version without
storing more personal data than necessary. The local application's individual Discord sign-in identifies the operator and is not a
term-acceptance flow. Per-session consent and revocation behavior are governed by the server's own policy and
need not be implemented unless an approved feature explicitly requires them.

## Development Workflow and Architecture Records

No implementation MAY begin before the relevant planning artifact has been reviewed and explicitly
approved. Each approved plan MUST identify affected modules, local-versus-remote processing,
security and privacy implications, test strategy, error/resource handling, and any new operational
complexity. Material architectural choices and their rationale MUST be recorded in project
documentation before or alongside implementation. Reviews MUST verify compliance with this
constitution and reject unplanned complexity or violations of consent and data protection rules.

## Governance

This constitution supersedes conflicting development practices for the D4 bot. Amendments require
an explicit proposal, documented rationale and impact on existing behavior, and approval before
they take effect. Every plan and review MUST include a compliance check against these principles.

Constitution versions follow semantic versioning: MAJOR for incompatible removals or redefinitions
of governance; MINOR for a new principle or material expansion; PATCH for clarifications and
non-semantic refinements. The ratification date records first adoption; the last-amended date MUST
change for every approved amendment. Architecture decision records and approved plans are the
evidence used during compliance reviews.

**Version**: 3.1.0 | **Ratified**: 2026-12-22 | **Last Amended**: 2026-12-23
