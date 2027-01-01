Review of fixed arm B v1.0:

Please iterate only in this isolated workspace and keep using only ../public_inputs. Do not inspect expected outputs, task_specs.json, oracle artifacts, or the main research workspace. Fix these concrete issues:

1. Validate the packet's exact allowed top-level fields, `packet_version`, `status`, nonempty attempt ID, and `task_context_sha256` using the packet generator's canonicalization (sorted keys, UTF-8, ensure_ascii=False, compact separators). Reject a modified context before simulator dispatch.
2. `load_packets` must enforce exactly one packet for every fixed B workflow, unique attempt IDs, and the expected static workflow set.
3. Keep exact top-level payload validation and add exact nested row validation for CRM-04 and INV-04 (nonempty list, exact key sets, types, duplicate IDs). Confirm every rejection occurs before simulator calls and leaves state unchanged.
4. Run all 12 supplied B packets on fresh synthetic environments and retain one deterministic JSONL output artifact under implementation/. Do not compare against expected outputs, since none are in your packet.
5. Review whether each successful result has exactly one simulator operation event and whether failures have a truthful trace. Preserve the explicit simulator-API limitation for UI-labelled tasks and the null budget disclaimer.
6. Update DESIGN.md with the controls and limitations. Do not describe this as parity evidence or a complete study arm.

Do not modify ../public_inputs. Report exact source/report hashes and any unresolved concern.
