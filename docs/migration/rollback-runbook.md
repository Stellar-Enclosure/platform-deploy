# Native recovery

Preserve the sole owner and safety fences throughout recovery. Each recovery point has a prior verified Cilium-native release and an independently restored data checkpoint. Recover the initial native deployment from its pre-sealed native fallback.

| State | Immediate action | Required evidence to resume |
| --- | --- | --- |
| Before exclusive handoff | Keep the target in maintenance. Keep the old writer and candidate activation state within the approved freeze. | Reconcile the final export, current fence state, and all missing gate observations. |
| After exclusive handoff | Freeze new writes, publishers and worker claims. Drain or checkpoint outstanding work. Keep legacy ingress and identities fenced. | Verify exact fallback image, Route, policy and config hashes, data checkpoint, and forward-compatible schema. |
| Recovered release or forward fix | Move the single ownership set only after the replacement is proven. Probe internal and external paths and newly applicable policies. | Fallback has passed the applicable tests, observes withdrawal and quota state, and exceeds the existing Redis issuance watermark. |

The fallback bundle contains a native manifest plus the pinned, readable image archive, routes, policies, configuration and data checkpoint artifacts. Keep the fallback in an environment-accessible immutable store and make its reviewed bytes available to the local gate. A digest or image tag on its own does not establish restorability. An isolated restoration must demonstrate usable images and matching listener, grants, Services, configuration and data state using the safe checkpoint. Maintain Cilium as the gateway and traffic plane.

Prefer a rehearsed forward fix when data state cannot be reversed safely. When the DBA chooses point-in-time recovery, record the recovery point and reconcile commit cursors, run checkpoints, consumed approval events, withdrawn Route tombstones, idempotency, and settled quotas against post-handoff operations. Applied DDL and PVC history remain protected. Legacy DDC and the Java proxy are retired assets and stay out of native recovery.

Bind the fallback to the same registered Redis authorities and pools. Before another process can issue, fence abandoned owners and workers, prove current Redis Cluster authority and generation, and preserve a verified upper bound for every shared ID domain. Restoring old lease keys gives a stale owner no claim. Reused machines generate IDs only above the recovered bounds. Keep the workload in maintenance when authority, history, or owner state is uncertain.
