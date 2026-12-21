"""Kurulu Chrome'u DevTools protokoluyle suren kucuk surucu (`test_e2e_journeys.py` icin; bagimlilik: requirements'taki `websockets`).

Tiklama gercek fare olayidir: oge gorunur, ekranin icinde ve uzeri ortulmemis olmalidir; yoksa test duser. Her `Page` ayri bir
tarayici oturumudur (cerezleri ayri), `tab()` ayni oturumda ikinci sekme acar. Konsol hatalari ve basarisiz istekler `errors`'ta birikir.
Chrome bulunamazsa: `CHROME_PATH` ortam degiskeni.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time

from websockets.sync.client import connect

CANDIDATES = (os.environ.get("CHROME_PATH"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
              *(shutil.which(n) for n in ("google-chrome", "chromium", "chromium-browser", "chrome")))

FIND = """(sel, text) => [...document.querySelectorAll(sel)].find(e =>
  (text === null || e.innerText.trim().toLocaleLowerCase('tr') === text.toLocaleLowerCase('tr')) && e.checkVisibility())"""
IDLE = "!!document.querySelector('#page-content')?.children.length && !document.querySelector('[data-dash-is-loading=true]')"


class Chrome:
    def __init__(self):
        exe = next((p for p in CANDIDATES if p and os.path.exists(p)), None)
        if exe is None:
            raise RuntimeError("Chrome bulunamadi; CHROME_PATH ortam degiskeniyle yolunu verin")
        self.profile = tempfile.mkdtemp(prefix="rlt_chrome_")
        self.proc = subprocess.Popen([exe, "--headless=new", "--remote-debugging-port=0", f"--user-data-dir={self.profile}",
                                      "--no-first-run", "--disable-extensions", "--lang=tr", "about:blank"],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port_file, end = os.path.join(self.profile, "DevToolsActivePort"), time.time() + 30
        while not (os.path.exists(port_file) and len(open(port_file).read().split()) == 2):
            if time.time() > end or self.proc.poll() is not None:
                raise RuntimeError("Chrome acilamadi")
            time.sleep(0.1)
        port, path = open(port_file).read().split()
        self.ws = connect(f"ws://127.0.0.1:{port}{path}", max_size=None, compression=None)
        self.n, self.pages, self.front = 0, {}, None

    def send(self, method: str, session: str | None = None, **params):
        self.n += 1
        mine = self.n
        self.ws.send(json.dumps({"id": mine, "method": method, "params": params, **({"sessionId": session} if session else {})}))
        while True:
            m = json.loads(self.ws.recv(timeout=60))
            if m.get("id") == mine:
                if "error" in m:
                    raise RuntimeError(f"{method}: {m['error']}")
                return m["result"]
            page = self.pages.get(m.get("sessionId"))
            if page:
                page.on_event(m.get("method"), m.get("params") or {})

    def page(self, base: str, width: int = 1440, height: int = 900) -> "Page":
        return Page(self, base, self.send("Target.createBrowserContext")["browserContextId"], width, height)

    def close(self):
        try:
            self.send("Browser.close")
        except Exception:
            pass
        try:
            self.proc.wait(10)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        shutil.rmtree(self.profile, ignore_errors=True)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


class Page:
    def __init__(self, chrome: Chrome, base: str, context: str, width: int, height: int):
        self.chrome, self.base, self.context, self.errors, self.busy = chrome, base, context, [], set()
        target = chrome.send("Target.createTarget", url="about:blank", browserContextId=context)["targetId"]
        self.sid = chrome.send("Target.attachToTarget", targetId=target, flatten=True)["sessionId"]
        chrome.pages[self.sid] = chrome.front = self                       # yeni sekme one gelir
        for domain in ("Page", "Runtime", "Network"):
            self.cmd(f"{domain}.enable")
        self.size(width, height)

    def tab(self) -> "Page":
        return Page(self.chrome, self.base, self.context, *self.wh)

    def cmd(self, method: str, **params):
        return self.chrome.send(method, self.sid, **params)

    def on_event(self, method: str, p: dict) -> None:
        if method == "Network.requestWillBeSent" and "_dash-update-component" in p["request"]["url"]:
            self.busy.add(p["requestId"])
        elif method in ("Network.loadingFinished", "Network.loadingFailed"):
            self.busy.discard(p["requestId"])
        elif method == "Runtime.exceptionThrown":
            d = p["exceptionDetails"]
            self.errors.append("istisna: " + str((d.get("exception") or {}).get("description") or d.get("text"))[:300])
        elif method == "Runtime.consoleAPICalled" and p["type"] == "error":
            self.errors.append("konsol: " + " ".join(str(a.get("value", a.get("description"))) for a in p["args"])[:300])
        elif method == "Network.responseReceived" and p["response"]["status"] >= 400:
            self.errors.append(f"http {p['response']['status']}: {p['response']['url'].replace(self.base, '')}")

    def take_errors(self) -> list:
        out, self.errors = self.errors, []
        return out

    def focus(self) -> None:
        """Arka plandaki sekmede fare olayi ve goruntu saniyelerce bekler."""
        if self.chrome.front is not self:
            self.cmd("Page.bringToFront")
            self.chrome.front = self

    def size(self, width: int, height: int = 900) -> None:
        self.wh = (width, height)
        self.cmd("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=1, mobile=False)

    def ev(self, js: str):
        r = self.cmd("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in r:
            raise RuntimeError(f"{js[:120]} -> {r['exceptionDetails'].get('exception', {}).get('description')}")
        return r["result"].get("value")

    def wait(self, js: str, what: str = "", timeout: float = 20):
        """`js` dogru olana kadar bekler; olmazsa ekrandaki metinle duser."""
        end = time.time() + timeout
        while True:
            try:
                v = self.ev(f"!!({js})")
            except RuntimeError as exc:                    # gezinme sirasinda baglam degisebilir
                v, last = None, exc
            if v:
                return v
            if time.time() > end:
                raise AssertionError(f"beklenen olmadi: {what or js}\n--- {self.path()}\n{self.text()[:1500]}")
            time.sleep(0.05)

    def settle(self) -> None:
        """Dash geri cagirmalari bitene kadar bekler (art arda uc olcum)."""
        end, quiet = time.time() + 30, 0
        while quiet < 3:
            quiet = quiet + 1 if self._idle() else 0
            if time.time() > end:
                raise AssertionError(f"sayfa durulmadi: {self.path()}")
            time.sleep(0.08)

    def _idle(self) -> bool:
        try:
            return bool(self.ev(IDLE)) and not self.busy
        except RuntimeError:
            return False

    def path(self) -> str:
        return self.ev("location.pathname")

    def text(self, sel: str = "body") -> str:
        return self.ev(f"document.querySelector({json.dumps(sel)})?.innerText || ''")

    def goto(self, path: str, dash: bool = True) -> None:
        self.busy.clear()
        self.cmd("Page.navigate", url=self.base + path)
        self.wait("document.readyState === 'complete'")
        if dash:
            self.settle()

    def box(self, sel: str, text: str | None = None):
        """Ogenin tiklanabilir merkezi; ekran disinda ya da ortuluyse None."""
        return self.ev(f"""(() => {{ const e = ({FIND})({json.dumps(sel)}, {json.dumps(text)}); if (!e) return null;
          e.scrollIntoView({{block: 'center', inline: 'nearest', behavior: 'instant'}});
          const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2, h = document.elementFromPoint(x, y);
          return h && (e.contains(h) || h.contains(e)) && !e.disabled ? [x, y] : null; }})()""")

    def click(self, sel: str, text: str | None = None, timeout: float = 15) -> None:
        self.focus()
        end, prev = time.time() + timeout, None
        while True:                                        # ayni yerde iki kez olculmeli: acilma canlandirmasi bitmis olsun
            at = self.box(sel, text)
            if at and at == prev:
                break
            if time.time() > end:
                raise AssertionError(f"tiklanamiyor: {sel} {text or ''} ({self.path()})\n{self.text()[:1500]}")
            prev = at
            time.sleep(0.05)
        for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
            self.cmd("Input.dispatchMouseEvent", type=kind, x=at[0], y=at[1], button="left" if kind != "mouseMoved" else "none",
                     clickCount=0 if kind == "mouseMoved" else 1)

    def fill(self, sel: str, value: str) -> None:
        self.click(sel)
        self.ev(f"document.querySelector({json.dumps(sel)}).select()")
        self.cmd("Input.insertText", text=value)

    def fetch(self, method: str, path: str, body: dict | None = None) -> tuple:
        """Sayfanin kendi cerezleriyle istek -> (durum, govde)."""
        return tuple(self.ev(f"""(async () => {{
          const c = (document.cookie.match(/rlt_csrf=([^;]+)/) || [])[1] || '';
          const r = await fetch({json.dumps(path)}, {{method: {json.dumps(method)}, headers: {{'Content-Type': 'application/json',
            'X-CSRF-Token': c, 'X-Requested-With': 'XMLHttpRequest'}}{', body: ' + json.dumps(json.dumps(body)) if body is not None else ''}}});
          return [r.status, await r.json().catch(() => null)]; }})()"""))

    def screenshot(self, path: str) -> None:
        import base64
        self.focus()
        with open(path, "wb") as fh:
            fh.write(base64.b64decode(self.cmd("Page.captureScreenshot", format="png")["data"]))
