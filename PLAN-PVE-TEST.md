# Stellar-Enclosure（星垣）接入 `pveprod` 测试环境分波次执行计划

> **状态**：**已批准冻结（2026-11-26）** — 可按 [PROMPTS-PVE-TEST.md](PROMPTS-PVE-TEST.md) 分波次调度 Multi-Agent 执行  
> **目标平台**：Proxmox VE 9.2 云原生底座 `pveprod-07-04`（K8s `v1.35.10` / Cilium `1.20.5` + Gateway API `1.6.3` / CNPG PG 18.7 + pgvector 0.8.7 / OT Redis Cluster 8.12 / RabbitMQ 4.4 / GitLab CE + Runner + Rootless BuildKit / Harbor / Nexus / Argo CD / Grafana LGTM + Alloy / Stage 13 CEL 准入护栏）  
> **端到端主链路**：本机代码推入内网 GitLab → 基础库/SDK 发布内网 Nexus → 业务后端与前端镜像走 CI Rootless BuildKit 推送内网 Harbor（`@sha256`）→ `platform-deploy/overlays/pve-test/` 经 Argo CD 自动同步部署至测试环境（高可用 + 全栈可观测）

---

## 0. 硬性红线与架构契约（全流程不可突破）

| 红线项 | 约束细则 |
| --- | --- |
| **Mac 管理端定位** | 本机 Mac 仅作管理端，**严禁**启动 Docker/kind/k3d/Podman，**严禁**修改 Clash Verge 配置；全部构建与验证在 `pveprod` GitLab Runner（K8s 动态 Pod）及 `admin`（`172.22.92.15`）上完成。 |
| **目录与仓库边界** | **严禁**将 `infra-sre/` 推送至任何远程公网 GitHub；**严禁**部署 `dba/`；**严禁**让 Argo CD 接管第 10 步数据底座（`data-test`、`data-prod`、`root/platform-data`）。 |
| **节点调度隔离** | **严禁**调度任何业务 Pod、迁移 Job 或 CI 构建 Pod 到 `storage01–03` 或 `cp01–03`；业务统一 `worker01–02`（权重 80）+ `infra01–02`（权重 20）跨节点弹性调度 + 同类副本反亲和。 |
| **安全与准入护栏** | **严禁**关闭 SELinux、firewalld、TLS `verify-full`、PSA `restricted`、Stage 13 原生 CEL VAP 准入或 BuildKit 镜像源策略；所有业务镜像必须为 `harbor.k8s.internal.egon.top/<project>/<name>@sha256:...`，禁止 `:latest`；口令/Token 绝不入 Git、镜像或日志。 |
| **环境命名空间隔离** | `overlays/pve-test/` 使用 `-test` 后缀命名空间，与未来同集群的 `pve-prod`（`*-prod`）物理隔离，且所有测试命名空间统一打标 `workload.egon.top/environment=test`、`security.egon.top/business-workload=true` 与 PSA `restricted`（`v1.35`）。 |

---

## 1. 工作区盘点与关键技术发现（已核对源码与底座契约）

通过核对本工作区全部 19 个 Git 仓、`Stellar-Enclosure-Parent/release/maven-release-order.json`、`web-sdk`、全部 9 个可执行后端 `pom.xml`/`application.yml`、7 个前端仓及 `infra-sre/pveprod/` 06–13 阶段契约，识别出 **6 项必须在执行前统一处理的关键现状**：

1. **`Stellar-Enclosure-Parent/pom.xml` 默认关闭 `maven-deploy-plugin`**：当前根 POM 中 `maven-deploy-plugin` 设 `<skip>true</skip>` 且 `<distributionManagement>` 仅指向公网 Sonatype Central（`-Prelease` 强绑定 GPG 签名与 `central-publishing-maven-plugin`）。**对策**：新增无侵入的 `<profile><id>nexus-internal</id>`（或在 CI 显式传 `-Dmaven.deploy.skip=false` + `altReleaseDeploymentRepository` / `altSnapshotDeploymentRepository` 并跳过 `central-publishing-maven-plugin`），不影响公网发布逻辑。
2. **`maven-release-order.json` 含 69 个模块、存在跨仓环状拓扑与 3 个 SNAPSHOT**：
   - `Stellar-Enclosure-Components/stellar-enclosure-component-rpc-tianshu-adapter` 反向依赖 `tianshu-starter` 和 `tianquan-shoubing-starter`，而 `tianshu-ai-starter` 又依赖 `rpc-tianshu-adapter`；因此必须严格按 **8 个拓扑层级** 分批发布，不能按仓库一把梭。
   - 有 3 个模块为 SNAPSHOT 版本（`llm-client-starter:0.0.1-SNAPSHOT`、`agent-flow-starter:0.0.2-SNAPSHOT`、`transactional-outbox-starter:0.0.2-SNAPSHOT`），须同时建 `maven-releases` 与 `maven-snapshots` 两个 hosted 仓。
3. **`web-sdk` 硬编码公网 `publishConfig.registry`**：两个子包均在 `package.json` 声明 `https://registry.npmjs.org/`。**对策**：CI 发布时通过 `npm publish --registry https://nexus.svc.internal.egon.top/repository/npm-hosted/` 显式覆写，并注入内部 CA（`NODE_EXTRA_CA_CERTS`）。
4. **现有 Dockerfile 均不满足 `pveprod` CEL/PSA/BuildKit 基线**：
   - 现有 4 个后端 Dockerfile（`tianshu-admin`、`yaoguang-admin`、`yuheng-admin`、`mcp-access-service`）均拉取公网 `eclipse-temurin:25-jre*`，且 `tianshu-admin` 缺失非 root `USER`；另有 **5 个可执行后端完全缺失 Dockerfile**（`tianquan-shoubing-admin`、`tianquan-jianshen-admin`、`model-access-service`、`tianji-agent-server`、`tianji-process-server`）。
   - 现有 3 个前端 Dockerfile（`tianshu-web`、`yaoguang-web`、`yuheng-web`）均用公网 `node:24-alpine` + `static-server.mjs`，另有 **4 个前端缺失 Dockerfile**（`portal`、`tianquan-shoubing-web`、`tianquan-jianshen-web`、`tianji-web`）。**对策**：全部 7 个前端统一收口为 Stage 11 标准（CI 在 Harbor `node` 镜像内编译 `dist/` 并校验 `permission-build.json`，BuildKit 仅 `COPY` 进 Harbor 锁定 `nginx-unprivileged:1.30.8-alpine`，同源 `/api` 与 `/apps` 路由由 Cilium Gateway `HTTPRoute` 承接）。
5. **全栈可观测依赖缺口**：当前 9 个后端 POM 中均未引入 `micrometer-registry-prometheus` 与 `micrometer-tracing-bridge-otel` / `opentelemetry-exporter-otlp`，且 `management.endpoints.web.exposure.include` 仅开 `health,info,metrics`（缺 `prometheus`），管理端口不统一（`8081`/`18085`/复用业务端口）。**对策**：在 `Stellar-Enclosure-Parent/platform-parent` 统一引入 Prometheus + OTLP Tracing 依赖，并利用 Spring Boot 4.1 原生结构化日志（`logging.structured.format.console=logstash`）输出带 `trace_id`/`span_id` 的 JSON 日志到 stdout，配合 `overlays/pve-test/` 统一注入 `MANAGEMENT_SERVER_PORT=9090`。
6. **`redis-test` ACL 键前缀限制**：第 10 步默认 `redis-app` ACL 仅放行 `cache:*` 与 `session:*`，而星垣服务（ID 发号器租约、天枢/天权/玉衡/摇光缓存与 MCP 规则）使用 `stellar:*`、`tianshu:*`、`shoubing:*`、`jianshen:*`、`yuheng:*`、`yaoguang:*`、`tianji:*` 前缀。**对策**：在 `data-test/redis-test` 增配专属测试 ACL 用户 `stellar-test-app`（不动生产 `redis-prod`）。

---

## 2. 总体波次总览与 Multi-Agent 并行分工

```text
Wave 0（平台与制品前置）
  ├─ 0A: GitLab 建组/建仓/迁仓/保护分支/公共 CI 模板
  ├─ 0B: Nexus 补仓 (maven-releases/snapshots, npm-hosted) + 发布账号
  ├─ 0C: Harbor 建 stellar-enclosure 项目 + Trivy 扫描 + push/pull robot
  └─ 0D: 数据与入口前置 (pg-test 6库/角色 + redis-test ACL + rabbitmq-test vhost + 测试 VIP/DNS/TLS)
         │
         ▼
Wave 1（基础库与 SDK 发包到 Nexus）
  ├─ 1A: 严格按 maven-release-order.json 8 级拓扑发布 69 个 Maven 制品 (+ 天玑共享库)
  └─ 1B: 发布 web-sdk (@stellar-enclosure/web-shared → tianquan-jianshen-react-sdk)
         │
         ▼
Wave 2（Dockerfile 补齐/合规改造 + 观测依赖注入 + 全量 CI 推 Harbor @sha256）
  ├─ 2A: 9 个后端可执行服务 Dockerfile + 统一 Prometheus/OTLP/JSON 日志配置 → CI 构建推 Harbor
  └─ 2B: 7 个 SPA 前端 Dockerfile + Nginx 配置 + .npmrc → CI 构建推 Harbor
         │
         ▼
Wave 3（platform-deploy/overlays/pve-test/ 编排 + 分批上线 Wave A → B → C）
  ├─ 3.0: 构建 overlays/pve-test/（命名空间、Secret 引用、PreSync Flyway Job、PDB、HPA、HTTPRoute、Argo CD Apps）
  ├─ Wave A: 天枢 + 天权手秉 + 天权剑身 + Portal / tianshu-web / shoubing-web / jianshen-web
  ├─ Wave B: 玉衡控制面/发布器 + model-access + mcp-access + yuheng-web
  └─ Wave C: 摇光 API/Worker + 天玑 Agent/Process/Flowable Worker + yaoguang-web / tianji-web
         │
         ▼
Wave 4（高可用演练 + 全栈可观测接入 + 终态验收门禁）
  ├─ 4A: Alloy 采集接入 (:9090/actuator/prometheus + OTLP 4317/4318 + Loki JSON trace_id)
  ├─ 4B: Grafana "Stellar-Enclosure Test" 大盘 + Prometheus/Alertmanager Telegram 告警规则
  └─ 4C: HA（跨节点打散/PDB/HPA/滚更/驱逐）+ 端到端业务与可观测全门禁验收
```

---

## 3. 分阶段详细执行设计

### Phase 0（Wave 0）：GitLab、Nexus、Harbor 与数据/入口前置

#### 3.1 GitLab 迁仓清单与分支/CI 策略（`https://gitlab.svc.internal.egon.top/stellar-enclosure`）

在内网 GitLab 创建私有 Group `stellar-enclosure`（禁止匿名访问），本机各仓新增独立远端 `pve-gitlab`（保留原 GitHub `origin` 不破坏），推送当前 `main` 分支，并同步建立 `dev` 分支（作为测试环境发布触发分支，与 Stage 11 规范对齐；`main` 与 `dev` 均设为 **Protected Branch**）。

| 分类 | 仓库名（19 个，含 1 个新建公共 CI 仓） | 说明 | 是否推公网 GitHub |
| --- | --- | --- | --- |
| 公共 CI | `ci-templates`（**新建**） | 存放 Java Maven/Nexus、Node/npm、BuildKit/Harbor、GitOps digest 更新公共 CI 模板与内部根 CA 证书引用 | 否（仅内网） |
| 基础库 (4) | `Stellar-Enclosure-Parent`、`Stellar-Enclosure-Components`、`Stellar-Enclosure-COLA`、`web-sdk` | 基础 POM/BOM/组件库/前端 SDK | 沿用现有 |
| 后端服务 (6) | `tianshu-service`、`tianquan-shoubing-service`、`tianquan-jianshen-service`、`yuheng-service`、`yaoguang-service`、`tianji-service` | 9 个可执行 Spring Boot 服务源码 | 沿用现有 |
| 前端 SPA (7) | `portal`、`tianshu-web`、`tianquan-shoubing-web`、`tianquan-jianshen-web`、`yuheng-web`、`yaoguang-web`、`tianji-web` | 7 个 Vite+React SPA 源码 | 沿用现有 |
| GitOps (1) | `platform-deploy` | 星垣纯应用拓扑 + `overlays/pve-test/`（Argo CD 同步源） | 仅内网（按需） |
| **明确排除** | `infra-sre/`、`dba/` | **`infra-sre/` 严禁推任何公网 GitHub**；`dba/` 不迁不部署 | **严禁** |

**Group 级受保护 CI/CD 变量（仅 `Protected + Masked` 暴露给受保护分支，使用既有 Runner tag `stage11-release`）**：
- `NEXUS_URL=https://nexus.svc.internal.egon.top`、`NEXUS_READER_USER` / `NEXUS_READER_PASSWORD`、`NEXUS_PUBLISHER_USER` / `NEXUS_PUBLISHER_PASSWORD`
- `HARBOR_REGISTRY=harbor.k8s.internal.egon.top`、`HARBOR_PROJECT=stellar-enclosure`、`HARBOR_PUSH_USER` / `HARBOR_PUSH_PASSWORD`
- `GITOPS_REPO_URL=https://gitlab.svc.internal.egon.top/stellar-enclosure/platform-deploy.git`、`GITOPS_PUSH_TOKEN`（仅具 `platform-deploy` 写权限的 Project Access Token）

#### 3.2 Nexus 私有托管制品仓库配置（`https://nexus.svc.internal.egon.top`）

1. 在 `nexus`（`172.22.92.14`）通过 Nexus REST API 幂等补齐 3 个 hosted 仓库并挂载至现有 Group（排在 proxy 仓库之前）：
   - `maven-releases`（`maven2` hosted，Version policy: `Release`，Write policy: `Allow once`；首次联调完成后锁定禁止覆盖）→ 加入 `maven-public`
   - `maven-snapshots`（`maven2` hosted，Version policy: `Snapshot`，Write policy: `Allow redeploy`）→ 加入 `maven-public`
   - `npm-hosted`（`npm` hosted，Write policy: `Allow once`）→ 加入 `npm-public`（同时核对 npm Bearer Token Realm 已启用）
2. 权限最小化：
   - 复用 `cnpl-reader`（对 `maven-public`、`npm-public` 只读）供常规编译/拉依赖；
   - 新建 `stellar-publisher`（仅对 `maven-releases`、`maven-snapshots`、`npm-hosted` 具写权限，无管理员权限），凭据存 `admin:/home/ops/.cnpl-secrets/stellar-nexus-publisher.json`（`0600`）并写入 GitLab 受保护变量。

#### 3.3 Harbor 项目与机器人配置（`https://harbor.k8s.internal.egon.top`）

1. 新建私有项目 `stellar-enclosure`（存储配额 15 GiB，开启 **Trivy 推送自动扫描**，默认阻止 Critical 漏洞策略先设为告警/记录，待首轮扫描基线建立后收紧；配置 Tag Retention 保留最近 10 个版本及全部在用摘要）。
2. 新建两个项目级最小权限 Robot：
   - `robot$stellar-enclosure+ci-push`：仅 `stellar-enclosure` 项目的 `repository:push/pull` + `artifact:read`（同时授予 `stage11-platform` 只读 pull 权限供 BuildKit 拉锁定的 `temurin-jre` / `nginx-unprivileged` 基镜）；
   - `robot$stellar-enclosure+k8s-pull`：仅 `stellar-enclosure` 项目的 `repository:pull`，分发为各测试命名空间的 `stellar-harbor-pull` Secret。

---

### Phase 1（Wave 1）：Nexus 制品发布顺序（严格按拓扑 DAG）

#### 3.4 Maven 制品 8 级拓扑发布顺序（依据 `Stellar-Enclosure-Parent/release/maven-release-order.json`，共 69 项 + 天玑库）

所有发布均在 GitLab Runner（`maven:3.9.15-eclipse-temurin-25-noble` 锁定镜像 + 内部 CA truststore + `settings.xml` 指向 `maven-public`）中执行，命令启用 `-Pnexus-internal -DskipTests`（单元测试在 `verify` 阶段执行）。

| 发布层级 | 仓库 | 发布模块（精确 artifactId & 版本） | 目标 Nexus 仓 |
| --- | --- | --- | --- |
| **L1 根 BOM 与父 POM** | `Stellar-Enclosure-Components` → `Stellar-Enclosure-Parent` | 1. `stellar-enclosure-components-bom:0.0.1` (`pom`)<br>2. `stellar-enclosure-parent:0.0.1` (`pom`)<br>3. `stellar-enclosure-platform-parent:0.0.1` (`pom`) | `maven-releases` |
| **L2 COLA 开放 Facade 与父 POM** | `Stellar-Enclosure-COLA` | `source-service-open-facade`、`source-web-open-facade`、`archetypes-parent`、`archetype-{agent,light,light-open,react-admin,service-open,web-open}`（9 项，`0.0.1`） | `maven-releases` |
| **L3 Components 核心组件（除 `rpc-tianshu-adapter`）** | `Stellar-Enclosure-Components` | `components-parent` → `common`（`test`/`trace`/`core`/`trace-starter`/`cache-starter`/`crypto`/`data-desensitize-starter`/`id-starter`/`mybatis-plus-sharding-jdbc-ext-starter`）、`bytecode`（`api`/`bridge`/`core`/`runtime`/`agent`/`architecture-maven-plugin`/`starter`）、`dynamic-thread-pool`+`starter`、`method-extension`+`starter`、`access-guard-starter`、`rag-starter`、`rule-engine-starter`、`rpc`+`rpc-starter`、`code-generator`（30 项 Release）<br>**以及 3 项 SNAPSHOT**：`llm-client-starter:0.0.1-SNAPSHOT`、`agent-flow-starter:0.0.2-SNAPSHOT`、`transactional-outbox-starter:0.0.2-SNAPSHOT` | 30 项 → `maven-releases`<br>3 项 → `maven-snapshots` |
| **L4 身份与网关契约/Starter** | `tianquan-shoubing-service` → `tianquan-jianshen-service` → `yuheng-service` → `Stellar-Enclosure-COLA` | 1. `shoubing`: root POM + `core` + `rpc-contract` + `starter`（4 项）<br>2. `jianshen`: root POM + `contract` + `core` + `processor` + `manifest-cli` + `starter`（6 项，依赖 `shoubing-starter`）<br>3. `yuheng`: root POM + `contract` + `starter` + `starter-openapi` + `starter-openapi-{webflux,webmvc}`（6 项）<br>4. `COLA` 非开放部分: `source-{service,web}-facade`、`archetype-{service,web}`（4 项） | `maven-releases` |
| **L5 天枢基础 Starter** | `tianshu-service` | root POM (`stellar-enclosure-tianshu`) + `stellar-enclosure-tianshu-starter`（依赖 `jianshen-contract/processor`、`shoubing-starter`） | `maven-releases` |
| **L6 跨仓桥接适配器** | `Stellar-Enclosure-Components` | `stellar-enclosure-component-rpc-tianshu-adapter:0.0.1`（依赖 `tianshu-starter`、`shoubing-starter`、`rpc-starter`） | `maven-releases` |
| **L7 天枢高层客户端** | `tianshu-service` | `stellar-enclosure-tianshu-list-client:0.0.1` + `stellar-enclosure-tianshu-ai-starter:0.0.1`（依赖 `rpc-tianshu-adapter`） | `maven-releases` |
| **L8 天玑共享库（按需）** | `tianji-service` | `tianji-contract`、`tianji-client`、`tianji-worker-starter`（供独立消费端复用） | `maven-releases` |

> **验收门禁（Wave 1 Maven）**：清空临时容器本地 `~/.m2/repository` 后，仅配置 `nexus` `maven-public` 镜像，拉取并成功编译下游 `yaoguang-service` 与 `tianji-service`，确认零公网直连、零缺失构件。

#### 3.5 `web-sdk` 发布顺序（Nexus `npm-hosted`）

1. `@stellar-enclosure/stellar-enclosure-web-shared@0.1.1` → `npm publish --registry https://nexus.svc.internal.egon.top/repository/npm-hosted/`
2. `@stellar-enclosure/stellar-enclosure-tianquan-jianshen-react-sdk@0.1.1`（依赖 `web-shared@0.1.1`）→ 同上发布

> **验收门禁（Wave 1 npm）**：在干净 Node 24 CI 容器中仅配置 `registry=https://nexus.svc.internal.egon.top/repository/npm-public/`，在 `portal` 与 `tianquan-jianshen-web` 执行 `npm ci && npm run build` 成功。

---

### Phase 2（Wave 2）：Dockerfile 补齐/合规改造与 Harbor 镜像构建（`@sha256`）

#### 3.6 锁定基镜与构建策略（完全遵循 Stage 11 Rootless BuildKit 约束）

- **CI 编译容器**：`maven@sha256:f7a00146...`（JDK 25）、`node@sha256:acaf2d5e...`（Node 24.17）
- **BuildKit 打包容器**：`buildkit@sha256:ef70e344...`（Rootless，仅 `COPY` 产物，不访问公网）
- **Java 运行基镜**：`harbor.k8s.internal.egon.top/stage11-platform/temurin-jre@sha256:334f294a3edd3fc7c2a7b12ed0f4b3f43c2e9bd39de2867996b4ae6a652721bf`（`USER 10001:10001`，`exec java -jar /app/app.jar`）
- **SPA 运行基镜**：`harbor.k8s.internal.egon.top/stage11-platform/nginx-unprivileged@sha256:1e31c2253d7f0ff6f02ebc801a2c9d9b7dc5ecb8046816d59e25dc822e9cf0f7`（`USER 101:101`，监听 `8080`，提供 `/healthz`、`index.html` `no-cache`、`/assets/*` `immutable`）

#### 3.7 后端 9 个可执行镜像清单（覆盖 `platform-deploy` 全部 18 个 Java Deployment）

| # | Harbor 镜像路径（`harbor.k8s.internal.egon.top/stellar-enclosure/...`） | 源码模块路径 | Dockerfile 动作 | 端口（业务/RPC/管理） | 驱动的 K8s Deployment（18 个） |
| --- | --- | --- | --- | --- | --- |
| 1 | `tianshu-admin` | `tianshu-service/stellar-enclosure-tianshu-admin` | **改造**（换 Harbor 基镜 + `USER 10001:10001` + 保留 `/opt/stellar/probe`） | `18080` / `19080` / `9090` | `tianshu-admin-stable`、`tianshu-admin-canary`、`tianshu-config`、`tianshu-observer`、`tianshu-config-publisher`（5 个） |
| 2 | `tianquan-shoubing-admin` | `tianquan-shoubing-service/stellar-enclosure-tianquan-shoubing-admin` | **新建** | `18120` / `18122` / `9090` | `tianquan-shoubing-stable`、`tianquan-shoubing-canary`（2 个） |
| 3 | `tianquan-jianshen-admin` | `tianquan-jianshen-service/stellar-enclosure-tianquan-jianshen-admin` | **新建** | `18124` / — / `9090` | `tianquan-jianshen`（1 个） |
| 4 | `yuheng-admin` | `yuheng-service/stellar-enclosure-yuheng-admin` | **改造**（换 Harbor 基镜 + `USER 10001:10001` + 保留 `/opt/stellar/probe`） | `8080` / — / `9090` | `yuheng-admin`、`yuheng-publisher`（2 个） |
| 5 | `model-access-service` | `yuheng-service/stellar-enclosure-model-access-service` | **新建** | `8080` / — / `9090` | `model-access-service`（1 个） |
| 6 | `mcp-access-service` | `yuheng-service/stellar-enclosure-mcp-access-service` | **改造**（换 Harbor 基镜 + `USER 10001:10001` + 移除隐式 `VOLUME` 改 K8s `emptyDir`） | `18084` / — / `9090` | `mcp-access-service`（1 个） |
| 7 | `yaoguang-admin` | `yaoguang-service/stellar-enclosure-yaoguang-admin` | **改造**（换 Harbor 基镜 + `USER 10001:10001`） | `8080` / — / `9090` | `yaoguang-stable`、`yaoguang-canary`、`yaoguang-worker`（3 个） |
| 8 | `tianji-agent-server` | `tianji-service/stellar-enclosure-tianji-agent-server` | **新建** | `8080` / — / `9090` | `tianji-agent-api`（1 个） |
| 9 | `tianji-process-server` | `tianji-service/stellar-enclosure-tianji-process-server` | **新建** | `8080` / — / `9090` | `tianji-process-api`、`tianji-flowable-worker`（2 个） |

> **后端观测底座统一改造（Wave 2 同步合入）**：
> - 在 `Stellar-Enclosure-Parent/platform-parent/pom.xml` 引入 `micrometer-registry-prometheus`、`micrometer-tracing-bridge-otel`、`opentelemetry-exporter-otlp`（或按服务补齐）；
> - 统一支持环境变量驱动：`MANAGEMENT_SERVER_PORT=9090`、`MANAGEMENT_ENDPOINTS_WEB_EXPOSURE_INCLUDE=health,info,metrics,prometheus`、`MANAGEMENT_OTLP_TRACING_ENDPOINT=http://alloy-cluster.observability.svc.cluster.local:4318/v1/traces`、`LOGGING_STRUCTURED_FORMAT_CONSOLE=logstash`（Spring Boot 4 原生 JSON 日志，自动携带 `trace_id`/`span_id`）。

#### 3.8 前端 7 个 SPA 镜像清单（统一收口为 `nginx-unprivileged`）

| # | Harbor 镜像路径 | 仓库 | Dockerfile 动作 | 挂载运行时配置 |
| --- | --- | --- | --- | --- |
| 1 | `portal-web` | `portal` | **新建**（Nginx + `default.conf`） | `/srv/app/config.js`（ConfigMap，注入各子系统测试域名与 OIDC 公开参数） |
| 2 | `tianshu-web` | `tianshu-web` | **改造**（`node:24-alpine` → Harbor `nginx-unprivileged`，CI 阶段校验 `dist/permission-build.json`） | `/srv/app/config.js` |
| 3 | `tianquan-shoubing-web` | `tianquan-shoubing-web` | **新建** | `/srv/app/config.js` |
| 4 | `tianquan-jianshen-web` | `tianquan-jianshen-web` | **新建**（含 `build:release` 与 `permission-build.json` 校验） | `/srv/app/config.js` |
| 5 | `yuheng-web` | `yuheng-web` | **改造**（`node:24-alpine` → Harbor `nginx-unprivileged`） | `/srv/app/config.js` |
| 6 | `yaoguang-web` | `yaoguang-web` | **改造**（`node:24-alpine` → Harbor `nginx-unprivileged`） | `/srv/app/config.js` |
| 7 | `tianji-web` | `tianji-web` | **新建** | `/srv/app/config.js` |

> **验收门禁（Wave 2）**：16 个镜像全部经 GitLab Runner 真实流水线构建推送至 `harbor.k8s.internal.egon.top/stellar-enclosure/*`，全部获得 `@sha256` 摘要，Trivy 扫描完成，无 root 用户，无公网基础层引用。

---

### Phase 3（Wave 3）：`data-test` 规划、测试域名规划与分波次部署（Wave A → B → C）

#### 3.9 `pg-test` 数据库 / Schema / 独立角色与连接池预算

在既有 `data-test/pg-test`（PG `18.7` + pgvector `0.8.7`，3 副本，`1Gi`，`max_connections=200`）中，由 `admin` 通过受控脚本幂等创建 **6 个独立业务库** 与 **每域三角色模型**（`<domain>_owner` 无登录、`*_migrate` 仅 PreSync Job 使用、`*_runtime` 仅 DML 权限，拒绝 DDL）：

| 业务域 | 数据库名 | Schema 清单 | `vector` 扩展 | 独立角色（Owner / Migrate / Runtime） | 迁移源（独立 PreSync Job 执行） | 单 Pod Hikari 上限 | 测试副本数 / 峰值连接 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 天枢 | `tianshu_test` | `public`, `egon_outbox` | 启用（SI 向量） | `tianshu_owner` / `tianshu_migrate` / `tianshu_runtime` | `db/postgresql`(9) + `db/egon-mp`(12) + `db/egon-outbox-mp`(3) + `egon-ddl`/`operation-log` | admin:4 / config:3 / ctrl:2 | 6 Pod / ~26 |
| 天权手秉 | `tianquan_shoubing_test` | `public`, `egon_outbox` | 否 | `shoubing_owner` / `shoubing_migrate` / `shoubing_runtime` | `db/migration`(6) + `db/egon-mp`(10) + `db/egon-outbox-mp`(3) | 4 | 2 Pod / ~12 |
| 天权剑身 | `tianquan_jianshen_test` | `public`, `egon_outbox` | 否 | `jianshen_owner` / `jianshen_migrate` / `jianshen_runtime` | `db/migration`(19) + `db/egon-outbox-mp`(3) | 4 | 2 Pod / ~12 |
| 玉衡域 | `yuheng_test` | `public`, `egon_outbox` | 否 | `yuheng_owner` / `yuheng_migrate` / `yuheng_runtime` | `db/migration`(13) + `db/egon-mp`(4) + `db/egon-outbox-mp`(3)（供 `yuheng-admin` / `publisher` / `model-access` / `mcp-access` 共用） | admin:4 / access:3 / pub:2 | 7 Pod / ~28 |
| 摇光 | `yaoguang_test` | `public`, `egon_outbox` | 启用（知识库） | `yaoguang_owner` / `yaoguang_migrate` / `yaoguang_runtime` | `db/egon-mp`(1) + `db/egon-outbox-mp`(3) | api:4 / worker:3 | 3 Pod / ~15 |
| 天玑 | `tianji_test` | `public`, `tianji_agent`, `tianji_process`, `egon_outbox` | 启用（记忆向量） | `tianji_owner` / `tianji_migrate` / `tianji_runtime` | `db/tianji-agent`(18) + `db/tianji-process`(15) + `db/tianji-worker`(3) + `db/egon-agent-memory`(2) + `db/egon-outbox-mp`(3) + Flowable 表 | agent:4 / proc:4 / worker:3 | 5 Pod / ~22 |
| **合计** | **6 库** | — | 3 库启用 | **18 角色（6 组隔离）** | **全部走 PreSync Job，应用启动禁跑 DDL** | — | **稳态 ~84 / 滚更峰值 ~115 ≤ 160** |

> **TLS 与网络策略契约**：
> - 全部 pgJDBC URL 强制 `?sslmode=verify-full&sslrootcert=/etc/stellar/trust/ca.crt`；
> - `redis-test` 新增测试 ACL 用户 `stellar-test-app`（覆盖 `stellar:*`、`tianshu:*`、`shoubing:*`、`jianshen:*`、`yuheng:*`、`yaoguang:*`、`tianji:*`、`cache:*`、`session:*`），业务使用 TLS Cluster 模式连 `redis-test-leader.data-test.svc.cluster.local:6379`；
> - `rabbitmq-test` 新增 vhost `stellar-test` 及 `stellar-test-publisher` / `stellar-test-consumer` 用户（AMQPS `5671` + Quorum 队列）；
> - 所有业务 Pod 按第 10 步契约打标：`access.platform-data.egon.top/pg-test: "true"`，按需追加 `redis-test: "true"`、`rabbitmq-test: "true"`；
> - 运行 Secret 由 `admin` 经受控脚本注入各测试命名空间，Git 仅存 Secret 名称与 key 引用。

#### 3.10 测试命名空间、测试域名与 Gateway 入口规划

- **测试命名空间（5 个，全量打标 `workload.egon.top/environment=test`、`security.egon.top/business-workload=true`、PSA `restricted`）**：
  - `stellar-platform-test`（原 `platform-prod`：`tianshu-admin`、`yuheng-admin`）
  - `stellar-system-test`（原 `platform-system`：`tianshu-config`、`tianshu-observer`、`tianshu-config-publisher`、`yuheng-publisher`）
  - `stellar-permission-test`（原 `permission-prod`：`tianquan-shoubing`、`tianquan-jianshen`）
  - `stellar-apps-test`（原 `apps-prod`：`yaoguang`、`yaoguang-worker`、`tianji-agent-api`、`tianji-process-api`、`tianji-flowable-worker`、`model-access-service`、`mcp-access-service`）
  - `stellar-web-test`（7 个 SPA 前端 + `HTTPRoute`；配合各后端命名空间 `ReferenceGrant` 跨命名空间转发 `/api`）

- **Gateway VIP 与内网 DNS 方案（推荐方案 A：独立 MetalLB VIP `172.22.92.202`）**：
  - **推荐理由**：现有 `.201` 承载全平台运维面板（Argo CD / Grafana / Prometheus / Rancher 等）；为星垣测试环境从既有 MetalLB 池（`172.22.92.201–210`）分配独立 VIP **`172.22.92.202`**，新建 `Gateway` `stellar-test-gw`（`gatewayClassName: cnpl-internal`），由第 06 步内部根 CA 签发单张覆盖全部测试子域名的多 SAN 叶证书（`stellar-test-tls`），既与平台面板物理隔离，又直接复用 Cilium Gateway API 底座。
  - **备选方案 B**：复用 `.201`（`cnpl-0801/internal`），追加 7 个测试 HTTPS Listener（操作简单，但与 infra 面板共用同一 Gateway 资源与 VIP）。

- **测试域名清单（内网 DNS `172.22.92.11` 全部指向 `172.22.92.202`）**：

| 子域名 | 同源路径分流（`HTTPRoute`） | 所属上线波次 |
| --- | --- | --- |
| `portal.test.stellar.k8s.internal.egon.top` | `/` → `portal-web:8080` | Wave A |
| `tianshu.test.stellar.k8s.internal.egon.top` | `/api/`、`/apps/` → `tianshu-admin:18080`；`/` → `tianshu-web:8080` | Wave A |
| `shoubing.test.stellar.k8s.internal.egon.top` | `/api/`、`/oauth2/`、`/.well-known/` → `tianquan-shoubing:18120`；`/` → `tianquan-shoubing-web:8080` | Wave A |
| `jianshen.test.stellar.k8s.internal.egon.top` | `/api/` → `tianquan-jianshen:18124`；`/` → `tianquan-jianshen-web:8080` | Wave A |
| `yuheng.test.stellar.k8s.internal.egon.top` | `/api/` → `yuheng-admin:8080`；`/` → `yuheng-web:8080` | Wave B |
| `yaoguang.test.stellar.k8s.internal.egon.top` | `/api/` → `yaoguang:8080`；`/` → `yaoguang-web:8080` | Wave C |
| `tianji.test.stellar.k8s.internal.egon.top` | `/api/v1/agent/` → `tianji-agent-api:8080`；`/api/v1/process/` → `tianji-process-api:8080`；`/` → `tianji-web:8080` | Wave C |

#### 3.11 `platform-deploy/overlays/pve-test/` 目录结构与 Argo CD 编排

```text
platform-deploy/
  overlays/pve-test/
    shared/             # 5 个测试命名空间、NetworkPolicy（连 data-test + 东西向 + Alloy）、ReferenceGrant、Gateway
    wave-a/             # PreSync Flyway Jobs (tianshu/shoubing/jianshen) + Wave A 后端/前端/PDB/HPA/HTTPRoute
    wave-b/             # PreSync Flyway Job (yuheng) + Wave B 后端/前端/PDB/HPA/HTTPRoute
    wave-c/             # PreSync Flyway Jobs (yaoguang/tianji) + Wave C 后端/前端/PDB/HPA/HTTPRoute
    argocd/             # AppProject (stellar-test) + 4 个分波次 Application (shared / wave-a / wave-b / wave-c)
```

- **Argo CD 关键配置**：
  - 独立 `AppProject: stellar-test`：源仅限 `gitlab.svc.internal.egon.top/stellar-enclosure/platform-deploy.git`，目标命名空间严格白名单限定在 5 个 `stellar-*-test` 命名空间（绝不包含 `data-test`/`data-prod`/`observability`/`cnpl-*`）；
  - 每个 Application 启用 `automated: { selfHeal: true, prune: false }`，并配置 `ignoreDifferences` 忽略 `apps/Deployment` 的 `/spec/replicas` + `syncOptions: [RespectIgnoreDifferences=true]`，避免与 HPA 冲突；
  - 推送 `platform-deploy` 通过 GitLab Webhook 触发 Argo CD 自动同步。

#### 3.12 分波次上线计划、高可用规格与容量预算

> **节点可调度总预算**：`worker01–02`（2 × 8 vCPU / 16 GiB）优先（权重 80）+ `infra01–02`（2 × 8 vCPU / 12 GiB）溢出（权重 20），扣除底座组件后可用余量 > 30 GiB RAM / > 24 vCPU。全部工作负载延续 `base/workloads/` 的 JVM 与反亲和约束，**`*-canary` 保持 `replicas: 0`**（按需启用）。

| 波次 | 上线工作负载与初始副本 | HA 配置（PDB / HPA / 探针） | 波次资源预算（Req / Lim） | 波次放行门禁 |
| --- | --- | --- | --- | --- |
| **Wave A**<br>配置与身份底座 | • `tianshu-admin-stable` ×2<br>• `tianshu-config` ×2<br>• `tianshu-observer` ×1、`tianshu-config-publisher` ×1<br>• `tianquan-shoubing-stable` ×2<br>• `tianquan-jianshen` ×2<br>• `portal-web` / `tianshu-web` / `tianquan-shoubing-web` / `tianquan-jianshen-web` 各 ×2 | • 全部在线服务：`minReplicas=2, maxReplicas=4`（CPU 70% / Mem 80%）、`PDB minAvailable: 1`<br>• 三探针：`startupProbe`（`/actuator/health/readiness` 10s×18）、`readinessProbe`（`/actuator/health/readiness` 10s）、`livenessProbe`（`/actuator/health/liveness` 15s）均走 `:9090`<br>• `preStop: sleep 8` + `terminationGracePeriodSeconds: 35`<br>• 轻量执行器使用 `/opt/stellar/probe` exec 探针 | 10 Java + 8 Nginx<br>CPU Req: `1.26` 核<br>Mem Req: `3.84 GiB`<br>Mem Lim: `7.90 GiB` | 1. 3 个 PreSync Flyway Job `Succeeded`<br>2. 全部 Pod Ready 且跨节点打散（零 Pod 落 `storage`/`cp`）<br>3. `tianquan-jianshen` → `tianquan-shoubing` GAMMA gRPC 连通<br>4. 浏览器/curl 严格 TLS 访问 Portal 及 3 个子前端、登录签发 OIDC Token 通过<br>5. `pg-test` / `redis-test` 读写与越权拒绝通过 |
| **Wave B**<br>玉衡网关与接入层 | • `yuheng-admin` ×2<br>• `yuheng-publisher` ×1<br>• `model-access-service` ×2<br>• `mcp-access-service` ×2<br>• `yuheng-web` ×2 | 同 Wave A（4 个在线后端 + `yuheng-web` 配 2 副本 + PDB + HPA + 三探针 + `preStop: 8s`；`mcp-access-service` 挂 `emptyDir` 至 `/var/lib/egon-yuheng-mcp`） | 7 Java + 2 Nginx<br>CPU Req: `0.71` 核<br>Mem Req: `2.62 GiB`<br>Mem Lim: `5.30 GiB` | 1. `yuheng` PreSync Flyway Job `Succeeded`<br>2. `yuheng-admin` → `rabbitmq-test` AMQPS 连通，outbox 投递正常<br>3. `yuheng.test.stellar...` 页面及 API 管理接口通过<br>4. `model-access` / `mcp-access` 健康与隔离出口策略校验通过 |
| **Wave C**<br>摇光知识与天玑执行 | • `yaoguang-stable` ×2、`yaoguang-worker` ×1<br>• `tianji-agent-api` ×2<br>• `tianji-process-api` ×2、`tianji-flowable-worker` ×1<br>• `yaoguang-web` / `tianji-web` 各 ×2 | 同 Wave A（在线 API 配 2 副本 + PDB + HPA；Worker 配 1 副本、可按队列/负载独立扩容） | 8 Java + 4 Nginx<br>CPU Req: `0.88` 核<br>Mem Req: `3.20 GiB`<br>Mem Lim: `6.50 GiB` | 1. `yaoguang` / `tianji` PreSync Flyway Job `Succeeded`（含 `vector` 扩展表与 Flowable schema）<br>2. `yaoguang` / `tianji` 前端及核心 API 联调通过<br>3. 跨服务调用链（Portal → Shoubing/Jianshen → Tianshu/Yuheng/Yaoguang/Tianji）端到端通过 |
| **全量汇总** | **25 Java Pod + 14 Nginx Pod = 39 Pod** | 核心在线服务 100% 双活 + PDB + HPA | **CPU Req `2.85` 核 / Mem Req `9.66 GiB` / Mem Lim `19.7 GiB`** | 节点内存利用率 < 75%，`pg-test` 连接数 < 120/200，Ceph/PVE thin pool 水位健康 |

---

### Phase 4（Wave 4）：全栈可观测与终态验收门禁

#### 3.13 全栈可观测接入（复用 Stage 12 LGTM + Alloy + Telegram）

1. **Metrics（Prometheus via `alloy-cluster`）**：
   - 在 `infra-sre/pveprod/12-observability/cluster-alloy/render.py` 新增 4 个业务命名空间（`stellar-platform-test`、`stellar-system-test`、`stellar-permission-test`、`stellar-apps-test`）的 Pod 发现目标（匹配 `stellar.io/management-port=9090`，路径 `/actuator/prometheus`，`job="stellar-enclosure-test"`），同步补齐对应命名空间的 `Role/RoleBinding`（只读 `pods`）与 additive `CiliumNetworkPolicy`（仅放行 `observability/alloy-cluster` 访问 `:9090`）。
2. **Traces & Service Graph（Tempo via `alloy-cluster` OTLP）**：
   - 所有后端通过 `MANAGEMENT_OTLP_TRACING_ENDPOINT=http://alloy-cluster.observability.svc.cluster.local:4318/v1/traces` 上报 OTLP；
   - 在 `alloy-cluster` 与 4 个业务命名空间补充 additive `CiliumNetworkPolicy` 放行 `4317/4318`；
   - 确认 Tempo Metrics Generator 生成 `traces_service_graph_request_total` / `traces_spanmetrics_*` 并在 Grafana Tempo Service Graph 展示星垣微服务拓扑边。
3. **Logs（Loki via `alloy-node`）**：
   - Stage 12 `alloy-node` DaemonSet 已全局采集 `/var/log/pods/*/*/*.log` 进 Loki；各后端开启 Spring Boot 4 原生 `logstash` JSON 输出，包含 `trace_id`/`span_id`/`service`，在 Grafana Explore 配置 Loki Derived Field 一键跳转 Tempo Trace。
4. **Grafana 大盘与 Telegram 告警规则**：
   - 新增持久化 Grafana Dashboard **`Stellar-Enclosure Test`**（覆盖：全服务可用率/QPS/5xx/P99、JVM 堆/GC/线程、HikariCP 连接池与 `pg-test` 连接占比、Redis/RabbitMQ 状态、微服务调用拓扑 Service Graph、Loki 错误日志流）；
   - 在 Stage 12 `prometheus/rules.yaml` 追加 `stellar.enclosure.test` 规则组（复用现有 Telegram 告警通道）：
     - `StellarTestHTTP5xxHigh`（5xx > 2% 持续 2m，warning/critical）
     - `StellarTestHTTPP99High`（P99 > 1s 持续 3m，warning）
     - `StellarTestPodCrashLoopOrNotReady`（Pod 不可用/频繁重启 3m，critical）
     - `StellarTestJVMHeapHigh`（Old Gen > 85% 持续 5m，warning）
     - `StellarTestHikariPoolExhausted`（待获取连接线程 > 0 持续 2m，warning）
     - `StellarTestFlywayJobFailed`（PreSync 迁移 Job 失败，critical）
     - `StellarTestArgoCDOutOfSync`（`stellar-test-*` 失步 > 5m，warning）

#### 3.14 终态验收门禁清单（全部通过方可收官）

| 维度 | 验收项与实测证据 |
| --- | --- |
| **CI/CD & 制品** | GitLab 受保护分支触发构建、非受保护分支无法读取凭据；Nexus `maven-releases`/`maven-snapshots`/`npm-hosted` 全量制品可离线拉取；Harbor 16 镜像全为 `@sha256` + Trivy 扫描通过。 |
| **安全与准入** | 5 个测试命名空间全部启用 `security.egon.top/business-workload=true` + PSA `restricted`；Stage 13 CEL 准入 100% 放行全部 39 个 Pod（零例外、零降级）；无任何业务 Pod 落在 `storage01–03`/`cp01–03`。 |
| **高可用演练** | 1. 核查双副本全部跨节点分散；<br>2. 对 `tianshu-admin-stable` 与 `tianquan-shoubing-stable` 执行滚动更新 + 单 Pod 驱逐演练，验证 PDB `minAvailable: 1` 与 `preStop: 8s` 零 5xx；<br>3. 验证 HPA 扩缩容时 Argo CD 保持 `Synced/Healthy` 不回滚副本数。 |
| **数据与隔离** | 6 个业务库 PreSync Flyway 记录完整；验证运行账号执行 `CREATE TABLE` 被 PostgreSQL 拒绝；验证测试 Pod 无法访问 `data-prod/*`（跨环境网络隔离）。 |
| **全栈可观测** | Prometheus 全部后端 `up == 1`（`:9090/actuator/prometheus`）；Tempo Service Graph 出现真实跨服务调用边；Loki 日志可按 `trace_id` 关联跳转 Tempo；Grafana `Stellar-Enclosure Test` 大盘有数；Telegram 告警与恢复演练实收。 |

---

## 4. 已冻结决策项（2026-11-26 审查确认）

1. **测试入口 VIP**：**已确认方案 A** — 从既有 MetalLB 池分配独立 VIP **`172.22.92.202`**，新建 `stellar-test-gw`（`gatewayClassName: cnpl-internal`）承接 `*.test.stellar.k8s.internal.egon.top`，与 `.201` 运维面板物理隔离。
2. **前端镜像统一**：**已确认统一** — 全部 7 个前端（含现有 3 个 `node:24-alpine` 前端与 4 个缺失 Dockerfile 前端）统一收口为 Harbor 锁定 `nginx-unprivileged@sha256:1e31c225...`，同源 `/api` 与 `/apps` 路由由 Cilium Gateway `HTTPRoute` 承接。
3. **3 个 SNAPSHOT 组件**：**已确认方案 A** — `llm-client-starter:0.0.1-SNAPSHOT`、`agent-flow-starter:0.0.2-SNAPSHOT`、`transactional-outbox-starter:0.0.2-SNAPSHOT` 保持原版本发布至 Nexus `maven-snapshots`，其余 66 项 Release 发布至 `maven-releases`。
4. **测试分支与自动同步**：**已确认 `dev` 保护分支驱动测试环境** — 内网 GitLab 全部业务仓与基础库仓均新建并保护 `dev` 分支（同步保留受保护 `main`），推送 `dev` 触发 `stage11-release` Runner 构建推送 Harbor 并自动更新 `platform-deploy/overlays/pve-test/` 触发 Argo CD 自动同步。

> **Multi-Agent 分波次调度指令集**：详见 [PROMPTS-PVE-TEST.md](PROMPTS-PVE-TEST.md)。
