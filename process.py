import json, os, re, subprocess, sys, urllib.request

TOK = os.environ["BOT_TOKEN"]; FILE_ID = os.environ["FILE_ID"]; OP = os.environ["OP"]
CHAT_ID = os.environ["CHAT_ID"]; JOB = os.environ.get("JOB", "")
try:
    P = json.loads(os.environ.get("PARAMS") or "{}")
except Exception:
    P = {}

def num(v, lo, hi, default):
    try:
        f = float(v)
    except Exception:
        return default
    return max(lo, min(hi, f))

def api(method, data=None, files=None):
    url = f"https://api.telegram.org/bot{TOK}/{method}"
    if files:
        boundary = "ffx9bound"
        body = b""
        for k, v in (data or {}).items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
        for name, (fname, blob, mime) in files.items():
            body += f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"{fname}\"\r\nContent-Type: {mime}\r\n\r\n".encode() + blob + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        req = urllib.request.Request(url, data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    else:
        req = urllib.request.Request(url, data=json.dumps(data or {}).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())

def say(text):
    try: api("sendMessage", {"chat_id": CHAT_ID, "text": text})
    except Exception: pass

def run(argv):
    subprocess.run(argv, check=True, timeout=480)

try:
    fr = api("getFile", {"file_id": FILE_ID})
    fpath = fr["result"]["file_path"]
    with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOK}/{fpath}", timeout=240) as r:
        open("in.mp4", "wb").write(r.read())

    if OP == "trim":
        st = num(P.get("start"), 0, 36000, 0); dur = num(P.get("dur"), 1, 600, 30)
        run(["ffmpeg", "-y", "-ss", str(st), "-i", "in.mp4", "-t", str(dur), "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "aac", "out.mp4"])
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
    elif OP == "compress":
        scale = int(num(P.get("scale"), 144, 1080, 720)); crf = int(num(P.get("crf"), 20, 40, 30))
        run(["ffmpeg", "-y", "-i", "in.mp4", "-vf", f"scale=-2:{scale}", "-c:v", "libx264", "-preset", "veryfast", "-crf", str(crf), "-c:a", "aac", "-b:a", "96k", "out.mp4"])
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
    elif OP == "audio":
        run(["ffmpeg", "-y", "-i", "in.mp4", "-vn", "-c:a", "libmp3lame", "-b:a", "128k", "out.mp3"])
        kind, fname, mime = "sendAudio", "audio.mp3", "audio/mpeg"
    elif OP == "mute":
        run(["ffmpeg", "-y", "-i", "in.mp4", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "out.mp4"])
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
    elif OP == "gif":
        st = num(P.get("start"), 0, 36000, 0); dur = num(P.get("dur"), 1, 10, 5)
        run(["ffmpeg", "-y", "-ss", str(st), "-i", "in.mp4", "-t", str(dur), "-vf", "fps=12,scale=480:-2:flags=lanczos", "-loop", "0", "out.gif"])
        kind, fname, mime = "sendAnimation", "animation.gif", "image/gif"
    elif OP == "speed":
        f = num(P.get("factor"), 0.25, 4, 2)
        run(["ffmpeg", "-y", "-i", "in.mp4", "-filter_complex", f"[0:v]setpts={1/f:.4f}*PTS[v];[0:a]atempo={max(0.5,min(2,f)):.3f}[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "out.mp4"])
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
    elif OP == "watermark":
        txt = re.sub(r"[:'\\\\%\\[\\];\\n\\r]", " ", str(P.get("text", "")))[:60].strip() or "DevPro"
        pos = str(P.get("pos", "br"))
        xy = {"tl": "24:24", "tr": "w-text_w-24:24", "bl": "24:h-text_h-24", "br": "w-text_w-24:h-text_h-24"}.get(pos, "w-text_w-24:h-text_h-24")
        font = "Cairo.ttf" if os.path.exists("Cairo.ttf") else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        run(["ffmpeg", "-y", "-i", "in.mp4", "-vf", f"drawtext=fontfile={font}:text='{txt}':fontsize=42:fontcolor=white:borderw=3:bordercolor=black@0.7:x={xy.split(':')[0]}:y={xy.split(':')[1]}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", "out.mp4"])
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
    else:
        say("\u26a0\ufe0f \u0639\u0645\u0644\u064a\u0629 \u063a\u064a\u0631 \u0645\u0639\u0631\u0648\u0641\u0629.")
        sys.exit(1)

    with open({"sendVideo": "out.mp4", "sendAudio": "out.mp3", "sendAnimation": "out.gif"}[kind], "rb") as f:
        blob = f.read()
    key = {"sendVideo": "video", "sendAudio": "audio", "sendAnimation": "animation"}[kind]
    res = api(kind, {"chat_id": CHAT_ID, "caption": "\u2705 \u062c\u0627\u0647\u0632! \u0627\u0644\u0645\u0648\u0646\u062a\u0627\u062c \u062a\u0645 \u0628\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a \ud83c\udfac"}, {key: (fname, blob, mime)})
    if not res.get("ok"):
        res2 = api("sendDocument", {"chat_id": CHAT_ID, "caption": "\u2705 \u062c\u0627\u0647\u0632!"}, {"document": (fname, blob, mime)})
        if not res2.get("ok"):
            say("\u26a0\ufe0f \u0627\u0644\u0646\u062a\u064a\u062c\u0629 \u0623\u0643\u0628\u0631 \u0645\u0646 \u062d\u062f \u062a\u064a\u0644\u064a\u062c\u0631\u0627\u0645 (50 \u0645\u064a\u062c\u0627). \u062c\u0631\u0628 \u0625\u0639\u0627\u062f\u0629 \u0627\u0644\u0636\u063a\u0637 \u0628\u0645\u0642\u0627\u0633 \u0623\u0635\u063a\u0631.")
except Exception as e:
    say("\u26a0\ufe0f \u0627\u0644\u0645\u0648\u0646\u062a\u0627\u062c \u0645\u0643\u0645\u0644\u0634 \u0627\u0644\u0645\u0631\u0629 \u062f\u064a. \u062c\u0631\u0628 \u062a\u0627\u0646\u064a \u0623\u0648 \u063a\u064a\u0631 \u0627\u0644\u0637\u0644\u0628.")
    sys.exit(1)
