import asyncio
import os
from datetime import datetime
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
import uvicorn
from playwright.async_api import async_playwright

app = FastAPI()

state = {
    "running": False,
    "status_badge": "جاهز للبدء",
    "phase": "مش هتبدأ أي جلسة لسه",
    "progress": 0,
    "activities": 0,
    "target_url": "https://egy.app.spx-learning-square.com/",
    "logs": [],
    "stop_requested": False,
}

def add_log(msg: str):
    now = datetime.now().strftime("%H:%M:%S")
    state["logs"].append(f"[{now}] {msg}")
    if len(state["logs"]) > 200:
        state["logs"] = state["logs"][-200:]

async def run_automation(year: str, track: str, username: str, password: str, subject: str):
    state["running"] = True
    state["stop_requested"] = False
    state["status_badge"] = "جاري التشغيل"
    state["phase"] = "جاري فتح المتصفح والاتصال بالمنصة..."
    state["progress"] = 10
    state["activities"] = 0
    add_log(f"بدء الجلسة | السنة: {year} | النوع: {track} | المادة: {subject}")

    try:
        async with async_playwright() as p:
            add_log("تشغيل متصفح Chromium السحابي...")
            browser = await p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                    "--single-process",
                    "--no-zygote",
                ],
            )
            context = await browser.new_context()
            page = await context.new_page()

            state["phase"] = "جاري فتح منصة Sprix..."
            state["progress"] = 25
            add_log(f"الانتقال إلى {state['target_url']}")
            await page.goto(state["target_url"], timeout=60000)
            add_log("تم تحميل صفحة تسجيل الدخول بنجاح.")

            state["phase"] = "جاري محاولة تسجيل الدخول ببيانات الجلسة..."
            state["progress"] = 45
            add_log(f"تم استلام حساب الطالب ({username[:3]}***) داخل الجلسة المؤقتة فقط.")
            await asyncio.sleep(2)

            if state["stop_requested"]:
                add_log("تم إيقاف الجلسة بناءً على طلب المستخدم.")
            else:
                state["phase"] = "متصل بالمنصة وجاهز لربط محرك الحل"
                state["progress"] = 100
                add_log("الموقع السحابي والمتصفح يعملان بنجاح!")

            await browser.close()
    except Exception as e:
        state["phase"] = "حدث خطأ أثناء التشغيل"
        add_log(f"خطأ: {str(e)}")
    finally:
        state["running"] = False
        state["status_badge"] = "جاهز للبدء"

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
  .btn-secondary { background: #1e2238; color: #cbd5e1; margin-top: 8px; }
  .btn-danger { background: #dc2626; }
  .step-panel { display: none; }
  .step-panel.active { display: block; }
  .progress-track { width: 100%; height: 6px; background: #1f243d; border-radius: 99px; overflow: hidden; margin: 12px 0; }
  .progress-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #6366f1, #a855f7); transition: width 0.4s; }
  .log-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .log-box { background: #090b14; border: 1px solid #1e2238; border-radius: 10px; padding: 12px; height: 180px; overflow-y: auto; font-family: monospace; font-size: 12px; color: #a5b4fc; line-height: 1.6; }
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
    <p>يسجل الدخول، يفتح النشاط التالي، يطابق السؤال من قاعدة الإجابات أو الذكاء الاصطناعي، ويكمل الدروس والاختبارات.</p>
  </div>

  <div class="card">
    <div class="card-title">بيانات الدخول والإعدادات</div>
    <div class="card-sub">تُستخدم داخل جلسة المتصفح فقط ولا تُحفظ على القرص.</div>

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
      <button class="btn btn-danger" id="stopBtn" style="display:none;" onclick="stopBot()">إيقاف الجلسة</button>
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
      <span id="targetUrl" class="url-text">https://egy.app.spx-learning-square.com/</span>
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

async function startBot() {
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value.trim();
  if (!username || !password) { alert('أدخل بيانات الدخول في الخطوة 3 أولاً'); goStep(3); return; }
  await fetch('/api/start', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({ ...formData, username, password })
  });
}

async function stopBot() { await fetch('/api/stop', { method: 'POST' }); }
async function clearLogs() { await fetch('/api/clear', { method: 'POST' }); }

setInterval(async () => {
  try {
    const res = await fetch('/api/status');
    const data = await res.json();
    document.getElementById('topBadge').innerText = data.status_badge;
    document.getElementById('phaseBadge').innerText = data.running ? 'يعمل' : 'جاهز';
    document.getElementById('phaseText').innerText = data.phase;
    document.getElementById('progressBar').style.width = data.progress + '%';
    document.getElementById('actCount').innerText = data.activities + ' نشاط مفتوح';
    document.getElementById('startBtn').style.display = data.running ? 'none' : 'block';
    document.getElementById('stopBtn').style.display = data.running ? 'block' : 'none';
    const box = document.getElementById('logBox');
    box.innerHTML = data.logs.length ? data.logs.map(l => `<div>${l}</div>`).join('') : 'في انتظار بدء الجلسة...';
    if (document.getElementById('autoScroll').checked) box.scrollTop = box.scrollHeight;
  } catch (e) {}
}, 1000);
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_PAGE

@app.post("/api/start")
async def start_session(req: Request):
    if state["running"]:
        return JSONResponse({"ok": False, "msg": "الجلسة تعمل بالفعل"})
    body = await req.json()
    asyncio.create_task(run_automation(
        body.get("year", ""), body.get("track", ""),
        body.get("username", ""), body.get("password", ""),
        body.get("subject", "")
    ))
    return JSONResponse({"ok": True})

@app.post("/api/stop")
async def stop_session():
    state["stop_requested"] = True
    return JSONResponse({"ok": True})

@app.post("/api/clear")
async def clear_logs():
    state["logs"] = []
    return JSONResponse({"ok": True})

@app.get("/api/status")
async def get_status():
    return JSONResponse(state)

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 10000))
    uvicorn.run(app, host="0.0.0.0", port=port)
