# Phase 4B-1.5 tenant entry stable promotion

[Effective contract](../../../docs/egon/spec/2026-12-03-tenant-ingress-phase4b15/contract.md) · [Execution plan](../../../docs/egon/plans/2026-12-03-01-34-tenant-ingress-phase4b15.md)

The existing five backend Deployments retain their names, selectors, legacy Service and Route destinations, container ports, and application probes. The upgraded Pods have the additional `stellar.io/entry-variant=tenant-ingress` label. Each entry Service and the private authority Service requires that label and `release=stable`. The standalone publisher remains at zero replicas. The four new web Deployments retain two replicas each. The existing Shoubing Web Deployment serves the approved login assets using its sealed image and existing Service.

## Render and review

From the `platform-deploy` root, fill an owner-only copy of [parameters.template.json](parameters.template.json) outside the repository. Record the actual environment inputs in the protected execution sheet. Use the five per-role JAR digests for `artifactDigests` and ten immutable Harbor image references for `images`. The three existing TianShu system roles use the TianShu image's bare OCI digest for their artifact environment field. The Admin and stopped canary use the JAR digest. The existing ordinary Yuheng publisher retains its image and runtime configuration. The independent tenant-entry publisher uses the sealed Yuheng image.

```sh
umask 077
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b15/test_render.py
UV_CACHE_DIR=/tmp/stellar-phase0-uv-cache uv run --offline --with pyyaml==6.0.4 --with jsonschema==4.26.0 \
  python candidates/pve-test/tenant-ingress-phase4b15/render.py \
  --parameters "$TENANT_ENTRY_PARAMETERS" --output-dir "$TENANT_ENTRY_OUT" \
  --gateway-baseline "$TENANT_ENTRY_GATEWAY_READBACK"
```

The renderer invokes only local Kustomize. It writes a new protected directory and leaves the inputs untouched. Keep the prepared bundle outside Git until the release owner reviews the allowed Git content. The actual administration subjects, any credential values, and the desired document remain private. A structural-only render may use clearly labelled check fixtures for unapproved execution inputs. It never qualifies as the B2 execution input.

| Output | Ownership and purpose |
| --- | --- |
| `00-route-namespace.yaml` | Independent namespace with the live test namespace's admission labels. |
| `10-access-and-policy.yaml` | Independent least-privilege SA, roles, grants, admission and port-scoped Cilium rules. |
| `20-stable-updates.yaml` | Review and server-dry-run preview of the five existing Deployment updates. The original Argo Applications own these Deployments. |
| `21-entry-services-and-authority.yaml` | Five 18128 Services and the private TianShu 18443 Service and proxy ConfigMap. |
| `30-static-candidates.yaml` | Four new path-specific static Deployments and Services. |
| `40-gateway-listener-fragment.yaml`, optional `40-gateway-listener.patch.json` | The independent Gateway owner's proposed listener and fresh readback-bound append CAS. |
| `50-publisher-candidate.yaml` | Independent publisher repository digest, infra02 placement, zero replicas. |
| `60-two-tenant-desired.yaml` | Private proposal for the TianShu contract. The document is outside Kubernetes submission and Git. |
| `promotions/wave-{a,b,c}`, `promotions/review.json` | Reproducible complete hook-free waves, four original source rendering digests, removed migration inventory and HPA maintenance profile. |

## Preflight and controlled rollout

- `BOOTSTRAP_DENY` takes empty trusted and startup peer CIDR arrays. The 18128 Spring JSON setting explicitly binds an empty list at higher priority than mounted configuration. Preserve the old application startup, readiness and liveness checks. The 18129 access policy only grants the dedicated publisher identity and keeps explicit port-scoped denies for other sources. No kubelet CIDR is admitted for 18129. The upgraded marker does not authorize publication until receiver peer, TLS and runtime evidence is approved.
- `MEASURED` requires reviewed, nonempty trusted CIDRs for all five receivers and a protected `peerEvidenceRef`. Record the actual socket peer of the Gateway path according to the effective contract. Revalidate allow and deny paths, identity, digest and all Ready instances before publishing any new Route.
- Set `hpaWindow.evidenceRef` to the fresh protected readback and `hpaWindow.replicas` to the 17 exact current Deployment counts by namespace/HPA name. The maintenance wave sets each HPA's `minReplicas=maxReplicas` and its target Deployment's `spec.replicas` to the same confirmed count. The stable review preview uses those counts too. Confirm that current Ready, desired and actual replica counts agree before source coordination. Existing Application owners continue to adjust the rollout through the reviewed Argo procedure. The five planned post-maintenance caps in the review report are a separate PG scenario. Release of the freeze requires a separate scheduling and connection-budget review.
- Preserve the existing Argo Applications and their ownership of old Deployment, Service and Route resources. The three generated paths are independent of the four active roots. After B2 approval, the existing Application owners coordinate the source transition and target the necessary sync resources in order. The full waves contain no historic migration or grant hooks. Apply the HPA maintenance profile first. Sequence the Jianshen relocation before adding the TianShu authority sidecar, preserving Jianshen's original `maxSurge: 0`, `maxUnavailable: 1` and pod anti-affinity. Confirm the infra01 reservation after Jianshen terminates there. Recheck the legacy endpoints after each rollout. The Gateways and published Routes still have distinct owners.
- Keep the publisher scaled to zero through infrastructure and compatibility work. Freeze the affected producers with their owners, use the approved database/qualification runbooks, and keep the TianShu canary at zero. Bind DNS and Gateway only after the approved readback, endpoint and TLS checks. Use the rollout and recovery instructions in the execution plan for source rollback and runtime compatibility.

The tests verify render semantics, hook removal and byte-equivalent original source roots. Server dry-run can verify target API admission and the Gateway CAS. It leaves the actual workload rollout, Cilium verdicts, socket peers, certificates, DNS and tenant acceptance pending.

The stable-port policies use Cilium's explicit deny precedence and preserve the existing ingress default-mode decision. [Cilium policy enforcement](https://docs.cilium.io/en/stable/security/policy/intro/) · [Cilium deny policies](https://docs.cilium.io/en/stable/security/policy/deny/)
