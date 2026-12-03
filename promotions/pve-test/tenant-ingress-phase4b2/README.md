# B2 controlled promotion sources

These complete wave sources are generated from stable-reuse candidate 4a85b764 and the approved 17-HPA maintenance window. They retain original resource identities and remove historical PreSync Jobs and migration ConfigMaps. No Secret object or actual tenant subject is included. The four original active overlay source roots are unchanged.

Only the original A/B/C Applications may adopt these paths after automated sync/self-heal is paused and their full UID/resourceVersion/source snapshots are preserved. Pin the reviewed commit. Selectively synchronize only the 17 HPAs for the freeze; do not synchronize Deployments before new backup readback, exact isolated restore/migration rehearsal, live migration and runtime Secret gates pass. Shared remains on its original path. No prune or force sync.

User-approved B2 confirmation/runbook: [execution contract](../../../evidence/pve-test/2026-12-03-tenant-ingress-phase4b15/b2-runbook.md). A fresh baseline, health and drift checks are mandatory. These source files alone do not record or prove live changes.
