# Release 1.1.0 candidate verification

On December 12, 2026, the candidate was prepared on
`codex/remove-audit-size-limits` from reviewed base `2628b6e`.

- The supplied HTML fixture exceeds 2 MB and contains 52 controls with long
  source and declared ARIA names. The inventory exceeds 64 KiB. Checks confirm
  complete labels, continuation and cross-range associations, inert parsing,
  redaction, and the original file's integrity.
- The chunked loopback fixture exceeds 5 MB and places a UTF-8 title after the
  former limit. Collection records the full byte count and minimized
  metadata. A second run with a 5 MB opt-in budget reports incomplete retrieval
  without static passes. A 60 MB opt-in budget remains valid in the report.
- File validation accepts a canonical report over 12 MiB and verifies a
  21 MiB evidence file. Appending data to the artifact invalidates its hash.
- The four targeted regressions failed on the 1.0.1 runtime as expected. The
  ordinary HTTP positive control passed there.
- An intermediate module version change failed report validation because the
  compatible 1.0 schema pins that identity. The module and schema identities
  stay at 1.0.0. The separately versioned collector identifies new runs as 1.1.0.
- Node.js 24.22.3 installed the pinned optional dependencies without lifecycle
  scripts. Generation, all 91 Node.js tests, all 13 offline native harness
  tests, the 71-rule synchronization check, and the whitespace check passed.

Before updating, all 45 source-owned files in the existing Codex 1.0.1 user
installation matched the prior runtime manifest. The known local skill and
plugin roots contained no other installed copy. This record describes the
candidate and installation baseline. Publication and native acceptance are
verified separately against the released build.
