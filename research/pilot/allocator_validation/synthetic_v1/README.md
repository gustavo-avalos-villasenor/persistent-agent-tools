# Synthetic allocator validation fixture v1

This directory contains fabricated records only. `p1`, `ethics-1`, both task
IDs, all evidence URIs, and every price/time value are synthetic placeholders;
they are not a participant, ethics determination, or study result. The output
has `claim_eligible_as_arm_result: false` and is retained only to show the
allocator's accounting behavior.

## End-to-end CLI case

The fixture contains two assigned attempts (one oracle-successful, one failed),
two direct attempt expenses in separate currencies, a shared USD compute event
split 50/50, an explicit zero-cost infrastructure event, five attempt-scoped
operator minutes, and ten shared reviewer minutes split across the cohort. The
allocator CLI generated `report.json` from the six CSVs. It reported EUR 2.00
and USD 11.000 separately, one success out of two assigned attempts, 5 operator
minutes and 10 reviewer minutes, and `total_human_inclusive_cost_estimate_eligible`
as false. The non-normalized decimal string `11.000` is numerically USD 11.00;
the calculation uses `Decimal` values.

Reproduce the valid case from the project root:

```bash
python3 research/pilot/allocate_lifecycle_costs.py \
  --attempts research/pilot/allocator_validation/synthetic_v1/attempts.csv \
  --activities research/pilot/allocator_validation/synthetic_v1/activities.csv \
  --resources research/pilot/allocator_validation/synthetic_v1/resources.csv \
  --scenarios research/pilot/allocator_validation/synthetic_v1/scenarios.csv \
  --allocations research/pilot/allocator_validation/synthetic_v1/allocations.csv \
  --inventory research/pilot/allocator_validation/synthetic_v1/inventory.csv \
  --output /tmp/allocator-report.json
```

The retained `report.json` records hashes for each fixture CSV and the
allocator source used to produce it. Regenerating after an allocator change
will intentionally produce a different source hash.

## Additional negative probes

The same turn exercised in-memory variants that were not retained as study
files: removing the shared compute price left the direct-monetary eligibility
flag false and listed `shared`; moving the shared human segment to overlap
`act1` raised `AllocationError`; changing its two shares to 0.6 each raised
`AllocationError` because they summed to 1.2. The valid case also verifies a
zero cost with explicit currency and separate EUR/USD totals. These are
synthetic code-path checks, not evidence about measurement accuracy, actual
cost, time capture, arm parity, or study outcomes. They do not replace a full
review of the ledger or an approved pilot.
