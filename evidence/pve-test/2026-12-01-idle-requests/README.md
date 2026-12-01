# Idle frontend request release

This release removes idle permission polling, proactive browser token renewal,
focus/reconnect refresh, and business polling from the shared SDK and seven SPAs.
Page entry, explicit refresh, business interaction and permitted failure recovery
remain the request triggers.

## Published SDK

- SDK commit: `ea97edf94db388062989813af4a046b5283c77e3`.
- Shared package: `0.1.9`; Jianshen React SDK: `0.1.3`.
- Protected GitLab pipeline `262` completed before the SPA pipelines.
- Both Nexus `npm-hosted` and `npm-public` tarballs were downloaded and their
  integrity, version, gitHead and shared dependency verified (`sdk-nexus.json`).

## SPA build evidence

All seven protected `dev` pipelines passed their verification and image jobs.
`spa-ci.json` contains the exact source commits and job IDs. `verified-images.json`
pins the immutable Harbor image references. `artifacts/<repository>/` contains
the official permission scanner output, artifact record and file manifest.

The independently downloaded CI archive and Harbor image have matching complete
static file sets. Five managed Web producer candidates preserve the current
permission and metadata digests (`catalog-comparison.json`). Their native catalog
activation must preserve all eight existing Java members.

## Deployment state

SDK and SPA images are published. All five native Web candidates have reached
`READY` without permission expansion (`native-registrations-ready.json`). The
GitOps change pins all seven SPA image digests. The running deployment and final
catalog activations still require their post-rollout observations. Do not treat
the published images alone as evidence of a running deployment.

The first native publisher window closed without any registration, qualification
or activation request. All temporary Jobs, Secrets and plaintext handoffs were
removed; both temporary tenant credentials were rejected after closure. See
`native-window-1-closed.json`.

Jianshen's existing backend initially failed its native read-descriptor request
with `503 OAUTH_AUDIT_DELIVERY_UNAVAILABLE`. Replacing one continuously unready
Jianshen Pod with its unchanged ReplicaSet/image did not resolve the failure.
The actual cause was one Shoubing replica with a terminal Redis Snowflake
issuance lease; it failed before creating audit inbox records. Three real
read-only requests were correlated with that precise server exception. Only
that faulty Shoubing replica was then gracefully replaced with the same
ReplicaSet/image, preserving its continuously healthy peer. The native read
returned HTTP 200 at `2026-12-01T16:35:44Z` with the unchanged active baseline.
See `audit-dependency-recovery.json`. No backend image, configuration, audit check
or authentication check was changed. The initial trigger of the lease loss was
not established.

The temporary CI scheduling adjustment was reverted to the exact original Helm
values after all SDK and SPA jobs succeeded. `runner-restored.json` records the
restored `2Gi` memory request, `6Gi` limit and `64Mi` helper request.

## Remaining sequence

1. Push the seven SPA image changes in the test GitOps overlay to protected `dev`,
   and observe the exact Argo revision and actual Pod digests/readiness.
2. Qualify and atomically activate each complete member set, then read back the
   immutable descriptor and active database pointer.
3. Close and verify the native publisher window, and record final deployment
   receipts here.

No browser network acceptance has been claimed by this evidence package.
