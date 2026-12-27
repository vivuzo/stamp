"""Mở bản web trên Chrome với camera giả: 8 ngôn ngữ không lỗi, không tràn ngang; bấm được từng chức năng ở Trang chủ."""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright
G = pathlib.Path(__file__).resolve().parent.parent / "web"
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(G))); threading.Thread(target=s.serve_forever, daemon=True).start()
U = f"http://127.0.0.1:{s.server_port}/index.html"; loi = []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    def mo():
        g = b.new_context(viewport={"width": 360, "height": 780}).new_page(); g.on("pageerror", lambda e: loi.append(f"{nhan}: {e}")); g.goto(U); g.wait_for_timeout(1200)
        for _ in range(3):
            if g.locator("dialog[open]").count(): g.keyboard.press("Escape"); g.wait_for_timeout(150)
        return g
    nhan = "mở app"; g = mo(); ds = g.evaluate("[...document.querySelectorAll('#lang option')].map(o=>o.value)")
    if len(ds) != 8: loi.append(f"có {len(ds)} ngôn ngữ, cần 8")
    for l in ds:
        nhan = "ngôn ngữ " + l; g.evaluate("l=>{const s=document.querySelector('#lang');s.value=l;s.dispatchEvent(new Event('change',{bubbles:true}))}", l); g.wait_for_timeout(250)
        t = g.evaluate("document.documentElement.scrollWidth-innerWidth"); t > 0 and loi.append(f"{nhan}: tràn ngang {t}px")
    NUT = "[...document.querySelectorAll('button')].filter(x=>x.offsetParent&&x.innerText.trim()&&!x.disabled)"
    g = mo(); n = g.evaluate(NUT + ".length"); n < 10 and loi.append(f"Trang chủ chỉ có {n} nút")
    for i in range(n):
        g = mo(); nhan = "nút " + g.evaluate(f"{NUT}[{i}]?.innerText.trim().split('\\n')[0]||'?'"); g.evaluate(f"{NUT}[{i}]?.click()"); g.wait_for_timeout(500); g.context.close()
print(f"{len(ds)} ngôn ngữ, {n} nút, {len(loi)} lỗi"); print("\n".join(loi)); sys.exit(bool(loi))
