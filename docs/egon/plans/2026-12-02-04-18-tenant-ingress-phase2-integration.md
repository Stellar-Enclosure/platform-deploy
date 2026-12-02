# Phase 2 parent integration execution plan

| Field | Value |
| --- | --- |
| Document | 2026-12-02-04-18-tenant-ingress-phase2-integration.md |
| Template Version | 6 |
| Status | Review |
| Created | 2026-12-02 04:18 America/Puerto_Rico |
| Updated | 2026-12-02 04:18 America/Puerto_Rico |
| Owner | root integration owner |
| Repository | Stellar-Enclosure workspace; repository-local commit boundaries |
| Scope | Parent-owned Phase 2 integration files only; shared issuer/snapshot owners have separate execution records |
| Source Requirement | Current user approval of Phase 1 and explicit Phase 2 implementation, message msg_01a235ab-d64f-77d2-8650-4f5658c0857f |
| Baseline Revision | Phase 2 baseline.json: Portal 2eef8e3, Jianshen 5824a7b, Yuheng 735fe0c, platform-deploy bf59ef1 |
| Implements Spec | [Approved Phase 0 contract](../spec/2026-12-02-tenant-ingress-phase0/contract.md) |
| Spec Status | Approved — 原契约及本轮 Phase 2 修订均获用户明确批准；Phase 1 已批准，当前实施 Phase 2 |
| Spec Revision | tenant-ingress-phase0-v1 + phase2-compat-v1 |
| Effective Specs | [Contract](../spec/2026-12-02-tenant-ingress-phase0/contract.md), [Routes](../spec/2026-12-02-tenant-ingress-phase0/routes.md) |
| Depends On Plans | None |
| Supersedes | None |
| Superseded By | None |
| Related Plans | [Starter execution record](../../../../tianquan-shoubing-service/docs/egon/plans/2026-12-02-04-15-tenant-ingress-phase2-core.md), [RBAC delegated USER proof](../../../../tianquan-jianshen-service/docs/egon/plan/2026-12-02-tenant-ingress-phase2-rbac-proof.md) |

## 1. Summary

Integrate the already approved domain issuer and common snapshot boundary into the parent-owned Portal, Jianshen and Yuheng paths. The user has authorized Phase 2 execution. The Review label is a structural planning label and adds no new approval gate. Phase 1 frontend/build/candidate edits remain uncommitted. No Phase 3 writer or Phase 4 K8s publisher/cutover is included.

## 2. Target Spec and Effective Design

Contract sections 1.1, 2, 3, 4 and T04/T05/T06 govern this subset. Source-backed companion work owns the common starter, Shoubing issuer, Tianshu authoritative read store/config/feed and Yaoguang avatar. The shared ingress signatures are locked before consuming modules compile. Cross-repository implementation contributions may progress independently under the user AGENTS parallel-work instruction; final verification/commits remain ordered after common-artifact integration.

## 3. Effective Requirements and Acceptance

| Alias | Accepted source | Acceptance |
| --- | --- | --- |
| PLAN-REQ-001 | Contract 1.1 avatar consumer | Same-origin exact new/legacy avatar URLs use configured credential authority; no prefix duplication or cross-host bearer |
| PLAN-REQ-002 | Contract 2/3, T04/T06 | Pinned Portal tuple reaches the explicit verified identity tenant; wrong tuple is rejected before facts queries; legacy chain remains |
| PLAN-REQ-003 | Contract 3, T05 | Dedicated connector identity/physical peer/original Host precede forwarding; default-off and old-port refusal remain |
| PLAN-REQ-004 | Contract 6/7 and user Phase boundary | Evidence distinguishes isolated checks and runtime gates; all Phase 1 artifacts and old overlays preserved |

## 4. Implementation Strategy and Dependency Order

Tests first for changed avatar/directory behavior, shared pure URL classification next, then application-owned transport and the smallest dedicated Portal chain handoff. The common module owns lease and JWT policy, while Admin modules own Tomcat types. Repository-local commits are a commit set because the workspace is not a Git repository; Portal Phase 1 overlapping work stays pending user review.

### 4.5 Spec Simplicity and Implementation-necessity Audit

| Spec element | Spec necessity verdict/section | Current repository evidence |
| --- | --- | --- |
| Shared URL classification | Required contract 1.1 consumption | Two current private-avatar checks recognize only old root paths |
| Dedicated Portal overload | Required sections 2/3 | Current PortalDirectoryService refuses all tenants except one legacy deployment tenant |
| Thin Tomcat adapters | Required section 3 | Admin WebMVC has typed Tomcat; starter has no compile Tomcat types |
| Candidate-only activation notes | Required phase boundary | Existing overlay baseline recorded; no live mutation authorized here |

### 4.6 Change-unit Dependency Matrix

| Change unit | Requirements | Proof/RED point |
| --- | --- | --- |
| Avatar consumer | PLAN-REQ-001 | Old code rejects /portal URL and renders unauthenticated img; test then helper and consumers |
| Portal directory | PLAN-REQ-002 | Old fixed-tenant guard rejects pinned tenant 11; reuse facts/catalog pipeline after guard |
| Typed transport | PLAN-REQ-003 | Real two-socket probe, port/default/conflict matrix; common capture API prerequisite |
| Delivery | PLAN-REQ-004 | Hash Phase 1/old overlays and retain no-apply boundary |

### 4.7 Java, Spring, and Egon-COLA Implementation Standards

| Concern | Current repository evidence | Effective Spec decision |
| --- | --- | --- |
| Architecture | Existing admin Controller/Service/Repository tree | Preserve current structure and MP/DDL owning boundaries |
| Value models | Shared ingress VO records, existing IdentityPrincipal | Pass immutable request context, do not add global Tenant ThreadLocal |
| Validation | Shared filter/guard owns untrusted HTTP input | Local dedicated Portal service guards only its own tuple handoff |
| Beans/injection | Existing Boot/Spring/Lombok dependencies | Explicit names, Slf4j; Service required constructor with Autowired; pure filter constructor through Lombok |

| Need | Candidates inspected | Exact evidence | Fit/gap | Decision |
| --- | --- | --- | --- | --- |
| OAuth/lease | Existing Shoubing starter | TenantIngressRequestContextVO, TenantIngressPrincipalGuard, IdpBearerAuthenticationFilter | Shared API handles crypto/authority/audit before context install | Reuse |
| Tomcat | Existing admin WebMVC | Boot4 TomcatServletWebServerFactory, getEngineValves/addAdditionalConnectors | Transport types absent from starter compile graph | Thin admin adapters without POM changes |
| Persistence | Existing PortalDirectoryFactsRepository/catalog | Explicit identity.tenantId queries and repeatable-read recheck | No new parent-owned schema or write needed | Reuse, no JPA/MP migration expansion |
| Mapping/JSON | Existing ResultRecord and endpoint mapper | Existing directory view serialization | No new cross-layer converter or JSON library needed | Preserve established response path |

### 4.8 User-mandated Java Rule Implementation Matrix

| Literal rule | Spec source | Repository evidence | Exact files and order | Implementation obligations | Validation gate | Steps | Status/blocker |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Rule 1 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Use role-specific Configuration, Endpoint, Service, VO names | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 2 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Trust shared admission validation and guard the dedicated service tuple once | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 3 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Use immutable shared VO and Lombok Service constructor; retain established mapping | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 4 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Named Beans and Slf4j; required constructor with Autowired on managed Service | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 5 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Only JDK and existing managed framework utilities | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 6 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Existing Jackson ResultRecord envelope; no alternate JSON stack | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 7 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | New connector off by default; no existing environment overlay edit | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 9 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Keep thin transport adapter and direct service overload; reuse source SPI | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 10 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Retain Instant credential expiry; no new date/calendar conversion | Compile, focused tests and diff audit | Step 1 | PASS design decision |
| Rule 11 | Effective project Java/CQE contract | Existing admin sources and shared ingress API | Ordered files in Step 1 | Preserve current admin architecture and common starter direction; no new business persistence or event | Compile, focused tests and diff audit | Step 1 | PASS design decision |

### 4.9 Time semantics and conversion contract

Time contract: Required

| Time ID | Fields/symbols | Semantics | Java/runtime type | Storage policy | Wire policy | Business zone source | Display zone source | Boundary / DST rules | Precision / Clock | Compatibility | Verification |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| TIME-001 | IdentityPrincipal.expiresAt, directory result expiresAt | Occurred instant | Instant | Not persisted | UTC Z | UTC credential instant | No new UI date rendering | Expiry rejects nonfuture results, independent of DST | Existing injected clock/facts observation; Instant precision | Existing legacy and pinned paths share expiry semantics | TEST-001 PortalDirectoryServiceTest, Step 1 |

## 5. Change File Tree

- `MODIFY yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayAdminSecurityConfiguration.java` — preserve ingress error envelope; Step 1; PLAN-REQ-003.

All paths below are workspace-relative and map to their owning repository for Git operations.
- `CREATE portal/src/auth/portalAvatar.test.tsx` — Portal private avatar paths; Step 1; PLAN-REQ-001.
- `CREATE portal/src/auth/portalAvatarPath.ts` — portalAvatarPath; Step 1; PLAN-REQ-001.
- `MODIFY portal/src/auth/portalAuth.ts` — createPortalAuth.loadAvatar; Step 1; PLAN-REQ-001.
- `MODIFY portal/src/pages/PortalProfilePage.tsx` — ProfileAvatar; Step 1; PLAN-REQ-001.
- `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryServiceTest.java` — PortalDirectoryServiceTest; Step 1; PLAN-REQ-002.
- `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfigurationTest.java` — TianquanTenantIngressConfigurationTest; Step 1; PLAN-REQ-003.
- `CREATE yuheng-service/stellar-enclosure-yuheng-admin/src/test/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfigurationTest.java` — GatewayTenantIngressConfigurationTest; Step 1; PLAN-REQ-003.
- `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryService.java` — PortalDirectoryService.current; Step 1; PLAN-REQ-002.
- `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryEndpoint.java` — PortalDirectoryEndpoint.doFilterInternal; Step 1; PLAN-REQ-002.
- `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/PortalDirectorySecurityConfiguration.java` — portalDirectorySecurityFilterChain and allowed; Step 1; PLAN-REQ-002.
- `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfiguration.java` — TianquanTenantIngressConfiguration.configure; Step 1; PLAN-REQ-003.
- `CREATE yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfiguration.java` — GatewayTenantIngressConfiguration.configure; Step 1; PLAN-REQ-003.
- `CREATE platform-deploy/candidates/pve-test/tenant-entry-backend/README.md` — Phase 2 backend candidate activation contract; Step 1; PLAN-REQ-004.

## 6. Prerequisites, Constraints, and Plan Clarifications

Review amendment: exact raw lowercase avatar paths and protected-address placeholders; only enabled Web issuer bindings enter the new directory; bound explicit NONE and absence of RemoteIpValve are required; a pure Gateway error-body helper preserves the existing envelope. These are intent-preserving fixes to contract sections 1.1/3, with focused regression cases.

Shared starter jar is installed to the configured local Maven repository before consumer verification. Java 25, existing Boot 4.1.2/Tomcat 11.0.27 and Node24 toolchain are reused. No dependency changes. Existing Phase 1 file hashes and 69 overlays are in baseline.json. Only disposable local services/browsers may run. Actual Cilium ingress identity, EndpointSlices and online route activation remain Phase 4 runtime gates. Exact current default-off property names come from TenantIngressProperties.

## 7. Ordered File-by-file Implementation Steps

### Step 1 — Integrate the approved Phase 2 consumer boundaries

- Requirements: PLAN-REQ-001, PLAN-REQ-002, PLAN-REQ-003, PLAN-REQ-004
- Dependencies: Approved contract and shared starter API/installed artifact; companion owners independently validate their source before final integration
- Baseline state: baseline.json records per-repo HEAD and Phase 1 pending edits; legacy fixed Portal tenant and root avatar path guards
- Observable outcome: The new request-pinned Portal chain and private avatar paths work while existing deployment paths retain their explicit legacy binding
- End state: Tests pass on the integrated candidate, old overlays match baseline, all runtime-only acceptance gaps recorded without Phase 3/4 changes
- Test-first gate: Required for avatar and directory behavior; transport-only wiring uses real socket acceptance matrix
- Manual Checks: MC-ARCH-001, MC-REUSE-001, MC-DEP-001, MC-NAME-001, MC-VALID-001, MC-MODEL-001, MC-CONVERT-001, MC-LOG-001, MC-BEAN-001, MC-UTIL-001, MC-JSON-001, MC-TIME-001, MC-CONFIG-001, MC-PATTERN-001, MC-SCOPE-001, MC-TEST-001, MC-BLOCKER-001
- Literal Rules: Rule 1, Rule 2, Rule 3, Rule 4, Rule 5, Rule 6, Rule 7, Rule 9, Rule 10, Rule 11
- Ordered files:

#### File 1 — `CREATE portal/src/auth/portalAvatar.test.tsx`

- Purpose: Prove the old prefix failure before changing credential dispatch
- Symbols: Portal private avatar paths
- Repository evidence: portalAuth.loadAvatar and ProfileAvatar currently recognize only root /api paths
- Dependencies and consumers: Portal private avatar paths participates in PLAN-REQ-001; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-001.
- Contract/signature changes: Exercise the two registered UUID paths, reject cross-origin/credentials/query/hash/extra path and render the new prefix through authenticated Blob fetch; prove object URL cleanup.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Exercise the two registered UUID paths, reject cross-origin/credentials/query/hash/extra path and render the new prefix through authenticated Blob fetch; prove object URL cleanup.
- Verification contribution: npm test -- src/auth/portalAvatar.test.tsx
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 2 — `CREATE portal/src/auth/portalAvatarPath.ts`

- Purpose: Share one narrow same-origin URL classification between rendering and fetch
- Symbols: portalAvatarPath
- Repository evidence: portalAuth.ts and PortalProfilePage.tsx duplicate pathname checks
- Dependencies and consumers: portalAvatarPath participates in PLAN-REQ-001; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-001.
- Contract/signature changes: Return only the logical /api/v1/portal/files/avatar/UUID for exact root and /portal variants; reject URL credentials, query, fragment, controls and malformed URLs without rendering failure.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Return only the logical /api/v1/portal/files/avatar/UUID for exact root and /portal variants; reject URL credentials, query, fragment, controls and malformed URLs without rendering failure.
- Verification contribution: portalAvatar.test.tsx
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 3 — `MODIFY portal/src/auth/portalAuth.ts`

- Purpose: Keep the established SDK credential authority and API prefix
- Symbols: createPortalAuth.loadAvatar
- Repository evidence: Existing authority.apiBaseUrl already applies the configured /portal prefix
- Dependencies and consumers: createPortalAuth.loadAvatar participates in PLAN-REQ-001; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-001.
- Contract/signature changes: Resolve avatar logical path through portalAvatarPath and pass that path to requestBlob; do not attach new credentials to another Host or duplicate /portal.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Resolve avatar logical path through portalAvatarPath and pass that path to requestBlob; do not attach new credentials to another Host or duplicate /portal.
- Verification contribution: portalAvatar.test.tsx plus formal-lock browser fixture
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 4 — `MODIFY portal/src/pages/PortalProfilePage.tsx`

- Purpose: Consume the newly returned private URL through the existing authenticated fetch
- Symbols: ProfileAvatar
- Repository evidence: ProfileAvatar currently renders new /portal URLs as direct img src
- Dependencies and consumers: ProfileAvatar participates in PLAN-REQ-001; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-001.
- Contract/signature changes: Use the same helper to classify private URLs; retain cancellation and Blob revocation and preserve the existing account UI and Phase 1 build/layout files.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Use the same helper to classify private URLs; retain cancellation and Blob revocation and preserve the existing account UI and Phase 1 build/layout files.
- Verification contribution: portalAvatar.test.tsx
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 5 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryServiceTest.java`

- Purpose: Prove pinned tenant/resource acceptance and mismatch refusal before database work
- Symbols: PortalDirectoryServiceTest
- Repository evidence: Existing tests cover fixed legacy tenant 10 and resource
- Dependencies and consumers: PortalDirectoryServiceTest participates in PLAN-REQ-002; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-002.
- Contract/signature changes: Add a successful distinct tenant 11 with only snapshot-enabled configured apps and reject wrong tenant, audience and app without facts/catalog reads.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Add a successful distinct tenant 11 with only snapshot-enabled configured apps and reject wrong tenant, audience and app without facts/catalog reads.
- Verification contribution: mvn -o -pl stellar-enclosure-tianquan-jianshen-admin -am -Dtest=PortalDirectoryServiceTest -Dsurefire.failIfNoSpecifiedTests=false test
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 6 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfigurationTest.java`

- Purpose: Verify actual connector identity and physical peer capture
- Symbols: TianquanTenantIngressConfigurationTest
- Repository evidence: Admin already consumes Boot 4.1.2 and Tomcat 11.0.27 via WebMVC
- Dependencies and consumers: TianquanTenantIngressConfigurationTest participates in PLAN-REQ-003; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-003.
- Contract/signature changes: Assert configured 18128/default off/conflict/forwarding rejection; run two ephemeral loopback Tomcat sockets and a later rewriting Valve, checking original authority, peer and connector instance.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Assert configured 18128/default off/conflict/forwarding rejection; run two ephemeral loopback Tomcat sockets and a later rewriting Valve, checking original authority, peer and connector instance.
- Verification contribution: TianquanTenantIngressConfigurationTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 7 — `CREATE yuheng-service/stellar-enclosure-yuheng-admin/src/test/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfigurationTest.java`

- Purpose: Verify the second consuming Admin transport
- Symbols: GatewayTenantIngressConfigurationTest
- Repository evidence: Gateway Admin already consumes the same Boot/Tomcat transport
- Dependencies and consumers: GatewayTenantIngressConfigurationTest participates in PLAN-REQ-003; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-003.
- Contract/signature changes: Run the same actual two-connector capture and configuration boundaries in the Gateway module without loading its production database or K8s.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Run the same actual two-connector capture and configuration boundaries in the Gateway module without loading its production database or K8s.
- Verification contribution: GatewayTenantIngressConfigurationTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 8 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryService.java`

- Purpose: Accept the new pinned Portal tuple while preserving old deployment guard
- Symbols: PortalDirectoryService.current
- Repository evidence: Existing service queries facts explicitly by verified identity tenant and has a fixed legacy guard
- Dependencies and consumers: PortalDirectoryService.current participates in PLAN-REQ-002; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-002.
- Contract/signature changes: Keep legacy current(identity); add current(identity, ingress) checking Portal BUSINESS tenant/audience, intersect snapshot enabled apps with configured directory apps, then reuse existing fact/recheck/catalog order and credential expiry. Use named Service, Slf4j and Lombok required constructor with explicit Autowired.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Keep legacy current(identity); add current(identity, ingress) checking Portal BUSINESS tenant/audience, intersect snapshot enabled apps with configured directory apps, then reuse existing fact/recheck/catalog order and credential expiry. Use named Service, Slf4j and Lombok required constructor with explicit Autowired.
- Verification contribution: PortalDirectoryServiceTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 9 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryEndpoint.java`

- Purpose: Pass the captured request snapshot into the service
- Symbols: PortalDirectoryEndpoint.doFilterInternal
- Repository evidence: Dedicated Endpoint runs after AuthorizationFilter and currently calls current(identity)
- Dependencies and consumers: PortalDirectoryEndpoint.doFilterInternal participates in PLAN-REQ-002; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-002.
- Contract/signature changes: Choose the pinned overload only when the request carries verified ingress context; preserve old overload, active runtime policy validation, ResultRecord envelope, no-store and error statuses. Retain explicit constructor behavior through Lombok.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Choose the pinned overload only when the request carries verified ingress context; preserve old overload, active runtime policy validation, ResultRecord envelope, no-store and error statuses. Retain explicit constructor behavior through Lombok.
- Verification contribution: PortalDirectorySecurityChainTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 10 — `MODIFY tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/PortalDirectorySecurityConfiguration.java`

- Purpose: Retain the Portal authorization boundary for a domain issuer
- Symbols: portalDirectorySecurityFilterChain and allowed
- Repository evidence: Dedicated Portal chain has an independent fixed Portal JWT verifier and portal:entry gate
- Dependencies and consumers: portalDirectorySecurityFilterChain and allowed participates in PLAN-REQ-002; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-002.
- Contract/signature changes: Use shared request-aware Bearer verifier; authorize verified USER using pinned Portal tenant/exact issuer/single audience, retain portal:entry and old properties guard when no ingress context. Name configuration/bean and retain existing audit and deployment policy.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Use shared request-aware Bearer verifier; authorize verified USER using pinned Portal tenant/exact issuer/single audience, retain portal:entry and old properties guard when no ingress context. Name configuration/bean and retain existing audit and deployment policy.
- Verification contribution: PortalDirectorySecurityChainTest plus MultiIssuerResourceServerTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 11 — `CREATE tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfiguration.java`

- Purpose: Install a thin application-owned Tomcat adapter
- Symbols: TianquanTenantIngressConfiguration.configure
- Repository evidence: Typed WebServerFactoryCustomizer, factory.addAdditionalConnectors, Engine Valve and Coyote raw MimeHeaders are present in the existing dependencies
- Dependencies and consumers: TianquanTenantIngressConfiguration.configure participates in PLAN-REQ-003; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-003.
- Contract/signature changes: Always capture original transport for old-port refusal, add 18128 only when explicitly enabled, enforce JIANSHEN and forwarding NONE, reject port conflicts, use actual Connector identity/getPeerAddr, reject encoded separators, and prepend capture Valve before forwarding. No new Tomcat dependency in the shared starter.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Always capture original transport for old-port refusal, add 18128 only when explicitly enabled, enforce JIANSHEN and forwarding NONE, reject port conflicts, use actual Connector identity/getPeerAddr, reject encoded separators, and prepend capture Valve before forwarding. No new Tomcat dependency in the shared starter.
- Verification contribution: Corresponding TianquanTenantIngressConfigurationTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 12 — `CREATE yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfiguration.java`

- Purpose: Install a thin application-owned Tomcat adapter
- Symbols: GatewayTenantIngressConfiguration.configure
- Repository evidence: Typed WebServerFactoryCustomizer, factory.addAdditionalConnectors, Engine Valve and Coyote raw MimeHeaders are present in the existing dependencies
- Dependencies and consumers: GatewayTenantIngressConfiguration.configure participates in PLAN-REQ-003; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-003.
- Contract/signature changes: Always capture original transport for old-port refusal, add 18128 only when explicitly enabled, enforce YUHENG and forwarding NONE, reject port conflicts, use actual Connector identity/getPeerAddr, reject encoded separators, and prepend capture Valve before forwarding. No new Tomcat dependency in the shared starter.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: Always capture original transport for old-port refusal, add 18128 only when explicitly enabled, enforce YUHENG and forwarding NONE, reject port conflicts, use actual Connector identity/getPeerAddr, reject encoded separators, and prepend capture Valve before forwarding. No new Tomcat dependency in the shared starter.
- Verification contribution: Corresponding GatewayTenantIngressConfigurationTest
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.

#### File 13 — `CREATE platform-deploy/candidates/pve-test/tenant-entry-backend/README.md`

- Purpose: Document only the candidate configuration and migration inputs
- Symbols: Phase 2 backend candidate activation contract
- Repository evidence: Phase 1 preserves 69 existing overlay hashes and separate web candidates
- Dependencies and consumers: Phase 2 backend candidate activation contract participates in PLAN-REQ-004; existing callers and shared immutable ingress context are preserved; this repository already supplies required framework types.
- Why now: Ordered after the preceding focused test or shared API definition; contributes only to PLAN-REQ-004.
- Contract/signature changes: List per-service receiver, explicit peer CIDRs/control identity/fixed feed URL with the exact existing internal HTTP exception and alias tuples; hold existing overlays, routes and data untouched. Document managed topology upgrade and unsafe old-binary restart after migration.
- Input/output and state mapping: Portal paths map only to the exact registered logical avatar path; directory reads use verified identity tenant and pinned enabled apps; connector captures raw transport before forwarding. No default tenant, new persistence write or event.
- Error and edge behavior: Deny foreign Host/tenant/issuer/audience, malformed private URL or connector configuration before work; retain old explicit bindings and existing no-store/error envelope behavior.
- Standards impact: MC-ARCH-001, MC-VALID-001, MC-BEAN-001, MC-SCOPE-001, MC-TEST-001; existing architecture, named Beans and immutable request data.
- Literal rule enforcement: Rule 1 semantic roles; Rule 2 owning-boundary validation; Rule 3 immutable shared VO/Lombok; Rule 4 named Beans/injection; Rule 5 existing utilities; Rule 6 Jackson; Rule 7 default-off; Rule 9 direct flow; Rule 10 Instant; Rule 11 preserve existing tree.
- Required change: List per-service receiver, explicit peer CIDRs/control identity/fixed feed URL with the exact existing internal HTTP exception and alias tuples; hold existing overlays, routes and data untouched. Document managed topology upgrade and unsafe old-binary restart after migration.
- Verification contribution: Baseline hash comparison and candidate static checks
- After this file: Its stated responsibility is present in the current candidate; dependent integration waits for compatible common artifact and focused verification.


#### File 14 — `MODIFY yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayAdminSecurityConfiguration.java`

- Purpose: Preserve the existing Gateway error envelopes on admission failures.
- Symbols: writeSecurityErrorBody and existing writeSecurityError.
- Repository evidence: The existing private writer wraps code/message/timestamp and uses GatewayAdminErrorVO on exposure paths.
- Dependencies and consumers: GatewayTenantIngressConfiguration supplies a local TenantIngressErrorWriter; existing Spring Security denial handlers retain their audit ordering.
- Why now: Independent review proved the common default envelope misses the Gateway timestamp and exposure fields.
- Contract/signature changes: Extract a package-visible pure body writer; keep audit decisions and their mapped status inside the existing handler.
- Input/output and state mapping: Supplied fixed code/status to the existing ordinary or exposure JSON shape, retaining Instant UTC timestamp and request ID, no persistence or event.
- Error and edge behavior: HEAD emits headers only, raw admission failures keep their contract status and Retry-After/no-store; signed-token auth audit remains on its existing path.
- Standards impact: MC-JSON-001, MC-TIME-001, MC-SCOPE-001 and MC-TEST-001; existing named configuration and Jackson types remain.
- Literal rule enforcement: Rule 1 configuration role; Rule 2 caller-owned status; Rule 3 existing VO; Rule 4 existing Slf4j; Rule 5 JDK/framework only; Rule 6 Jackson; Rule 7 no profile change; Rule 9 direct body writer; Rule 10 Instant; Rule 11 existing Admin tree.
- Required change: Reuse one pure Gateway security error body serializer from both the existing audited handler and the new ingress error writer without changing authentication audit behavior.
- Verification contribution: GatewayTenantIngressConfigurationTest fixed status/body/HEAD checks and existing Gateway security tests.
- After this file: New admission errors match the established service envelope and preserve their fixed ingress status.

#### File 15 — `CREATE platform-deploy/candidates/pve-test/tenant-entry-backend/tianshu-persistence.candidate.yaml`

- Purpose: Supply the exact managed migration topology input without editing the active overlay.
- Symbols: ddc_tenant_ingress_binding and ddc_tenant_ingress_snapshot routes.
- Repository evidence: Existing wave-a/tianshu-persistence.yaml lacks the two approved technical read tables; the source resource already adds them.
- Dependencies and consumers: PLAN-REQ-004; the existing managed migration CLI consumes a protected effective target configuration.
- Why now: The candidate README's mandatory prestart upgrade requires a reviewable topology input.
- Contract/signature changes: None; copy the existing persistence configuration and insert only two STANDARD_TENANT_ID routes.
- Input/output and state mapping: Preserve the existing PRIMARY, LOCAL transaction, placeholders and all old table definitions; new permanent technical identity rows stay in the control partition.
- Error and edge behavior: This file is not referenced by an overlay and is not applied; real migration and startup coordination require the later authorized deployment window.
- Standards impact: MC-CONFIG-001 and MC-SCOPE-001; original overlay hashes stay identical.
- Literal rule enforcement: Rule 7 and Rule 11 preserve managed topology; other parent source rules remain as listed above.
- Required change: Add the isolated candidate with the two routes and no unrelated content changes.
- Verification contribution: Parse candidate and baseline YAML, remove exactly the two new keys and compare full object equality; preserve baseline overlay byte hash.
- After this file: Deployment review can inspect the exact prerequisite topology; no migration has run.

- Validation working directory: Per file owning repository under /Users/mario/SelfProject/Stellar-Enclosure
- Verification command: Portal npm test -- src/auth/portalAvatar.test.tsx and npm run typecheck; Jianshen mvn -B -o -Daether.enhancedLocalRepository.trackingFilename=.codex-ingress-offline -pl stellar-enclosure-tianquan-jianshen-admin -am -Dtest=PortalDirectoryServiceTest,PortalDirectorySecurityChainTest,TianquanTenantIngressConfigurationTest -Dsurefire.failIfNoSpecifiedTests=false test; Yuheng equivalent -pl stellar-enclosure-yuheng-admin -Dtest=GatewayTenantIngressConfigurationTest
- Expected result: Zero focused failures/skips, exact new/legacy paths, real raw socket capture and unchanged preserved hashes
- Failure returns to: The owning ordered file and its source-bound requirement; revise smallest implementation detail and rerun affected tests
- Completion criteria: Focused checks and final manual audit pass against stable shared artifact, candidate notes list live runtime boundary and review scope
- Rollback: Restore only this Step candidate paths to baseline or revert its repository-local completion commits; retain Phase 1 pending edits and do not reverse applied managed DDL
- Commit paths: `platform-deploy/candidates/pve-test/tenant-entry-backend/tianshu-persistence.candidate.yaml`, `yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayAdminSecurityConfiguration.java`, `portal/src/auth/portalAvatar.test.tsx`, `portal/src/auth/portalAvatarPath.ts`, `portal/src/auth/portalAuth.ts`, `portal/src/pages/PortalProfilePage.tsx`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryServiceTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/test/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfigurationTest.java`, `yuheng-service/stellar-enclosure-yuheng-admin/src/test/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfigurationTest.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryService.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/authorization/runtime/portal/PortalDirectoryEndpoint.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/PortalDirectorySecurityConfiguration.java`, `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/src/main/java/top/egon/cola/platform/tianquan/jianshen/admin/config/security/TianquanTenantIngressConfiguration.java`, `yuheng-service/stellar-enclosure-yuheng-admin/src/main/java/top/egon/cola/component/yuheng/admin/config/GatewayTenantIngressConfiguration.java`, `platform-deploy/candidates/pve-test/tenant-entry-backend/README.md`
- Commit: feat(tenant-ingress): integrate pinned Portal and dedicated consumer connectors; repository-local commit set, Portal overlap remains uncommitted per user Phase 1 preservation requirement

## 8. Test, Validation, and Quality Gates

TEST-001 covers directory legacy/pinned identity, enabled apps and original expiry. TEST-002 covers two physical loopback connectors and original Host/peer before mutation. TEST-003 covers authenticated avatar rendering, precise URL refusal and cleanup. Reuse complete shared starter crypto/lease tests and companion Shoubing/Yaoguang tests for integration. Do not count a mocked response as real Cilium or remote database acceptance. After source stabilizes, rerun touched tests only when evidence or changes justify it.

## 9. Migration, Compatibility, Rollout, and Rollback

This parent subset adds no DDL or persistence writer. Companion Tianshu managed additive schema remains unapplied; its topology fingerprint migration and shared Outbox ownership require documented rollout ordering. Connector defaults remain closed; live Gateway/services/old Deployments are unchanged. Phase 1 dirty build/config paths remain intact. A later runtime phase must verify actual Cilium source isolation and choose activation and migration order before apply.

## 10. Requirement-to-Step Traceability Matrix

| Requirement | Step | Evidence owner |
| --- | --- | --- |
| PLAN-REQ-001 | Step 1 | Parent integration tests and phase receipt |
| PLAN-REQ-002 | Step 1 | Parent integration tests and phase receipt |
| PLAN-REQ-003 | Step 1 | Parent integration tests and phase receipt |
| PLAN-REQ-004 | Step 1 | Parent integration tests and phase receipt |

## 11. Risks, Blockers, and User Decisions

No new product decision blocks this already authorized implementation subset. Runtime Cilium isolation, exact deployed peer ranges, SSO data/migration rollout and online change approval are intentionally outside this parent local validation scope. These remain explicit later-stage gates. Parallel Maven builds must not rewrite one module target concurrently. Source/component fixes remain with their assigned owner until integration.

## 12. Review and Acceptance

This is a reviewed execution design for the parent-owned subset. Passing design review does not assert implementation test completion. The final Phase 2 receipt records actual command statuses and remaining runtime gaps.

### 12.5 Blocking Manual Check

| Check ID | Applicability | Status | Evidence | Finding | Required action/exception |
| --- | --- | --- | --- | --- | --- |
| MC-ARCH-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Existing traditional Admin structure retained | None |
| MC-REUSE-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Reuse shared starter, typed WebMVC Tomcat and established directory pipeline | None |
| MC-DEP-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | No POM or framework dependency change planned | None |
| MC-NAME-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Exact role symbols listed per file | None |
| MC-VALID-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Shared filter owns raw HTTP, dedicated service validates its tuple | None |
| MC-MODEL-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Shared immutable VO and Lombok Service retained | None |
| MC-CONVERT-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | No new model converter; existing endpoint response serialization preserved | None |
| MC-LOG-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Touched behavior classes use Slf4j and no token logging | None |
| MC-BEAN-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Explicit names and required constructor injection included | None |
| MC-UTIL-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | JDK/framework types only | None |
| MC-JSON-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Existing Jackson response shapes retained | None |
| MC-TIME-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | TIME-001 keeps UTC Instant expiry and deadline rejection | None |
| MC-CONFIG-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Default closed connector, existing profiles untouched | None |
| MC-PATTERN-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Direct overload plus thin transport adapter justified by concrete boundary | None |
| MC-SCOPE-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Exact files, Phase 1 hashes and old overlays identified | None |
| MC-TEST-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | RED/GREEN and real socket commands defined; runtime evidence explicitly separate | None |
| MC-BLOCKER-001 | Applicable | PASS | Ordered file blocks, contract sections 1.1/3/6 and validation commands | Accepted design can execute without changing authority or phase scope | None |

PASS — Ready for user review

The explicit user message already authorizes Phase 2 execution. This planning verdict adds no request to approve the same work again. Completion remains contingent on the execution receipt and manual candidate audit.

## 13. Final execution record

Intent-preserving revisions: the exact existing internal HTTP feed Service replaces the unavailable internal-TLS assumption; no public Route or generic HTTP exception is introduced. Ordinary RBAC proof now uses a separately verified finite delegated USER binding, retaining SERVICE source authority. The candidate persistence input supplies the already-required managed migration routes. These clarify approved Phase 2 compatibility and do not authorize Phase 3/4.

Final source, command, full Manual Check and literal-rule evidence, requirement status and commit paths are recorded in [the Phase 2 receipt](../../../evidence/pve-test/2026-12-02-tenant-ingress-phase2/README.md). The four frontend primary histories and Phase 1 candidates remain uncommitted by user instruction. Source delivery and isolated verification do not assert live deployment acceptance.
