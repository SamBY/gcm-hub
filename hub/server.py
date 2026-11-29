# -*- coding: utf-8 -*-
"""GCM Hub - modern companion UI for Game Cheats Manager (stdlib only)."""
import difflib, json, os, re, shutil, socket, subprocess, sys, threading, time, zipfile
import urllib.request, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

ROOT = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(ROOT)
WEB = os.path.join(ROOT, "web")
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)

GCM_DIR = os.path.join(BASE, "app", "GameCheatsManager")
GCM_EXE = os.path.join(GCM_DIR, "Game Cheats Manager.exe")
APPDATA = os.environ.get("APPDATA", os.path.expanduser("~"))
GCM_SETTINGS = os.path.join(APPDATA, "GCM Settings", "settings.json")

CATALOG_URL = "https://gamezonelabs.com/api/data/gcm"
RELEASE_API = "https://api.github.com/repos/dyang886/Game-Cheats-Manager/releases/latest"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
CATALOG_FILE = os.path.join(DATA, "catalog.json")
PID_FILE = os.path.join(DATA, "hub.pid")

TASKS = {}
CATALOG = {"items": [], "updated": 0, "index": {}}


def http_get(url, headers=None, timeout=40):
    h = {"User-Agent": UA, "Accept": "*/*", "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8"}
    if headers:
        h.update(headers)
    return urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout)


def github_json(path, timeout=25):
    errs = []
    for base in ("https://api.github.com", "https://gh-proxy.com/https://api.github.com",
                 "https://ghproxy.net/https://api.github.com"):
        try:
            with http_get(base + path, headers={"Accept": "application/vnd.github+json"}, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            errs.append("%s: %s" % (base.split("/")[2], e))
    raise RuntimeError("; ".join(errs))


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(tmp, path)


def read_gcm_settings():
    return load_json(GCM_SETTINGS, {})


def download_path():
    return read_gcm_settings().get("downloadPath") or os.path.join(APPDATA, "GCM Trainers")


def norm(s):
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]+", "", (s or "").lower())


# 中文常见异体/同音写法互换：茨<->兹、渥<->沃、之<->的。
# 两侧同时做同样的映射，只要差异仅是这些字，查询与条目就会命中。
ZH_SWAP = str.maketrans("兹沃之的", "茨渥的之")


def zh_norm(s):
    return norm(s).translate(ZH_SWAP)


def item_key(it):
    return (norm(it.get("name")) + "|" + zh_norm(it.get("zh")) + "|"
            + norm(it.get("alt")))


def prepare_catalog(items):
    for it in items:
        it.setdefault("zh", "")
        it.setdefault("alt", "")
        it.setdefault("gcm", "")
        it["k"] = item_key(it)
    return items


def zh_map():
    """官方 translations.json：英文名 -> 中文名，用来补全缺中文名的条目。"""
    data = load_json(os.path.join(APPDATA, "GCM Settings", "db", "translations.json"), None)
    m = {}
    if isinstance(data, list):
        for e in data:
            en, zh = e.get("en_US"), e.get("zh_CN")
            if en and zh:
                m.setdefault(norm(en), zh)
    return m


def official_items():
    r"""官方 GCM 自带数据库（%APPDATA%\GCM Settings\db），含 gcm_url 与最新条目。"""
    db = os.path.join(APPDATA, "GCM Settings", "db")
    srcs = {"fling_main.json": "fling", "fling_archive.json": "fling",
            "cheat_table.json": "cheat_table", "gcm_trainers.json": "gcm",
            "xiaoxing.json": "xiaoxing"}
    out = []
    for fn, src in srcs.items():
        data = load_json(os.path.join(db, fn), None)
        if not isinstance(data, list):
            continue
        for e in data:
            name = (e.get("game_name") or "").strip()
            if not name:
                continue
            out.append({"name": name, "zh": "", "alt": "",
                        "ver": e.get("version") or "", "src": src,
                        "origin": e.get("origin") or fn[:-5],
                        "url": e.get("official_url") or "", "author": "",
                        "gcm": e.get("gcm_url") or ""})
    return out


# 常见中文外号 -> 正式译名（仅用于搜不到时的兜底）
NICK = {
    "老头环": "艾尔登法环", "大表哥2": "荒野大镖客2", "大表哥": "荒野大镖客",
    "黑猴": "黑神话", "给他爱5": "侠盗猎车手5", "给他爱": "侠盗猎车手",
    "gta5": "侠盗猎车手5", "gta": "侠盗猎车手", "巫师三": "巫师3",
    "2077": "赛博朋克", "荒野之息": "塞尔达传说 旷野之息", "塞尔达": "塞尔达传说",
    "蜘蛛侠2": "漫威蜘蛛侠2", "地平线5": "极限竞速 地平线5", "地平线": "极限竞速 地平线",
    "双人成行": "双人成行", "博德3": "博德之门3", "ff7": "最终幻想7",
    "美末": "最后生还者", "死亡搁浅": "死亡搁浅", "只狼": "只狼",
}


def fuzzy_score(qn, it):
    best = 0.0
    head = qn[0]
    for cand in (norm(it.get("name")), zh_norm(it.get("zh")), norm(it.get("alt"))):
        if not cand:
            continue
        c = cand.translate(ZH_SWAP)
        if len(c) > len(qn) and qn in c:
            return 1.0
        # 中文/英文拼错时首字几乎总是对的，用首字约束避免 hogwarts -> wartales 这类噪音
        if head not in c:
            continue
        sm = difflib.SequenceMatcher(None, qn, c)
        if sm.quick_ratio() < 0.55:
            continue
        r = sm.ratio()
        if r > best:
            best = r
    return best


def search_catalog(text, srcs):
    pool = CATALOG["items"]
    if srcs:
        pool = [it for it in pool if it["origin"] in srcs or it["src"] in srcs]
    t = (text or "").strip()
    if not t:
        return pool
    toks = [x for x in (norm(p) for p in t.split()) if x]
    if not toks:
        toks = [norm(t)]
    qn = zh_norm(t) or norm(t)
    extra = NICK.get(t.strip().lower()) or NICK.get(norm(t))
    hit, scored = [], []
    for it in pool:
        k = it.get("k") or item_key(it)
        flat = k + "|" + k.translate(ZH_SWAP)
        if all(tok in flat or tok.translate(ZH_SWAP) in flat for tok in toks):
            hit.append(it)
            continue
        if len(hit) < 40 and len(qn) >= 2:
            r = fuzzy_score(qn, it)
            if r >= 0.55:
                scored.append((r, it))
    if not hit and extra:
        ek = norm(extra)
        hit = [it for it in pool if ek in (it.get("k") or item_key(it))]
    if scored:
        scored.sort(key=lambda x: -x[0])
        seen = set(id(x) for x in hit)
        for _r, it in scored:
            if id(it) in seen:
                continue
            hit.append(it)
            seen.add(id(it))
            if len(hit) >= 80:
                break
    return hit


def human(n):
    n = float(n)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%.1f %s" % (n, unit)) if unit != "B" else ("%d B" % n)
        n /= 1024.0


def app_version():
    try:
        with open(os.path.join(DATA, "installed_version.txt"), "r", encoding="utf-8") as fh:
            return fh.read().strip() or "2.5.5"
    except Exception:
        return "2.5.5"


def refresh_catalog():
    with http_get(CATALOG_URL, timeout=60) as r:
        payload = json.loads(r.read().decode("utf-8"))
    items = []
    for raw in payload.get("trainers", []):
        name = (raw.get("game_name") or "").strip()
        if not name:
            continue
        src = raw.get("source") or raw.get("origin") or "community"
        zh = raw.get("zhName") or raw.get("custom_name_zh") or ""
        alt = raw.get("custom_name_en") or raw.get("custom_name") or ""
        items.append({"name": name, "zh": zh, "alt": alt,
                      "ver": raw.get("version") or "", "src": src,
                      "origin": raw.get("origin") or src,
                      "url": raw.get("official_url") or "",
                      "author": raw.get("author") or "",
                      "k": norm(name) + "|" + norm(zh) + "|" + norm(alt)})
    # 合并官方 GCM 本地数据库：补全 gcm_url，并补上官网接口缺的条目
    seen = {}
    for it in items:
        seen.setdefault(norm(it["name"]), it)
    for it in official_items():
        k = norm(it["name"])
        cur = seen.get(k)
        if cur is None:
            items.append(it)
            seen[k] = it
        elif it["gcm"] and not cur.get("gcm"):
            cur["gcm"] = it["gcm"]
            cur["origin"] = cur.get("origin") or it["origin"]
    tr = zh_map()
    if tr:
        for it in items:
            if not it.get("zh"):
                it["zh"] = tr.get(norm(it["name"]), "")
    items = prepare_catalog(items)
    items.sort(key=lambda x: x["name"].lower())
    CATALOG["items"] = items
    CATALOG["updated"] = int(time.time())
    CATALOG["index"] = {}
    for it in items:
        CATALOG["index"].setdefault(norm(it["name"]), it)
    save_json(CATALOG_FILE, {"updated": CATALOG["updated"], "items": items})
    return len(items)


def load_catalog():
    d = load_json(CATALOG_FILE, None)
    if d:
        CATALOG["items"] = prepare_catalog(d.get("items", []))
        CATALOG["updated"] = d.get("updated", 0)
        for it in CATALOG["items"]:
            CATALOG["index"].setdefault(norm(it["name"]), it)
    if not CATALOG["items"]:
        threading.Thread(target=lambda: refresh_catalog(), daemon=True).start()


TRAINER_EXT = {".exe", ".ct", ".zip", ".rar", ".7z", ".bat", ".cmd"}


def scan_library():
    root = download_path()
    out = []
    if not os.path.isdir(root):
        return out
    for entry in sorted(os.listdir(root)):
        full = os.path.join(root, entry)
        if entry.startswith("."):
            continue
        try:
            if os.path.isdir(full):
                size, files, main, best = 0, 0, None, -1
                for dp, _, fns in os.walk(full):
                    for fn in fns:
                        fp = os.path.join(dp, fn)
                        try:
                            sz = os.path.getsize(fp)
                        except OSError:
                            continue
                        size += sz
                        files += 1
                        if fn.lower().endswith(".exe") and sz > best:
                            best, main = sz, fp
                out.append({"name": entry, "path": full, "kind": "dir", "size": size,
                            "files": files, "exe": main, "mtime": int(os.path.getmtime(full))})
            else:
                ext = os.path.splitext(entry)[1].lower()
                if ext not in TRAINER_EXT:
                    continue
                out.append({"name": os.path.splitext(entry)[0], "path": full, "kind": "file",
                            "size": os.path.getsize(full), "files": 1,
                            "exe": full if ext == ".exe" else None,
                            "mtime": int(os.path.getmtime(full))})
        except OSError:
            continue
    for it in out:
        meta = CATALOG["index"].get(norm(it["name"]))
        it["zh"] = meta["zh"] if meta else ""
        it["src"] = meta["src"] if meta else ""
        it["size_h"] = human(it["size"])
    out.sort(key=lambda x: -x["mtime"])
    return out


def launch_path(path, admin=False):
    if not path or not os.path.exists(path):
        raise RuntimeError("文件不存在")
    if admin:
        ps = "Start-Process -FilePath '%s' -Verb RunAs" % path.replace("'", "''")
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                         creationflags=0x08000000)
    else:
        os.startfile(path)


def delete_path(path):
    root = os.path.abspath(download_path())
    p = os.path.abspath(path)
    if not p.startswith(root):
        raise RuntimeError("拒绝删除训练器目录之外的路径")
    if os.path.isdir(p):
        shutil.rmtree(p)
    else:
        os.remove(p)


def fling_install(task_id, item):
    t = TASKS[task_id]

    def step(pct, msg):
        t["pct"] = pct
        t["message"] = msg

    try:
        page = item.get("url") or ""
        if "flingtrainer.com" not in page:
            raise RuntimeError("该来源不支持直接安装，请用官方 GCM 下载")
        step(3, "读取官方页面…")
        with http_get(page) as r:
            html = r.read().decode("utf-8", "ignore")
        m = re.search(r"https://flingtrainer\.com/downloads/[A-Za-z0-9\-_,]+", html)
        if not m:
            raise RuntimeError("页面中未找到下载链接")
        step(8, "解析下载地址…")
        req = urllib.request.Request(m.group(0), headers={
            "User-Agent": UA, "Referer": page, "Accept": "*/*"})
        resp = urllib.request.urlopen(req, timeout=60)
        final = resp.geturl()
        fname = os.path.basename(urllib.parse.unquote(urlparse(final).path)) or "trainer.bin"
        total = int(resp.headers.get("Content-Length") or 0)
        root = download_path()
        os.makedirs(root, exist_ok=True)
        folder = os.path.join(root, re.sub(r'[\\/:*?"<>|]+', "_", item["name"]).strip() or "Trainer")
        os.makedirs(folder, exist_ok=True)
        target = os.path.join(folder, fname)
        got = 0
        with open(target, "wb") as fh:
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                fh.write(chunk)
                got += len(chunk)
                pct = min(90, 10 + int(got * 80 / total)) if total else 50
                step(pct, "下载中 %s / %s" % (human(got), human(total) if total else "?"))
        resp.close()
        if zipfile.is_zipfile(target):
            step(93, "解压中…")
            with zipfile.ZipFile(target) as z:
                z.extractall(folder)
            os.remove(target)
        step(100, "安装完成")
        t["status"] = "done"
        t["result"] = {"folder": folder}
    except Exception as e:
        t["status"] = "error"
        t["message"] = str(e)


def app_update(task_id, asset_url, version):
    t = TASKS[task_id]

    def step(pct, msg):
        t["pct"] = pct
        t["message"] = msg

    stage = os.path.join(DATA, "update")
    try:
        shutil.rmtree(stage, ignore_errors=True)
        os.makedirs(stage, exist_ok=True)
        zip_path = os.path.join(stage, "app.zip")
        urls = [asset_url, "https://gh-proxy.com/" + asset_url, "https://ghproxy.net/" + asset_url]
        ok = False
        for u in urls:
            try:
                step(4, "连接下载源…")
                resp = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60)
                total = int(resp.headers.get("Content-Length") or 0)
                got = 0
                with open(zip_path, "wb") as fh:
                    while True:
                        chunk = resp.read(262144)
                        if not chunk:
                            break
                        fh.write(chunk)
                        got += len(chunk)
                        pct = min(80, 6 + int(got * 74 / total)) if total else 40
                        step(pct, "下载中 %s / %s" % (human(got), human(total) if total else "?"))
                resp.close()
                if os.path.getsize(zip_path) > 1000000:
                    ok = True
                    break
            except Exception:
                continue
        if not ok:
            raise RuntimeError("下载失败，请检查网络或稍后重试")
        step(85, "解压中…")
        dist = os.path.join(stage, "dist")
        os.makedirs(dist, exist_ok=True)
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(dist)
        src = dist
        entries = os.listdir(dist)
        if len(entries) == 1 and os.path.isdir(os.path.join(dist, entries[0])):
            src = os.path.join(dist, entries[0])
        if not os.path.exists(os.path.join(src, "Game Cheats Manager.exe")):
            raise RuntimeError("更新包结构异常，未找到主程序")
        step(92, "安装中…")
        bak = GCM_DIR + ".bak"
        shutil.rmtree(bak, ignore_errors=True)
        if os.path.exists(GCM_DIR):
            os.rename(GCM_DIR, bak)
        shutil.move(src, GCM_DIR)
        shutil.rmtree(bak, ignore_errors=True)
        with open(os.path.join(DATA, "installed_version.txt"), "w", encoding="utf-8") as fh:
            fh.write(version)
        step(100, "更新完成")
        t["status"] = "done"
        t["result"] = {"version": version}
    except Exception as e:
        t["status"] = "error"
        t["message"] = str(e)
        shutil.rmtree(stage, ignore_errors=True)


def check_update():
    cur = app_version()
    try:
        rel = github_json("/repos/dyang886/Game-Cheats-Manager/releases/latest")
        latest = (rel.get("tag_name") or "").lstrip("v")
        assets = [{"name": a["name"], "url": a["browser_download_url"], "size": a["size"]}
                  for a in rel.get("assets", []) if a["name"].lower().endswith(".zip")]
        assets.sort(key=lambda a: 0 if "Portable" in a["name"] else 1)
        newer = False
        try:
            newer = latest and tuple(map(int, latest.split("."))) > tuple(map(int, cur.split(".")))
        except Exception:
            newer = latest != cur
        return {"current": cur, "latest": latest, "newer": newer,
                "notes": (rel.get("body") or "")[:4000], "published": rel.get("published_at"),
                "assets": assets, "page": rel.get("html_url")}
    except Exception as e:
        return {"current": cur, "error": str(e), "newer": False, "assets": []}


def do_action(b):
    kind = b.get("type")
    admin = bool(read_gcm_settings().get("launchAsAdmin", True))
    if kind == "launch":
        launch_path(b.get("path"), admin)
        return {"ok": True}
    if kind == "delete":
        delete_path(b.get("path"))
        return {"ok": True}
    if kind == "reveal":
        p = b.get("path") or download_path()
        if os.path.isdir(p):
            subprocess.Popen(["explorer", p])
        else:
            subprocess.Popen(["explorer", "/select,", p])
        return {"ok": True}
    if kind == "open_gcm":
        launch_path(GCM_EXE, admin)
        return {"ok": True}
    if kind == "open_url":
        os.startfile(b.get("url", ""))
        return {"ok": True}
    return {"error": "unknown action"}


class Handler(BaseHTTPRequestHandler):
    server_version = "GCMHub/1.0"

    def log_message(self, fmt, *args):
        pass

    def send_json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def send_file(self, path):
        ext = os.path.splitext(path)[1].lower()
        types = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".js": "application/javascript; charset=utf-8", ".svg": "image/svg+xml",
                 ".png": "image/png", ".ico": "image/x-icon", ".json": "application/json"}
        try:
            with open(path, "rb") as fh:
                body = fh.read()
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", types.get(ext, "application/octet-stream"))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        p = u.path
        try:
            if p in ("/", "/index.html"):
                return self.send_file(os.path.join(WEB, "index.html"))
            if p.startswith("/static/"):
                rel = os.path.normpath(p[len("/static/"):]).replace("\\", "/")
                if rel.startswith(".."):
                    self.send_error(403)
                    return
                return self.send_file(os.path.join(WEB, rel))
            if p == "/api/state":
                lib = scan_library()
                return self.send_json({
                    "downloadPath": download_path(),
                    "gcm": {"installed": os.path.exists(GCM_EXE), "version": app_version(), "path": GCM_EXE},
                    "catalog": {"count": len(CATALOG["items"]), "updated": CATALOG["updated"]},
                    "library": {"count": len(lib), "size": sum(x["size"] for x in lib)},
                })
            if p == "/api/library":
                return self.send_json({"items": scan_library(), "downloadPath": download_path()})
            if p == "/api/catalog":
                text = (q.get("q", [""])[0] or "").strip()
                srcs = set(filter(None, (q.get("src", [""])[0] or "").split(",")))
                off = int(q.get("offset", ["0"])[0])
                lim = min(120, int(q.get("limit", ["60"])[0]))
                res = search_catalog(text, srcs)
                return self.send_json({"total": len(res), "offset": off, "query": text,
                                       "items": res[off:off + lim]})
            if p == "/api/update":
                return self.send_json(check_update())
            if p.startswith("/api/task/"):
                return self.send_json(TASKS.get(p.rsplit("/", 1)[-1]) or {"status": "missing"})
            self.send_error(404)
        except Exception as e:
            self.send_json({"error": str(e)}, 500)

    def do_POST(self):
        u = urlparse(self.path)
        n = int(self.headers.get("Content-Length") or 0)
        try:
            body = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            body = {}
        try:
            if u.path == "/api/action":
                return self.send_json(do_action(body))
            if u.path == "/api/catalog/refresh":
                return self.send_json({"ok": True, "count": refresh_catalog(), "updated": CATALOG["updated"]})
            if u.path == "/api/app/update":
                tid = "u%d" % int(time.time() * 1000)
                TASKS[tid] = {"status": "running", "pct": 0, "message": "准备更新", "name": body.get("version", "")}
                threading.Thread(target=app_update, args=(tid, body.get("url", ""), body.get("version", "")), daemon=True).start()
                return self.send_json({"task": tid})
            if u.path == "/api/install":
                tid = "t%d" % int(time.time() * 1000)
                TASKS[tid] = {"status": "running", "pct": 0, "message": "准备中", "name": body.get("name", "")}
                threading.Thread(target=fling_install, args=(tid, body), daemon=True).start()
                return self.send_json({"task": tid})
            if u.path == "/api/shutdown":
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return self.send_json({"ok": True})
            self.send_error(404)
        except Exception as e:
            self.send_json({"error": str(e)}, 500)


def open_window():
    edge = None
    for c in [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Microsoft\Edge\Application\msedge.exe")]:
        if os.path.exists(c):
            edge = c
            break
    url = "http://127.0.0.1:%d/" % PORT
    if edge:
        subprocess.Popen([edge, "--app=" + url, "--window-size=1400,900",
                          "--user-data-dir=" + os.path.join(DATA, "ui_profile"),
                          "--no-first-run", "--no-default-browser-check",
                          "--disable-sync", "--disable-features=msEdgeSyncPromo,msUserSatisfactionSurvey",
                          "--hide-crash-restore-bubble"])
    else:
        os.startfile(url)


def port_busy(port):
    s = socket.socket()
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


PORT = 8777


def main():
    global PORT
    for i, a in enumerate(sys.argv):
        if a == "--port" and i + 1 < len(sys.argv):
            PORT = int(sys.argv[i + 1])
    if port_busy(PORT):
        open_window()
        return
    load_catalog()
    with open(PID_FILE, "w") as f:
        f.write(str(os.getpid()))
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    if "--no-open" not in sys.argv:
        threading.Timer(0.9, open_window).start()
    print("GCM Hub on http://127.0.0.1:%d" % PORT)
    srv.serve_forever()


if __name__ == "__main__":
    main()
