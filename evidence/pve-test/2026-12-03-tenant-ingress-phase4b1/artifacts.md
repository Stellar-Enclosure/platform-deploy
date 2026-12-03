# 正式制品与源码清单

九个本轮镜像已封存，均为 `linux/amd64`。构建渠道是内部GitLab精确SHA、新Nexus缓存和既有集群外工具链；原生CI因调度内存不足取消，不能称原生流水线成功。完整回读与FULL/依赖摘要见[后端](backend-artifacts.json)、[前端](frontend-artifacts.json)及[机器清单](artifacts.json)。

| 仓库 | 最终源码 SHA | Harbor 不可变引用 |
| --- | --- | --- |
| portal | `73854bd3fa0146c9ec4d0e7204654b225e24d473` | `harbor.k8s.internal.egon.top/stellar-enclosure/portal-web@sha256:a6a705b4edf2f534955bd2add96a5348138e8d344566a6c0c701dcccae48a0db` |
| tianquan-jianshen-web | `533e66428705f1ff3428b1406daa7ec40f7c11f3` | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-jianshen-web@sha256:2cab53eb4bd2b8d53572e1da5969245529c9f972ff741c4aad07f6bb9dea8ca3` |
| yuheng-web | `484617ee4b1df4bfec89f0e867800ecd2670990a` | `harbor.k8s.internal.egon.top/stellar-enclosure/yuheng-web@sha256:c5f414c7e99dde66239d5653d1191ad1c253600f54b67813de6b3bda6ca074e8` |
| tianshu-web | `0b6e6f004f1547365c60f74949c8ac068d661e8e` | `harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-web@sha256:0ec4f9b06cf9e30fb36ba36ed1c149241c511cbfd5e66fd24afd39340b587755` |
| tianquan-shoubing-service | `feb2f872f58d8091aec39ba56dab70830c711473` | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-shoubing-admin@sha256:05ba9f1e949c575c383e380f55d63f4bf062eeaffadbaf2ebfe9f0badc325ba4` |
| tianquan-jianshen-service | `9004ac764a659a0ed7d02bf71ae118cfe495fe51` | `harbor.k8s.internal.egon.top/stellar-enclosure/tianquan-jianshen-admin@sha256:5d0515d4f449f1beaf96bd7881d939a7a8610f11f91d9524f6119822698bd1e6` |
| tianshu-service | `8f53b229b4dbb3412740bd82ae84369025bd384b` | `harbor.k8s.internal.egon.top/stellar-enclosure/tianshu-admin@sha256:1bfe2b3e1a24587958eb2781a4408b57779b1104351b2a99665a5e73b3e7a074` |
| yuheng-service | `433e38b19b8b56059c44f6ca6c11506ca0b15050` | `harbor.k8s.internal.egon.top/stellar-enclosure/yuheng-admin@sha256:080000d75fdca761bd2196775938af11c7e6433f497aaaaf302c95fb70423a0a` |
| yaoguang-service | `b825b6e0a4aa68a629df35d320cf46c6961ee58d` | `harbor.k8s.internal.egon.top/stellar-enclosure/yaoguang-admin@sha256:c16d134230e62178c34ed572d9d1df160f0c1eecd2bd2ac9f0506c87aa79d79a` |

玉衡独立入口publisher复用本表玉衡Admin镜像，通过专用子命令启动；没有额外第六个后端镜像。天枢authority和玉衡https-edge复用的既有sidecar镜像另在最终渲染image inventory记录。

## 新 Maven 坐标

新版本均先确认不存在，再以正式发布身份提交，并由hosted/group独立回读POM/JAR。Parent/BOM及已有底层版本保持；源叶POM显式固定既有依赖，防止父POM的 `${project.version}` 随叶模块升版改变解析结果。

| 坐标 | POM SHA-256 | JAR SHA-256 |
| --- | --- | --- |
| `top.egon:stellar-enclosure-tianquan-shoubing-starter:0.0.2` | `7bf6deff42bcd391485ecae6d2cdb0104afe85e34ba9cf6fc891a70814da09ef` | `9d00aad51e1bf1ffa4f53b53e76d203e30071a7f84faaa5075cee3b14f3f8c63` |
| `top.egon:stellar-enclosure-tianquan-jianshen-starter:0.0.3` | `7101fa790c1b36aac1463548cbd8416216aa7e9f2b751a3ff2129154ada3b659` | `0cc77bd5c150bd81954c3257428a48dfde37f60bc1958481ca907fb93af195fd` |
| `top.egon:stellar-enclosure-tianshu-starter:0.0.2` | `77b65688325bf0408938d7181cd94b2075d80c93809dcf8babae2eab74d51d70` | `1280f79d1605f24d79782b84b21bbb46a67bcf50d8321b9da8e2d99492733a86` |
| `top.egon:stellar-enclosure-yuheng-starter-openapi-webmvc:0.0.2` | `99a1b239424185a20d51a452815ca0fc907943534a0b0afe7c66d9c6f2db2a28` | `db8e2ef4268cda43456461ff577c8c9dc8b8190bfb310ca117d0ff667ec67761` |
| `top.egon:stellar-enclosure-component-rpc-tianshu-adapter:0.0.2` | `72473ea7280a78a7cbe94f77a39318008aec6b7d82988e261a53fafeb5299df5` | `39ebd5bb7793c0f51f3361d8e054fcd7bb4dfbaf92841373edf25515aa0167f2` |

## 依赖与权限产物

五份Admin空缓存真实Nexus解析并核对24个首方坐标、103次打包依赖；TianShu PACKAGED_JAR来自同源Starter，FULL commit/buildId/version配对。Outbox的实际时间戳版本和POM/JAR摘要、所有内嵌依赖记录见后端回执。Java25.0.5.1/Maven3.9.14/crane0.22.1的工具与固定基础digest均入回执。

[完整打包依赖字节摘要](backend-dependency-digests.json)由相同五份已封存exec.jar再次独立解包核对，列出全部`BOOT-INF/lib`文件的SHA-256和消费者，以及103次首方JAR与正式Nexus POM/JAR的精确配对，不仅保存数量统计。

四前端SDK精确使用shared0.1.11和React SDK0.1.5，gitHead `6322918b6d8f633e963deafa42e1bb82f2827df3`，hosted/public tarball字节与SHA-512一致。各仓package-lock、toolchain lock、manifest canonical/raw摘要、dist全文件集与四个固定base路径均在前端回执。

本轮FULL/测试/运行边界见[验证记录](validation.md)。九镜像齐全不能代替运行参数、真实Pod启动或冻结Route额外引用的旧AuthAssets依赖核对。
