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

## 版本管理（Git / Gitee）

- **Git**：已安装 2.56.1 便携版在 `E:\Git`，并写入用户 PATH（新开的终端 / 资源管理器里 `git` 可直接用；已打开的窗口需重开）。
- **本地仓库**：`E:\GameCheats` 已 `git init`，主分支 `main`，含首版提交。`.gitignore` 排除了 `python\`、`app\`、`src\`、压缩包与截图，仓库体积约 600 KB。
- **推送到 Gitee**：双击 `推送到 Gitee.cmd` →
  1. 先在 <https://gitee.com/projects/new> 建一个**空仓库**（不要勾选「使用 README 初始化」）；
  2. 把仓库地址（如 `https://gitee.com/用户名/gcm-hub.git`）粘贴进去；
  3. 按提示输入 Gitee 用户名和密码（输入密码时不回显；开了两步验证就用「私人令牌」当密码）。
- 凭据保存位置：`E:\.git-credentials`（明文，想撤销就删掉这个文件）。
- 也可以手动：`git remote add origin <地址>` → `git push -u origin main`。
- 改了 `推送到 Gitee.cmd` 的文案可编辑 `tools\make_push_cmd.py` 后运行它重新生成（脚本文件本身是 GBK 编码，cmd 才不乱码）。

### 同时推送到 GitHub

本机 `github.com:443` 直连被阻断，但 `ssh.github.com:443` 可用（v2rayN 的 `127.0.0.1:10808` 也能打通 443，已写入仓库配置 `http.https://github.com/.proxy` 作为 HTTPS 兜底），所以 GitHub 走 **SSH over 443**，不用装 GitHub 客户端：

- 公钥：`E:\GameCheats\.ssh\id_ed25519.pub`（私钥同目录，已在 `.gitignore` 里，绝不入库）
- 通道配置：`E:\GameCheats\.ssh\config` 把 `github.com` 指到 `ssh.github.com:443`
- 首次使用：把公钥粘贴到 <https://github.com/settings/keys>
- 推送：双击 `推送到 GitHub.cmd` → 输入 GitHub 用户名 → 仓库名（默认 gcm-hub）→ 自动推 `main` 并挂上 `github` 远端
- **在线仓库**：<https://github.com/SamBY/gcm-hub>（`main` 已推送；SSH 免密，改完直接 `git push github main`）
- 一次提交可以同时推两个远端：`git push origin main`（Gitee）、`git push github main`（GitHub）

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