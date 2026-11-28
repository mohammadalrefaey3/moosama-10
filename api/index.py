import base64
import json
import os
import re
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from google import genai
from google.genai import types

app = FastAPI()

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>MOOSAMA-10 — لوحة التحكم</title>
<style>
  * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
  body { background: #0a0c16; color: #e2e8f0; margin: 0; padding: 16px; min-height: 100vh; }
  .container { max-width: 520px; margin: 0 auto; }
  .topbar { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
  .brand { font-weight: 800; font-size: 18px; letter-spacing: 1px; color: #fff; }
  .badge { background: #171a2d; border: 1px solid #2b2f4a; color: #a5b4fc; padding: 6px 12px; border-radius: 999px; font-size: 12px; display: flex; align-items: center; gap: 6px; }
  .dot { width: 8px; height: 8px; border-radius: 50%; background: #7c3aed; }
  .dot.ok { background: #22c55e; }
  .dot.err { background: #ef4444; }
  .hero h1 { font-size: 22px; margin: 6px 0; color: #fff; }
  .hero p { font-size: 13px; color: #94a3b8; line-height: 1.6; margin: 0 0 16px; }
  .card { background: #121526; border: 1px solid #22263f; border-radius: 16px; padding: 18px; margin-bottom: 16px; }
  .card-title { font-weight: 700; font-size: 15px; margin-bottom: 4px; color: #fff; }
  .card-sub { font-size: 12px; color: #808ca3; margin-bottom: 14px; }
  .row { display: flex; gap: 8px; align-items: center; }
  .steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 16px; }
  .step-pill { background: #191d34; border: 1px solid #282d4a; border-radius: 10px; padding: 8px 4px; text-align: center; font-size: 12px; color: #94a3b8; }
  .step-pill.active { background: #26204d; border-color: #7c3aed; color: #fff; font-weight: 700; }
  .option-card { background: #161a2e; border: 1px solid #262b46; border-radius: 12px; padding: 14px; margin-bottom: 10px; cursor: pointer; transition: 0.2s; }
  .option-card.selected { border-color: #7c3aed; background: #1e1b3a; }
  .option-card h3 { margin: 0 0 4px; font-size: 15px; color: #fff; display: flex; align-items: center; justify-content: space-between; }
  .option-card span { font-size: 12px; color: #94a3b8; }
  .lang-tag { font-size: 11px; padding: 2px 8px; border-radius: 999px; background: #26204d; color: #c4b5fd; font-weight: 700; }
  input { width: 100%; background: #0d101d; border: 1px solid #282e4a; color: #fff; padding: 11px 12px; border-radius: 10px; margin-bottom: 10px; font-size: 14px; outline: none; }
  input:focus { border-color: #7c3aed; }
  .ltr { direction: ltr; text-align: left; }
  .btn { width: 100%; background: linear-gradient(90deg, #6366f1, #7c3aed); color: #fff; border: none; padding: 12px; border-radius: 12px; font-size: 14px; font-weight: 700; cursor: pointer; margin-top: 6px; }
  .btn:disabled { opacity: 0.55; cursor: not-allowed; }
  .btn-secondary { background: #1e2238; color: #cbd5e1; margin-top: 8px; }
  .btn-danger { background: #991b1b; color: #fff; margin-top: 8px; display: none; }
  .btn-inline { width: auto; white-space: nowrap; margin: 0 0 10px; padding: 11px 14px; }
  .step-panel { display: none; }
  .step-panel.active { display: block; }
  .progress-track { width: 100%; height: 6px; background: #1f243d; border-radius: 99px; overflow: hidden; margin: 12px 0; }
  .progress-fill { height: 100%; width: 0%; background: linear-gradient(90deg, #6366f1, #a855f7); transition: width 0.4s; }
  .log-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .log-box { background: #090b14; border: 1px solid #1e2238; border-radius: 10px; padding: 12px; height: 240px; overflow-y: auto; font-family: monospace; font-size: 12px; color: #a5b4fc; line-height: 1.7; }
  .small-btn { background: #1e2238; border: 1px solid #2e3454; color: #cbd5e1; padding: 4px 10px; border-radius: 8px; font-size: 11px; cursor: pointer; }
  .url-text { font-size: 11px; color: #64748b; direction: ltr; text-align: left; word-break: break-all; }
  .bridge-status { font-size: 12px; margin-top: -2px; color: #94a3b8; }
</style>
</head>
<body>
<div class="container">
  <div class="topbar">
    <div class="brand">MOOSAMA-10</div>
    <div class="badge"><span class="dot" id="topDot"></span><span id="topBadge">جاهز للبدء</span></div>
  </div>

  <div class="hero">
    <div style="font-size:12px;color:#818cf8;">لوحة التحكم السحابية</div>
    <h1>شغّل الحل التلقائي وسيب الباقي عليه</h1>
    <p>متصل بمحرك Gemini AI على Vercel وبمتصفح Playwright الحقيقي على Termux لفتح الدروس وحل أسئلة وأكواد Python وJava والثقافة المالية تلقائياً.</p>
  </div>

  <div class="card">
    <div class="card-title">ربط جسر Termux (Playwright)</div>
    <div class="card-sub">الصق رابط Cloudflare Tunnel الظاهر في Termux ثم اضغط فحص.</div>
    <div class="row">
      <input type="url" id="bridgeUrl" class="ltr" placeholder="https://xxxx.trycloudflare.com">
      <button class="btn btn-inline" onclick="checkBridge()">فحص</button>
    </div>
    <div class="bridge-status" id="bridgeStatus">لم يتم فحص الاتصال بعد.</div>
  </div>

  <div class="card">
    <div class="card-title">بيانات الدخول والإعدادات</div>
    <div class="card-sub">تُرسل مباشرة لجسر المتصفح الخاص بك ولا تُحفظ على أي سيرفر.</div>

    <div class="steps">
      <div class="step-pill active" id="pill1">1 السنة</div>
      <div class="step-pill" id="pill2">2 النوع</div>
      <div class="step-pill" id="pill3">3 البيانات</div>
      <div class="step-pill" id="pill4">4 المادة</div>
    </div>

    <div class="step-panel active" id="step1">
      <div class="option-card selected" onclick="selectOpt('year','أولى ثانوي',this)">
        <h3>أولى ثانوي</h3><span>منهج السنة الأولى</span>
      </div>
      <div class="option-card" onclick="selectOpt('year','تانية ثانوي',this)">
        <h3>تانية ثانوي</h3><span>منهج السنة الثانية</span>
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
      <div class="option-card selected" onclick="selectSubject('البرمجة — بايثون','python',this)">
        <h3><span>البرمجة (بايثون)</span><span class="lang-tag">Python</span></h3>
        <span>فتح QUREO وحل دروس وأكواد Python تلقائياً</span>
      </div>
      <div class="option-card" onclick="selectSubject('البرمجة — جافا','java',this)">
        <h3><span>البرمجة (جافا)</span><span class="lang-tag">Java</span></h3>
        <span>فتح QUREO وحل دروس وأكواد Java تلقائياً</span>
      </div>
      <div class="option-card" onclick="selectSubject('الثقافة المالية','finance',this)">
        <h3><span>الثقافة المالية</span><span class="lang-tag">مالية</span></h3>
        <span>فتح Learning Square وحل الثقافة المالية تلقائياً</span>
      </div>
      <button class="btn" id="startBtn" onclick="startBot()">ابدأ الحل التلقائي الآن</button>
      <button class="btn btn-danger" id="stopBtn" onclick="stopBot()">إيقاف الجلسة الآن</button>
      <button class="btn btn-secondary" onclick="goStep(3)">رجوع</button>
    </div>
  </div>

  <div class="card">
    <div style="display:flex;justify-content:space-between;align-items:center;">
      <div>
        <div style="font-size:11px;color:#94a3b8;">المرحلة الحالية</div>
        <div id="phaseText" style="font-weight:700;margin-top:4px;">في انتظار بدء الجلسة</div>
      </div>
      <div class="badge" id="phaseBadge">جاهز</div>
    </div>
    <div class="progress-track"><div class="progress-fill" id="progressBar"></div></div>
    <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
      <span id="actCount" style="font-size:12px;color:#94a3b8;">0 خطوة منفذة</span>
      <span id="targetUrl" class="url-text">https://me-portal.qureo.education/</span>
    </div>
  </div>

  <div class="card">
    <div class="log-header">
      <div>
        <div class="card-title" style="margin:0;">سجل التنفيذ المباشر</div>
        <div style="font-size:11px;color:#808ca3;">بث حي لكل خطوة ينفذها المتصفح</div>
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
let formData = {
  year: 'أولى ثانوي',
  track: 'عام (عربي)',
  subject: 'البرمجة — بايثون',
  language: 'python'
};
let pollTimer = null;

window.onload = () => {
  const saved = localStorage.getItem('moosama_bridge_url');
  if (saved) {
    document.getElementById('bridgeUrl').value = saved;
    checkBridge();
  }
};

function cleanBridgeUrl() {
  const raw = document.getElementById('bridgeUrl').value.trim().replace(/\/+$/, '');
  if (raw) localStorage.setItem('moosama_bridge_url', raw);
  return raw;
}

function selectOpt(key, val, el) {
  formData[key] = val;
  el.parentElement.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
}

function selectSubject(subjectVal, langVal, el) {
  formData.subject = subjectVal;
  formData.language = langVal;
  el.parentElement.querySelectorAll('.option-card').forEach(c => c.classList.remove('selected'));
  el.classList.add('selected');
  document.getElementById('targetUrl').innerText =
    langVal === 'finance' ? 'https://egy.app.spx-learning-square.com/login' : 'https://me-portal.qureo.education/';
}

function goStep(n) {
  document.querySelectorAll('.step-panel').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.step-pill').forEach(p => p.classList.remove('active'));
  document.getElementById('step' + n).classList.add('active');
  document.getElementById('pill' + n).classList.add('active');
}

function setLogs(lines) {
  const box = document.getElementById('logBox');
  box.innerHTML = lines && lines.length ? lines.map(l => `<div>${l}</div>`).join('') : 'في انتظار بدء الجلسة...';
  if (document.getElementById('autoScroll').checked) box.scrollTop = box.scrollHeight;
}

function clearLogs() {
  setLogs([]);
}

async function checkBridge() {
  const url = cleanBridgeUrl();
  const st = document.getElementById('bridgeStatus');
  const dot = document.getElementById('topDot');
  if (!url) {
    st.innerText = 'الصق رابط trycloudflare.com أولاً.';
    return false;
  }
  st.innerText = 'جاري فحص الاتصال بالجسر...';
  try {
    const res = await fetch(url + '/health');
    const data = await res.json();
    if (data.ok) {
      st.style.color = '#4ade80';
      st.innerText = 'متصل بجسر Termux بنجاح — جاهز للتشغيل!';
      dot.className = 'dot ok';
      return true;
    }
  } catch (e) {}
  st.style.color = '#f87171';
  st.innerText = 'تعذر الاتصال بالجسر — تأكد أن bridge.py وcloudflared يعملان في Termux.';
  dot.className = 'dot err';
  return false;
}

async function pollStatus() {
  const url = cleanBridgeUrl();
  if (!url) return;
  try {
    const res = await fetch(url + '/status');
    const data = await res.json();
    document.getElementById('phaseText').innerText = data.phase || '';
    document.getElementById('progressBar').style.width = (data.progress || 0) + '%';
    document.getElementById('actCount').innerText = (data.steps_done || 0) + ' خطوة منفذة';
    if (data.current_url) document.getElementById('targetUrl').innerText = data.current_url;
    setLogs(data.logs || []);

    if (!data.running) {
      clearInterval(pollTimer);
      pollTimer = null;
      document.getElementById('startBtn').disabled = false;
      document.getElementById('stopBtn').style.display = 'none';
      document.getElementById('topBadge').innerText = 'جاهز للبدء';
      document.getElementById('phaseBadge').innerText = 'انتهى';
    }
  } catch (e) {}
}

async function startBot() {
  const url = cleanBridgeUrl();
  if (!url) {
    alert('الصق رابط جسر Termux (trycloudflare.com) في الأعلى أولاً');
    return;
  }
  const username = document.getElementById('username').value.trim();
  const password = document.getElementById('password').value.trim();
  if (!username || !password) {
    alert('أدخل بيانات الدخول في الخطوة 3 أولاً');
    goStep(3);
    return;
  }

  document.getElementById('startBtn').disabled = true;
  document.getElementById('stopBtn').style.display = 'block';
  document.getElementById('topBadge').innerText = 'جاري التشغيل';
  document.getElementById('phaseBadge').innerText = 'يعمل';
  document.getElementById('phaseText').innerText = 'جاري تشغيل متصفح Playwright على Termux...';

  try {
    const res = await fetch(url + '/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        ...formData,
        username,
        password,
        solver_api: window.location.origin + '/api/solve'
      })
    });
    const data = await res.json();
    if (!data.ok) {
      alert(data.message || 'تعذر بدء الجلسة');
      document.getElementById('startBtn').disabled = false;
      document.getElementById('stopBtn').style.display = 'none';
      return;
    }
    if (pollTimer) clearInterval(pollTimer);
    pollTimer = setInterval(pollStatus, 2000);
    pollStatus();
  } catch (e) {
    alert('فشل الاتصال بجسر Termux. تأكد من صحة رابط trycloudflare.com وأنه ما زال مفتوحاً.');
    document.getElementById('startBtn').disabled = false;
    document.getElementById('stopBtn').style.display = 'none';
    document.getElementById('topBadge').innerText = 'جاهز للبدء';
    document.getElementById('phaseBadge').innerText = 'جاهز';
  }
}

async function stopBot() {
  const url = cleanBridgeUrl();
  if (!url) return;
  try {
    await fetch(url + '/stop', { method: 'POST' });
    pollStatus();
  } catch (e) {}
}
</script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def home():
    return HTML_PAGE


@app.post("/api/solve")
async def solve_screen(req: Request):
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return JSONResponse({"error": "GEMINI_API_KEY غير موجود في Vercel"}, status_code=500)

    body = await req.json()
    image_b64 = body.get("image_b64", "")
    page_text = (body.get("page_text") or "")[:3500]
    url = body.get("url", "")
    subject = body.get("subject", "")
    language = body.get("language", "python")
    year = body.get("year", "")
    track = body.get("track", "")

    prompt = f"""أنت مساعد أتمتة ذكي لمنصات التعليم (QUREO للبرمجة وLearning Square للثقافة المالية).
بيانات الطالب المختارة:
- السنة: {year} | النوع: {track}
- المادة المطلوبة: {subject} | لغة البرمجة المطلوبة: {language}
- الرابط الحالي: {url}

النص المستخرج من الصفحة:
{page_text}

حلل لقطة الشاشة المرفقة (أبعادها موحدة من 0 إلى 1000 على المحورين X و Y حيث 0,0 أعلى اليسار و 1000,1000 أسفل اليمين)، ثم اختر الإجراء الوحيد الصحيح التالي للتقدم وحل الدرس أو السؤال:
- إذا كان هناك اختيار كورس أو لغة، اختر ما يطابق ({subject} / {language}).
- إذا كان هناك درس مفتوح أو زر "التالي / Next / ابدأ / Start / متابعة / تحقق / Run / Check"، اضغط عليه.
- إذا كان هناك سؤال اختيار من متعدد، اختر الإجابة الصحيحة بدقة.
- إذا كان هناك محرر كود يطلب كتابة كود {language}، استخدم action="type_code" واكتب الكود الصحيح والكامل فقط في code_or_text، وضع إحداثيات محرر الكود في x_norm, y_norm.
- إذا انتهت كل الأنشطة أو ظهر خطأ تسجيل دخول (كلمة مرور خاطئة)، استخدم action="done".

أرجع JSON فقط بهذا الشكل الصارم بدون أي كلام إضافي:
{{
  "thought": "وصف قصير بالعربي لما وجدته وما ستفعله الآن",
  "action": "click" | "type_code" | "type_input" | "scroll" | "wait" | "done",
  "target_text": "النص الظاهر على الزر أو الاختيار المراد الضغط عليه إن وجد، وإلا فارغ",
  "x_norm": 500,
  "y_norm": 500,
  "code_or_text": "الكود أو النص المطلوب كتابته عند type_code أو type_input فقط",
  "submit_text": "نص زر الإرسال/التشغيل بعد الكتابة إن وجد مثل Run أو تحقق أو إرسال، وإلا فارغ"
}}"""

    try:
        client = genai.Client(api_key=api_key)
        contents = [prompt]
        if image_b64:
            img_bytes = base64.b64decode(image_b64)
            contents.append(types.Part.from_bytes(data=img_bytes, mime_type="image/jpeg"))

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        raw = (response.text or "").strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.S)
        decision = json.loads(raw)
        return JSONResponse({"ok": True, "decision": decision})
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=500)
