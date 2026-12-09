import json, os, re, subprocess, sys, math
import urllib.request

TOK = os.environ.get("BOT_TOKEN", "")
FILE_ID = os.environ.get("FILE_ID", "")
OP = os.environ.get("OP", "")
CHAT_ID = os.environ.get("CHAT_ID", "")
JOB = os.environ.get("JOB", "")
try:
    P = json.loads(os.environ.get("PARAMS") or "{}")
except Exception:
    P = {}

W, H = 720, 1280
FPS = 25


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
    try:
        api("sendMessage", {"chat_id": CHAT_ID, "text": text})
    except Exception:
        pass


def run(argv):
    subprocess.run(argv, check=True, timeout=480)


# ---------------- text video renderer (no input footage needed) ----------------

try:
    from PIL import features as _pf
    HAS_RAQM = bool(_pf.check("raqm"))
except Exception:
    HAS_RAQM = False
try:
    import arabic_reshaper as _ar
    from bidi.algorithm import get_display as _gd
    HAS_AR = True
except Exception:
    HAS_AR = False


def _shape(t):
    if HAS_RAQM or not HAS_AR:
        return t
    try:
        return _gd(_ar.reshape(t))
    except Exception:
        return t


def _load_pil():
    from PIL import Image, ImageDraw, ImageFont
    return Image, ImageDraw, ImageFont


def _font(size, weight=400):
    from PIL import ImageFont
    path = "Cairo.ttf" if os.path.exists("Cairo.ttf") else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    f = ImageFont.truetype(path, size)
    try:
        f.set_variation_by_axes([0, weight])
    except Exception:
        pass
    return f


def _text_img(text, size, weight, color, max_w, spacing=1.35, align="center"):
    Image, ImageDraw, _ = _load_pil()
    f = _font(size, weight)
    text = _shape(str(text))
    words = str(text).split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        try:
            wd = f.getlength(t, direction="rtl", language="ar")
        except Exception:
            wd = f.getlength(t)
        if wd <= max_w or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if not lines:
        lines = [""]
    lh = int(size * spacing)
    img = Image.new("RGBA", (max_w + 8, lh * len(lines) + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        y = 4 + i * lh + lh // 2
        try:
            d.text((img.width // 2, y), ln, font=f, fill=color, anchor="mm", direction="rtl", language="ar")
        except Exception:
            try:
                d.text((img.width // 2, y), ln, font=f, fill=color, anchor="mm")
            except Exception:
                pass
    return img


def _gradient():
    Image, ImageDraw, _ = _load_pil()
    from PIL import ImageFilter
    base = Image.new("RGB", (W, H), (10, 15, 30))
    d = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        r = int(9 + 12 * t)
        g = int(14 + 14 * t)
        b = int(28 + 30 * t)
        d.line([(0, y), (W, y)], fill=(r, g, b))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W - 420, -260, W + 240, 400], fill=(124, 92, 255, 120))
    gd.ellipse([-260, H - 520, 300, H + 60], fill=(34, 211, 238, 70))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    return Image.alpha_composite(base.convert("RGBA"), glow)


def render_make(params, out="out.mp4"):
    Image, ImageDraw, _ = _load_pil()
    from PIL import ImageFilter

    title = str(params.get("title") or "").strip()[:120] or "فيديو من DevPro"
    lines = [str(x).strip()[:160] for x in (params.get("lines") or []) if str(x).strip()][:4]
    secs = num(params.get("seconds"), 6, 30, 12)
    n = int(secs * FPS)

    base = _gradient()

    # accent sweep (soft diagonal light bar)
    sweep = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sweep).polygon([(0, 0), (160, 0), (0, 900)], fill=(255, 255, 255, 14))
    sweep = sweep.filter(ImageFilter.GaussianBlur(60))

    t_img = _text_img(title, 54, 700, (255, 255, 255, 255), W - 120, 1.3)
    l_imgs = [_text_img(x, 32, 400, (198, 210, 240, 255), W - 150, 1.4) for x in lines]
    small = _text_img("DevPro Assistant", 24, 600, (150, 165, 205, 255), W - 120)

    brand = _text_img("DevPro", 46, 700, (255, 255, 255, 255), W - 120)
    brand2 = _text_img("DevPro Assistant", 22, 500, (160, 175, 215, 255), W - 120)

    # vertical layout: centre the whole group
    gap = 30
    total_h = t_img.height + 44 + sum(im.height + gap for im in l_imgs) - (gap if l_imgs else 0)
    y0 = max(90, (H - total_h) // 2 - 15)

    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    t_title = 0.35
    t_lines = [1.5 + i * 1.45 for i in range(len(l_imgs))]
    t_end = max(2.5, secs - 3.0)

    def ease(x):
        x = max(0.0, min(1.0, x))
        return 1 - (1 - x) ** 3

    for i in range(n):
        t = i / FPS
        img = base.copy()

        # drifting light sweep
        sx = int(-260 + (t / secs) * (W + 520))
        img.alpha_composite(sweep, (sx - 300, 0)) if sx - 300 > -W else None

        drift = int(8 * (t / secs))
        content_a = 1.0 - ease((t - t_end) / 0.55)

        # title
        a = ease((t - t_title) / 0.6) * content_a
        if a > 0.01:
            lay = t_img.copy()
            alpha = lay.split()[3].point(lambda v: int(v * a))
            lay.putalpha(alpha)
            x = (W - t_img.width) // 2
            y = y0 - drift + int(18 * (1 - a))
            img.alpha_composite(lay, (x, y))
            # accent underline grows
            w = int((W - 220) * ease((t - t_title - 0.15) / 0.7))
            if w > 4:
                d = ImageDraw.Draw(img)
                d.rounded_rectangle([(W - w) // 2, y + t_img.height + 4, (W + w) // 2, y + t_img.height + 10], 3, fill=(124, 92, 255, 220))

        # lines
        y = y0 + t_img.height + 44 - drift
        for j, im in enumerate(l_imgs):
            a = (ease((t - t_lines[j]) / 0.6) if t >= t_lines[j] else 0.0) * content_a
            if a > 0.01:
                lay = im.copy()
                lay.putalpha(lay.split()[3].point(lambda v: int(v * a)))
                img.alpha_composite(lay, ((W - im.width) // 2, y + int(14 * (1 - a))))
            y += im.height + gap

        # end card
        ae = ease((t - t_end - 0.25) / 0.8)
        if ae > 0.01:
            ov = Image.new("RGBA", (W, H), (6, 9, 20, int(190 * ae)))
            img = Image.alpha_composite(img, ov)
            by = H // 2 - 40 + int(12 * (1 - ae))
            lay = brand.copy()
            lay.putalpha(lay.split()[3].point(lambda v: int(v * ae)))
            img.alpha_composite(lay, ((W - brand.width) // 2, by))
            lay2 = brand2.copy()
            lay2.putalpha(lay2.split()[3].point(lambda v: int(v * ae)))
            img.alpha_composite(lay2, ((W - brand2.width) // 2, by + brand.height + 6))
            d2 = ImageDraw.Draw(img)
            lw = int((W - 320) * ae)
            if lw > 4:
                d2.rounded_rectangle([(W - lw) // 2, by - 26, (W + lw) // 2, by - 20], 3, fill=(124, 92, 255, int(230 * ae)))

        # global fade in/out
        fade = 1.0
        if t < 0.5:
            fade = t / 0.5
        if t > secs - 0.5:
            fade = max(0.0, (secs - t) / 0.5)
        if fade < 1.0:
            img = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), img, fade)

        ff.stdin.write(img.convert("RGB").tobytes())

    ff.stdin.close()
    ff.wait()
    return out


def main():
    if OP == "make":
        render_make(P, "out.mp4")
        kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
        caption = str(P.get("caption") or "🎬 الفيديو جاهز")[:900]
    else:
        fr = api("getFile", {"file_id": FILE_ID})
        path = fr["result"]["file_path"]
        with urllib.request.urlopen(f"https://api.telegram.org/file/bot{TOK}/{path}", timeout=240) as r:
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
            run(["ffmpeg", "-y", "-i", "in.mp4", "-filter_complex", f"[0:v]setpts={1/f:.4f}*PTS[v];[0:a]atempo={max(0.5, min(2, f)):.3f}[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "out.mp4"])
            kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
        elif OP == "watermark":
            txt = re.sub(r"[:'\\%\[\];\n\r]", " ", str(P.get("text", "")))[:60].strip() or "DevPro"
            pos = str(P.get("pos", "br"))
            xy = {"tl": "24:24", "tr": "w-text_w-24:24", "bl": "24:h-text_h-24", "br": "w-text_w-24:h-text_h-24"}.get(pos, "w-text_w-24:h-text_h-24")
            font = "Cairo.ttf" if os.path.exists("Cairo.ttf") else "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
            run(["ffmpeg", "-y", "-i", "in.mp4", "-vf", f"drawtext=fontfile={font}:text='{txt}':fontsize=42:fontcolor=white:borderw=3:bordercolor=black@0.7:x={xy.split(':')[0]}:y={xy.split(':')[1]}", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-c:a", "copy", "out.mp4"])
            kind, fname, mime = "sendVideo", "video.mp4", "video/mp4"
        else:
            say("⚠️ عملية غير معروفة.")
            sys.exit(1)
        caption = "✨ جاهز! المونتاج تم بالكامل على السيرفر ☁️"

    with open({"sendVideo": "out.mp4", "sendAudio": "out.mp3", "sendAnimation": "out.gif"}[kind], "rb") as f:
        blob = f.read()
    res = api(kind, {"chat_id": CHAT_ID, "caption": caption}, {kind == "sendAnimation" and "animation" or ("audio" if kind == "sendAudio" else "video"): (fname, blob, mime)})
    print("SENT", json.dumps({k: res.get(k) for k in ("ok", "error_code", "description")}), "message_id", (res.get("result") or {}).get("message_id"))
    if not res.get("ok"):
        res2 = api("sendDocument", {"chat_id": CHAT_ID, "caption": caption}, {"document": (fname, blob, mime)})
        print("SENT_DOC", json.dumps({k: res2.get(k) for k in ("ok", "description")}))
        if not res2.get("ok"):
            say("⚠️ النتيجة اتعملت بس مقدرتش أبعتها (الحجم أكبر من حد تيليجرام).")
            sys.exit(1)


if __name__ == "__main__":
    main()
