# Native staging acceptance evidence

Run acceptance probes only on the registered, dedicated staging target after every phase in the [staging runbook](../operations/staging-runbook.md) has passed. Use the authorized staging endpoint, synthetic requests, and isolated test credentials. Record the acceptance start in UTC before the probes. Preserve the same run UUID, versions, and cluster inventory throughout the run. The checker reads local files and renders locally with Kustomize. Cluster operations and probe execution require separate authorization.

## Publish and verify

Run from the platform checkout. Set `staging_context`, `staging_run_id`, and `acceptance_start_utc` from the approved staging record. Leave raw diagnostics and the complete phase journal in their protected directories.

```sh
python3 -m scripts.checks.staging_runner \
  --context "$staging_context" --run-id "$staging_run_id" --check-complete
python3 scripts/evidence/scrub.py \
  --input ".private/staging/$staging_run_id/acceptance" \
  --output out/evidence/native-staging --check
python3 -m scripts.checks.accept_release_evidence \
  --context "$staging_context" --run-id "$staging_run_id" \
  --not-before "$acceptance_start_utc" --evidence out/evidence/native-staging
```

An unchanged sanitized directory can be verified again. Use a separate output directory for another run or revised evidence. The verifier exits successfully only when all 16 tests pass. Its JSON result indexes each checked report by SHA-256. `UNEXECUTED` identifies absent observations. `BLOCKED` identifies invalid inputs, an unavailable precondition, or mismatched provenance. `FAIL` identifies an observed result outside the acceptance limits. Review the indexed evidence and the protected inputs before recording a release decision. A valid report or digest by itself does not authenticate the operator or authorize a cutover.

## Report contract

Place one file named `TEST-nnn.json` per test in the protected acceptance directory. Use schema version 2, with the following fields.

| Field | Required content |
| --- | --- |
| `scope` | The six scope fields from `--check-complete` excluding `verifiedPhases`. Its own `schemaVersion` is 1. |
| `mode`, `testId`, `result` | `staging`, the matching filename stem, and `PASS`, `FAIL`, `BLOCKED`, or `UNEXECUTED`. `fixture` is reserved for synthetic test fixtures and cannot satisfy this gate. |
| `phaseJournalSha256` | SHA-256 of the exact private `journal.json` bytes from this run. |
| `startedAt`, `finishedAt` | ISO 8601 UTC timestamps with `Z`, within the approved acceptance window. |
| `source` | The owning repository and its exact probe source `revision` as a full Git SHA. |
| `nodes` | Registered node name to Kubernetes Node UID. |
| `workloads` | Observed workload key `namespace/name` to `imageDigest` and `sourceCommit`. Both values must match the frozen release-set inventory. |
| `cases` | Named outcomes, allowlisted numeric and boolean facts, and `proofSha256` for each corresponding private observation. Same-node and cross-node path cases also bind `sourceNode`, `destinationNode`, and `identitySha256` in `placement`. |
| `windows` | Additional per-protocol GAMMA windows for TEST-013. |
| `issuers` | Additional bounded synthetic Snowflake sample groups for TEST-016. |

The exact case identifiers, mandatory workloads, owners, value types, and counter predicates are in [acceptance_contract.py](../../scripts/evidence/acceptance_contract.py). Collect each named case using the corresponding owning repository and preserve the links between the private observation, the observed version, and the digest in the public report.

| Test | Observation |
| --- | --- |
| TEST-001 | Approved URL and handler counts for unmatched paths and methods |
| TEST-002 | Close, withdraw, stale generations, propagation, and recovery |
| TEST-003 | Public HTTPS, plaintext backends, OAuth results, and isolated management ports |
| TEST-004 | Native h2c and method-specific per-attempt behavior |
| TEST-005 | Resource admission, logical quota, and Redis loss |
| TEST-006 | Immutable baseline, HOT configuration, receipts, and Secret boundaries |
| TEST-007 | SERVICE plus Pod credentials, expiry, revocation and cold start |
| TEST-008 | Immutable SI closure and actual Tianji execution and recovery |
| TEST-009 | Freeze, data restore, and sole writer/consumer during handoff |
| TEST-010 | Cilium-only runtime inventory with native listeners and issuer bindings |
| TEST-011 | MCP ownership, direct calls, adapters, access policy, and rollback |
| TEST-012 | Real direct browser login, REST, SSE, and termination behavior |
| TEST-013 | Three protocols, weighted traffic, connection comparison, and failure-path counts |
| TEST-014 | Network and host verdicts, destination checks, CIDR and egress probes |
| TEST-015 | Cross-node WireGuard and same-node plaintext evidence for Pod, GAMMA, and northbound paths |
| TEST-016 | Redis Cluster authority and ACLs, common-id fencing, overlap, capacity, and reuse |

For TEST-013 submit 18 windows across three protocols, three consecutive phases, and single-connection and comparison modes. Record the fixed matched method, Route UID, distinct trace digest, observed generation and its acknowledgement on every registered node, and the serving Pod UIDs, nodes, versions, and counters. Each window has 10,000 logical calls and exactly 10,000 Envoy attempts. The weighted phase accepts 400–600 canary hits. Both stable-only phases require zero. The index includes the 95% Wilson interval. Keep the evidence for retry, removal, and overload scenarios in the corresponding separate cases.

For TEST-016 submit complete selected ID samples from synthetic probes as decimal strings and bind each group to a registered pool, authority, deployment, Pod, node, and slot. Include overlapping workloads and the predecessor and successor samples for recovered slots. In a shared ID domain, compare complete IDs across all sampled issuers and prove the recovered IDs decode strictly above the prior slot watermark. Production or customer IDs are outside this workflow.

Protect private proof bundles according to the environment's retention and access controls. Publish only after field checks and review. Preserve metadata, source revisions, hashes, and derived counters. Keep authorization headers, tokens, kubeconfigs, application payloads, raw captures, unredacted database exports, and private configuration out of the published report.
