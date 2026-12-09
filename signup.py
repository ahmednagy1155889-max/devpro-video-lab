import json, os, re, sys, urllib.request
from playwright.sync_api import sync_playwright

TOK = os.environ["BOT_TOKEN"]; SITE = os.environ["SITE"].lower().strip()
NAME = os.environ["NAME"]; EMAIL = os.environ["EMAIL"]; CHAT = os.environ["CHAT_ID"]
PWT = re.sub(r"[^a-f0-9]", "", os.environ["PW_TOKEN"])
BLOCK = re.compile(r"(^|\.)(facebook|fb|instagram|meta|whatsapp|threads)\.(com|net|me|org)$", re.I)
ORIGIN = "https://wa-assistant.ahmednagy1155889.workers.dev"

def tg(method, data, files=None):
    url = f"https://api.telegram.org/bot{TOK}/{method}"
    if files:
        b = "pwb0und"; body = b""
        for k, v in data.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        for k, (fn, blob, mime) in files.items():
            body += f'--{b}\r\nContent-Disposition: form-data; name="{k}"; filename="{fn}"\r\nContent-Type: {mime}\r\n\r\n'.encode() + blob + b"\r\n"
        body += f"--{b}--\r\n".encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    else:
        req = urllib.request.Request(url, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=60).read()
    except Exception:
        pass

def say(t): tg("sendMessage", {"chat_id": CHAT, "text": t})
def shot(page, cap):
    tg("sendPhoto", {"chat_id": CHAT, "caption": cap}, {"photo": ("s.png", page.screenshot(), "image/png")})

if BLOCK.search(SITE) or not re.match(r"^[a-z0-9.\-]+\.[a-z]{2,}$", SITE):
    say("⚠️ الموقع ده مش مسموح بالتسجيل التلقائي فيه."); sys.exit(0)

try:
    req = urllib.request.Request(f"{ORIGIN}/pw/{PWT}", data=b"{}", method="POST", headers={"content-type": "application/json", "User-Agent": "Mozilla/5.0"})
    PW = json.loads(urllib.request.urlopen(req, timeout=30).read()).get("password", "")
except Exception:
    PW = ""
if not PW:
    say("⚠️ مقدرتش أجيب الباسورد المؤقت. اتبع الخطوات اليدوية اللي اتبعتتلك."); sys.exit(0)
print("::add-mask::" + PW)

CAPTCHA = re.compile(r"captcha|recaptcha|hcaptcha|turnstile|verify you are human|are you a robot", re.I)
try:
    with sync_playwright() as p:
        br = p.chromium.launch()
        page = br.new_page(viewport={"width": 1100, "height": 900})
        entry = None
        for path in ["/signup", "/sign-up", "/register", "/join", "/users/sign_up", "/"]:
            try:
                r = page.goto(f"https://{SITE}{path}", timeout=30000, wait_until="domcontentloaded")
                if r and r.status < 400 and page.locator("input[type=password]").count():
                    entry = path; break
            except Exception:
                continue
        page.wait_for_timeout(1500)
        if not entry:
            shot(page, "🧭 مقدرتش ألاقي فورم التسجيل تلقائيًا. افتح الموقع بنفسك واتبع الخطوات اليدوية (الباسورد في اللينك الآمن).")
            br.close(); sys.exit(0)
        if CAPTCHA.search(page.content()):
            shot(page, "🧩 الموقع طالب اختبار تحقق (CAPTCHA). ده لازم تحله بنفسك، مفيش تجاوز. كمّل يدويًا بالخطوات والباسورد اللي في اللينك الآمن.")
            br.close(); sys.exit(0)
        em = page.locator("input[type=email], input[name*=email i], input[id*=email i]").first
        if em.count(): em.fill(EMAIL)
        nm = page.locator("input[name*=name i]:not([name*=user i]):not([type=hidden]), input[autocomplete=name]").first
        if nm.count(): nm.fill(NAME)
        un = page.locator("input[name*=user i], input[id*=user i]").first
        if un.count() and not un.input_value(): un.fill(re.sub(r"[^a-z0-9]", "", EMAIL.split("@")[0].lower())[:20] or "devproclient")
        for i in range(page.locator("input[type=password]").count()):
            page.locator("input[type=password]").nth(i).fill(PW)
        for cb in page.locator("input[type=checkbox]").all()[:3]:
            try: cb.check(timeout=1000)
            except Exception: pass
        shot(page, "📝 ملأت الفورم (الباسورد مخفي). هضغط تسجيل دلوقتي.")
        btn = page.locator("button[type=submit], input[type=submit], button:has-text('Sign up'), button:has-text('Create'), button:has-text('Register'), button:has-text('Continue')").first
        if btn.count(): btn.click(timeout=5000)
        page.wait_for_timeout(5000)
        if CAPTCHA.search(page.content()):
            shot(page, "🧩 ظهر اختبار تحقق بعد الإرسال. لازم تحله أنت بنفسك. كمّل من الموقع.")
        else:
            shot(page, "📬 اتبعت الطلب. افتح إيميلك ودوس على لينك التفعيل بنفسك (لو ظهرت أخطاء في الصورة كمّل يدويًا). بعدها قولي «خلصت».")
        br.close()
except Exception:
    say("⚠️ التسجيل التلقائي مكملش. اتبع الخطوات اليدوية اللي اتبعتتلك.")
