# iTV 0.3.9 APK 复核

对 **`iTV-v0.3.9-release.apk`**（包名 `com.itv.app`）的静态功能、架构、安全与合规复核。

- APK SHA-256：`3a07e6be0405e6278f03049ce54eb2080e99923849e9977e77c9819d75d72ad9`
- 版本：`0.3.9`（versionCode `494729`）
- 大小：`14,085,621` 字节（约 13.4 MiB）
- 复核日期：2026-12-13
- 方式：静态拆包（Manifest / DEX / 资源 / assets / native 库 / 签名块），**未在真机或模拟器运行**
- 结论性质：技术复核，不构成法律意见

> 复核环境无法连接其自有后端 `39.108.175.141:5080`，也无法运行 ARM-only 的 TV 应用，因此下文所说的“支持/具备”指**代码路径、资源与 UI 文案存在**，不代表在当前网络、地区或设备上实际可播放、可登录。

---

## 一句话结论

**这是一个功能极全、工程完成度相当高的中文 Android TV 聚合客户端**：直播、影视、音乐、电台/有声书、播客、复古游戏、手机投送、账号同步、3D 地球与屏保都在一个 APK 里，且没有发现第三方广告/统计 SDK 或明显恶意行为。

但它同时具备一组不适合作为“可信生产应用”的特征：**账号与同步全链路走明文 HTTP、原生模拟器核心从 HTTP 下载后 `dlopen`、局域网控制台无鉴权、Release 使用 Android Debug 证书、大量未授权内容源与成人内容**。功能分很高，安全与合规分很低。

| 维度 | 评价 | 说明 |
|---|---|---|
| 功能完整度 | **A** | 8 大板块、离线数据丰富、TV/手机双端交互 |
| 工程实现 | **B+** | Compose + Media3 + OkHttp + Rhino + libretrodroid，结构现代；大量混淆与单体 Application |
| 安全性 | **D** | 明文账号链路、未签名原生核心、无鉴权 LAN 服务、Debug 签名 |
| 隐私 | **C-** | 无第三方追踪是优点；但自有后端可见账号/历史/搜索，且明文传输；敏感本地数据明文 |
| 合规/版权 | **F** | 聚合采集站、IPTV、音乐、有声书、ROM、成人内容，未见授权与合规材料 |
| 可维护性 | **C** | 重混淆、单 IP 后端、强依赖第三方接口，接口一变即失效 |

> 评分为复核者的主观工程判断，仅用于快速定位问题，不是审计认证。

---

## 关键事实

| 项目 | 值 |
|---|---|
| 包名 / 应用名 | `com.itv.app` / `iTV` |
| 版本 | `0.3.9` / `494729` |
| minSdk / targetSdk / compileSdk | `23` / `37` / `37` |
| MainActivity | `com.itv.app.MainActivity`（exported，LAUNCHER + LEANBACK_LAUNCHER，支持 PiP） |
| 组件 | 1 个 Activity、0 个 Service、1 个非导出 FileProvider、1 个 AndroidX 初始化 Provider、1 个受 `DUMP` 权限保护的 AndroidX Receiver |
| ABI | `arm64-v8a`、`armeabi-v7a`（无 x86/x86_64） |
| DEX | 2 个，6,937 个类 |
| 签名 | v1 + v2（无 v3/v3.1）；证书 `CN=Android Debug, O=Android, C=US` |
| 证书 SHA-256 | `d48fcfe52519dd7dfac272b954aa2ab10b8cd1d5ebebbd6aff02d73d297d3a9c` |
| 构建 | Android Gradle Plugin `9.4.1`；`version-control-info` 为 `NO_VALID_GIT_FOUND` |
| 后端 | `http://39.108.175.141:5080`（明文 HTTP，IP 直连） |
| 资源 locale | 声明 85 个，但自有 UI 文案硬编码中文 |

---

## 功能地图

| 板块 | 主要能力 |
|---|---|
| **直播** | 央视/卫视/地方/港澳台/海外频道，m3u/txt 订阅、TVBox 配置、EPG/正在播出、线路测速与自动切换、IPv6、自定义 UA/Referer、频道过滤、关注主播/直播间、弹幕、慢直播、成人频道 PIN、青少年模式 |
| **影视** | 25 个苹果 CMS 采集站聚合搜索、详情/选集/线路、海报墙、豆瓣/TMDB 元数据、榜单与影展专题、片头片尾跳过、多平台弹幕、片单/收藏/历史/续播 |
| **音乐** | QQ 音乐/网易云搜索与播放、Spotify/Apple Music/Oricon 等榜单、专辑/歌手、MV（YouTube）、歌词（lrclib/QQ）、音效与倍速 |
| **听** | 环球电台（Radio Browser/iptv-org + 3D 地球/主题歌单）、有声书（喜马拉雅/懒人/蜻蜓/猫耳/酷我/荔枝）、播客 RSS、WebDAV 书库、手机上传、书架、定时关闭 |
| **游戏** | libretrodroid（FC/街机）、手柄配对/按键映射/震动、即时存档、着色器、2P、游戏模式 |
| **手机投送** | 局域网 HTTP 控制台（8899）：推送直播间、电视搜索、编辑直播/影视源、上传有声书、添加 WebDAV/RSS、弹幕屏蔽词；跨网通过自有 relay |
| **账号** | 用户名/密码注册登录、设备码扫码登录、access/refresh token、ECDSA ticket、收藏/历史/片单/搜索/电台音乐收藏/书架多端同步；另有 B 站扫码登录 |
| **发现/系统** | 3D 地球、极光/慢直播屏保、电影/音乐奖项与榜单、画质/音效/画面滤镜、家长控制、检查更新、PiP |

更细的逐项证据见 [功能复核](docs/01-功能复核.md)。

---

## 最值得肯定的设计

- **更新包有签名**：`/v1/update` 返回 ECDSA P-256 签名的 payload，客户端验签后再比较 `versionCode`，并用 payload 里的 SHA-256 校验下载的 APK；安装走系统安装器，不是静默安装。
- **JS 沙箱相对克制**：Rhino 使用 `initSafeStandardObjects()`，只注入一个 `__md5`，没有 `Packages`/`getClass`/`DexClassLoader`/`Runtime.exec`。
- **组件面很小**：没有 Service、没有引导广播、没有 overlay/无障碍/短信/通讯录权限。
- **设备标识克制**：账号设备 ID 是随机 UUID，未见 IMEI、Android ID、MAC 地址采集。
- **没有第三方广告/统计 SDK**：未发现 Firebase、Crashlytics、友盟、Bugly、AppsFlyer、AdMob 等。
- **BT 扫描声明了 `neverForLocation`**，定位权限仅到 Android 11（BLE 扫描的旧限制）。
- **工程优化到位**：R8 repackage + 资源压缩、Baseline Profile、双 ABI、FFmpeg 音频解码。

---

## 主要风险（按优先级）

| 级别 | 问题 | 影响 |
|---|---|---|
| **高** | 账号、同步、relay 全部走 `http://` / `ws://` | 同 Wi-Fi/链路攻击者可截获用户名密码、access/refresh token、收藏与观看历史、搜索词，并可重放 token 推送内容 |
| **高** | 模拟器核心从 HTTP 下载，清单未签名，随后 `dlopen` | 中间人可同时替换 `.so` 与其 SHA-256，获得应用沙箱内的原生代码执行 |
| **中** | 局域网控制台 `0.0.0.0:8899` 无鉴权、无 CSRF token | 同网设备或恶意网页可改源、清空配置、加 WebDAV/订阅、上传文件、触发播放/搜索，读取源站信息 |
| **中** | Release 使用 Android Debug 证书，且只有 v1+v2 | 无法上架、后续换正式签名必须卸载重装；Debug keystore 泄露可签出同签名恶意更新 |
| **中** | WebDAV 密码、B 站 Cookie、成人 PIN 明文存 SharedPreferences，且部分进入系统备份 | Root/取证/云备份可获取；B 站 Cookie 等同账号凭据 |
| **中** | 网络安全配置全局允许明文 | 为上述 HTTP 链路敞开大门，无法阻止降级/明文源 |
| **低** | 斗鱼远程 JS 无超时/指令数限制 | 安全对象隔离了 Java 访问；异常脚本可让电视卡死/内存耗尽 |
| **低** | 单 IP、无域名、无 TLS、无多活 | 服务不可达时账号/TMDB/游戏/更新/台标等多点失效；从复核网络即不可达 |
| **低** | 无隐私政策、无第三方许可清单、无账号注销入口 | 商店/监管/开源许可证合规风险 |

完整证据与修复建议见 [安全与隐私评估](docs/02-安全与隐私评估.md)。

---

## 内容与合规

这是本 APK 最大的非技术风险：

- 内置 **25 个苹果 CMS 采集站**、**12,148 行豆瓣影视目录**、**14,421 条奖项数据**、**1 万余条环球频道数据**、**226 部有声书**、**1,198 张经典专辑**、**452 个 YouTube 直播映射**、**68 条慢直播**，以及服务器上的 FC/街机 ROM 与模拟器核心。
- 这些内容大多来自公开接口/公开列表的抓取，**未见授权文件、版权声明、DMCA/侵权投诉入口或地域限制说明**。
- 存在专门入口的**成人频道/成人点播**，仅靠本地 PIN 与青少年模式控制，**没有年龄验证**。
- 通过非官方 API 提取 B 站、抖音、虎牙、斗鱼、爱奇艺、芒果、腾讯的直播/弹幕，通常违反平台条款，且随时可能失效。

详见 [内容与合规风险](docs/03-内容与合规风险.md)。**本节不构成法律意见，正式分发前应做专项法律评估。**

---

## 技术架构速览

- Kotlin + Jetpack Compose for TV（`androidx.tv`、leanback、D-pad 焦点）
- Media3/ExoPlayer + FFmpeg（`libavcodec 60.3.100`，AAC/AC3/DTS/MP3 等音频解码）+ HLS/DASH
- OkHttp/Okio、Coil 3、kotlinx.coroutines、Rhino（斗鱼签名 JS）
- libretrodroid + 自下载 libretro 核心（FC/街机），OpenGL ES 2.0
- 自研轻量 HTTP 服务（`ServerSocket:8899`）+ HTML 表单，用于手机投送
- 数据层以 SharedPreferences + 应用私有文件 + 内置 TSV/JSON 资产为主，未发现 Room/SQLite
- R8 `-repackageclasses` 到 `defpackage`，资源文件名缩短；大量字符串硬编码中文

详见 [技术架构](docs/04-技术架构.md)。

---

## 仓库结构

```
.
├── README.md
├── docs/
│   ├── 01-功能复核.md            # 逐项功能、数据资产、边界与未验证项
│   ├── 02-安全与隐私评估.md      # 威胁模型、F-01~F-11、权限/组件/存储/网络
│   ├── 03-内容与合规风险.md      # 版权、成人内容、平台条款、分发
│   ├── 04-技术架构.md            # 技术栈、启动流程、体积、构建
│   └── 05-方法与限制.md          # 工具、命令、局限、伦理
├── data/
│   ├── AndroidManifest.xml       # 解码后的 Manifest（证据）
│   ├── apk-info.json             # 哈希、版本、签名、统计
│   ├── permissions.csv           # 权限与用途/评价
│   ├── components.csv            # 组件与暴露面
│   ├── endpoints.csv             # 主要网络端点与敏感性
│   ├── features.csv              # 功能矩阵
│   ├── assets.csv                # 内置数据资产
│   └── xml/                      # 网络安全/备份/FileProvider 配置
└── scripts/
    └── apk_scan.py               # 可复现的静态扫描脚本
```

> 仓库**不包含 APK**，避免再分发第三方应用；只记录哈希与静态结论。

---

## 复核方法与限制

- 工具：`androguard 4.1.4`、`jadx 1.5.1`、`baksmali 2.5.2`、`unzip`、`strings`。
- 未做：真机/模拟器运行、动态抓包、服务端探测、签名私钥分析、源码级审计。
- 应用经 R8 重打包混淆，类名无意义；本报告用混淆后的短类名（如 `ab0`、`qj`、`vz3`、`bk0`）标注证据位置，便于复核。
- 服务端 `39.108.175.141:5080` 从复核环境不可达，未验证在线接口的真实返回、内容可用性与区域限制。

详见 [方法与限制](docs/05-方法与限制.md)。

---

## 免责声明

本仓库用于**安全研究、互操作性与产品质量评估**。不含 APK、不含破解/绕过代码、不提供侵权源地址。文中“采集站/未授权内容”等判断基于 APK 内的资产注释、接口与代码路径，不构成对开发者的法律定性。若你是权利人并认为某处内容不当，请通过仓库 Issue 联系删除。
