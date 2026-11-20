# One-time native handoff

The cutover gate checks evidence from a dedicated staging rehearsal. The production maintenance window, target, credentials, and execution are authorized separately. Keep northbound release and workload access closed while the rehearsal preconditions are being established.

## Prepare and isolate

1. Start from the [tagged source map](contract-map.csv). Verify exact deployed legacy revisions and enumerate the effective URLs, RPC methods, OAuth clients, MCP servers and tool identities, providers, callbacks, outbox consumers, jobs, storage, and Runs per tenant and environment. Include enabled contracts that only exist in deployment configuration. Have each owner confirm the target, authorization floor, canonical resource identifier and migration. Missing required mappings and unknown protocol replacements block the handoff.
2. Map northbound public gRPC to an approved HTTP/JSON or independent protocol endpoint with unchanged authorization and quota. Verify the replacement against the actual client contract. Reserve the original directory RPC wire for its approved internal h2c Service. Match public REST and SSE by the exact approved Cilium Gateway routes.
3. Reconcile old MCP definitions from both owners. Inventory provider scopes, historical versions, aliases, tool IDs, in-flight approvals, consumption receipts, and active Run references. Merge matching identity and digest only after the authorization floor has been checked. Record conflict dispositions and import ownership. Keep unresolved exposure private.
4. Prepare a sealed Cilium-native fallback and test its recovery in the isolated target. Record the production RTO/RPO, DNS TTL, certificate path, data checkpoint, Redis authority and pool watermarks, allowed CIDRs, node guard qualification and peer isolation procedure.
5. Complete the [staging phase journal](../operations/staging-runbook.md) and [all 16 acceptance reports](../evidence/README.md). Use an isolated synthetic client and a restricted staging VIP. Check that production DNS and traffic were untouched.

## Freeze, restore, and transfer

1. Freeze old URL publishing, config assignments, write handlers, schedulers, worker leases, and new Run admission. Drain or checkpoint in-flight writes and streams. Reconcile quota reservations, idempotency receipts, callbacks and Flowable/outbox pending items. Every resumable task needs a verified checkpoint and owner.
2. Fence the old ingress and writer, consumer, scheduler, publisher and static issuer identities. Revoke or isolate their credentials and verify that the old pods cannot acquire work or generate IDs. Record the final DB cursor and per-pool historical Snowflake time upper bound after the final old issuer is fenced. Keep this fence in effect through recovery.
3. Restore and reconcile in isolation by tenant, environment, ownership, reference, revision, count and digest. Preserve withdrawn tombstones, settled quota and worker receipts. Prove recovery on the native fallback. Reconcile each Redis Cluster authority generation and confirm the recovered upper bound is at least the historic upper bound. The first new ID timestamp must strictly exceed the recovered bound.
4. Verify the Cilium-class gateway, protected nodes, WireGuard paths, and edge/host firewall decisions. Qualify the packaged original-destination guard for the target nodes. A candidate probe or a signed waiver does not supply production guard qualification.
5. In the isolated rehearsal, transfer one VIP owner, one writer owner, and one consumer owner to the new system. Check external and internal probes, TLS, already-withdrawn exposures and the stale DNS path. Enable authorized workers only after the data and ID fences hold. Keep the legacy address in maintenance and confirm zero traffic mirroring and dual writes.
6. Reauthorize public clients through PKCE and the trusted issuer. Confirm the retired confidential callback and Edge cookies can no longer authorize requests. Preserve permitted SSE resume cursors and the original Run identity. Keep all eleven direct-browser observations under the same original runner manifest.
7. Seal the protected rehearsal bundle after all observations are recorded. Network operations and the DBA each review the same exact manifest and sign it with their own approved public-key identity. Retain only the checked summary for handoff.

## Verify the rehearsal

The checker validates local evidence and pinned inputs. A successful result is scoped to the registered staging target and run. The production maintenance window follows its own approval even when the rehearsal is ready.

```sh
bash acceptance/cutover-rehearsal.sh --environment staging --synthetic-only --no-production-dns \
  --context "$staging_context" --run-id "$staging_run_id" \
  --not-before "$acceptance_start_utc" \
  --contract-map docs/migration/contract-map.csv \
  --acceptance out/evidence/native-staging \
  --network-key "$network_public_key" --network-key-sha256 "$approved_network_key_sha256" \
  --dba-key "$dba_public_key" --dba-key-sha256 "$approved_dba_key_sha256"
```

Supply trusted public keys and fingerprints from the independently approved owner records. The verifier reads the private bundle under `.private/staging/<runId>/cutover`. An unsuccessful or incomplete result keeps the rehearsal in maintenance. Follow the [native recovery runbook](rollback-runbook.md) after an isolated failure.

### Protected bundle

- `rehearsal.json` records the Step 56 scope and private journal SHA-256, the UTC rehearsal window, the sixteen checked acceptance file SHA-256 values, and the exact migration CSV, proof, restoration manifest, browser index, browser intent and issuer recovery digests.
- `network.sig` and `dba.sig` are detached SHA-256 signatures of the exact `rehearsal.json` bytes. The signing approvals travel independently of the bundle.
- `proofs/` contains fixed observations of isolation, inventory, drain, fences, restore, protection and exclusive handoff. Each observation embeds the same run scope and its UTC observation time. The [gate source](../../scripts/checks/check_cutover_gate.py) defines the admissible fields.
- `browser/` holds the original Java runner manifest, full-case `intent.json`, `browser-cilium-direct.json`, and eleven named case files. The original file bytes must agree with the runner index. Their timestamps must fall inside the TEST-012 observation window. Each TEST-012 case references the exact browser index SHA-256 in its `proofSha256`.
- `fallback/` contains the sealed native artifact list and the corresponding local bytes. `issuer-recovery.json` records the recovery observation and exact registered pool/authority bindings, including the confirmed historic and restored upper bounds.
- Protect private evidence with restricted filesystem access. Evidence files contain only approved metadata and synthetic observations. The verifier prints the rehearsal scope and evidence digests without publishing private observations or invoking Kubernetes.
