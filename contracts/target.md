# 目标构建契约 · MySQL 8.0.22

- 任务卡：B01「锁定 MySQL 8.0.22 构建来源」
- 唯一目标版本：**MySQL 8.0.22**（Oracle MySQL Community Server）
- 文档状态：**候选契约，未经规划方验收**；本文只登记来源、判据与可取得性，**不代表本机已安装或已启动 8.0.22 实例**
- 编制时间：2026-12-13（Asia/Shanghai）；实施者：本批实施模型
- 适用读者：实施模型（B06/B07/B08/W01 等）与规划方复核
- 证据等级约定：`实测`＝在本机实际执行并留存输出；`一手`＝官方来源原文；`存档`＝第三方存档的官方页面副本；`未验证`＝只登记方法，未执行

---

## 1. 结论摘要

| 问题 | 结论 | 证据等级 |
|---|---|---|
| 目标产品 | Oracle MySQL Community Server（GPL），非 MariaDB / Percona / TiDB / NDB Cluster 等 | 一手（官方包内 README、INFO_BIN、`mysqld --version`） |
| 版本三元组 | 8.0.22（major=8, minor=0, patch=22），`MYSQL_VERSION_EXTRA` 为空 | 一手（上游 tag `mysql-8.0.22` 的 `MYSQL_VERSION`） |
| 上游源码身份 | tag `mysql-8.0.22` → commit `ee4455a33b10f1b1886044322e4893f587b319ed`（轻量标签，直接指向 commit） | 一手（`git ls-remote` + 浅克隆 `git cat-file -t`） |
| 发行说明 | 官方页面标题为 “Changes in MySQL 8.0.22 (2020-10-19, General Availability)” | 存档（Wayback 快照；本环境直连 dev.mysql.com 返回 403） |
| 官方二进制可取得性 | 8 个发行包在 `cdn.mysql.com/archives/mysql-8.0/` 可取得，均带官方 MD5 侧车；已探测的 7 个包带 PGP `.asc`（i686 未探测 `.asc`） | 实测（HTTP 探测 + 侧车内容） |
| 校验值可取得性 | 官方**只提供 MD5 侧车与 PGP 签名**，无 SHA256 侧车；SHA256 只能本地计算并自行记录 | 实测 |
| 本机已验证项 | `mysql-8.0.22-macos10.15-x86_64.tar.gz` 已下载、MD5 与官方侧车一致、已计算 SHA256；解压后 `mysqld --version` 输出版本 8.0.22 | 实测 |
| 本机未做 | **未初始化数据目录、未启动任何 8.0.22 实例、未安装到系统目录、未触碰本机 8.0.45 Homebrew 实例** | — |
| arm64 原生包 | 未发现 8.0.22 的 macOS arm64 与 Linux aarch64 官方包（探测名均 404） | 实测（仅对已探测文件名成立） |
| 阻塞项 | 无“无法取得”类阻塞；实例可用性属 B06/B08 范围，本卡不代做 | — |

---

## 2. 目标身份判据（供 B06/B07/B08/W01 使用）

判定必须**同时**满足 P、V、S 三组条件；任何一条不满足即判为“非目标构建”，实测任务报 blocked 或按夹具隔离。

### 2.1 P · 产品判据

- P1 产品必须是 Oracle 官方 MySQL Server。判定依据是**产品标识 + 来源**，不是版本字符串。
- P2 官方发行包的二进制自述为 `MySQL Community Server - GPL`（本卡实测字符串，见 §6.2）。运行期对应 `@@version_comment`。
- P3 默认只接受 **Community Server**。以下产品即使报告 8.0.22 或 “兼容 MySQL 8.0.22”，一律拒绝作为目标基线：
  - MySQL Enterprise Server / MySQL NDB Cluster（注意：上游存在同版本号的 `mysql-cluster-8.0.22` 标签，属不同产品）
  - MariaDB、Percona Server、GreatSQL、TiDB、OceanBase、PolarDB、Amazon Aurora MySQL、各云厂商 RDS MySQL
  - 任何仅声明“兼容 8.0.22”的第三方分支或自编译改版
- P4 `@@version_comment` 可被构建方改写，因此 P2 只是必要条件，必须与 S 组来源判据联合使用。

### 2.2 V · 版本三元组与发行后缀判据

- V1 版本字符串来源（按优先级，全部需要记录原始字符串）：
  1. 会话：`SELECT VERSION()` / `@@version`
  2. 二进制：`mysqld --version`
  3. 构建记录：发行包 `docs/INFO_BIN`、容器镜像元数据、源码 `MYSQL_VERSION`
- V2 解析规则：用正则 `^(\d+)\.(\d+)\.(\d+)(.*)$` 取**开头数字三元组**，要求 `(8, 0, 22)` **精确相等**。
  - **禁止** `startswith("8.0.22")`、`in`、子串或只比较 `major.minor`。
  - 拒绝示例：`8.0.45`（patch=45）、`8.0.220`（patch=220）、`8.0.2`（patch=2）、`8.0.22.1`（三元组后出现额外版本号）、`8.0.22-8.0.45`。
- V3 发行后缀＝三元组之后的剩余字符串（可为空）。分类处理：

| 后缀类别 | 示例 | 处理 |
|---|---|---|
| 空 | `8.0.22` | 接受 |
| 纯打包后缀（不改变三元组与产品） | `-1.el7`、`-1.el8`、`-0ubuntu0.20.04.3`、`+deb11u1` | 接受，但必须**原样记录**到证据环境的 `version_suffix` 字段，并连同来源一起写入 run 记录 |
| 构建变体后缀（改变代码或调试行为） | `-debug`、`-commercial`、`-enterprise`、`-cluster`、`-ndb`、`-embedded` | **拒绝**作为基线；如确需使用，须由规划方另行批准并单列适用范围 |
| 含额外版本号或产品名 | `8.0.22.1`、`8.0.22-mariadb`、`8.0.22-percona` | **拒绝** |

- V4 MySQL 8.0.22 之后没有 8.0.22.x 补丁版本（下一版为 8.0.23）。因此“补丁级差异”指与 8.0.21 / 8.0.23 等相邻版本的差异，详见 `inventory/version-notes.md`（B05）。
- V5 客户端版本不构成判据：`mysql --version` 只能说明客户端，必须以**服务端**字符串为准。

### 2.3 S · 来源判据（三选一，必须可复现）

| 代号 | 来源类型 | 必须留存的证据 |
|---|---|---|
| S1 | 官方发行包 | 获取 URL、`Content-Length`、官方 MD5 侧车内容、下载后本地计算的 MD5/SHA256、`docs/INFO_BIN` 摘要 |
| S2 | 容器镜像 | 镜像仓库、**固定 digest**（不得只用 tag）、manifest 中平台/架构、镜像内 `mysqld --version` 与 `SELECT VERSION()` 原始输出 |
| S3 | 源码构建 | 上游 tag 与 commit SHA、`MYSQL_VERSION` 内容、Boost 版本、编译器与 CMake 关键开关、构建产物哈希 |

- S4 **不足以判定**的来源：包管理器名称（如 “Homebrew mysql@8.0”）、镜像 tag、仓库名、发行说明文字、他人转述。
- S5 本机现有 `/opt/homebrew/bin/mysqld` 为 **8.0.45（Homebrew）**，**不得**作为目标实例，也不得用于验证上述判据；版本检查的负面夹具属 B07，且必须与实测证据隔离存放。

---

## 3. 上游源码身份

| 项 | 值 | 复核命令 |
|---|---|---|
| 仓库 | `https://github.com/mysql/mysql-server` | — |
| 标签 | `mysql-8.0.22`（轻量标签，`git cat-file -t` 返回 `commit`） | `git ls-remote --tags https://github.com/mysql/mysql-server \| grep 'refs/tags/mysql-8\.0\.22'` |
| commit | `ee4455a33b10f1b1886044322e4893f587b319ed` | 同上；`git fetch --filter=blob:none --depth 1 origin refs/tags/mysql-8.0.22` 后 `git log -1 --format=%H` |
| commit 时间 | author date `2020-06-11 13:15:33 +0200`；committer date `2020-09-23 14:11:18 +0200` | `git log -1 --format='%ad %cd'` |
| `MYSQL_VERSION` | `MAJOR=8`、`MINOR=0`、`PATCH=22`、`EXTRA`（空） | `curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/MYSQL_VERSION` |
| 同版本其他产品标签 | `mysql-cluster-8.0.22`（NDB Cluster，**不同产品**，按 P3 拒绝） | `git ls-remote --tags ... \| grep 8.0.22` |
| 源码构建依赖 | Boost `boost_1_73_0`（`cmake/boost.cmake` 第 41 行 `SET(BOOST_PACKAGE_NAME "boost_1_73_0")`） | `curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/cmake/boost.cmake \| sed -n '41p'` |

说明：标签 commit 的 committer date（2020-09-23）与官方 macOS 包的构建时间（`INFO_BIN`：2020-09-24 22:29:13）相互印证，可作为“该标签即发行源码”的旁证；**未做**逐文件比对（源码 tarball 未下载），此点见 §9。

---

## 4. 发行说明核对

| 项 | 内容 |
|---|---|
| 官方页面 | `https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html` |
| 本环境直连结果 | **HTTP 403**（Oracle “Technical Difficulties” 反爬页），`dev.mysql.com` 与 `downloads.mysql.com` 的 HTML 页面在本环境均不可直接抓取 |
| 取得方式 | Wayback Machine 快照：`https://web.archive.org/web/20220119034429/https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html`（HTTP 200，170,412 字节） |
| 快照标题原文 | `Changes in MySQL 8.0.22 (2020-10-19, General Availability)` |
| 证据等级 | **存档**（第三方保存的官方页面副本）。用于确认版本号、GA 状态与日期；**不得**作为行为结论依据 |
| 限制 | 快照抓取于 2022-01-19，页面侧栏含当时尚未发布的 8.0.29 条目；引用时必须标注快照时间 |

---

## 5. 可取得的官方发行包清单

来源根路径：`https://cdn.mysql.com/archives/mysql-8.0/`（`cdn.mysql.com` 在本环境可访问；`downloads.mysql.com/archives/community/` 页面返回 403）。
“探测结果”列为本机实际 HTTP 探测结论；**除 §6 已下载的一项外，其余包未下载、未校验**。

| 文件 | 平台 / 架构 | Content-Length（字节） | 官方 MD5 侧车 | PGP `.asc` | 探测结果 |
|---|---|---:|---|---|---|
| `mysql-8.0.22-linux-glibc2.12-x86_64.tar.xz` | Linux glibc2.12 / x86_64 | 859,071,704 | `69640f7e9ecb7dff857b8e2873dc1539` | 有（232 B） | 206 可取 |
| `mysql-8.0.22-linux-glibc2.12-i686.tar.xz` | Linux glibc2.12 / i686 | 796,674,180 | `5311d79f6b3e726d8364d9b418b870bb` | 未探测 | 206 可取 |
| `mysql-8.0.22-el7-x86_64.tar.gz` | Linux EL7 / x86_64 | 931,826,505 | `52e312605f66aaaa0efcd272b9fc0a1f` | 有（232 B） | 206 可取 |
| `mysql-8.0.22-1.el7.x86_64.rpm-bundle.tar` | Linux EL7 RPM 包组 | 880,353,280 | `22b8dbf57a6bb0dc31fc1eb65c4a08be` | 有（232 B） | 206 可取 |
| `mysql-8.0.22-macos10.15-x86_64.dmg` | macOS 10.15 / x86_64 | 421,047,820 | `6fa385100e474ddc2a6a4e848b3f9284` | 有（232 B） | 206 可取 |
| `mysql-8.0.22-macos10.15-x86_64.tar.gz` | macOS 10.15 / x86_64 | 168,439,052 | `c4c8da9935f75f3a943609c74e28e737` | 有（232 B） | **已下载并校验，见 §6** |
| `mysql-8.0.22-winx64.zip` | Windows / x86_64 | 200,698,945 | `a78e5da2bb87b51b6df06690977be199` | 有（232 B） | 206 可取 |
| `mysql-8.0.22.tar.gz` | 源码 | 290,193,312 | `4729b41d8f7329b4603bc0cc80b38cd0` | 有（232 B） | 206 可取 |

### 5.1 探测为 404 的文件名（仅对下列名称成立）

`mysql-8.0.22-macos11-x86_64.dmg`、`mysql-8.0.22-macos11-x86_64.tar.gz`、`mysql-8.0.22-macos11-arm64.dmg`、`mysql-8.0.22-macos11-arm64.tar.gz`、`mysql-8.0.22-macos10.15-arm64.tar.gz`、`mysql-8.0.22-macos12-arm64.dmg`、`mysql-8.0.22-macos13-arm64.dmg`、`mysql-8.0.22-linux-glibc2.12-aarch64.tar.xz`、`mysql-8.0.22-linux-glibc2.17-aarch64.tar.xz`、`mysql-8.0.22-linux-glibc2.17-x86_64.tar.xz`、`mysql-8.0.22-linux-glibc2.28-x86_64.tar.xz`、`mysql-8.0.22-debian10-x86_64.tar.gz`、以及 `.sha256` / `.sha1` 侧车。

结论：**未发现 8.0.22 的 macOS arm64 或 Linux aarch64 官方二进制**。本机为 arm64 macOS，因此所有候选路径都需要 x86_64 转译或仿真（见 §7）。该结论只覆盖上列探测名，未穷举官方归档目录。

### 5.2 校验值可取得性

- 官方提供：`.md5` 侧车（内容形如 `<md5>  <filename>`，8 个包全部已探测）与 `.asc` PGP 分离签名（已探测的 7 个包均为 232 字节；i686 未探测）。
- 官方**未提供** `.sha256` / `.sha1` 侧车（探测 404）。因此 SHA256 只能下载后本地计算，并按 S1 记录。
- MD5 不抗碰撞，只作**完整性初筛**；正式封存必须同时记录本地 SHA256。
- PGP 签名密钥（取自 `.asc` 内容）：`MySQL Release Engineering <build@oss.oracle.com>`，签名者 key id `8C718D3B5072E1F5`。**本机未安装 gpg，未做签名验证**（见 §9）。

### 5.3 容器镜像（补充来源）

| 项 | 值 |
|---|---|
| 仓库 / 标签 | `library/mysql:8.0.22`（Docker Hub 官方镜像） |
| manifest list digest | `sha256:0fd2898dc1c946b34dceaccc3b80d38b1049285c1dab70df7480de62265d6213` |
| 可用平台 | **仅 `linux/amd64`**（manifest digest `sha256:7d83f4d89c92d7e72b366cc9d0f5c19b12cba934c5e135d21d81b2b84651df69`） |
| 证据等级 | 一手（registry API 与 `docker manifest inspect` 输出）；**未拉取镜像、未启动容器** |
| 注意 | 镜像 tag 不是判据（S4）；必须固定 digest 并在容器内核对服务端版本字符串 |

---

## 6. 本机已执行的校验（唯一已下载项）

### 6.1 下载与校验

| 项 | 值 |
|---|---|
| 文件 | `mysql-8.0.22-macos10.15-x86_64.tar.gz` |
| URL | `https://cdn.mysql.com/archives/mysql-8.0/mysql-8.0.22-macos10.15-x86_64.tar.gz` |
| 下载字节 | 168,439,052（与 `Content-Length` 一致） |
| 官方 MD5 侧车 | `c4c8da9935f75f3a943609c74e28e737` |
| 本地 MD5 | `c4c8da9935f75f3a943609c74e28e737`（**一致**） |
| 本地 SHA256 | `1d15ad054b436e5cf87e27aa7a3f704ec52425068356a0bf729ecb67eae57817` |
| 解压位置 | `/tmp/mysql8022-probe/`（**项目目录之外**，仅用于校验） |
| 归档条目数 | 298（顶层目录 `mysql-8.0.22-macos10.15-x86_64/`） |
| 解压后体积 | 689 MB |

### 6.2 构建指纹（`docs/INFO_BIN` 摘录）

- 构建时间与主机：`Build was run at 2020-09-24 22:29:13 on host 'leo20.no.oracle.com'`
- 构建平台：`Darwin-19.3.0 using x86_64`，`cmake 3.13.4`
- `CMAKE_BUILD_TYPE=RelWithDebInfo`，`WITH_DEBUG=OFF`，`CMAKE_OSX_ARCHITECTURES=x86_64`，`CMAKE_OSX_DEPLOYMENT_TARGET=10.14`
- `WITH_MYSQLX=ON`，`WITH_ROUTER=ON`，`WITH_BOOST=/System/Volumes/Data/usr/global/share`（`boost_1_73_0`），`WITH_UNIT_TESTS=ON`
- 编译器：`AppleClang 11.0.0.11000033`

### 6.3 版本字符串核对

```
$ ./bin/mysqld --version
/private/tmp/mysql8022-probe/mysql-8.0.22-macos10.15-x86_64/bin/mysqld  Ver 8.0.22 for macos10.15 on x86_64 (MySQL Community Server - GPL)

$ ./bin/mysql --version
./bin/mysql  Ver 8.0.22 for macos10.15 on x86_64 (MySQL Community Server - GPL)

$ arch -arm64 ./bin/mysqld --version
arch: posix_spawnp: ./bin/mysqld: Bad CPU type in executable
```

- `file bin/mysqld` → `Mach-O 64-bit executable x86_64`；`arch -arm64` 失败说明该二进制为 x86_64 专用，**本机成功执行依赖 Rosetta 2 转译**（本机 `arch -x86_64 /usr/bin/true` 可执行）。
- `bin/mysqld` 的 SHA256：`e4d95450e84d2639c7b75309baa3518157816917cc789032cdc03b3814487a8c`
- 依赖（`otool -L`）：`@loader_path/libprotobuf-lite.3.11.4.dylib`、`@loader_path/../lib/libssl.1.1.dylib`、`@loader_path/../lib/libcrypto.1.1.dylib`（随包自带，指向包内 `lib/`）。

### 6.4 明确未做的事

- 未执行 `mysqld --initialize`，未创建数据目录，未启动任何 8.0.22 实例，未监听端口或 socket。
- 未把任何文件安装到系统目录，未修改 PATH、my.cnf、launchd 或本机 8.0.45 Homebrew 实例及其数据目录。
- 未使用任何真实凭据；未执行任何业务 SQL。
- 因此：**本卡不构成“目标实例已就绪”的结论**；实例可用性由 B06/B08 判定。

---

## 7. 隔离启动路径候选（未验证，供 B06 选择）

通用要求（所有路径）：一次性数据目录置于临时目录；仅 Unix socket（`--skip-networking`，`--mysqlx=0`）；不写入宿主配置；短超时；测试库与测试表仅在本次实例创建；退出或中断时清理本次数据目录与进程；不得影响本机 8.0.45 实例。

| 路径 | 构建来源 | 前置条件 | 状态 | 主要风险 |
|---|---|---|---|---|
| A | `mysql-8.0.22-macos10.15-x86_64.tar.gz`（§6 已校验） | 本机 Rosetta 2 可用；8.0.22 x86_64 二进制能在 macOS 26.3.1 上完成 `--initialize` 与启动 | **部分验证**：仅 `--version` 成功；初始化与启动**未验证** | 转译环境下的时序、文件锁、信号与崩溃行为可能与原生平台不同；结论必须写明 `platform=macos10.15-x86_64 via Rosetta on arm64 host` |
| B | Docker `library/mysql:8.0.22@sha256:0fd2898d…`（linux/amd64） | 守护进程可用（本机 `colima` 已安装但**未运行**）；arm64 宿主上的 amd64 仿真 | **未验证**（未拉取、未启动） | 仿真性能与行为差异；镜像 tag 不可作判据，必须固定 digest 并在容器内核对服务端版本 |
| C | `mysql-8.0.22-linux-glibc2.12-x86_64.tar.xz` | 可用的 Linux x86_64 VM 或容器 | **未验证**（包未下载） | 与宿主隔离成本；glibc 版本差异 |
| D | 源码构建（tag `ee4455a3…` 或 `mysql-8.0.22.tar.gz` + Boost 1.73.0） | 编译工具链、Boost、充足时间与磁盘 | **未验证** | 耗时最长；自编译产物与官方包行为可能不同，必须单独记录构建指纹；是后续白盒覆盖（W01）的前置 |

推荐顺序（仅建议，不代替 B06 决策）：先验证路径 A 的初始化与启动（成本最低、来源已校验）；若 A 在 macOS 26 上不可用，退到 B 或 C；D 仅在需要白盒覆盖时启动。

**明确排除**：本机 Homebrew 8.0.45；任何未固定 digest 的镜像；任何未记录来源的第三方构建。

---

## 8. 运行期身份核对项（供 B07 实现，本卡只定判据）

连接建立后、任何业务 SQL 之前，必须以只读方式采集并原样保存：

1. `SELECT VERSION()`（原始字符串，含后缀）
2. `SELECT @@version_comment`
3. `SELECT @@version_compile_os, @@version_compile_machine`（8.0 可用）
4. 服务端 `mysqld --version` 输出（经由实例使用的二进制，而非 PATH 中其他版本）
5. 构建来源记录：S1/S2/S3 之一的完整证据（URL + 校验值 / digest / commit + 构建记录）
6. 平台与转译说明：宿主 OS/架构、是否 Rosetta 或 amd64 仿真

判定：P ∧ V ∧ S 全部满足才允许进入业务 SQL；任一不满足立即停止并记录原始输出。版本检查的**负面夹具**（8.0.45、8.0.220、缺来源、无法识别后缀、兼容产品）必须与实测证据隔离存放，不得充作证据（B07 验收要求）。

---

## 9. 未完成事项、风险与待确认

| 编号 | 事项 | 影响 | 建议处理 |
|---|---|---|---|
| U1 | 未下载源码包 `mysql-8.0.22.tar.gz`，未做“源码包 ↔ tag commit”逐文件比对 | W01 的源码身份只能靠 tag + commit + 构建时间旁证 | 需要时由 W01 下载并比对 `MYSQL_VERSION` 与关键文件哈希 |
| U2 | 未验证 PGP 签名（本机无 gpg） | 来源真实性仅有 MD5 侧车 + 官方 CDN 路径保证 | 规划方决定是否安装 gpg 并导入 Oracle 公钥后复核；本卡不代装工具 |
| U3 | 8.0.22 的 macOS arm64 / Linux aarch64 官方包“未发现”仅基于已探测文件名 | 若存在未探测到的命名，路径选择可能变化 | 需要时由规划方或 B06 扩大探测范围（含官方归档页，需可访问 downloads.mysql.com 的环境） |
| U4 | 路径 A 的初始化与启动未验证 | 不能声称 8.0.22 实例在本机可用 | 由 B06 用本卡认可来源实测；失败则按 §7 退到 B/C |
| U5 | dev.mysql.com / downloads.mysql.com 在本环境返回 403 | 发行说明与官方下载页只能经存档或 CDN 取得 | 记录为环境限制；引用时标注来源类型（存档 / CDN） |
| U6 | 官方只提供 MD5，无 SHA256 侧车 | 长期封存需要自行记录 SHA256 | 所有下载项在 S1 记录中同时写 MD5 与本地 SHA256 |
| R1 | 路径 A 依赖 Rosetta 转译 | 转译环境下的行为结论不可外推到 Linux 或原生平台 | 每条结论的适用范围必须写明平台与转译方式 |
| R2 | 本机已存在 8.0.45 实例与 PATH 中的 `mysqld` | 误用风险（静默回退到 PATH） | B06 必须显式选择二进制路径，禁止回退 PATH（B06 验收要求） |

**待规划方确认**：
1. 基线是否限定为 “MySQL Community Server 官方发行包”，从而正式排除 Enterprise / NDB Cluster / 第三方兼容产品（本卡按“排除”起草）。
2. 是否接受 Rosetta / amd64 仿真环境下的实测结论作为 8.0.22 基线，或要求原生 Linux x86_64 环境。
3. 是否需要把 PGP 签名验证纳入来源判据（S 组）的强制项。

---

## 10. 可复核命令与预期结果

```sh
# 1) 上游版本三元组
curl -sS https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/MYSQL_VERSION
# 预期：MYSQL_VERSION_MAJOR=8 / MINOR=0 / PATCH=22 / EXTRA 为空

# 2) 标签与 commit
git ls-remote --tags https://github.com/mysql/mysql-server | grep -E 'refs/tags/mysql-8\.0\.22$'
# 预期：ee4455a33b10f1b1886044322e4893f587b319ed  refs/tags/mysql-8.0.22

# 3) 发行包大小与官方 MD5（示例：Linux x86_64）
base=https://cdn.mysql.com/archives/mysql-8.0
curl -sSI "$base/mysql-8.0.22-linux-glibc2.12-x86_64.tar.xz" | grep -i content-length   # 预期 859071704
curl -sS  "$base/mysql-8.0.22-linux-glibc2.12-x86_64.tar.xz.md5"                       # 预期 69640f7e9ecb7dff857b8e2873dc1539

# 4) 已校验项复算（需重新下载；本卡记录的本地值见 §6.1）
curl -sS -o /tmp/m.tar.gz "$base/mysql-8.0.22-macos10.15-x86_64.tar.gz"
md5 -q /tmp/m.tar.gz        # 预期 c4c8da9935f75f3a943609c74e28e737
shasum -a 256 /tmp/m.tar.gz # 预期 1d15ad054b436e5cf87e27aa7a3f704ec52425068356a0bf729ecb67eae57817

# 5) 镜像 digest（需网络；不拉取镜像）
docker manifest inspect mysql:8.0.22
# 预期：manifest list 仅含 linux/amd64，digest sha256:0fd2898dc1c946b34dceaccc3b80d38b1049285c1dab70df7480de62265d6213

# 6) 发行说明（存档）
curl -sSL "https://web.archive.org/web/20220119034429/https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html" | grep -o 'Changes in MySQL 8.0.22 ([^)]*)'
# 预期：Changes in MySQL 8.0.22 (2020-10-19, General Availability)
```

---

## 11. 参考来源

| 来源 | 类型 | 备注 |
|---|---|---|
| `https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/MYSQL_VERSION` | 一手 | 版本三元组 |
| `https://github.com/mysql/mysql-server` tag `mysql-8.0.22`（commit `ee4455a3…`） | 一手 | 源码身份 |
| `https://raw.githubusercontent.com/mysql/mysql-server/mysql-8.0.22/cmake/boost.cmake` | 一手 | Boost 1.73.0 |
| `https://cdn.mysql.com/archives/mysql-8.0/`（8 个发行包 + `.md5` + `.asc`） | 一手 | 可取得性与校验值 |
| `https://web.archive.org/web/20220119034429/https://dev.mysql.com/doc/relnotes/mysql/8.0/en/news-8-0-22.html` | 存档 | 发行说明（官方页面副本） |
| `https://registry-1.docker.io/v2/library/mysql/manifests/8.0.22` | 一手 | 镜像 manifest 与平台 |
| 本机 `/tmp/mysql8022-probe/`（官方 macOS 包解压件） | 实测 | `INFO_BIN`、`mysqld --version`、MD5/SHA256 |

**不得作为来源**：本机 8.0.45 历史快照（`evidence/mysql-8.0.45/`）、8.0 跨补丁手册页面、任何未标注版本的第三方文章。

---

## 12. 回退方式

- 本卡在项目内只新增 `contracts/target.md`（及交接文件 `handoff/B01.json`）。回退＝删除这两个文件；未修改任何既有文件、计划文件或 `plan/progress.json`。
- 本机临时目录 `/tmp/mysql8022-probe/`（约 860 MB：168 MB 压缩包 + 689 MB 解压件）与 `/tmp/mysql8022-git/`（浅克隆）**不属于交付物**，可随时删除；删除后 §6 的结论仍可按 §10 的命令重建。
- 本卡未安装任何软件、未启动任何数据库进程、未改动系统配置，因此不存在需要恢复的宿主状态。
