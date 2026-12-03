# Stellar-Enclosure（星垣）接入 `pveprod` 测试环境 — Multi-Agent 分波次调度 Prompt 手册

> **配合文档**：[PLAN-PVE-TEST.md](PLAN-PVE-TEST.md)（已冻结基线）  
> **使用方式**：按下方 **编排拓扑** 依次把对应波次的 Prompt 派发给独立 Agent；同一波次标明「可并行」的 Agent 可同时启动，**跨波次必须等上一波门禁全部绿灯后再放行下一波**。

---

## 总控编排拓扑（依赖与并行关系）

```text
[Stage 0.1 并行]  Agent 0B (Nexus + Harbor)  ║  Agent 0C (data-test DB/Redis/MQ)
                          │                                  │
                          ▼                                  ▼
[Stage 0.2 并行]  Agent 0A (GitLab 迁仓/dev/CI变量)  ║  Agent 0D (VIP .202/DNS/TLS/NS/Secrets)
                          │                                  │
                          └──────────────┬───────────────────┘
                                         ▼
[Stage 1   并行]  Agent 1A (Maven 8 级拓扑发包)       ║  Agent 1B (web-sdk npm 发包)
                                         │
                                         ▼
[Stage 2   并行]  Agent 2A (9 后端 Dockerfile+观测+CI) ║  Agent 2B (7 前端 Nginx+CI)
                                         │
                                         ▼  (汇总 16 个 Harbor @sha256 摘要表)
[Stage 3.1 串行]  Agent 3A (platform-deploy/overlays/pve-test + Argo CD + Wave A 上线)
                                         │  (Wave A 门禁绿灯)
                                         ▼
[Stage 3.2 串行]  Agent 3B (Wave B 上线验收 → Wave C 上线验收)
                                         │  (Wave B & C 门禁绿灯)
                                         ▼
[Stage 4.1 串行]  Agent 4A (Stage 12 Alloy/OTLP/Loki/Grafana 大盘/Telegram 告警接入)
                                         │
                                         ▼
[Stage 4.2 串行]  Agent 4B (高可用演练 + 安全/隔离/可观测终态门禁验收 + 证据归档)
```

> **为什么这么拆分？**
> - **零文件写冲突**：同一并行组内的 Agent 操作完全不相交的系统或仓库（例如 0B 操作 Nexus/Harbor、0C 操作 `data-test`；1A 操作 Java 仓、1B 操作 `web-sdk`；2A 操作 6 个后端仓、2B 操作 7 个前端仓）。
> - **凭据交接零阻塞**：`0B` 先落盘 Nexus/Harbor 最小权限凭据到 `admin:/home/ops/.cnpl-secrets/`，`0C` 先落盘 `data-test` 6 域凭据；随后的 `0A` 与 `0D` 直接消费凭据完成 GitLab 受保护变量与 K8s Secret 注入，无需人工搬运口令。
> - **防集群资源冲击**：Wave 3 严格按 `Wave A → Wave B → Wave C` 串行放量，避免 39 个 Pod 与 6 组 Flyway 同时拉起冲爆内存或 `pg-test` 连接数。

---

## Wave 0：平台底座与数据/入口前置

### Prompt 0B（Stage 0.1 — 可与 0C 并行）：Nexus 私有仓 + Harbor 项目与最小权限机器人

```markdown
你是负责 **Wave 0B（Nexus 与 Harbor 制品底座初始化）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 与 `infra-sre/pveprod/13-security-and-recovery/RUNBOOK.md`。

### 目标
1. **Nexus（`https://nexus.svc.internal.egon.top`，`172.22.92.14`）**：
   - 通过 `admin`（`ssh -i ~/.ssh/id_ed25519_prodpve92 -J ProdPVE92 ops@172.22.92.15`）调用 Nexus REST API 幂等补齐 3 个私有 hosted 仓库：
     - `maven-releases`（maven2 hosted，versionPolicy=RELEASE，writePolicy=ALLOW_ONCE）
     - `maven-snapshots`（maven2 hosted，versionPolicy=SNAPSHOT，writePolicy=ALLOW）
     - `npm-hosted`（npm hosted，writePolicy=ALLOW_ONCE），确认 `npm Bearer Token Realm` 已启用
   - 将 `maven-releases`、`maven-snapshots` 加入既有 `maven-public` 组（排在 proxy 仓库之前）；将 `npm-hosted` 加入既有 `npm-public` 组（排在 proxy 之前）。
   - 创建最小权限发布角色与用户 `stellar-publisher`（仅对上述 3 个 hosted 仓具写入权，无管理员权），口令以强随机生成并加密/0600 落盘到 `admin:/home/ops/.cnpl-secrets/stellar-nexus-publisher.json`（保留既有 `cnpl-reader` 只读权限不变）。
2. **Harbor（`https://harbor.k8s.internal.egon.top`，`172.22.92.12`）**：
   - 创建私有项目 `stellar-enclosure`（配额 15 GiB，开启推送自动 Trivy 漏洞扫描，配置 tag retention 保留最近 10 个版本）。
   - 创建两个最小权限 Robot：
     - `robot$stellar-enclosure+ci-push`：对 `stellar-enclosure` 具备 push/pull + artifact read，对 `stage11-platform` 具备只读 pull（供 BuildKit 拉取锁定基镜）；
     - `robot$stellar-enclosure+k8s-pull`：仅对 `stellar-enclosure` 具备只读 pull。
   - 将两个 Robot 凭据 `0600` 落盘到 `admin:/home/ops/.cnpl-secrets/stellar-harbor-robots.json`。

### 硬性红线
- Mac 仅作管理端，严禁启动 Docker/Podman，不改 Clash Verge 配置；
- 严禁关闭 TLS 校验、SELinux 或 firewalld；口令/Token 绝不输出到终端日志或写入任何 Git 仓库。

### 验收与交接输出
- 验证 `cnpl-reader` 能读但写入 `maven-releases`/`npm-hosted` 返回 403；`stellar-publisher` 具备认证；
- 验证 `ci-push` 可访问 `stellar-enclosure` 与只读 `stage11-platform`，`k8s-pull` 无法推送；
- 输出非敏感的仓库列表、Robot 名称及 `admin` 凭据文件路径供 Agent 0A/0D 消费。
```

---

### Prompt 0C（Stage 0.1 — 可与 0B 并行）：`data-test` 业务库/角色、Redis ACL 与 RabbitMQ Vhost 初始化

```markdown
你是负责 **Wave 0C（测试数据底座 `data-test` 业务初始化）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.9 节与 `infra-sre/pveprod/10-storage-and-data/records/2026-11-26-10-stateful-data.md`。

### 目标（通过 `admin` + `/home/ops/.kube/pveprod-07-04.conf` 幂等执行）
1. **PostgreSQL `data-test/pg-test`**（`pg-test-rw.data-test.svc.cluster.local:5432`，PG 18.7 + pgvector 0.8.7）：
   - 保持既有 `app` 库不变，幂等新建 **6 个独立业务库** 与 **6 组三角色模型**（`<domain>_owner` NOLOGIN、`<domain>_migrate` 可 `SET ROLE <domain>_owner`、`<domain>_runtime` 仅 DML + `ALTER DEFAULT PRIVILEGES` 覆盖新建对象，**严禁授予 runtime 任何 DDL 权限**）：
     1. `tianshu_test`（schema: `public`, `egon_outbox`；启用 `vector` 扩展；角色: `tianshu_{owner,migrate,runtime}`）
     2. `tianquan_shoubing_test`（schema: `public`, `egon_outbox`；角色: `shoubing_{owner,migrate,runtime}`）
     3. `tianquan_jianshen_test`（schema: `public`, `egon_outbox`；角色: `jianshen_{owner,migrate,runtime}`）
     4. `yuheng_test`（schema: `public`, `egon_outbox`；角色: `yuheng_{owner,migrate,runtime}`）
     5. `yaoguang_test`（schema: `public`, `egon_outbox`；启用 `vector` 扩展；角色: `yaoguang_{owner,migrate,runtime}`）
     6. `tianji_test`（schema: `public`, `tianji_agent`, `tianji_process`, `egon_outbox`；启用 `vector` 扩展；角色: `tianji_{owner,migrate,runtime}`）
   - 为所有 `*_runtime` 与 `*_migrate` 设置独立随机强口令与合理 `CONNECTION LIMIT`，凭据 `0600` 落盘到 `admin:/home/ops/.cnpl-secrets/stellar-test-pg.json`。
2. **Redis Cluster `data-test/redis-test`**（`redis-test-leader.data-test.svc.cluster.local:6379`）：
   - 保持既有 `redis-app` 不变，新增测试 ACL 用户 `stellar-test-app`（覆盖键前缀 `~stellar:* ~tianshu:* ~shoubing:* ~jianshen:* ~yuheng:* ~yaoguang:* ~tianji:* ~cache:* ~session:*`，允许业务读写命令，禁用危险管理命令），同步生效至全部 6 个节点并确保符合 Operator 声明（不丢失重启持久化），凭据 `0600` 落盘到 `admin:/home/ops/.cnpl-secrets/stellar-test-redis.json`。
3. **RabbitMQ `data-test/rabbitmq-test`**（`rabbitmq-test.data-test.svc.cluster.local:5671`）：
   - 通过 `15671` TLS 管理 API 幂等创建 vhost `stellar-test`，创建最小权限用户 `stellar-test-publisher` 与 `stellar-test-consumer`，并预设 quorum 策略，凭据 `0600` 落盘到 `admin:/home/ops/.cnpl-secrets/stellar-test-rabbitmq.json`。

### 硬性红线
- **严禁触碰 `data-prod/*`**；**严禁让 Argo CD 接管 `data-test`/`data-prod`/`root/platform-data`**；**严禁部署 `dba/`**；
- 所有连接必须走严格 TLS（`verify-full` + 第 06 步内部 CA），绝不放宽 `pg_hba` 或关闭 TLS；口令不入日志与 Git。

### 验收与交接输出
- 逐库验证 `*_migrate` 可 `SET ROLE *_owner` 建/删临时表，`*_runtime` 执行 `CREATE TABLE` 返回 permission denied；验证 `tianshu_test`/`yaoguang_test`/`tianji_test` 已安装 `vector` 扩展；
- 验证 `stellar-test-app` 可在 `redis-test` 读写 `stellar:smoke:{1}` 且越权 key/命令被拒；验证 `stellar-test` vhost AMQPS 连通；
- 输出非敏感的库/schema/角色/vhost/Secret 索引清单供 Agent 0D 与 Wave 3 消费。
```

---

### Prompt 0A（Stage 0.2 — 等待 0B 完成后，与 0D 并行）：GitLab 建组迁仓、受保护 `dev`/`main` 分支与公共 CI 模板

```markdown
你是负责 **Wave 0A（GitLab 迁仓与公共 CI 模板）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.1 节与 `infra-sre/pveprod/11-delivery-platform/ci/release.yml`。

### 目标
1. **GitLab Group & 项目创建（`https://gitlab.svc.internal.egon.top`）**：
   - 创建私有 Group `stellar-enclosure`（禁止匿名访问），在其下创建以下 **19 个私有项目**：
     - 公共 CI：`ci-templates`（新建）
     - 基础库（4）：`Stellar-Enclosure-Parent`、`Stellar-Enclosure-Components`、`Stellar-Enclosure-COLA`、`web-sdk`
     - 后端（6）：`tianshu-service`、`tianquan-shoubing-service`、`tianquan-jianshen-service`、`yuheng-service`、`yaoguang-service`、`tianji-service`
     - 前端（7）：`portal`、`tianshu-web`、`tianquan-shoubing-web`、`tianquan-jianshen-web`、`yuheng-web`、`yaoguang-web`、`tianji-web`
     - GitOps（1）：`platform-deploy`
2. **代码推送与保护分支**：
   - 本机 18 个现有仓库均保留原 GitHub `origin` 不动，新增远端 `pve-gitlab` 指向内网 GitLab 对应项目；
   - 推送当前 `main` 分支，并从 `main` 新建 `dev` 分支推至 `pve-gitlab`；
   - 在 GitLab 将全部 19 个仓库的 **`main` 与 `dev` 均设为 Protected Branch**（允许 Maintainer 合并/推送，禁止 force-push）。
3. **公共 CI 模板仓 `stellar-enclosure/ci-templates`**：
   - 参考 `infra-sre/pveprod/11-delivery-platform/ci/release.yml` 与 `baseline-java/ci/nexus-maven.xml`，编写 4 套标准化可复用模板（均绑定既有 Runner tag `stage11-release`，全部使用 Stage 11 Harbor 锁定镜像摘要，挂载内部根 CA 公开证书 `ca.crt`）：
     - `templates/maven-library.yml`（Maven 编译 + `-Pnexus-internal` 发布至 Nexus `maven-releases`/`maven-snapshots`）
     - `templates/npm-library.yml`（Node 24 编译测试 + 发布至 Nexus `npm-hosted`）
     - `templates/java-service.yml`（Maven 编译 JAR → Rootless BuildKit 封装 `temurin-jre@sha256:334f294a...` 推送 Harbor 获取 `@sha256` → 自动回写 `platform-deploy` `overlays/pve-test/` 镜像摘要，仅受保护 `dev` 触发测试环境更新）
     - `templates/spa-web.yml`（Node 24 `npm ci` 从 Nexus `npm-public` 编译 `dist/` + 校验 `permission-build.json` → Rootless BuildKit 封装 `nginx-unprivileged@sha256:1e31c225...` 推送 Harbor 获取 `@sha256` → 自动回写 `platform-deploy`）
4. **Group 级受保护 CI 变量**：
   - 从 `admin:/home/ops/.cnpl-secrets/` 读取 0B 产出的凭据，并在 GitLab `platform-deploy` 生成最小权限 Project Access Token（仅写 `platform-deploy`），全部写入 `stellar-enclosure` Group 级 **Protected + Masked** CI 变量（`NEXUS_READER_*`、`NEXUS_PUBLISHER_*`、`HARBOR_PUSH_*`、`GITOPS_PUSH_TOKEN` 等），另将内部 CA 公开证书写入非敏感 File 变量 `INTERNAL_CA_CRT`。

### 硬性红线
- **严禁将 `infra-sre/` 推送至任何远程公网 GitHub**；**严禁迁移或部署 `dba/`**；
- 严禁向未受保护分支暴露任何发布凭据；口令/Token 不落明文于 Git 或日志。

### 验收与交接输出
- 确认全部 19 个项目均已存在且匿名访问返回 404，`main` 与 `dev` 均为受保护分支；
- 验证 `ci-templates` 语法通过 GitLab CI Lint；验证新建一条非受保护测试分支无法读取上述 Protected 变量（或复核保护配置无误）。
```

---

### Prompt 0D（Stage 0.2 — 等待 0B & 0C 完成后，与 0A 并行）：测试 VIP `.202`、DNS、内部 CA 证书、5 个测试命名空间与 Secret 注入

```markdown
你是负责 **Wave 0D（测试网络入口、DNS、TLS 与 5 个测试命名空间初始化）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.10 节、`infra-sre/pveprod/09-network-and-gateway/` 与 `infra-sre/pveprod/11-delivery-platform/gitops/gateway.py`。

### 目标（经 `admin` 执行）
1. **内网 DNS（`172.22.92.11`）**：
   - 新增 7 条 A 记录全部解析至独立业务 VIP **`172.22.92.202`**（不覆盖公网区、不动 `.201` 记录）：
     - `portal.test.stellar.k8s.internal.egon.top`
     - `tianshu.test.stellar.k8s.internal.egon.top`
     - `shoubing.test.stellar.k8s.internal.egon.top`
     - `jianshen.test.stellar.k8s.internal.egon.top`
     - `yuheng.test.stellar.k8s.internal.egon.top`
     - `yaoguang.test.stellar.k8s.internal.egon.top`
     - `tianji.test.stellar.k8s.internal.egon.top`
2. **内部 CA 叶证书签发（第 06 步内部根 CA）**：
   - 使用既有内部根 CA 签发覆盖上述 7 个 DNS SAN + IP SAN `172.22.92.202` 的叶证书，创建 TLS Secret `stellar-test-tls`（供 `stellar-test-gw` 终止 HTTPS）；临时私钥在 `admin` 受控目录安全清理。
3. **5 个测试命名空间初始化**：
   - 创建 `stellar-platform-test`、`stellar-system-test`、`stellar-permission-test`、`stellar-apps-test`、`stellar-web-test`，全部强制打标：
     - `workload.egon.top/environment: "test"`
     - `security.egon.top/business-workload: "true"`
     - `pod-security.kubernetes.io/enforce: "restricted"`
     - `pod-security.kubernetes.io/enforce-version: "v1.35"`
4. **受控基础 Secret/ConfigMap 分发（从 `admin:/home/ops/.cnpl-secrets/` 与 `/home/ops/.cnpl-pki/root/ca.crt` 注入）**：
   - 全部 5 个命名空间注入：Harbor 只读拉取密钥 `stellar-harbor-pull`（来自 0B 的 `k8s-pull` robot）与内部根 CA ConfigMap `stellar-internal-ca`（键 `ca.crt`）；
   - 按业务域最小权限向对应命名空间注入 0C 产出的 DB（`<domain>-pg-migrate-auth`、`<domain>-pg-runtime-auth`）、Redis（`stellar-redis-test-auth`）与 RabbitMQ（`stellar-rabbitmq-test-auth`）Secret（仅交付该命名空间实际需要的凭据）。
5. **独立 Cilium Gateway `stellar-test-gw`**：
   - 在 `stellar-web-test`（或按 `cnpl-internal` GatewayClass 要求部署）创建 `Gateway` `stellar-test-gw`，显式指定 `addresses: [{type: IPAddress, value: "172.22.92.202"}]`，挂载 `stellar-test-tls`，配置上述 7 个 HTTPS 443 Listener（仅允许 `stellar-web-test` 内 `HTTPRoute` 挂载），确认 MetalLB 成功分配 `.202` 且 Gateway `Programmed=True`。

### 硬性红线
- 不触碰 `.201`（`cnpl-0801/internal`）已有 Listener 与 TLS Secret；不触碰 `data-test`/`data-prod` 的数据 CR；
- 所有命名空间保持 PSA `restricted` + Stage 13 CEL 护栏启用；口令与私钥不入 Git 或终端日志。

### 验收与交接输出
- 在 `admin` 验证 7 个域名全部解析到 `172.22.92.202`，`curl --cacert /home/ops/.cnpl-pki/root/ca.crt https://portal.test.stellar.k8s.internal.egon.top/` 完成严格 TLS 握手（此时返回 404 无后端即正常）；
- 核对 5 个命名空间标签、Secret 名称与 key 清单并输出非敏感索引表供 Wave 3 消费。
```

---

## Wave 1：基础库与前端 SDK 发布至内网 Nexus

### Prompt 1A（Stage 1 — 可与 1B 并行）：Maven 8 级拓扑发布至 Nexus + 统一可观测依赖注入

```markdown
你是负责 **Wave 1A（Maven 基础库/契约/Starter 按拓扑发布至 Nexus）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.4 节与 `/Users/mario/SelfProject/Stellar-Enclosure/Stellar-Enclosure-Parent/release/maven-release-order.json`。

### 目标
1. **父 POM 最小化增强（`Stellar-Enclosure-Parent`）**：
   - 在 `Stellar-Enclosure-Parent/pom.xml` 新增无侵入 `<profile><id>nexus-internal</id>`：启用 `maven-deploy-plugin`（`<skip>false</skip>`），禁用 `central-publishing-maven-plugin` 与 GPG 强制签名，指向 Nexus `maven-releases`（`https://nexus.svc.internal.egon.top/repository/maven-releases/`）与 `maven-snapshots`（`https://nexus.svc.internal.egon.top/repository/maven-snapshots/`），**不破坏既有公网 Sonatype Central `-Prelease` 逻辑**。
   - 在 `Stellar-Enclosure-Parent/platform-parent/pom.xml` 的 `<dependencyManagement>`（及必要的公共依赖配置）中对齐 Spring Boot 4.1.2 兼容版本的 `io.micrometer:micrometer-registry-prometheus`、`io.micrometer:micrometer-tracing-bridge-otel`、`io.opentelemetry:opentelemetry-exporter-otlp`，为 Wave 2 全部后端统一暴露 `:9090/actuator/prometheus` 与 OTLP 上报铺平道路。
2. **严格按 8 级拓扑顺序通过内网 GitLab CI（`dev` 分支，`stage11-release` Runner）发布全部构件**：
   - **L1**：`Stellar-Enclosure-Components`（`stellar-enclosure-components-bom:0.0.1`）→ `Stellar-Enclosure-Parent`（`stellar-enclosure-parent:0.0.1`、`stellar-enclosure-platform-parent:0.0.1`）
   - **L2**：`Stellar-Enclosure-COLA`（`source-{service,web}-open-facade`、`archetypes-parent`、6 个 open/独立 archetype）
   - **L3**：`Stellar-Enclosure-Components` 核心 33 模块（**跳过 `rpc-tianshu-adapter`**；30 项 Release 发 `maven-releases`，**3 项 SNAPSHOT** `llm-client-starter:0.0.1-SNAPSHOT`、`agent-flow-starter:0.0.2-SNAPSHOT`、`transactional-outbox-starter:0.0.2-SNAPSHOT` 原样发 `maven-snapshots`）
   - **L4**：`tianquan-shoubing-service`（root/`core`/`rpc-contract`/`starter`）→ `tianquan-jianshen-service`（root/`contract`/`core`/`processor`/`manifest-cli`/`starter`）→ `yuheng-service`（root/`contract`/`starter`/`starter-openapi*`）→ `Stellar-Enclosure-COLA`（非 open facade 与 `archetype-{service,web}`）
   - **L5**：`tianshu-service`（root/`tianshu-starter`）
   - **L6**：`Stellar-Enclosure-Components`（`stellar-enclosure-component-rpc-tianshu-adapter:0.0.1`）
   - **L7**：`tianshu-service`（`tianshu-list-client`、`tianshu-ai-starter`）
   - **L8**：`tianji-service`（`tianji-contract`、`tianji-client`、`tianji-worker-starter`）
   - 若多模块仓库中存在部分模块已发布而后续层级需增量发布，使用 `mvn -pl <modules> -am deploy -Pnexus-internal -DskipTests` 精确控制。

### 硬性红线
- 所有构建与发布均在 `pveprod` GitLab Runner 执行（使用 Nexus `maven-public` 镜像与内部 CA），严禁在 Mac 起 Docker；
- 3 个 SNAPSHOT 保持原版本发 `maven-snapshots`；不推送任何内网凭据进 Git。

### 验收与交接输出
- 在干净 Runner 容器（空 `~/.m2/repository`，仅配 Nexus `maven-public` 镜像）中拉取依赖并成功编译下游 `yaoguang-service` 与 `tianji-service`；
- 输出全部 8 级发布的 Nexus 构件核对清单与 GitLab Pipeline 链接。
```

---

### Prompt 1B（Stage 1 — 可与 1A 并行）：`web-sdk` 发布至 Nexus `npm-hosted`

```markdown
你是负责 **Wave 1B（`web-sdk` 发布至 Nexus `npm-hosted`）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.5 节与 `/Users/mario/SelfProject/Stellar-Enclosure/web-sdk/package.json`。

### 目标
1. 为 `web-sdk` 接入 `.gitlab-ci.yml`（引用 `stellar-enclosure/ci-templates` 的 `templates/npm-library.yml`，推送 `dev` 触发）。
2. 在 GitLab Runner（锁定 `node:24.17.0-bookworm` 镜像 + `NODE_EXTRA_CA_CERTS` 内部根 CA）中：
   - 配置 CI 临时 `.npmrc` 指向 Nexus `npm-public` 拉取外部依赖，并配置 `npm-hosted` 发布认证；
   - 执行 `npm ci && npm run build && npm test`；
   - 显式通过 `--registry https://nexus.svc.internal.egon.top/repository/npm-hosted/` 覆盖 `package.json` 中的公网 `publishConfig`，严格按顺序发布：
     1. `@stellar-enclosure/stellar-enclosure-web-shared@0.1.1`
     2. `@stellar-enclosure/stellar-enclosure-tianquan-jianshen-react-sdk@0.1.1`

### 硬性红线
- 不破坏原仓库公网发布脚本；npm auth token 仅来自 GitLab Protected/Masked CI 变量，不入 Git；严禁在 Mac 起容器。

### 验收与交接输出
- 在干净 Node 24 CI 作业中仅配 `registry=https://nexus.svc.internal.egon.top/repository/npm-public/`，验证可解析并下载 `@stellar-enclosure/stellar-enclosure-web-shared@0.1.1` 与 `@stellar-enclosure/stellar-enclosure-tianquan-jianshen-react-sdk@0.1.1`；
- 输出 Pipeline ID 与 Nexus 制品核对证据。
```

---

## Wave 2：Dockerfile 补齐/改造、观测接入与 16 镜像真实 CI 推 Harbor

### Prompt 2A（Stage 2 — 等待 Wave 1 完成，与 2B 并行）：9 个后端服务 Dockerfile/观测改造与 CI 推 Harbor

```markdown
你是负责 **Wave 2A（9 个后端可执行镜像合规改造 + 观测依赖接入 + CI 构建推 Harbor `@sha256`）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.6–3.7 节。

### 目标（覆盖 6 个后端仓库，9 个可执行 Spring Boot 模块）
1. **统一观测能力接入**：
   - 确保全部 9 个可执行模块引入 `micrometer-registry-prometheus`、`micrometer-tracing-bridge-otel`、`opentelemetry-exporter-otlp`（复用 Wave 1A 在 `platform-parent` 管理的版本），并核实 Spring Boot 4 原生结构化 JSON 日志（`LOGGING_STRUCTURED_FORMAT_CONSOLE=logstash`）与 `MANAGEMENT_SERVER_PORT=9090`、`MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE=health,info,metrics,prometheus` 可被环境变量正确覆写。
   - 若服务 `application.yml` 存在写死管理端口或阻断环境变量覆写的情况，做最小化参数化修复。
2. **Dockerfile 补齐与合规改造（统一遵循 Stage 11 Rootless BuildKit 规范）**：
   - 基镜严格锁定：`FROM harbor.k8s.internal.egon.top/stage11-platform/temurin-jre@sha256:334f294a3edd3fc7c2a7b12ed0f4b3f43c2e9bd39de2867996b4ae6a652721bf`
   - 仅 `COPY --chown=10001:10001` CI 阶段编好的可执行 JAR，统一 `USER 10001:10001`，`ENTRYPOINT ["java", "-jar", "/app/app.jar"]`（依赖 `JAVA_TOOL_OPTIONS` 注入堆与 GC 参数）；
   - **改造 4 个现有 Dockerfile**：
     1. `tianshu-service/stellar-enclosure-tianshu-admin/Dockerfile`（修复 root 运行、切 Harbor 锁定基镜、**保留 `/opt/stellar/probe` 生成且归属/权限兼容非 root**）
     2. `yuheng-service/stellar-enclosure-yuheng-admin/Dockerfile`（切 Harbor 基镜、保留 `/opt/stellar/probe`）
     3. `yuheng-service/stellar-enclosure-mcp-access-service/Dockerfile`（切 Harbor 基镜、移除隐式 `VOLUME`、保证 `/var/lib/egon-yuheng-mcp` 可由 K8s `emptyDir` 挂载且 `10001:10001` 可写）
     4. `yaoguang-service/stellar-enclosure-yaoguang-admin/Dockerfile`（切 Harbor 基镜）
   - **新建 5 个缺失 Dockerfile**：
     5. `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin/Dockerfile`（`EXPOSE 18120 18122 9090`）
     6. `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin/Dockerfile`（`EXPOSE 18124 9090`）
     7. `yuheng-service/stellar-enclosure-model-access-service/Dockerfile`（`EXPOSE 8080 9090`）
     8. `tianji-service/stellar-enclosure-tianji-agent-server/Dockerfile`（`EXPOSE 8080 9090`）
     9. `tianji-service/stellar-enclosure-tianji-process-server/Dockerfile`（`EXPOSE 8080 9090`）
3. **接入 `.gitlab-ci.yml` 并走真实 CI 推送 Harbor**：
   - 在 6 个后端仓配置 `.gitlab-ci.yml`（引用 `ci-templates/templates/java-service.yml`），推送至内网 GitLab 受保护 `dev` 分支，触发 `stage11-release` Runner 真实编译并经 Rootless BuildKit 推送至 `harbor.k8s.internal.egon.top/stellar-enclosure/<service>`（多模块仓库如 `yuheng-service`、`tianji-service` 并行构建各自可执行镜像）。

### 硬性红线
- 严禁在 Dockerfile 中引用公网镜像或以 root 运行；严禁在 BuildKit 中访问公网下载依赖；严禁在 Mac 起 Docker。

### 验收与交接输出
- 全部 9 个后端镜像 CI 绿灯推送至 Harbor，Trivy 扫描完成；
- 汇总并输出 **9 个后端镜像的精确 `harbor.k8s.internal.egon.top/stellar-enclosure/<name>@sha256:...` 摘要与 commit 对照表**（供 Agent 3A 写入 `platform-deploy/overlays/pve-test/`）。
```

---

### Prompt 2B（Stage 2 — 等待 Wave 1 完成，与 2A 并行）：7 个前端 SPA 统一 `nginx-unprivileged` 与 CI 推 Harbor

```markdown
你是负责 **Wave 2B（7 个前端 SPA 统一 `nginx-unprivileged` Dockerfile + CI 构建推 Harbor `@sha256`）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.8 节与 `infra-sre/pveprod/11-delivery-platform/baseline-spa/{Dockerfile,nginx/default.conf}`。

### 目标（覆盖全部 7 个前端仓：`portal`、`tianshu-web`、`tianquan-shoubing-web`、`tianquan-jianshen-web`、`yuheng-web`、`yaoguang-web`、`tianji-web`）
1. **统一 Nginx SPA 容器标准（已冻结决策：7 仓全部收口至 Harbor `nginx-unprivileged`）**：
   - 基镜严格锁定：`FROM harbor.k8s.internal.egon.top/stage11-platform/nginx-unprivileged@sha256:1e31c2253d7f0ff6f02ebc801a2c9d9b7dc5ecb8046816d59e25dc822e9cf0f7`
   - 统一新增/改造 `nginx/default.conf` 与 `Dockerfile`：
     - 监听 `8080`，`USER 101:101`，根目录 `/srv/app`；
     - `/healthz` 返回 `200 ok`；`/index.html` 与 `/config.js` 返回 `Cache-Control: no-cache, must-revalidate`；带哈希 `/assets/*` 返回 `public, max-age=31536000, immutable`；SPA 历史路由回落 `try_files $uri /index.html`；禁止访问隐藏文件；
     - `/api/*`、`/apps/*`、`/oauth2/*` 不在容器内做 Node 代理，统一交由 Cilium Gateway `HTTPRoute` 同源分流；
   - 在 CI 编译阶段（Harbor 锁定 `node:24.17.0-bookworm` + Nexus `npm-public`）完成 `npm ci`、`typecheck`/`build` 与 `dist/permission-build.json` 完整性检查（凡需要该证据文件的子前端均保留校验，不降低安全标准）；BuildKit 仅 `COPY dist/` 与 `nginx/default.conf`。
2. **运行时公开配置支持**：
   - 核对各前端读取后端/Portal/OIDC 地址的方式（环境变量或 `window.__STELLAR_CONFIG__` / `/config.js`），确保同一镜像 Digest 可通过 K8s ConfigMap 挂载 `/srv/app/config.js` 适配测试环境 `*.test.stellar.k8s.internal.egon.top` 域名。
3. **接入 `.gitlab-ci.yml` 并走真实 CI 推送 Harbor**：
   - 全部 7 个前端仓推送至内网 GitLab 受保护 `dev` 分支，经 `stage11-release` Runner 真实构建并推送 Harbor：`portal-web`、`tianshu-web`、`tianquan-shoubing-web`、`tianquan-jianshen-web`、`yuheng-web`、`yaoguang-web`、`tianji-web`。

### 硬性红线
- 严禁使用 `node:24-alpine` 等公网基镜；严禁在 Mac 起容器；严禁将任何后端密钥/Token 写入前端构建产物或 `config.js`。

### 验收与交接输出
- 全部 7 个 SPA 镜像 CI 绿灯推送至 Harbor，Trivy 扫描完成；
- 汇总并输出 **7 个前端镜像的精确 `harbor.k8s.internal.egon.top/stellar-enclosure/<name>@sha256:...` 摘要与 commit 对照表**（供 Agent 3A 消费）。
```

---

## Wave 3：`platform-deploy/overlays/pve-test/` 编排与分波次上线（Wave A → B → C）

### Prompt 3A（Stage 3.1 — 等待 Wave 2 汇总 16 镜像 `@sha256` 后执行）：编排 `overlays/pve-test/` + 注册 Argo CD + 上线并验收 Wave A

```markdown
你是负责 **Wave 3A（`platform-deploy/overlays/pve-test/` GitOps 编排 + Argo CD 注册 + Wave A 上线验收）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.9–3.12 节，并获取 Wave 0D 的 Secret 索引与 Wave 2A/2B 产出的 **16 个 Harbor `@sha256` 镜像摘要**。

### 目标
1. **编写 `platform-deploy/overlays/pve-test/`（严格保持 `base/` 纯净与 Kustomize 可校验）**：
   - `shared/`：5 个测试命名空间声明（与 0D 标签一致）、东西向 + 访问 `data-test` 所需的 `CiliumNetworkPolicy`、`ReferenceGrant`（允许 `stellar-web-test` 的 `HTTPRoute` 跨命名空间引用后端 Service）、GAMMA 路由映射至测试命名空间。
   - `wave-a/`、`wave-b/`、`wave-c/`：
     - 所有 16 个工作负载均显式锁定 Harbor `@sha256` 摘要（`*-canary` 保持 `replicas: 0`）；
     - 为全部 6 个业务域编写 **Argo CD `PreSync` Flyway/DDL 迁移 Job**（使用各域镜像 `@sha256` + `<domain>-pg-migrate-auth` Secret + `stellar-internal-ca` + 禁用调度到 `storage`/`cp` + 显式 `requests`/`limits` 满足 Stage 13 CEL，`hook-delete-policy: BeforeHookCreation`）；所有运行 Deployment 强制使用 `<domain>-pg-runtime-auth` 且关闭启动期 DDL；
     - 统一注入第 10 步数据标签（`access.platform-data.egon.top/pg-test: "true"` 及按需 `redis-test`/`rabbitmq-test`）、内部 CA 挂载 `/etc/stellar/trust/ca.crt`、pgJDBC `?sslmode=verify-full&sslrootcert=/etc/stellar/trust/ca.crt`、Hikari 连接池上限（按 PLAN 第 3.9 节预算）；
     - 统一注入可观测环境变量：`MANAGEMENT_SERVER_PORT=9090`、`MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE=health,info,metrics,prometheus`、`MANAGEMENT_OTLP_TRACING_ENDPOINT=http://alloy-cluster.observability.svc.cluster.local:4318/v1/traces`、`MANAGEMENT_TRACING_SAMPLING_PROBABILITY=1.0`、`LOGGING_STRUCTURED_FORMAT_CONSOLE=logstash`；
     - 核心在线服务全部配置 **HA 套件**：初始 `replicas: 2`、跨 `worker`（80）/`infra`（20）弹性调度 + 反亲和、`startupProbe`/`readinessProbe`/`livenessProbe`（均走 `:9090`，执行器走 `/opt/stellar/probe`）、`preStop: sleep 8` + `terminationGracePeriodSeconds: 35`、`PodDisruptionBudget`（`minAvailable: 1`）、`HorizontalPodAutoscaler`（`minReplicas: 2, maxReplicas: 4`, CPU 70% / Mem 80%）；
     - 7 个测试域名 `HTTPRoute` 挂载至 `stellar-test-gw`（`.202`），同源分流 `/api`、`/apps`、`/oauth2`、`/.well-known` 至对应后端 Service。
   - `argocd/`：
     - 定义受限 `AppProject: stellar-test`（仅允许源 `gitlab.svc.internal.egon.top/stellar-enclosure/platform-deploy.git`，目标命名空间严格白名单限定在 5 个 `stellar-*-test`，**绝不含 `data-test`/`data-prod`/`observability`/`cnpl-*`**）；
     - 定义 4 个分波次 `Application`：`stellar-test-shared`、`stellar-test-wave-a`、`stellar-test-wave-b`、`stellar-test-wave-c`，全部开启 `selfHeal: true, prune: false` 并配置 `ignoreDifferences` 忽略 `apps/Deployment` 的 `/spec/replicas` + `RespectIgnoreDifferences=true`；
     - 在 GitLab `platform-deploy` 配置指向 Argo CD 的带密钥 Webhook。
2. **仅先同步并上线 `shared` + `Wave A`（暂不启动 Wave B/C）**：
   - 本地跑通 `kubectl kustomize` 全量离线校验 → 推送 `platform-deploy` `dev` 分支 → 先应用 `AppProject`、`stellar-test-shared` 与 `stellar-test-wave-a`（天枢 4 组件 + 天权手秉 + 天权剑身 + `portal-web`/`tianshu-web`/`shoubing-web`/`jianshen-web`）。

### 硬性红线
- 严禁触碰 `data-test`/`data-prod`/`root/platform-data`；严禁任何 Pod 落到 `storage01–03` 或 `cp01–03`；严禁绕过 PSA `restricted` 或 Stage 13 CEL 准入。

### Wave A 放行门禁（全部实测通过方可交接给 Agent 3B）
1. `tianshu`、`tianquan-shoubing`、`tianquan-jianshen` 3 个 PreSync Flyway Job 全部 `Succeeded`；
2. Wave A 10 个 Java Pod + 8 个 Nginx Pod 100% Ready，双副本跨节点打散，零 Pod 调度至 `storage`/`cp`；
3. `tianquan-jianshen` → `tianquan-shoubing` GAMMA gRPC 连通；
4. 严格 TLS 实测 `portal`/`tianshu`/`shoubing`/`jianshen` 四个测试子域名页面返回 200、OIDC 登录/健康与核心 API 通过；
5. `worker`/`infra` 节点内存与 `pg-test` 连接数在预算内。
```

---

### Prompt 3B（Stage 3.2 — 等待 Wave A 门禁全绿后执行）：递进上线并验收 Wave B → Wave C

```markdown
你是负责 **Wave 3B（Wave B 玉衡域 → Wave C 摇光与天玑域 递进上线与联调）** 的执行 Agent。前提条件：Agent 3A 的 Wave A 放行门禁已全部绿灯。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.12 节。

### 目标（严格先 B 后 C，单波绿灯再放下一波）
1. **上线并验收 Wave B（玉衡控制面、接入层与前端）**：
   - 在 Argo CD 激活并同步 `stellar-test-wave-b`（`yuheng-admin` ×2、`yuheng-publisher` ×1、`model-access-service` ×2、`mcp-access-service` ×2、`yuheng-web` ×2）；
   - **Wave B 门禁**：
     - `yuheng` PreSync Flyway Job `Succeeded`；
     - 7 Java + 2 Nginx Pod 全部 Ready 且跨节点分布、零 Pod 落 `storage`/`cp`；
     - `yuheng-admin` 与 `rabbitmq-test`（vhost `stellar-test`）AMQPS 5671 连通、outbox 队列正常；
     - `https://yuheng.test.stellar.k8s.internal.egon.top/` 页面与 API 严格 TLS 探测通过；
     - 核查当前节点内存利用率与 `pg-test` 活跃连接数（确认余量充足再进入 Wave C）。
2. **上线并验收 Wave C（摇光知识库、天玑 Agent/Process 与前端）**：
   - 在 Argo CD 激活并同步 `stellar-test-wave-c`（`yaoguang-stable` ×2、`yaoguang-worker` ×1、`tianji-agent-api` ×2、`tianji-process-api` ×2、`tianji-flowable-worker` ×1、`yaoguang-web` ×2、`tianji-web` ×2）；
   - **Wave C 门禁**：
     - `yaoguang` 与 `tianji` 2 个 PreSync Flyway Job `Succeeded`（核实 `vector` 向量表与 Flowable schema 均就绪）；
     - 8 Java + 4 Nginx Pod 全部 Ready 且跨节点分布、零 Pod 落 `storage`/`cp`；
     - 严格 TLS 实测 `yaoguang.test.stellar...` 与 `tianji.test.stellar...` 页面及核心 API 通过；
     - 验证全量 39 个 Pod 稳态运行下：全部 Argo CD Application `Synced/Healthy`，`pg-test` 连接数 < 120/200，`worker`/`infra` 内存健康，Ceph `HEALTH_OK`。

### 硬性红线
- Wave B 未全部绿灯前严禁启动 Wave C；任何变更必须走 GitOps 提交（`platform-deploy` `dev` 分支），严禁手工 `kubectl edit` 制造配置漂移。

### 验收与交接输出
- 输出 Wave B 与 Wave C 完整状态表（Pod 分布、PreSync Job 状态、连接数、节点资源、接口探测结果）供 Wave 4 消费。
```

---

## Wave 4：全栈可观测接入 + 高可用与终态验收

### Prompt 4A（Stage 4.1 — 等待 Wave 3B 全量上线后执行）：Stage 12 全栈可观测（Alloy / Prometheus / Tempo / Loki / Grafana / Telegram）

```markdown
你是负责 **Wave 4A（星垣测试环境全栈可观测接入）** 的执行 Agent。请先阅读 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.13 节、`infra-sre/pveprod/12-observability/cluster-alloy/render.py` 与 `infra-sre/pveprod/12-observability/prometheus/rules.yaml`。

### 目标（复用 Stage 12 既有 LGTM + Alloy + Telegram 底座，最小增量接入）
1. **Prometheus Metrics 采集（`alloy-cluster`）**：
   - 在 Stage 12 `cluster-alloy/render.py` 中新增 4 个星垣测试后端命名空间（`stellar-platform-test`、`stellar-system-test`、`stellar-permission-test`、`stellar-apps-test`）的 Pod 发现目标（匹配标签 `stellar.io/management-port="9090"`，采集 `:9090/actuator/prometheus`，`job="stellar-enclosure-test"`，保留 `namespace`/`pod`/`app`/`node` 标签）；
   - 同步补齐 `alloy-cluster` 对这 4 个命名空间的只读 `pods` RBAC 与 additive `CiliumNetworkPolicy`（仅放行 `observability/alloy-cluster` → 业务 Pod `:9090`），重新渲染并受控应用，确保既有 Stage 12 采集目标 100% 零回归。
2. **Tempo 分布式追踪与微服务 Service Graph（OTLP `4317/4318`）**：
   - 补齐 `alloy-cluster` 与 4 个业务命名空间的 additive `CiliumNetworkPolicy`（放行业务 Pod → `observability/alloy-cluster:4317,4318`）；
   - 触发一轮真实跨服务业务请求（经 Portal/Shoubing/Jianshen/Tianshu/Yuheng/Yaoguang/Tianji），在 Tempo 与 Prometheus 核实已产出 `traces_service_graph_request_total` 与真实跨服务拓扑边。
3. **Loki 结构化 JSON 日志与 Trace 联动**：
   - 确认既有 `alloy-node` DaemonSet 已将 `stellar-*-test` 容器 stdout JSON 日志写入 Loki，日志字段包含 `trace_id`/`span_id`；核对 Grafana Loki 数据源 Derived Field 可直接跳转 Tempo 对应 Trace。
4. **Grafana `Stellar-Enclosure Test` 持久化大盘与 Telegram 告警规则**：
   - 按 Stage 12 Grafana Dashboard 持久化方式新增大盘 **`Stellar-Enclosure Test`**（含全服务在线率/QPS/5xx/P99、JVM 堆与 GC、HikariCP 与 `pg-test` 连接占比、Redis/RabbitMQ、Service Graph 拓扑与 Loki 错误日志面板）；
   - 在 Stage 12 `prometheus/rules.yaml` 追加 `stellar.enclosure.test` 规则组（5xx、P99、Pod CrashLoop/NotReady、JVM Heap、Hikari 耗尽、Flyway Job 失败、Argo CD OutOfSync），重载 Prometheus 确认规则全部 `ok` 且路由至既有 Telegram 告警接收器。

### 硬性红线
- 仅增量追加，严禁破坏既有 Stage 12 监控、告警、自愈与 `node-agents` CEL 策略；严禁将 `infra-sre/` 推送至公网 GitHub。

### 验收与交接输出
- 提供 Prometheus 查询证据（全部星垣后端 `up{job="stellar-enclosure-test"} == 1`）、Tempo Service Graph 拓扑边证据、Loki 带 `trace_id` 日志样例、Grafana 大盘 URL 与新告警规则加载状态。
```

---

### Prompt 4B（Stage 4.2 — 终态收官）：高可用演练 + 安全/隔离/可观测全门禁验收与证据归档

```markdown
你是负责 **Wave 4B（高可用演练 + 终态全门禁验收 + 证据归档）** 的执行 Agent。请对照 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/PLAN-PVE-TEST.md` 第 3.14 节全部门禁逐项实测并留存证据。

### 目标（全量实测验收，不跳过任何一项）
1. **CI/CD 与制品门禁**：
   - 复核 16 个运行中镜像全部为 `harbor.k8s.internal.egon.top/stellar-enclosure/*@sha256:...`，零 `:latest`、零公网源；复核 Nexus 制品与非受保护分支凭据隔离。
2. **安全、准入与调度门禁**：
   - 核对 5 个 `stellar-*-test` 命名空间标签（`business-workload=true`、PSA `restricted`、`environment=test`）；确认 Stage 13 原生 CEL 策略 100% 启用且无例外放宽；
   - 核对全部 39 个 Pod 调度节点，证明 **`storage01–03` 与 `cp01–03` 零业务 Pod**，且所有双副本在线服务均跨节点打散；
   - **越权与跨环境隔离反例实测**：
     - 用任一业务 `*_runtime` 账号在 `pg-test` 执行 `CREATE TABLE` 验证被拒绝；
     - 从测试业务 Pod 探测 `pg-app-rw.data-prod.svc.cluster.local:5432` 验证被网络策略阻断。
3. **高可用演练（真实演练并采集零 5xx 证据）**：
   - 对 `tianshu-admin-stable` 与 `tianquan-shoubing-stable` 分别执行持续探测下的 **滚动重启 + 单 Pod 驱逐演练**，验证 `PDB minAvailable: 1` 与 `preStop: 8s` 全程零 5xx；
   - 演练一次 HPA 临时触发扩容（或模拟指标/手动校验副本变更）并观察 Argo CD 保持 `Synced/Healthy`、不将副本数强行回滚。
4. **可观测与 Telegram 告警闭环验收**：
   - 复核 Prometheus 指标、Tempo Service Graph、Loki `trace_id` 关联与 Grafana `Stellar-Enclosure Test` 大盘有实时数据；
   - 触发一次可控的测试告警规则（或验证告警路由）确认 Telegram 收到告警及恢复通知，演练后清理测试触发状态。
5. **证据归档**：
   - 将所有非敏感实测结果、镜像 `@sha256` 清单、域名清单、容量实测水位、演练耗时与截图/指标摘要汇总写入 `/Users/mario/SelfProject/Stellar-Enclosure/platform-deploy/docs/history/pve-test-bootstrap/EVIDENCE-PVE-TEST.md`（提交至内网 GitLab `platform-deploy` `dev` 分支）。

### 硬性红线
- 演练严禁破坏 `data-prod`、严禁遗留临时测试 Pod/表/策略；口令/Token 绝不写入 `EVIDENCE-PVE-TEST.md`；严禁将 `infra-sre/` 推送至公网 GitHub。
```
