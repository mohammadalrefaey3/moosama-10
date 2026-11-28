import os
from datetime import datetime, timezone, timedelta
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
import httpx

app = FastAPI()

PORTAL_URL = "https://sprixportal.jp"
EGYPT_TZ = timezone(timedelta(hours=2))

BROWSER_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
    "Accept-Language": "ar,en-US;q=0.9,en;q=0.8,ja;q=0.7",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_title = False
        self.title = ""
        self.forms = []
        self._current_form = None
        self.inputs_all = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "title":
            self.in_title = True
        elif tag == "form":
            self._current_form = {
                "action": a.get("action", ""),
                "method": (a.get("method", "post") or "post").upper(),
                "inputs": [],
            }
            self.forms.append(self._current_form)
        elif tag == "input":
            inp = {
                "name": a.get("name", ""),
                "type": (a.get("type", "text") or "text").lower(),
                "value": a.get("value", ""),
                "id": a.get("id", ""),
            }
            self.inputs_all.append(inp)
            if self._current_form is not None:
                self._current_form["inputs"].append(inp)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "title":
            self.in_title = False
        elif tag == "form":
            self._current_form = None

    def handle_data(self, data):
        if self.in_title:
            self.title += data.strip()


def now_str():
    return datetime.now(EGYPT_TZ).strftime("%H:%M:%S")


HTML_PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MOOSAMA-10 — لوحة التحكم</title>
<style>
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0a0c16; color: #e2e8f0; margin: 0; padding: 16px; min-height: 100vh; }
  .container { max-width: 520px; margin: 0 auto; }
  .topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
  .brand { font-weight: 800; font-size: 18px; letter-spacing: 1px; color: #fff; }
  .badge { background: #171a2d; border: 1px solid #2b2f4a; color: #a5b4fc; padding: 6px 14px; border-radius: 999px; font-size: 12px; display: flex; align-items: center; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #7c3aed; }
  .hero h1 { font-size: 24px; margin: 8px 0; color: #fff; }
  .hero p { font-size: 13px; color: #94a3b8; line-height: 1.6; margin: 0 0 18px; }
  .card { background: #121526; border: 1px solid #22263f; border-radius: 16px; padding: 18px; margin-bottom: 16px; }
  .card-title { font-weight: 700; font-size: 16px; margin-bottom: 4px; color: #fff; }
  .card-sub { font-size: 12px; color: #808ca3; margin-bottom: 16px; }
  .steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 18px; }
  .step-pill { background: #191d34; border: 1px solid #282d4a; border-radius: 10px; padding: 8px 4px; text-align: center; font-size: 12px; color: #94a3b8; }
  .step-pill.active { background: #26204d; border-color: #7c3aed; color: #fff; font-weight: 700; }
  .option-card { background: #161a2e; border: 1px solid #262b46; border-radius: 12px; padding: 16px; margin-bottom: 10px; cursor: pointer; transition: 0.2s; }
  .option-card.selected { border-color: #7c3aed; background: #1e1b3a; }
  .option-card h3 { margin: 0 0 4px; font-size: 15px; color: #fff; }
  .option-card span { font-size: 12px; color: #94a3b8; }
  input { width: 100%; background: #0d101d; border: 1px solid #282e4a; color: #fff; padding: 12px; border-radius: 10px; margin-bottom: 12px; font-size: 14px; outline: none; }
  input:focus { border-color: #7c3aed; }
  .btn { width: 100%; background: linear-gradient(90deg, #6366f1, #7c3aed); color: #fff; border: none; padding: 13px; border-radius: 12px; font-size: 14px; font-weight: 700; cursor: pointer; margin-top: 6px; }
  .btn:disabled { opacity: 0.6; cursor: not-allowed; }
  .btn-secondary { background: #1e2238; color: #cbd5e1; margin-top: 8px; }
  .step-panel { display: none; }
  .step-panel.active { display: block; }
  .progress-track { width: 100%; height: 6px; background: #1f243d; border-radius: 99px; overflow: hidden; margin: 12px 0; }
  .progress-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #6366f1, #a855f7); transition: width 0.4s; }
  .log-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .log-box { background: #090b14; border: 1px solid #1e2238; border-radius: 10px; padding: 12px; height: 220px; overflow-y: auto; font-family: monospace; font-size: 12px; color: #a5b4fc; line-height: 1.7; }
  .small-btn { background: #1e2238; border: 1px solid #2e3454; color: #cbd5e1; padding: 4px 10px; border-radius: 8px; font-size: 11px; cursor: pointer; }
  .url-text { font-size: 11px; color: #64748b; direction: ltr; text-align: left; word-break: break-all; }
</style>
</head>
<body>
<div class="container">
  <div class="topbar">
    <div class="brand">MOOSAMA-10</div>
    <div class="badge"><span class="dot"></span><span id="topBadge">جاهز للبدء</span></div>
  </div>

  <div class="hero">
    <div style="font-size:12px;color:#818cf8;">لوحة التحكم</div>
    <h1>شغّل الحل التلقائي وسيب الباقي عليه</h1>
    <p>يسجل الدخول عبر بوابة Sprix، يفتح النشاط التالي، يطابق السؤال من قاعدة الإجابات أو الذكاء الاصطناعي، ويكمل الدروس والاختبارات.</p>
  </div>

  <div class="card">
    <div class="card-title">بيانات الدخول والإعدادات</div>
    <div class="card-sub">تُستخدم داخل الجلسة فقط ولا تُحفظ على السيرفر.</div>

    <div class="steps">
      <div class="step-pill active" id="pill1">1 السنة</div>
      <div class="step-pill" id="pill2">2 النوع</div>
      <div class="step-pill" id="pill3">3 البيانات</div>
      <div class="step-pill" id="pill4">4 المادة</div>
    </div>

    <div class="step-panel active" id="step1">
      <div class="option-card selected" onclick="selectOpt('year','أولى ثانوي',this)">
        <h3>أولى ثانوي</h3><span>بنك إجابات ومنهج السنة الأولى</span>
      </div>
      <div class="option-card" onclick="selectOpt('year','تانية ثانوي',this)">
        <h3>تانية ثانوي</h3><span>بنك إجابات ومنهج السنة الثانية</span>
      </div>
      <button class="btn" onclick="goStep(2)">التالي: عام ولا لغات &lt;</button>
    </div>

    <div class="step-panel" id="step2">
      <div class="option-card selected" onclick="selectOpt('track','عام (عربي)',this)">
        <h3>عام (عربي)</h3><span>المنهج باللغة العربية</span>
      </div>
      <div class="option-card" onclick="selectOpt('track','لغات',this)">
        <h3>لغات (English)</h3><span>المنهج باللغة الإنجليزية</span>
      </div>
      <button class="btn" onclick="goStep(3)">التالي: إدخال البيانات &lt;</button>
      <button class="btn btn-secondary" onclick="goStep(1)">رجوع</button>
    </div>

    <div class="step-panel" id="step3">
      <input type="text" id="username" placeholder="كود الطالب / اسم المستخدم">
      <input type="password" id="password" placeholder="كلمة المرور">
      <button class="btn" onclick="goStep(4)">التالي: اختيار المادة &lt;</button>
      <button class="btn btn-secondary" onclick="goStep(2)">رجوع</button>
    </div>

    <div class="step-panel" id="step4">
      <div class="option-card selected" onclick="selectOpt('subject','البرمجة (Python / Java)',this)">
        <h3>البرمجة</h3><span>حل دروس وأنشطة البرمجة تلقائياً</span>
      </div>
      <div class="option-card" onclick="selectOpt('subject','الثقافة المالية',this)">
        <h3>الثقافة المالية</h3><span>حل دروس وأنشطة الثقافة المالية</span>
      </div>
      <button class="btn" id="startBtn" onclick="startBot()">ابدأ الحل التلقائي الآن</button>
      <button class="btn btn-secondary" onclick="goStep(3)">رجوع</button>
    </div>
  </div>

  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-size:11px;color:#94a3b8;">المرحلة الحالية</div>
        <div id="phaseText" style="font-weight:700;margin-top:4px;">مش هتبدأ أي جلسة لسه</div>
      </div>
      <div class="badge" id="phaseBadge">جاهز</div>
    </div>
    <div class="progress-track"><div class="progress-fill" id="progressBar"></div></div>
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <span id="actCount" style="font-size:12px;color:#94a3b8;">0 نشاط مفتوح</span>
      <span id="targetUrl" class="url-text">https://sprixportal.jp</span>
    </div>
  </div>

  <div class="card">
    <div class="log-header">
      <div>
        <div class="card-title" style="margin:0;">سجل التنفيذ المباشر</div>
        <div style="font-size:11px;color:#808ca3;">كل ما يفعله البوت خطوة بخطوة</div>
      </div>
      <div style="display:flex;align-items:center;gap:8px;">
        <label style="font-size:11px;color:#cbd5e1;"><input type="checkbox" id="autoScroll" checked style="width:auto;margin:0 4px;">تمرير تلقائي</label>
        <button class="small-btn" onclick="clearLogs()">مسح</button>
      </div>
    </div>
    <div class="log-box" id="logBox">في انتظار بدء الجلسة...</div>
  </div>
</div>

<script>
let formData = { year: 'أولى ثانوي', track: 'عام (عربي)', subject: 'البرمجة (Python / Java)' };
let logs = [];

function selectOpt(key, val, el) {
  formData[key] = val;
  el.parentElement.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function goStep(n) {
  document.querySelectorAll('.step-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.step-pill').forEach(p => p.classList.remove('active'));
  document.getElementById('step' + n).classList.add('active');
  document.getElementById('pill' + n).classList.add('active');
}

function renderLogs() {
  const box = document.getElementById('logBox');
  box.innerHTML = logs.length ? logs.map(l => `<div>${l}</div>`).join('') : 'في انتظار بدء الجلسة...';
  if (document.getElementById('autoScroll').checked) box.scrollTop = box.scrollHeight;
}

function addLocalLog(msg) {
  const t = new Date().toTimeString().split(' ')[0];
  logs.push(`[${t}] ${msg}`);
  renderLogs();
}

function clearLogs() {
  logs = [];
  renderLogs();
}

async function startBot() {
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value.trim();
  if (!username || !password) {
    alert('أدخل بيانات الدخول في الخطوة 3 أولاً');
    goStep(3);
    return;
  }

  const btn = document.getElementById('startBtn');
  btn.disabled = true;
  document.getElementById('topBadge').innerText = 'جاري التشغيل';
  document.getElementById('phaseBadge').innerText = 'يعمل';
  document.getElementById('phaseText').innerText = 'جاري الاتصال ببوابة Sprix وفحص الدخول...';
  document.getElementById('progressBar').style.width = '35%';
  addLocalLog(`بدء الجلسة | ${formData.year} | ${formData.track} | ${formData.subject}`);

  try {
    const res = await fetch('/api/start', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ ...formData, username, password })
    });
    const data = await res.json();
    if (data.logs) {
      data.logs.forEach(l => logs.push(l));
      renderLogs();
    }
    document.getElementById('phaseText').innerText = data.phase || 'اكتمل الفحص';
    document.getElementById('progressBar').style.width = (data.progress || 100) + '%';
  } catch (e) {
    addLocalLog('حدث خطأ في الاتصال بالسيرفر.');
    document.getElementById('phaseText').innerText = 'تعذر الاتصال بالسيرفر';
  } finally {
    btn.disabled = false;
    document.getElementById('topBadge').innerText = 'جاهز للبدء';
    document.getElementById('phaseBadge').innerText = 'جاهز';
  }
}
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_PAGE


@app.post("/api/start")
async def start_session(req: Request):
    body = await req.json()
    username = (body.get("username") or "").strip()
    password = (body.get("password") or "").strip()
    server_logs = []

    def log(msg: str):
        server_logs.append(f"[{now_str()}] {msg}")

    has_gemini = bool(os.environ.get("GEMINI_API_KEY", "").strip())
    log(f"حالة محرك Gemini AI: {'مفعل وجاهز' if has_gemini else 'غير مضاف في Environment Variables'}")
    log(f"تم استلام الحساب ({username[:3]}***) داخل الجلسة المؤقتة.")

    try:
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=20.0,
            headers=BROWSER_HEADERS,
        ) as client:
            log(f"جاري فتح البوابة: {PORTAL_URL}")
            resp = await client.get(PORTAL_URL)
            final_url = str(resp.url)
            log(f"الاستجابة: {resp.status_code} | الرابط النهائي: {final_url}")

            if resp.status_code == 403:
                log("تنبيه: البوابة رفضت الطلب (403) — يوجد حظر WAF أو حظر IP سحابي.")
                return JSONResponse({
                    "ok": False,
                    "phase": "البوابة رفضت الاتصال المباشر (403)",
                    "progress": 50,
                    "logs": server_logs,
                })

            html_text = resp.text
            inspector = PageInspector()
            inspector.feed(html_text)

            if inspector.title:
                log(f"عنوان الصفحة: {inspector.title}")

            # البحث عن نموذج تسجيل دخول يحتوي على خانة كلمة مرور
            login_form = None
            for f in inspector.forms:
                if any(i["type"] == "password" for i in f["inputs"]):
                    login_form = f
                    break

            if not login_form:
                is_spa = any(
                    marker in html_text
                    for marker in ('id="root"', 'id="app"', "__NEXT_DATA__", "__NUXT__", "vite", "chunk")
                )
                input_names = [i["name"] or i["id"] for i in inspector.inputs_all if i["name"] or i["id"]]
                if is_spa:
                    log("تم فتح الصفحة بنجاح (200)، لكنها صفحة JavaScript (SPA) تحمل واجهة الدخول ديناميكياً.")
                else:
                    log(f"لم يتم العثور على نموذج دخول مباشر. الحقول الموجودة: {input_names[:8]}")
                return JSONResponse({
                    "ok": True,
                    "phase": "تم فتح البوابة بنجاح — بانتظار مسار API الدخول",
                    "progress": 70,
                    "logs": server_logs,
                })

            # تجهيز بيانات الدخول من النموذج المكتشف
            payload = {}
            user_field = None
            pass_field = None
            for inp in login_form["inputs"]:
                name = inp["name"]
                if not name:
                    continue
                t = inp["type"]
                if t == "hidden":
                    payload[name] = inp["value"]
                elif t == "password" and not pass_field:
                    pass_field = name
                    payload[name] = password
                elif t in ("text", "email", "tel") and not user_field:
                    user_field = name
                    payload[name] = username

            action_url = urljoin(final_url, login_form["action"]) if login_form["action"] else final_url
            log(f"تم اكتشاف نموذج الدخول! الحقول: user={user_field}, pass={pass_field}")
            log(f"جاري إرسال طلب تسجيل الدخول إلى: {action_url}")

            parsed = urlparse(final_url)
            post_headers = {
                "Referer": final_url,
                "Origin": f"{parsed.scheme}://{parsed.netloc}",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            login_resp = await client.post(action_url, data=payload, headers=post_headers)
            after_url = str(login_resp.url)
            cookie_names = list(client.cookies.keys())

            log(f"نتيجة تسجيل الدخول: {login_resp.status_code} | الرابط بعد الدخول: {after_url}")
            log(f"عدد الكوكيز المستلمة: {len(cookie_names)} ({', '.join(cookie_names[:5])})")

            if after_url != final_url and login_resp.status_code == 200:
                log("تم تسجيل الدخول والتحويل بنجاح! جاهزون الآن لربط خطوة قراءة وحل الأسئلة.")
                phase = "تم تسجيل الدخول في Sprix بنجاح"
                progress = 100
            else:
                log("تم إرسال الطلب، لكن الرابط لم يتغير (قد تحتاج البوابة تحققاً إضافياً أو البيانات غير مطابقة).")
                phase = "تم إرسال محاولة الدخول — راجع السجل"
                progress = 85

            return JSONResponse({
                "ok": True,
                "phase": phase,
                "progress": progress,
                "logs": server_logs,
            })

    except Exception as e:
        log(f"خطأ أثناء الاتصال: {str(e)}")
        return JSONResponse({
            "ok": False,
            "phase": "حدث خطأ أثناء الاتصال بالبوابة",
            "progress": 40,
            "logs": server_logs,
        })
