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
    # Quét nhiều trang: trang đã xử lý phải nằm trên máy ngay, không đợi đóng camera (Android có thể tắt WebView bất cứ lúc nào)
    nhan = "quét nhiều trang"
    LAY = """()=>new Promise(ok=>{const q=indexedDB.open('ghidau-tailieu',1);q.onupgradeneeded=()=>q.result.createObjectStore('d',{keyPath:'id'});
      q.onsuccess=()=>{const r=q.result.transaction('d').objectStore('d').getAll();r.onsuccess=()=>{q.result.close();ok(r.result.map(d=>d.pages.length))}}})"""
    def quet():
        g = mo(); g.evaluate("GD.store.set('ghidau.quet',1);document.querySelector('[data-k=doc]').click()")
        g.wait_for_selector("#dCam #cS:not([disabled])", timeout=15000)
        for _ in range(3): g.click("#cS"); g.wait_for_timeout(300)
        g.wait_for_timeout(4000); return g
    g = quet(); g.reload(); g.wait_for_timeout(1500); t = g.evaluate(LAY)
    t == [3] or loi.append(f"{nhan}: nạp lại khi camera đang mở, còn {t} trang, cần [3]")
    g.context.close()
    # Tắt lúc còn đang xử lý: ảnh gốc của mọi trang đã chụp vẫn phải còn
    g = mo(); g.evaluate("const P=Worker.prototype.postMessage;Worker.prototype.postMessage=function(m,t){if(m.op!=='page')return P.call(this,m,t)};GD.store.set('ghidau.quet',1);document.querySelector('[data-k=doc]').click()")
    g.wait_for_selector("#dCam #cS:not([disabled])", timeout=15000)
    for _ in range(3): g.click("#cS"); g.wait_for_timeout(300)
    g.wait_for_timeout(2000); g.reload(); g.wait_for_timeout(1500); t = g.evaluate(LAY)
    t == [3] or loi.append(f"{nhan}: tắt lúc đang xử lý, còn {t} trang, cần [3]")
    g.context.close()
    g = quet(); g.click("#cE"); g.wait_for_timeout(3000); t = g.evaluate(LAY)
    t == [3] or loi.append(f"{nhan}: chụp xong, lưu {t} trang, cần [3]")
    g.context.close()
print(f"{len(ds)} ngôn ngữ, {n} nút, {len(loi)} lỗi"); print("\n".join(loi)); sys.exit(bool(loi))
