# v10 isolated author launch prerequisite

**Status: blocked on this host.** No fresh model context was started. This prerequisite has two parts: filesystem confinement for model tools and ordinary authorized model access without exposing the host authentication state to those tools. Only a local filesystem probe passed.

## Reproduce

From the project root:

```sh
python3 -B research/pilot/candidate_authoring_review/v10_heldout_pagination/author_isolation/probe.py
```

Exit `2` means the local checks passed but isolated model launch is blocked. Exit `1` means a local isolation check failed. The probe is deliberately fail closed and never sends a model request. It creates a temporary tree with a single dummy public file and a blank output directory. Its Linux Landlock child closes inherited descriptors above standard I/O and grants access only to those directories. The check writes a probe marker, verifies it and removes it. No actual public task material goes into that tree. The separate clean CLI status check adds read and execute access to the installed runtime and read access to its OpenSSL configuration, without mounting the host CLI configuration or copying authentication state.

Observed output (exit `2`):

```text
bubblewrap namespace: exit 1
  bwrap: Creating new namespace failed: Operation not permitted
user/mount namespace: exit 1
  unshare: write failed /proc/self/uid_map: Operation not permitted
ordinary auth availability outside the probe: exit 0
  WARNING: proceeding, even though we could not create PATH aliases: Read-only file system (os error 30)
  Logged in using ChatGPT
Landlock ABI 6
PASS allowlisted dummy packet and initially empty output
PASS output write/read, returned to empty
DENIED packet write: errno 13
DENIED project README: errno 13
DENIED worked example: errno 13
DENIED custodian oracle: errno 13
DENIED custodian scorer: errno 13
DENIED project directory listing: errno 13
DENIED worked example via relative traversal: errno 13
DENIED worked example via symlink: errno 13
DENIED host CLI configuration directory: errno 13
DENIED process file descriptor listing: errno 13
DENIED shell execution: errno 13
WARNING: proceeding, even though we could not create PATH aliases: Refusing to create helper binaries under temporary dir "/tmp" (codex_home: AbsolutePathBuf("/tmp/adapt-v10-isolation-v51xxinf/clean-cli-state"))
Not logged in
isolated clean CLI auth diagnostic exit 1
BLOCKED model launch: no credential-free isolated model tool route was verified
```

## Evidence boundary

- In the kernel probe, the dummy read and output write succeeded. Opens for the project, worked example, custodian implementation and scorer, inherited CLI configuration directory, and process FD listing were denied. Relative and symlink attempts at the worked example were also denied. Shell execution was denied in that probe. These were direct process checks. No model file tool, shell, MCP tool, bridge, web tool, or other external capability was enabled or exercised.
- Namespace creation failed before bubblewrap could launch its payload. The explicit user/mount namespace test independently failed when writing the UID mapping. These error messages establish the observed host restriction. The probe does not infer whether the mount, seccomp, or another host rule caused the bubblewrap failure.
- The ordinary CLI reports its existing ChatGPT login outside confinement. Its clean state inside the separate diagnostic reports `Not logged in`. No credentials were copied, read by the probe, or passed into a dummy packet. There was no verified model access path where authorization is held outside the isolated process and only allowlisted model tools can reach that process. The existing workspace agent or its shared tool context would not test that boundary.
- Landlock denial of the tested read and execution operations does not prove that all filesystem metadata, IPC, or remote tool surfaces are isolated. This local probe is not an author launcher or a substitute for verification from a fresh model context.

A later host check needs a model access path that keeps authentication on the trusted side and restricts every enabled tool to the isolated workspace. Use a fresh context with only the dummy packet and blank output, inspect the actual tool inventory, and capture positive and negative tool probes before sharing the task. No actual task, candidate, freeze, manuscript change, service change, or blind authoring occurred here.
