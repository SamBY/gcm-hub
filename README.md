# GCM Hub · 本地修改器中心

Game Cheats Manager v2.5.5 的本地部署 + 现代化界面。官方程序负责签名下载与在线更新，GCM Hub 提供更漂亮的浏览 / 启动 / 版本管理界面。

## 目录结构

| 路径 | 说明 |
| --- | --- |
| `app\GameCheatsManager\` | 官方 GCM v2.5.5 便携版（`Game Cheats Manager.exe`、`Updater.exe`） |
| `hub\server.py` | GCM Hub 后端（Python 标准库，无第三方依赖，端口 8777） |
| `hub\web\` | 前端页面（HTML/CSS/JS 单页应用） |
| `hub\data\` | 目录缓存、日志、Edge 窗口配置 |
| `python\` | 独立的 Python 3.12 运行时（只给 Hub 用，不污染系统） |

修改器本体放在 `C:\Users\yinpe\AppData\Roaming\GCM Trainers`，与官方 GCM 共用同一目录，两边都能看到。

## 怎么用

- 桌面 **GCM Hub** 图标 → 打开界面窗口（Edge 应用模式，无地址栏）。
- 桌面 **Game Cheats Manager** 图标 → 打开官方 GCM（签名下载、在线更新都在这里）。
- `启动 GCM Hub.cmd` / `关闭 GCM Hub.cmd` → 启动或关闭后台服务（重复启动只会把已开着的窗口拉到前面）。

界面里的四个页面：

1. **修改器库** — 扫描已安装修改器，支持搜索、启动、打开目录、删除，双击卡片即启动。
2. **在线目录** — 4038 条在线数据（FLiNG / 社区 / 作弊表 / 小幸 / GCM），Ctrl+K 搜索、来源筛选、无限滚动；FLiNG 条目可一键安装（真实下载 + 解压）。
3. **更新** — 检查 GitHub 最新版本（国内直连 403，自动走 gh-proxy 镜像），显示更新说明；目录数据可随时刷新。
4. **设置** — 路径、主题色（5 套）、动效开关（localStorage 记忆）。

## 搜索说明

- 支持中文名、英文名、来源筛选，并做了三层兜底：
  1. **异体字/同音字互换**：茨↔兹、之↔的，所以「霍格沃兹的遗产」能搜到《霍格沃茨之遗》；
  2. **模糊匹配**：拼错一个字（如「霍格沃滋」）也能命中；
  3. **常见外号**：老头环、黑猴、GTA5、大表哥2、巫师三、只狼等。
- 目录数据 = 官方公共接口（4038 条）∪ 官方 GCM 本地数据库（`%APPDATA%\GCM Settings\db`），并补全 gcm_url 与缺失中文名，覆盖面与官方一致。

## 在线更新

- 官方 GCM 自带更新：设置 → 检查更新，或直接运行 `app\GameCheatsManager\Updater.exe`。
- Hub 的「更新」页会比对 GitHub Releases 最新 tag；有新版本时出现「下载并安装」按钮，走镜像下载便携包、解压替换，旧版本自动改名 `.bak`。

## 常用接口（便于排查）

```
GET  /api/state          服务状态、路径、版本、统计
GET  /api/library        已安装修改器列表
GET  /api/catalog?q=&src=&offset=&limit=
POST /api/catalog/refresh
GET  /api/update         版本检查
POST /api/install        {name, url}       FLiNG 直接安装
POST /api/app/update     {url, version}    升级官方 GCM
POST /api/action         {type: launch|delete|reveal|open_gcm|open_url}
POST /api/shutdown
```

日志：`hub\data\server.log`。
