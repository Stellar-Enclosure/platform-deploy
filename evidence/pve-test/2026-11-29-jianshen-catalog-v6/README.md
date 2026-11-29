# Jianshen catalog v6 cutover

Captured at `2026-11-29T07:01:52Z` for catalog scope `81000003` in `pve-test`.

## Outcome

- GitOps workload revision: `c4dda1cde1bf7c6dccdfeb13bab372f8f7cc71b2`.
- Catalog activation operation: `5a7de733-ddd3-43b0-87c3-229577a519df`.
- Active catalog changed atomically from revision `5` to `6`; activation and current tenant policy are both `23`.
- The complete active producer set is `tianquan-jianshen-java` v6 plus `tianquan-jianshen-web` v2.
- Both server plans reported `conflicts=false` and `authorizationExpansion=false`.
- A real Portal USER flow completed OIDC Authorization Code + PKCE, verified the access-token signature and ID-token nonce, then received HTTP `200`, result code `10000`, and all six expected application codes from `GET /api/v1/portal/applications`.
- The one-use publisher resource and both publisher clients were disabled after delivery. Both generation-7 credentials were rejected with HTTP `401 invalid_client`; the credential files and temporary Kubernetes Jobs/Secrets were removed.

## Producer evidence

| Producer | Version | Commit / build | Artifact digest | Manifest digest | Qualification |
| --- | ---: | --- | --- | --- | --- |
| `tianquan-jianshen-java` | 6 | `d033c239e2e910fd648ddbcd58693c24369195b7` / `gitlab-196` | `df558453541b2256604e423632389b405cb64f57cf34efb4a35ba5b796ddaa9a` | `cff3fd92fb64fee12bec3866338fcea2fac82754403be4ae0dab34e9699ac3d1` | `120417682037702656` |
| `tianquan-jianshen-web` | 2 | `10e45a1338304aa9b52258253920ef1c1fca947b` / `gitlab-190-394` | `3e7614085e0fb94a485d0db8a13e4e24a531b94b75f7fb8079b302f25fce1508` | `c67bfb55b489bba0fd38a997c1b202b4bfffed4a4005b4f4161c5cb438af07df` | `120417693261660160` |

The Java artifact digest is the SHA-256 of the running executable JAR. The Web artifact digest was independently reconstructed from the immutable Harbor image rootfs using the repository's sorted file-list and canonical JSON algorithm. The two live Web replicas matched every immutable file; the approved `config.js` ConfigMap override was checked separately.

The previously stale Web entry in `overlays/pve-test/images.lock.json` was aligned to the already-deployed `d4c266c8...` image. Harbor recorded immutable tag `10e45a13-5`; the repository image builder defines tags as `<CI_COMMIT_SHORT_SHA>-<CI_PIPELINE_IID>`, and local Git resolves that prefix to the full commit above. Harbor's completed Trivy scan reported Critical 0, High 6, Medium 7, Low 3, total/fixable 16.

## Registration and source receipts

| Producer | Registration operation | Plan | Source receipt | READY at |
| --- | --- | --- | --- | --- |
| Java v6 | `a6653578-1856-5926-baa9-4b4dc8db20c5` | `120415688505970688` | `120415755845668864` | `2026-11-29T06:49:13.410158Z` |
| Web v2 | `9a3a4661-65ca-539c-8089-6d6df53fdd29` | `120415721708081152` | `120415769942724608` | `2026-11-29T06:49:16.771365Z` |

Fresh deployment qualifications were verified at `2026-11-29T06:56:52.091645Z` and `2026-11-29T06:56:55.300861Z`; the CAS activation committed at `2026-11-29T06:56:56.600916Z` while both proofs were valid.

## Runtime attestation

- Java: 3/3 Ready replicas from one ReplicaSet; EndpointSlice Ready target UIDs exactly matched those Pods. Each replica matched the pinned image, JAR SHA, `gitlab-196` build ID, v6 artifact digest, generated runtime ConfigMap and v6 binding.
- Web: 2/2 Ready replicas from one ReplicaSet; EndpointSlice Ready target UIDs exactly matched those Pods. Each replica matched the pinned image and the verified immutable artifact files.
- Six Portal API/FIELD keys were ACTIVE in catalog revision 6.
- Argo CD synced the workload revision successfully. The overall `stellar-test-wave-a` Application remained `Degraded` because the unrelated `tianquan-shoubing-stable` Deployment already had one `CrashLoopBackOff` Pod; this record does not claim full-wave health.

## Identity lifecycle

- Recover operation: `f7987435-4eea-481d-890b-d65791d927ce` — two credentials rotated, one dedicated resource and one exact grant enabled.
- Revoke operation: `80b915bf-9700-4b4b-bbfe-6e24987c2930` — both clients and the dedicated resource disabled.
- No publisher token or plaintext credential is retained in this repository or in the admin evidence directory.

## Private evidence index

The detailed non-secret receipts remain mode `0600` under `/home/ops/.local/state/stellar/jianshen-catalog-upgrade-20261129`. Selected SHA-256 values:

| File | SHA-256 |
| --- | --- |
| `baseline.json` | `eb3b4d510578a7ab31d38de75b6bb830bedf1197edd7c2d4422a74ea500c86bc` |
| `java-manifest.json` | `cff3fd92fb64fee12bec3866338fcea2fac82754403be4ae0dab34e9699ac3d1` |
| `java-artifact-evidence.json` | `86daa180213a87d6638b8c781d040fcbfb7a9dcf226221ba72657bb1f588ee2a` |
| `web-manifest.json` | `a4649fba8a7b5d4bbf778769b982867a46f5c83988f4a082ccd4671f8c5cfc0f` |
| `web-artifact-evidence.json` | `f349ebccffcca026970abe59205b445b8be5d2adad8c94da1f30002cbf744d28` |
| `upgrade-activation.json` | `f647627f42247dcfb1ed30b37d290ce086b9ada975d8927806506c2f55a0c2b2` |
| `active-runtime-verification.json` | `0ec39b08da2e535dd39fb69cfeaae2ffa9bd54570ba40868d2c42bed0534a52d` |
| `portal-user-smoke.json` | `d67a29701ca0ded1950603332fc92ee79163e0f08463b388e2a3948694f953fe` |
| `publisher-revocation-proof.json` | `e436507fe1f0e06806f8e365f275c29e1f945e33b450fe004a12fc830e5ae80b` |
