# Dedicated staging deployment

Use one registered Linux staging cluster with synthetic data and a restricted test VIP. Platform operations owns API access, node policy, the VIP and execution. The data owner provides independently restorable PostgreSQL and Redis fixtures. The application owners provide immutable bootstrap maps, verified Tianshu baselines, image digests and the approved absence of production credentials. Acceptance owns the observations used to approve each phase.

## Verify the target and inputs

1. Record the explicit context, HTTPS API endpoint, CA fingerprint, kube-system UID, every node, its UID and current boot ID, exact device names, Pod and Service CIDRs, IPAM mode, VIP owner and management CIDRs. Compare this inventory with the actual target using the read-only preflight. A workstation Kind cluster or an existing lab context needs its own approval and registration. Keep a dedicated kubeconfig with explicit trust and network access restricted to staging.
2. Bind the Step 10 original-destination result and the Step 34 SI artifact promotion to this cluster UID in the immutable release registration. Validate the signed image and configuration references using the existing [workload release procedure](workload-rollout.md). Register the database restore exercise, distinct Redis TLS and ACL roles, the historical ID watermark, the secret references and the operator-approved traffic limits. Keep credentials in their owning Secret store.
3. Confirm the Kubernetes API is reachable from the control plane and worker host networks before enabling kube-proxy replacement. Bind the installed Kubernetes and Cilium versions to the platform lock. Use the registered API host and port, the exact device list and IPAM mode in `environments/staging/cilium-platform-values.yaml`. For cluster-pool IPAM, set the operator's IPv4 and IPv6 Pod pools to the approved CIDRs. Record matching per-node Pod CIDRs for Kubernetes IPAM. Verify the VIP, registry, DNS, NTP, storage, CSI, webhook and health-check dependencies against the approved inventory.
4. Confirm that all declared devices support the pinned Cilium dataplane. Prove independent console access for one control-plane and one worker canary, and identify the exact recovery rules before changing host policy. Check that unrelated nodes have no labels that would make them join either canary profile. Keep public DNS and the staging edge closed to general access through Step 56. Confirm no existing business Route is attached before creating or changing the Gateway.

Run the read-only preflight only after the target has been registered and authorized. Use the same distinct context for every live command in the run.

```sh
set -eu
umask 077
: "${STELLAR_STAGING_CONTEXT:?Set the approved staging context}"
: "${STELLAR_RUN_ID:?Allocate a new UUID for this approved rollout}"
: "${STELLAR_ARTIFACT_DIR:?Set the directory containing the locked upstream artifacts}"
: "${STELLAR_SCHEMA_PYTHON:?Set the interpreter with the existing schema dependencies}"

bash acceptance/preflight.sh --context "$STELLAR_STAGING_CONTEXT" --environment staging --read-only
bash acceptance/render.sh --environment staging --offline
bash acceptance/render.sh --environment staging --offline --release-set

staging_phase() {
  "$STELLAR_SCHEMA_PYTHON" -m scripts.checks.staging_runner \
    --context "$STELLAR_STAGING_CONTEXT" --run-id "$STELLAR_RUN_ID" \
    --artifact-dir "$STELLAR_ARTIFACT_DIR" "$@"
}

staging_phase --phase crds
```

The phase command locally reassembles the locked release, checks the pinned Gateway API and Cilium artifacts, and emits a phase summary or a single manifest batch. It uses client-side Kustomize and never calls the cluster API. The approval record must come from an actual staging run. The tool verifies the journal's binding, order and report hashes. Operators demonstrate the underlying checks before recording them.

## SI adapter promotion handoff

Use the existing approved build, Maven promotion and image signature workflow before sealing the release. Compare the promoted `top.egon:stellar-enclosure-component-rpc-tianshu-adapter:0.0.1` bytes read back from the artifact repository with the build selected for promotion. Write the reviewed read-back JAR to `.private/inputs/staging/si-promotion/adapter.jar`. Keep the repository and image provenance observations in the approved evidence store. Promotion evidence comes from the repository read-back after the selected build is released.

For each locked consumer, verify the image signature and source commit for the exact digest reference, then obtain the actual Boot JAR from that verified image. Use the same observation for multiple roles only when their image reference and source commit are identical. Run the offline inspector against that Boot JAR and the saved Maven read-back.

```sh
: "${STELLAR_SI_CONSUMER_BOOT_JAR:?Set the Boot JAR from the verified image}"
"$STELLAR_SCHEMA_PYTHON" -m scripts.evidence.si_artifact_promotion \
  --adapter .private/inputs/staging/si-promotion/adapter.jar \
  --boot-jar "$STELLAR_SI_CONSUMER_BOOT_JAR"
```

The inspector prints the Maven coordinate and observed adapter and Boot JAR SHA-256. It verifies the fixed SI wire, packaging and matching nested JAR bytes. The command reads local files and emits measurements. The reviewers bind the observations to the verified repository and image reads.

Seal the reviewed `environments/staging/evidence/siArtifactPromotion.json` by its exact file SHA-256 under `release-set.lock.json.evidence.siArtifactPromotion`. Use these fields.

| Object | Required fields |
| --- | --- |
| Receipt | `schemaVersion=1`, `environment=staging`, registered `context` and `clusterUid`, `gate=siArtifactPromotion`, `result=verified`, `scope=staging-registry-promotion`, `artifact`, `consumers` |
| Maven artifact | `coordinate`, Components `sourceCommit`, `buildSha256`, `repositorySha256`, and `repositoryEvidenceSha256` for the reviewed read-back record |
| Each consumer | Exact locked `image` digest reference and application `sourceCommit`, measured `bootJarSha256` and `adapterSha256`, and `imageEvidenceSha256` for the approved signature, provenance and extraction observation |

The `consumers` object is keyed by namespace and Deployment name. Include `platform-prod/tianshu-admin-stable`, `platform-prod/tianshu-admin-canary`, `platform-system/tianshu-config`, `platform-system/tianshu-config-publisher`, `platform-system/tianshu-observer`, `platform-prod/yuheng-admin`, `platform-system/yuheng-publisher`, `apps-prod/mcp-access-service`, and `apps-prod/tianji-agent-api`. Include roles reserved at zero replicas. A changed consumer image or source commit requires a reviewed observation for the new bytes and a resealed release.

## Original-destination candidate handoff

Keep the candidate work on an independently authorized staging foundation with the same registered target, pinned Cilium version and intended Cilium values. The release gate ties this evidence to the input lock before application deployment. Keep the candidate client, backend, policy and cleanup approval narrowly scoped to the experiment.

Use [the Step 10 candidate](../../experiments/service-address-guard/README.md) and the durable node entrypoints after the environment is registered. The two node commands run locally on the selected Linux worker. Register current boot IDs by node name in `cluster.json.guardBootIds`. Prepare one binding from the candidate schema using the current node identity, local Linux boot clock, Pod binding and approved dependencies. Set `STELLAR_GUARD_BINDING` to its private JSON path and `STELLAR_GUARD_NODE` to the registered node name.

```sh
bash experiments/service-address-guard/preflight.sh --environment staging --synthetic-only \
  --context "$STELLAR_STAGING_CONTEXT" --node "$STELLAR_GUARD_NODE" --binding "$STELLAR_GUARD_BINDING"

mkdir -p .private/guard-candidate
bash experiments/service-address-guard/probe.sh --environment staging --synthetic-only \
  --context "$STELLAR_STAGING_CONTEXT" --node "$STELLAR_GUARD_NODE" --binding "$STELLAR_GUARD_BINDING" \
  --build-dir .private/guard-candidate/candidate-worker-one
```

The first result attests to the local tool, node and binding checks. The second records the output digest of the private candidate build after the boot, lease and BTF are checked again. The worker uses its installed Linux toolchain. The wrappers do not register targets, mutate cluster state, attach hooks or remove quarantine. Use the separate authorized node test procedure and verified guard implementation to produce the runtime observations. Keep the candidate checkout and private evidence locked to the approving owner.

The reviewed `originalDestination.json` includes schema version 1, staging context, cluster UID, `gate=originalDestination`, `result=verified`, `scope=dedicated-staging-candidate`, and the input fingerprint returned by `probe.sh --input-scope` for the selected registered context. For every registered node include its UID, boot ID, exact tool and kernel versions, BTF, compiled object and policy digests, epoch, exact attached hooks, Cilium version, observation freshness window and cleanup evidence digest. Provide all support-matrix cases with original and policy observations, exact attempt and handler counts and a digest referring to the sanitized underlying proof. Verify common source identity for the paired paths, distinct placement for cross-node probes, and closure of prior connections for the fenced paths. The verifier rejects omitted cases, synthetic build status, boot drift and expired evidence. Use the matching [evidence contract](../../scripts/evidence/original_destination.py) for field names and required observations.

```sh
bash experiments/service-address-guard/probe.sh --environment staging --synthetic-only \
  --context "$STELLAR_STAGING_CONTEXT" --evidence .private/guard-candidate/reviewed.json
```

After independent approval, place the unchanged reviewed receipt at `environments/staging/evidence/originalDestination.json` in the controlled release checkout and seal its exact SHA-256 as `release-set.lock.json.evidence.originalDestination`. The offline phase driver verifies the receipt against the current locked inputs and all registered nodes before preparing a phase. If the release inputs or registered boot state change, repeat the qualification where required and start a new locked run. A case that was tested as disabled stays disabled. Retain any unverified or dequalified workloads in quarantine.

## Deploy in order

Apply one batch at a time. Recheck the registered target and the current phase before each write. Once the GVK and destination namespaces exist, run a server-side dry-run on the exact batch. Keep the approved batch bytes through the subsequent apply. Leave concurrent deployers paused and keep field conflicts visible.

```sh
run_dir=".private/staging/$STELLAR_RUN_ID"
mkdir -p "$run_dir"
batch="$run_dir/crds.gateway-crds.yaml"
staging_phase --phase crds --batch gateway-crds > "$batch"

kubectl --context "$STELLAR_STAGING_CONTEXT" apply --server-side \
  --dry-run=server --field-manager=stellar-platform-staging -f "$batch"
kubectl --context "$STELLAR_STAGING_CONTEXT" apply --server-side \
  --field-manager=stellar-platform-staging -f "$batch"
kubectl --context "$STELLAR_STAGING_CONTEXT" wait --for=condition=Established \
  --timeout=120s -f "$batch"
```

| Phase | Batches and action | Required observations before advancing |
| --- | --- | --- |
| `crds` | Apply `gateway-crds` from the locked Gateway API standard artifact. | `dedicated-target` records preflight identity. `gateway-crds-established` verifies discovery and Established on each named CRD. `api-bootstrap` records registered API reachability from the affected hosts before the Cilium install. |
| `cilium` | Install the pinned Cilium Helm release in kube-system with the two locked values files. Get their hashes from `staging_phase --phase cilium`. Keep chart ownership under Helm. | `cilium-node-readiness` records the pinned agent, operator and Envoy on the expected registered nodes and confirms a single Service dataplane. `gateway-class` records the Cilium controller and acceptance of the required class. |
| `identities` | Apply `namespaces`, `rbac`, `admission-policies`, then `admission-bindings`. This includes the upstream Gateway API safe-upgrades admission pair and the staged northbound gate. | `namespaces-and-rbac` records fixed names and least-privilege ServiceAccounts. `admission-denials` verifies rejection of writes to protected labels, rollout fields and routes from an unapproved identity. The staged gate also denies a nonempty northbound parentRefs from the approved publisher. `out-of-band-management` verifies the console before host policy installation. |
| `isolation` | Apply `pod-policies`, then canary `host-policies` under the registered labels. Confirm synthetic storage, projected credentials, Redis ACLs and immutable configuration before workloads. | `data-and-credentials` records restore/fencing and references. `dependency-and-deny-policies` proves the allowed links and default deny. `host-canary` and `original-destination-fence` must cover the actual canaries and any node that will run a protected workload. Extend a host profile only after confirming its canary can be reached and recovered. |
| `inert-entry` | Apply `services-and-grants`, then `gateway`. Validate the registered VIP, TLS Secret reference and ClusterIP backends. | `gateway-and-service-bindings` verifies the unique class, VIP, listener, backend ports and exact grants. `northbound-closed` proves that neither a preexisting nor a newly generated business Route is attached to the Gateway. Keep restored publication intent inactive to avoid a delivery backlog. The staged admission gate independently denies attachment until acceptance. |
| `workloads` | Apply `deployments`, then `scaling-and-disruption`. Before starting an issuing workload, verify its staged Redis authority and the registered target node guard. Quarantine unqualified nodes and Pods. | `workloads-admitted` records current Deployment UID/generation and admitted identity/roles. `guard-qualified-pods` checks actual node assignment and isolation. An unqualified placement halts the run. Workloads that depend on GAMMA may remain NotReady until producer routes exist. |
| `producer-routes` | Apply `service-parent-routes`. Parents are same-namespace stable Services. The versioned Services select their registered backends. | `approved-service-parents` verifies the applied matcher, weights, parent and backend references. `northbound-still-closed` repeats the negative check for attached business routes. |
| `conditions` | Collect read-only status and run bounded synthetic staging probes. This phase has no manifest batch. | `current-gateway-and-route-conditions` binds evidence to live UIDs, generations, parent/controller and observed generations. `current-workload-and-config-receipts` verifies the current Pod identity, config revision, readiness and lease. `cilium-dataplane` checks actual proxy/node applicability and current configuration. `synthetic-probes` covers intended reachability and denial. Step 57 adds the discriminating traffic, failure and WireGuard acceptance. |

For the Helm phase, use the pinned Helm version from `versions.lock.json`. Verify that all three hashes in `ciliumInputs` match immediately before installation. Use the private chart render for offline validation and install the locked chart through Helm. Capture only reviewed results from these commands.

```sh
: "${STELLAR_HELM:?Set the pinned Helm executable}"
"$STELLAR_HELM" upgrade --install cilium "$STELLAR_ARTIFACT_DIR/cilium-1.20.5.tgz" \
  --kube-context "$STELLAR_STAGING_CONTEXT" --namespace kube-system \
  --values environments/staging/cilium-platform-values.yaml \
  --values base/network/cilium-cloud-native-values.yaml \
  --wait --timeout 10m
```

## Record phase evidence

Keep a single writer for `.private/staging/<runId>/journal.json`. Take the six scope fields from the approved phase summary (`schemaVersion`, `environment`, `context`, `clusterUid`, `runId`, `releaseSetSha256`). The journal contains that scope plus the ordered `phases` array. Each completed entry has exactly these fields.

```json
{
  "phase": "crds",
  "inputSha256": "<from the phase summary>",
  "result": "verified",
  "checks": {
    "dedicated-target": "<SHA-256 of crds.dedicated-target.json>",
    "gateway-crds-established": "<SHA-256 of crds.gateway-crds-established.json>",
    "api-bootstrap": "<SHA-256 of crds.api-bootstrap.json>"
  }
}
```

Place each reviewed report at `evidence/<phase>.<check>.json` under the private run directory. Its fields include the six scope fields from the summary, `phase`, `inputSha256`, the exact `check`, `result` equal to `verified`, and a nonempty `observations` list. Record bounded observations with concrete object identity, generation and results where applicable. Use hash references to approved sanitized outputs. Preserve the bytes hashed in the journal, write updates atomically and keep the journal and reports private. A matching hash establishes which report was reviewed. Actual observation and authorization remain the owner’s responsibility.

Keep raw kubeconfigs, certificate and token values, payloads and authority credentials out of retained evidence. Redact and scan material before handoff. Unknown, stale or ambiguous observations block the next batch. After `conditions` is registered, run `staging_phase --check-complete` and preserve the complete journal and release digest for Step 57. Keep the staged northbound gate installed until separately approved synthetic northbound acceptance. Before enabling those cases, recheck the restricted VIP, restore only the original locked `stellar-north-http-route` policy from the Step 55 release, and verify the unchanged Deny binding and all publication constraints. Keep unrelated URL intents inactive.

## Isolate and recover

On any failed command, unexpected identity, unauthorized Route, node drift or unknown condition, halt the run. Record the current phase with its `inputSha256`, `result` equal to `failed` and any available report references in `checks`. The verifier blocks further batches on that run. Keep the edge and writer fences in place. Preserve pending work, configuration receipts, lease ownership, the last safe ID timestamp and withdrawal tombstones.

Use the approved out-of-band canary rollback when host reachability is impaired. Identify the exact node or resource, verify scope again and restore the last verified rule or quarantined state. A previously validated native release may be restored using its original policy, identity, config and image digests. For the first deployment, leave the scope isolated when no prior native release qualifies. Storage restore and ID recovery proceed through the approved bounded procedure. After the owner reviews the fault and recovery proof, allocate a new run ID and re-verify the target and ordered phases.

## Review the observed paths and rehearsal

Use `bash acceptance/staging.sh` with the same explicit `--context`, `--run-id`, and phase options as `staging_runner`. After all phases complete, collect and publish the reports described in the [acceptance contract](../evidence/README.md). Keep collection tied to the actual staged workloads, service account, listener, node, and traffic configuration. Observe each applicable path at the application and Cilium/host boundaries.

Evidence review runs locally against the checked reports. Each command takes the same `--context`, `--run-id`, `--not-before` UTC time and `--acceptance` directory.

| Entry point | Evidence |
| --- | --- |
| `acceptance/network.sh` | Public TLS and management boundaries, Cilium-only inventory, per-path source/host/CIDR controls |
| `acceptance/conditions.sh` | Completed phase journal, accepted and detached URL generations, current config receipts and runtime inventory |
| `acceptance/traffic.sh` | Native h2c and logical quota, per-method GAMMA and northbound windows, node acknowledgements and attempts |
| `acceptance/wireguard.sh` | Same-node plaintext and cross-node wire evidence for all three path classes |
| `acceptance/faults.sh` | Disconnect, withdrawal, degraded auth/config, microsegmentation and Redis Cluster fault and recovery observations |

A suite result is scoped to its tests. Use the complete [one-time handoff review](../migration/cutover-runbook.md) with the independently signed manifest, all test reports, native fallback and inventory to verify the rehearsal. Keep the production maintenance window under its own authorization.
