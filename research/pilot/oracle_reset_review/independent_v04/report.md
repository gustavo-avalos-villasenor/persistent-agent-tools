# Independent oracle/reset derivation — v0.4

**Identity/role:** AI-authored independent derivation agent. **Conflicts:** none known. **Implementation:** Python standard library; `derive.py`; run with `python3 derive.py`.

This is a deterministic contract model derived only from Stage A and the bundle-root manifest. It is not human review, production runtime execution, or arm data. No project implementation or sealed Stage B contents were inspected.

## Integrity

All eight Stage A file SHA-256 values were checked against `manifest.json`; see `results.json`. Each archive member was also hashed and matched to the manifest. The ZIP SHA-256 is recorded, but the manifest specifies no expected ZIP digest.

## Derivation and evidence

The script implements the twelve operations from the public contracts against independent copies of the three fixtures. Results include exact result objects, RFC 6901 changed paths, complete final JSON states, and canonical state hashes. It models each of the eight controlled mutations independently for each of three apps, restoring fixture state and app-specific default environment after every probe. It records all six ordered cross-app write attempts and checks both app state hashes remain unchanged. Five negative controls exercise missing writes, wrong values, extra writes, stale version rejection, and an uncleared environment field.

## Residual ambiguities

The bundle describes mutation dirty values as reset observability, but does not define a runtime state schema or field-level representation beyond the enumerated environment defaults. The model represents each dirty field in that environment object and treats application state as fixture JSON. It models reset and dispatcher behavior; it does not observe an implementation. `DOC-03` verifies reference existence based on the fixture relationship stated by contract, but those cross-fixture inputs are modeled from the supplied fixture data.

The CRM-04 contract says records are validated before writing and duplicate identifiers produce `duplicate_identifier`; the supplied batch is valid. Negative tests for rejected malformed batch payloads were outside the requested five controls. Canonical final-state hash is distinct from each fixture byte digest.

## Conclusion

The contract model generated all requested artifacts and self-checks. No comparison with sealed targets was performed. Interpret these files as an independently authored expected-output oracle specification, not evidence about runtime conformance.
