Updated the isolated functional probe to call `env.mutate("field_rename", "breaking")` and revised its report description and the design note. The separate probe run confirms the baseline CRM-04 packet fails as an operation (`SafeFailure: API contract drift`) and application state is unchanged.

The 12-run baseline artifact remained byte-for-byte unchanged; its SHA-256 is `1c5b8b9739a4215d342fdb732b0178c0d6107921af86b288f3644a3709cac691`.

Changed artifact hashes:

- Source [verify_and_run.py](/tmp/adapt-b-author/workspace/implementation/verify_and_run.py): `41f7a3ef77d2fdf1ee76095ff6259a4cd01ae94031aa35af731b0f8c714026fe`
- Probe report [synthetic_field_rename_failure.json](/tmp/adapt-b-author/workspace/implementation/synthetic_field_rename_failure.json): `ffeaf745dca06a1e93a7180f6f4139dc3fc878bb22231b688f8e1966c6833530`
- Design note [DESIGN.md](/tmp/adapt-b-author/workspace/implementation/DESIGN.md): `62d7702b0f447810aff7a40f81a82f8a3037a83889fb4c7a3a07255ef629fb74`