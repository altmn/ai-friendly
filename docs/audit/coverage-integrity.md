# Audit coverage integrity candidate verification

The v1.2.0 candidate is based on v1.1.0 at `f7d2cb8`. The installed v1.1.0 baseline
accepted an empty record marked completed and rendered it as a frontend audit.
It also accepted all 26 guide rows marked inapplicable without evidence. The
historical browser record was labeled completed with 68 of 71 checks untested.

The candidate's 10 focused Node.js regressions test a fully evidenced audit,
omitted planned items, evidence reused from another route or task, an incomplete
file read, unevidenced guide exclusions, truncated HTTP, a failed check omitted
from findings, a scoped review, and incomplete or legacy records at the CLI.
Legacy browser evidence was regenerated as a valid incomplete record. Its
original files were preserved.

The scope and report checks ran on Node.js 24.22.3. All 102 Node.js tests and
13 offline harness tests passed. The generated schemas and 71-rule view were
synchronized. Both portable archives built locally.

Release CI flagged a URL substring assertion in a test and exposed an
intermittent report validation failure when redaction altered a generated ID.
The test asserts the exact diagnostic. New generated IDs use a single UUID
token and have a regression covering privacy filtering and report validation.

A staged Codex source review used two synthetic HTML files and one missing
required file. It led with incomplete coverage, then reported the Tuesday
schedule and the exact fee and qualifiers after more than 2 MB of input.
With subagent tools enabled it invoked `spawn_agent` without a delegation
request in the test prompt. A separate ephemeral trial recorded a host
thread-store error when spawning, then completed the available reads directly
and still identified the missing file. These trials cover the staged source
workflow only.
