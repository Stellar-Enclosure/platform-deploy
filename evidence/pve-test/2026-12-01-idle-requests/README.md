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

The SDK and all seven SPAs are published and deployed to the internal `pve-test`
environment. The deployment commit is
`a6d379a2ef44cba85425e633ceca71ddae83fbf7`. At `2026-12-01T16:53:39Z`, Argo Waves
A/B/C were all `Synced` / `Healthy` at that exact revision. Each SPA had 2/2 Ready
replicas; all 14 runtime image IDs matched the pinned artifacts. The eight Java
member workloads retained their existing images and were Ready. See
`rollout-receipt.json`. Eight SDK/SPA source repositories were also independently
read back from protected internal `dev` (`source-remotes-verified.json`).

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

The existing Tianshu configuration publisher and Yuheng publisher also had
terminal Snowflake renewal failures at `13:56:34Z` and `13:56:49Z`, before the
deployment change. Each unavailable process was replaced exactly once with
UID/resourceVersion preconditions. Their ReplicaSets, Pod templates and image
digests were preserved, and both became Ready before catalog activation. See
`publisher-recovery-receipt.json`.

The temporary CI scheduling adjustment was reverted to the exact original Helm
values after all SDK and SPA jobs succeeded. `runner-restored.json` records the
restored `2Gi` memory request, `6Gi` limit and `64Mi` helper request.

## Completed native catalog activation

All five Web candidates reached `READY` with empty, non-expanding server diffs.
After observing the running artifacts, the complete member sets received fresh
qualifications and were atomically activated through the native API. Immutable
descriptors and SQL active pointers agreed member by member. The versions,
source/build and artifact digests of all eight Java members were preserved.
All 13 members retained their policy and metadata digests. See
`catalog-activation-receipt.json` and `final-validation.json`.

| Web producer | Scope | Web version | Active revision |
| --- | --- | --- | --- |
| tianquan-shoubing-web | 81000002 | 7 | 11 |
| tianquan-jianshen-web | 81000003 | 5 | 9 |
| yuheng-web | 81000004 | 3 | 3 |
| yaoguang-web | 81000005 | 6 | 7 |
| tianji-web | 81000006 | 3 | 3 |

The second native window closed at `2026-12-01T16:56:16Z`. Native closure disabled
four temporary clients, two source resources and two target grants. Both
available temporary tenant credentials returned `401 invalid_client`. Temporary
Jobs, Secrets and plaintext copies were all zero, and the supervisor lock was
released (`window-closure-receipt.json`). Earlier registration/window snapshots
are historical observations, not the final authorization state.

No browser network acceptance has been claimed by this evidence package.
