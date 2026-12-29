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
    t = g.evaluate(LAY.replace("d.pages.length", "d.pages.map(p=>!!p.th&&!(p.out.size===p.raw.size&&p.out.type===p.raw.type))"))
    t == [[True] * 3] or loi.append(f"{nhan}: chụp xong, trang chưa được thay bằng ảnh đã xử lý {t}")
    g.context.close()
    # Máy giả: có phần gốc Android, ống kính 25 mm. Lưu ảnh hỏng khi __hong bật
    MAY = """(()=>{window.__hong=false;let n=0;const tra={tieuCu:{mm:25},save:()=>{if(__hong)throw new Error('đầy bộ nhớ');return{uri:'content://a/'+(++n)}},gio:()=>({tin:Date.now(),he:Date.now(),nguon:'thử'}),loi:{ds:'[]'},geocode:{text:''}};
window.Capacitor={isNativePlatform:()=>true,getPlatform:()=>'android',convertFileSrc:u=>u,nativePromise:async(m,k,a)=>{if(window.__goc&&k in __goc){__goi.push([k,a]);return __goc[k](a)}if(m==='bao')return{};const t=tra[k];if(k==='ky')throw new Error('không có chip');return typeof t==='function'?t():t||{}}};
const P=MediaStreamTrack.prototype;Object.defineProperty(P,'label',{get(){return 'camera2 0, facing back'}});localStorage.setItem('ghidau.huongdan','1');localStorage.setItem('ghidau.baoloi','"khong"')})()"""
    def dung(x, ten): x or loi.append(f"{nhan}: {ten}")
    def may(ma=MAY):
        c = b.new_context(viewport={"width": 360, "height": 780}, has_touch=True, is_mobile=True, locale="vi-VN"); ma and c.add_init_script(ma); g = c.new_page(); g.on("pageerror", lambda e: loi.append(f"{nhan}: {e}")); g.goto(U); g.wait_for_timeout(1000)
        for _ in range(3):
            if g.locator("dialog[open]").count(): g.keyboard.press("Escape"); g.wait_for_timeout(150)
        return g, c.new_cdp_session(g)
    def cham(d, kieu, *ds): d.send("Input.dispatchTouchEvent", {"type": kieu, "touchPoints": [{"x": x, "y": y, "id": i} for i, (x, y) in enumerate(ds)]})
    def chum(d, a, z):
        """Hai ngón mở từ khoảng cách a ra z"""
        cham(d, "touchStart", (180, 300)); cham(d, "touchStart", (180, 300), (180, 300 + a))
        for i in range(1, 9): cham(d, "touchMove", (180, 300), (180, 300 + a + (z - a) * i / 8)); g.wait_for_timeout(16)
        cham(d, "touchEnd")
    def gat(d, dx, y=300):
        x = 180 - dx / 2; cham(d, "touchStart", (x, y))
        for i in range(1, 9): cham(d, "touchMove", (x + dx * i / 8, y)); g.wait_for_timeout(12)
        cham(d, "touchEnd"); g.wait_for_timeout(500)
    M = lambda: g.evaluate("[GD.x.zoom,GD.x.mmZ]"); NUTZ = lambda: g.evaluate("document.querySelector('[data-z][aria-pressed=true]').innerText.replace(/\\s+/g,' ')")
    def mo_cam(): g.evaluate("document.getElementById('hShot').click();window.NAT||document.getElementById('shot').click()"); g.wait_for_function("GD.x.V.videoWidth>0&&!GD.x.V.hidden"); g.wait_for_timeout(400)
    nhan = "zoom hai ngón"; g, d = may(); mo_cam(); chum(d, 100, 240); dung(g.evaluate("document.getElementById('zM').classList.contains('ro')"), "không hiện mức zoom khi chụm")
    z, mm = M(); dung(abs(z - 2.4) < .11, f"mức {z}"); dung(mm == round(25 * z) and NUTZ() == f"2,4× {mm}mm", f"nhãn {NUTZ()}")
    chum(d, 60, 460); dung(M()[0] == 5, f"mức cao nhất {M()}"); chum(d, 220, 30); dung(M()[0] == 1, f"mức thấp nhất {M()}"); g.click('[data-z="2"]'); dung(M()[0] == 2, "nút 2× không ăn")
    nhan = "tự lưu và gạt ảnh"
    for i in range(3): g.evaluate("window.__n=GD.mem().length;document.getElementById('shot').click()"); g.wait_for_function("GD.mem().length===__n+1"); g.wait_for_timeout(700)
    g.evaluate("document.getElementById('album').click();document.querySelectorAll('#grid button')[0].click()"); g.wait_for_timeout(500)
    LUU = "document.getElementById('vSave').offsetParent!==null"; TT = "document.getElementById('vT').textContent"; SRC = "GD.mem().findIndex(p=>p.url===document.getElementById('pv').src)"
    dung(not g.evaluate(LUU), "ảnh đã tự lưu mà còn nút Lưu"); dung(g.evaluate(SRC) == 0, "chưa ở ảnh mới nhất")
    gat(d, 200); dung(g.evaluate(SRC) == 0, "gạt quá ảnh đầu"); g.focus("#vNote"); g.keyboard.type("ghi chú gạt")
    gat(d, -200); dung(g.evaluate(SRC) == 1, "gạt trái không sang ảnh cũ hơn"); g.wait_for_timeout(1500); dung(g.evaluate("GD.mem()[0].note") == "ghi chú gạt" and g.evaluate("GD.mem()[1].note") != "ghi chú gạt", "ghi chú mất hoặc vào nhầm ảnh")
    gat(d, -200); gat(d, -200); dung(g.evaluate(SRC) == 2, "gạt quá ảnh cuối"); gat(d, 200); dung(g.evaluate(SRC) == 1, "gạt phải không sang ảnh mới hơn"); gat(d, 14); dung(g.evaluate(SRC) == 1, "chạm nhẹ mà đổi ảnh"); dung(g.evaluate("document.getElementById('pv').style.transform+document.getElementById('pv').style.opacity") == "", "ảnh bị lệch hoặc mờ sau khi gạt")
    nhan = "tự lưu bị lỗi"; g.evaluate("document.querySelectorAll('dialog[open]').forEach(x=>x.close());__hong=true;window.__n=GD.mem().length;document.getElementById('shot').click()"); g.wait_for_function("GD.mem().length===__n+1"); g.wait_for_timeout(700)
    g.evaluate("document.getElementById('album').click();document.querySelectorAll('#grid button')[0].click()"); g.wait_for_timeout(300); dung(g.evaluate(LUU), "lưu hỏng mà không có nút Lưu"); g.evaluate("__hong=false;document.getElementById('vSave').click()"); g.wait_for_timeout(700); dung(not g.evaluate(LUU) and g.evaluate("!!GD.mem()[0].uri"), "bấm Lưu lại không được")
    g.evaluate("(()=>{const p=GD.mem()[1];p.uri='';p.cho=0;document.querySelectorAll('dialog[open]').forEach(x=>x.close());GD.xem(p)})()"); dung(g.evaluate(LUU), "ảnh bản cũ chỉ có trong Album mà mất nút Lưu")
    nhan = "chụp khi phải cắt khung hình"; g.evaluate("""document.querySelectorAll('dialog[open]').forEach(x=>x.close());window.__n=GD.mem().length;window.__tinh=0;ImageCapture.prototype.takePhoto=async()=>{__tinh++;const c=document.createElement('canvas'),v=GD.x.V;c.width=v.videoWidth*1.5;c.height=v.videoHeight*2;const x=c.getContext('2d');x.fillStyle='#00f';x.fillRect(0,0,c.width,c.height);return new Promise(r=>c.toBlob(r,'image/jpeg'))};document.getElementById('shot').click()"""); g.wait_for_function("GD.mem().length===__n+1")
    r = g.evaluate("(async()=>{const i=await createImageBitmap(GD.mem()[0].blob),c=document.createElement('canvas'),v=GD.x.V;c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);const p=x.getImageData(i.width/2,i.height/3,1,1).data;return[__tinh,p[2]>200&&p[1]<60,i.height/(v.videoHeight/2*1.5)]})()"); dung(r[0] == 1 and r[1] and abs(r[2] - 1) < .02, f"không cắt từ ảnh tĩnh {r}")
    nhan = "xoay máy, đổi camera trong lúc chờ ảnh tĩnh"; g.evaluate("""(()=>{window.__n=GD.mem().length;const P=ImageCapture.prototype;P.takePhoto=async()=>{const c=document.createElement('canvas'),v=GD.x.V;c.width=v.videoWidth;c.height=v.videoHeight;const x=c.getContext('2d');x.fillStyle='#f00';x.fillRect(0,0,c.width/2,c.height);x.fillStyle='#00f';x.fillRect(c.width/2,0,c.width/2,c.height);const b=await new Promise(r=>c.toBlob(r,'image/jpeg'));await new Promise(r=>setTimeout(r,900));return b};
document.getElementById('shot').click();setTimeout(()=>{const e=new Event('ghidauhuong');e.goc=90;dispatchEvent(e);document.getElementById('flip').click()},500)})()"""); g.wait_for_function("GD.mem().length===__n+1")
    r = g.evaluate("(async()=>{const i=await createImageBitmap(GD.mem()[0].blob),c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);const p=x.getImageData(i.width*.2,i.height*.4,1,1).data;return[i.width<i.height,p[0]>p[2]]})()"); dung(r == [True, True], f"ảnh không theo lúc bấm: đứng, không lật = {r}")
    GOC = """window.__goi=[];window.__goc={mayMo:async()=>{await new Promise(r=>setTimeout(r,window.__cham||60));return{mm:24,min:.6,max:30,den:true}},mayKhung:()=>({}),mayZoom:()=>({}),mayDen:()=>({}),mayDong:()=>({}),mayChup:async()=>{if(window.__hongChup)throw new Error('chụp hỏng');const c=document.createElement('canvas');c.width=1500;c.height=2000;const x=c.getContext('2d');x.fillStyle='#00f';x.fillRect(0,0,1500,2000);return{duong:URL.createObjectURL(await new Promise(r=>c.toBlob(r,'image/jpeg')))}}};"""
    GOI = lambda k: g.evaluate("k=>__goi.filter(x=>x[0]===k).map(x=>x[1]||null)", k); CO = lambda: g.evaluate("[!!GD.x.may,!!GD.x.stream,document.documentElement.classList.contains('goc')]")
    def goc(them=""): g, d = may(GOC + them + MAY); g.evaluate("document.getElementById('hShot').click()"); g.wait_for_timeout(500); return g, d
    nhan = "camera gốc"; g, d = goc(); dung(CO() == [True, False, True], f"không mở camera gốc {CO()}"); k = GOI("mayMo")[0]; o = g.evaluate("(()=>{const r=document.getElementById('box').getBoundingClientRect();return[r.left,r.top,r.width,r.height].map(Math.round)})()"); dung([k["x"], k["y"], k["w"], k["h"]] == o and k["nen"] == -1, f"khung {k} khác {o}")
    dung(g.locator("#zW").inner_text().split() == ["0,6×"], "thiếu nút góc rộng"); g.click("#zW"); dung(GOI("mayZoom")[-1]["z"] == .6 and NUTZ() == "0,6× 14mm", f"góc rộng {NUTZ()}"); g.click('[data-z="1"]'); chum(d, 60, 460); dung(M()[0] == g.evaluate("Math.min(10,GD.x.zoom)") and GOI("mayZoom")[-1]["z"] == M()[0] > 5, f"zoom {M()}")
    g.click("#torch"); dung(GOI("mayDen")[-1]["on"], "đèn"); g.evaluate("GD.st.filt=4;GD.ui?.();document.getElementById('set').click();document.querySelectorAll('dialog[open]').forEach(x=>x.close())"); l = GOI("mayKhung")[-1]["loc"]; dung(l and len(l) == 20 and abs(sum(l[:3]) - 1.05) < .001, f"bộ lọc {l}"); g.evaluate("GD.st.filt=0")
    CHUP = "window.__n=GD.mem().length;document.getElementById('shot').click()"; g.evaluate(CHUP); g.wait_for_function("GD.mem().length===__n+1"); a = g.evaluate("createImageBitmap(GD.mem()[0].blob).then(i=>[i.width,i.height])"); dung(a == [1500, 2000], f"ảnh bị cắt thêm {a}")
    g.evaluate("GD.camSau().then(q=>window.__q=q)"); g.wait_for_function("window.__q"); dung(CO() == [False, True, False] and len(GOI("mayDong")) == 1, f"quét mà chưa trả camera {CO()}"); g.evaluate("__q.xong()"); g.wait_for_timeout(700); dung(CO() == [True, False, True], f"quét xong không về camera gốc {CO()}")
    g.click("#mV"); g.wait_for_timeout(1200); dung(CO() == [False, True, False] and M()[0] <= 5, f"quay video {CO()} {M()}"); g.click("#mA"); g.wait_for_timeout(700); dung(CO() == [True, False, True], "về chụp ảnh"); g.evaluate("GD.veNha()"); g.wait_for_timeout(200); dung(CO() == [False] * 3 and len(GOI("mayDong")) == 3, f"về trang chủ {CO()}")
    nhan = "chụp camera gốc rồi rời ngay"
    for roi in ("GD.veNha()", "document.getElementById('flip').click()"): g.evaluate("GD.vaoCam()"); g.wait_for_timeout(700); n = g.evaluate("GD.mem().length"); g.evaluate("(()=>{const f=Capacitor.nativePromise;Capacitor.nativePromise=(m,k,a)=>k==='gio'?new Promise(()=>{}):f(m,k,a);document.getElementById('shot').click();setTimeout(()=>{" + roi + "},60);setTimeout(()=>Capacitor.nativePromise=f,900)})()"); g.wait_for_timeout(1800); r = [g.evaluate("GD.mem().length") - n, g.evaluate("createImageBitmap(GD.mem()[0].blob).then(i=>[i.width,i.height])")]; dung(r == [1, [1500, 2000]], f"mất ảnh hoặc lấy nhầm hình cũ khi {roi} {r}")
    if g.evaluate("GD.x.facing") == "user": g.evaluate("document.getElementById('flip').click()"); g.wait_for_timeout(500)
    nhan = "bấm chụp liên tiếp khi máy xử lý ảnh chậm"; g.evaluate("GD.vaoCam()"); g.wait_for_timeout(700); n = g.evaluate("GD.mem().length")
    g.evaluate("""(async()=>{const f=Capacitor.nativePromise,s=document.getElementById('shot'),D=t=>new Promise(r=>setTimeout(r,t));window.__chop=0;window.__che=0;window.__doi=[];const xem=setInterval(()=>{const b=document.getElementById('box').getBoundingClientRect();for(const [x,y] of [[.5,.5],[.5,.3],[.3,.5]]){const e=document.elementsFromPoint(b.left+b.width*x,b.top+b.height*y);if(e.some(q=>q.tagName==='IMG'))__che++}if([...document.body.children].some(q=>q.tagName==='IMG'))__che++},30);const oDoi=()=>__doi.push(document.getElementById('thumb').classList.contains('doi'));const a=Element.prototype.animate;Element.prototype.animate=function(...x){if(this.id==='chop')__chop++;return a.apply(this,x)};
Capacitor.nativePromise=async(m,k,x)=>{if(k==='ky')await D(900);if(k==='mayChup')await D(250);return f(m,k,x)};s.click();await D(50);window.__ngay=__chop;oDoi();await D(50);s.click();await D(700);s.click();await D(4500);oDoi();clearInterval(xem);Capacitor.nativePromise=f;Element.prototype.animate=a;window.__het=1})()"""); g.wait_for_function("window.__het")
    r = g.evaluate("[GD.mem().length-" + str(n) + ",__ngay,__chop,getComputedStyle(document.getElementById('shot')).webkitTapHighlightColor]"); dung(r == [3, 1, 3, "rgba(0, 0, 0, 0)"], f"mất cú bấm, không chớp ngay, hoặc còn khung vuông {r}"); dung(CO() == [True, False, True], f"mất camera gốc {CO()}")
    r = g.evaluate("[__che,...__doi]"); dung(r == [0, True, False], f"ảnh xong che khung ngắm, hoặc ô Album không báo đang xử lý {r}")
    ten = g.evaluate("GD.mem().map(p=>p.name)"); dung(len(set(ten)) == len(ten), f"trùng tên {ten}")
    nhan = "đổi cài đặt khi ảnh còn chờ"; g.evaluate("""(async()=>{const f=Capacitor.nativePromise,s=document.getElementById('shot'),D=t=>new Promise(r=>setTimeout(r,t));GD.st.filt=0;Capacitor.nativePromise=async(m,k,x)=>{if(k==='ky')await D(700);return f(m,k,x)};window.__n=GD.mem().length;s.click();await D(300);s.click();await D(300);GD.st.filt=4;GD.st.fnP='Khac';await D(3000);GD.st.filt=0;GD.st.fnP='';Capacitor.nativePromise=f;const i=await createImageBitmap(GD.mem()[0].blob),c=document.createElement('canvas');c.width=i.width;c.height=i.height;const x=c.getContext('2d');x.drawImage(i,0,0);const p=x.getImageData(i.width/2,i.height/4,1,1).data;window.__mau=[GD.mem().length-__n,p[2]>200&&p[0]<60,GD.mem()[0].name.startsWith('VivuzoStamp')]})()"""); g.wait_for_function("window.__mau"); dung(g.evaluate("__mau") == [2, True, True], f"tấm đang chờ bị áp cài đặt mới {g.evaluate('__mau')}")
    nhan = "camera bị ngắt rồi bấm chụp"; g.evaluate("dispatchEvent(new Event('ghidaumay'))"); dung(CO() == [False] * 3, f"chưa tắt {CO()}"); g.evaluate("window.__n=GD.mem().length;document.getElementById('shot').click()"); g.wait_for_timeout(1800); dung(g.evaluate("GD.mem().length-__n") == 1, "cú bấm chỉ mở lại camera, không chụp")
    nhan = "đang quay video thì camera bị ngắt"; g.click("#mV"); g.wait_for_timeout(1000); g.evaluate("window.__n=GD.mem().length;GD.x.stream.getVideoTracks()[0].onended()"); dung(CO() == [False] * 3, f"chưa tắt {CO()}"); g.evaluate("document.getElementById('shot').click()"); g.wait_for_timeout(1500); r = g.evaluate("[GD.mem().length-__n,document.getElementById('app').classList.contains('quay')]"); dung(r == [0, True], f"bấm quay mà không quay, hoặc ra ảnh {r}"); g.evaluate("VD.dang()&&document.getElementById('shot').click()"); g.wait_for_function("!document.getElementById('app').classList.contains('quay')"); g.wait_for_timeout(500); g.click("#mA"); g.wait_for_timeout(700)
    nhan = "camera gốc chụp hỏng"; g.evaluate("GD.vaoCam()"); g.wait_for_timeout(500); g.evaluate("window.__n=GD.mem().length;__hongChup=true;document.getElementById('shot').click()"); g.wait_for_timeout(2500); dung(g.evaluate("GD.mem().length-__n") == 1, "chụp hỏng mà không tự chụp lại"); dung(CO() == [False, True, False], f"không chuyển sang cách cũ {CO()}"); g.evaluate(CHUP); g.wait_for_function("GD.mem().length===__n+1")
    nhan = "rời trang khi camera gốc đang mở"; g, d = goc("window.__cham=900;"); g.evaluate("GD.veNha()"); g.wait_for_timeout(1200); dung(CO() == [False] * 3 and len(GOI("mayDong")) == 1, f"{CO()} {GOI('mayDong')}")
    g.evaluate("__cham=1e6;GD.vaoCam()"); g.wait_for_timeout(300); g.evaluate("GD.veNha();__cham=60;GD.vaoCam()"); g.wait_for_timeout(1200); dung(CO() == [True, False, True], f"lần mở treo làm kẹt lần sau {CO()}")
    nhan = "xem thử kiểu chữ rồi chụp ngay"; g.evaluate("(()=>{const c=__goc.mayChup;let d=0;__goc.mayChup=async()=>{if(d)throw new Error('đang chụp');d=1;await new Promise(r=>setTimeout(r,500));d=0;return c()}})();document.getElementById('styB').click();document.getElementById('dSty').close()"); g.evaluate(CHUP); g.wait_for_function("GD.mem().length===__n+1"); dung(CO() == [True, False, True], f"mất camera gốc {CO()}")
    nhan = "bị che lúc đang mở camera gốc"; g.evaluate("(()=>{GD.veNha();const c=__goc.mayMo;__goc.mayMo=async()=>{__goc.mayMo=c;throw new Error('đã đóng')};GD.vaoCam()})()"); g.wait_for_timeout(1500); dung(CO() == [True, False, True], f"coi nhầm là máy hỏng {CO()}")
    nhan = "báo bản mới"; PH = lambda n, ten: "window.APK_INFO={build:70,channel:'apk'};window.__hoi=0;const F=window.fetch;window.fetch=(u,o)=>String(u).includes('api.github.com')?(__hoi++,Promise.resolve(new Response(JSON.stringify({tag_name:'v1.0.%d',assets:[{name:'%s'}]})))):F(u,o);" % (n, ten)
    def ban(n, ten, them=""):
        c = b.new_context(viewport={"width": 360, "height": 780}, locale="vi-VN"); c.add_init_script(MAY + ";" + them + PH(n, ten)); g = c.new_page(); g.on("pageerror", lambda e: loi.append(f"{nhan}: {e}")); g.goto(U); g.wait_for_timeout(1200); return g
    MOI = "document.getElementById('dUpd').open"; g = ban(71, "VivuzoStamp-1.0.71.apk"); dung(g.evaluate(MOI), "không hiện bảng"); dung(g.evaluate("document.getElementById('uG').href") == "https://github.com/vivuzo/stamp/releases/download/v1.0.71/VivuzoStamp-1.0.71.apk", "sai đường dẫn"); dung(g.locator("#uG").inner_text() == "Tải ngay" and g.locator("#uT").inner_text() == "Có bản mới: 1.0.71", "sai chữ")
    g.click("#uL"); g.reload(); g.wait_for_timeout(1200); dung(not g.evaluate(MOI) and g.evaluate("__hoi") == 0 and not g.evaluate("document.getElementById('upd').hidden"), "Để sau rồi mà hỏi lại, hoặc mất nút trong Cài đặt")
    g.evaluate("GD.vaoCam();localStorage.removeItem('ghidau.hoiMoi');GD.baoMoi(71)"); dung(not g.evaluate(MOI), "chắn lúc đang chụp"); g.evaluate("GD.veNha()"); dung(g.evaluate(MOI), "về trang chủ không hỏi")
    g = ban(70, "VivuzoStamp-1.0.70.apk"); dung(not g.evaluate(MOI), "đang dùng bản mới nhất mà vẫn báo"); g = ban(71, "khac.apk"); dung(not g.evaluate(MOI), "chưa có tệp cài mà đã báo"); g = ban(71, "VivuzoStamp-1.0.71.apk", "localStorage.removeItem('ghidau.huongdan');"); dung(not g.evaluate(MOI) and g.evaluate("document.getElementById('dGuide').open"), "chắn hướng dẫn lần đầu")
    nhan = "tắt camera gốc trong Cài đặt"; g, d = goc("localStorage.setItem('ghidau.v1','{\"oGoc\":false}');"); g.wait_for_timeout(700); dung(CO() == [False, True, False] and not GOI("mayMo"), f"{CO()}")
    nhan = "zoom khi không có thông số ống kính"; g, d = may(None); mo_cam(); chum(d, 100, 250); z, mm = M(); dung(abs(z - 2.5) < .11 and mm == 0 and "mm" not in NUTZ(), f"mức {z}, nhãn {NUTZ()}")
print(f"{len(ds)} ngôn ngữ, {n} nút, {len(loi)} lỗi"); print("\n".join(loi)); sys.exit(bool(loi))
