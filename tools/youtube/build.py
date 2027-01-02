#!/usr/bin/env python3
"""유튜브 롱폼 자동 편집기.  사용법은 README.md

  python3 build.py otto            초안 (빈자리 · 임시 화면 표시가 보임)
  python3 build.py otto --final    완성본 (빈자리가 남아 있으면 멈추고 목록을 알려 줌)
  python3 build.py otto --thumbs   썸네일만        --clean  자막을 영상에 안 박음
"""
import argparse, array, collections, csv, glob, hashlib, html, json, math, os, re, shutil, struct, subprocess, sys, threading, wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import episodes

REPO = Path(__file__).resolve().parents[2]
HOME = Path(os.environ.get("YT_HOME", "/mnt/c/Users/Robert"))
WORK = Path(os.environ.get("YT_WORK", HOME / "Videos/헥스랩_유튜브"))
CACHE = WORK / "_cache"
FONTS = CACHE / "fonts"
W, H, FPS = 1920, 1080, 30
RENDER = 5          # 화면 그리는 방식을 바꾸면 1 올리기 (장면을 새로 만든다)
ORANGE, BG, INK = "#ff7a2f", "#111214", "#f6f3ee"
STL = REPO / "prints/20261215-open-duck-mini-left-leg/STL"
BENCH = REPO / "docs/next/open-duck-mini/시험결과"
VID = (".mp4", ".mov", ".mkv", ".webm"); IMG = (".jpg", ".jpeg", ".png", ".webp"); AUD = (".m4a", ".wav", ".mp3", ".aac", ".ogg")

def run(*a):
    r = subprocess.run([str(x) for x in a], capture_output=True, text=True)
    if r.returncode: sys.exit(f"실패: {' '.join(map(str, a))[:600]}\n{r.stderr[-1800:]}")
    return r.stdout

def path(p): return Path(p.format(home=HOME, repo=REPO, work=WORK, ))
def key(*a):
    h = hashlib.sha1()
    for x in a:
        h.update(str(x).encode())
        if isinstance(x, Path) and x.exists(): h.update(f"{x.stat().st_size}{x.stat().st_mtime}".encode())
    return h.hexdigest()[:16]

def probe(p):
    j = json.loads(run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p))
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    w = h = 0
    if v:
        w, h = v["width"], v["height"]
        if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in v.get("side_data_list", [])): w, h = h, w
    return dict(w=w, h=h, dur=float(j["format"].get("duration", 0) or 0), audio=any(s["codec_type"] == "audio" for s in j["streams"]))

def need_fonts():
    FONTS.mkdir(parents=True, exist_ok=True)
    for w in ("Black", "Bold", "SemiBold"):
        f = FONTS / f"Pretendard-{w}.otf"
        if not f.exists():
            run("curl", "-sfL", "-o", f, f"https://cdn.jsdelivr.net/npm/pretendard@1.3.9/dist/public/static/Pretendard-{w}.otf")

def chrome():
    c = os.environ.get("CHROME") or next(iter(sorted(glob.glob(str(Path.home() / ".cache/ms-playwright/chromium-*/*/chrome")))), None) or shutil.which("chromium") or shutil.which("google-chrome")
    return c or sys.exit("크롬이 없습니다. CHROME=경로 로 알려 주세요.")

CSS = f"""
@font-face{{font-family:P;font-weight:900;src:url(fonts/Pretendard-Black.otf)}}
@font-face{{font-family:P;font-weight:700;src:url(fonts/Pretendard-Bold.otf)}}
@font-face{{font-family:P;font-weight:600;src:url(fonts/Pretendard-SemiBold.otf)}}
/*v2*/*{{box-sizing:border-box;margin:0}}html,body{{width:{W}px;height:{H}px;overflow:hidden}}
body{{font:700 44px/1.35 P;color:{INK};white-space:pre-line;word-break:keep-all}}
.card{{background:radial-gradient(#26282c 3px,transparent 3.5px) 0 0/48px 48px,{BG}}}
.card{{padding:96px 120px 210px;height:{H}px;display:flex;flex-direction:column}}
h1{{font-weight:900;font-size:76px;line-height:1.15;letter-spacing:-.03em}}
.sub{{font-weight:600;font-size:38px;color:#b9b4ab;margin-top:14px}}
.mid{{flex:1;display:flex;align-items:center;gap:34px}}.off{{visibility:hidden}}
.led{{width:26px;height:26px;border-radius:50%;background:{ORANGE};box-shadow:0 0 26px {ORANGE};flex:none}}
.tag{{position:absolute;left:0;top:0;background:#d62828;color:#fff;font-size:28px;padding:8px 20px}}
"""
E = html.escape

def card(sc, n):
    """장면 카드 HTML과 단계 수. n = 지금까지 드러난 항목 수"""
    k, *a = sc["pic"]
    head = f"<h1>{E(sc['h'])}</h1>" + (f"<div class=sub>{E(sc['sub'])}</div>" if sc["sub"] else "") if sc["h"] else ""
    off = lambda i: "" if i < n else " off"
    if k == "title":
        return 1, f"<div class=mid><div style='font-weight:900;font-size:176px;line-height:1.1;letter-spacing:-.04em'>{E(a[0])}</div></div>"
    if k == "big":
        return 1, head + f"<div class=mid style='flex-direction:column;justify-content:center;align-items:flex-start;gap:0'><div style='font-weight:900;font-size:270px;line-height:1.1;letter-spacing:-.05em;color:{ORANGE}'>{E(a[0])}</div><div style='font-size:52px'>{E(a[1])}</div></div>"
    if k == "list":
        fs = 84 if len(a[0]) < 5 else 66
        return len(a[0]), head + "<div class=mid style='flex-direction:column;justify-content:center;align-items:flex-start;gap:30px'>" + "".join(f"<div class='{off(i)}' style='display:flex;align-items:center;gap:34px;font-size:{fs}px;line-height:1.2;white-space:pre'><i class=led></i>{E(t)}</div>" for i, t in enumerate(a[0])) + "</div>"
    if k == "flow":
        return len(a[0]), head + "<div class=mid>" + "".join(f"<div class='{off(i)}' style='flex:1;height:330px;background:#1d1f23;border-top:10px solid {ORANGE};padding:52px 40px'><div style='font-weight:900;font-size:62px;line-height:1.15'>{E(t)}</div><div style='font-weight:600;font-size:40px;color:#cfcac1;margin-top:22px'>{E(d)}</div></div>" for i, (t, d) in enumerate(a[0])) + "</div>"
    if k == "bars":
        it, mx = a; lo = min(v for _, v, _ in it)
        return len(it), head + "<div class=mid style='flex-direction:column;justify-content:center;align-items:stretch;gap:38px'>" + "".join(f"<div class='{off(i)}' style='display:flex;align-items:center;gap:30px'><div style='width:400px;font-size:46px;text-align:right'>{E(t)}</div><div style='flex:1;display:flex;align-items:center;gap:26px'><div style='height:96px;width:{v/mx*72:.1f}%;min-width:8px;background:{ORANGE if i == len(it)-1 else '#6d6a66'}'></div><div style='font-weight:900;font-size:72px;white-space:nowrap'>{v:g}{E(u)}</div></div></div>" for i, (t, v, u) in enumerate(it)) + "</div>"
    if k == "curve":
        return 2, head + "<div class=mid>" + curve(n) + "</div>"
    if k == "shoot":
        return 1, f"<h1 style='color:{ORANGE}'>여기에 촬영본 {sc['id']}</h1><div class=mid><div style='border:6px dashed #6d6a66;padding:60px;width:100%;font-size:60px;line-height:1.4'>{E(sc['shoot'])}</div></div>"
    raise KeyError(k)

def curve(n):
    """85번 레지스터 50 / 0 일 때 실측 위치 곡선 (첫 번째 위로 가는 왕복)"""
    out = "";
    def pts(pat):
        f = sorted(BENCH.glob(pat))[-1]
        r = [(float(x["t_s"]), int(x["pos_step"])) for x in csv.DictReader(f.open()) if x["rep"] == "0" and x["dir"] == "up"]
        p0 = r[0][1]; return [(t, abs(p - p0) * 360 / 4096) for t, p in r if t <= 1.2]
    X = lambda t: 150 + t / 1.2 * 1300; Y = lambda d: 540 - d / 180 * 480
    for i, (pat, col, lab, ly) in enumerate([("20261207-*-r85_50-factory-6V.csv", "#a39e96", "공장값 50 → 160ms 뒤 출발", (880, 485)), ("20261207-*-r85_0-r85zero-6V.csv", ORANGE, "0으로 바꿈 → 54ms 뒤 출발", (230, 130))]):
        if i >= n: continue
        d = " ".join(f"{X(t):.1f},{Y(v):.1f}" for t, v in pts(pat))
        out += f"<polyline points='{d}' fill='none' stroke='{col}' stroke-width='10'/><text x='{ly[0]}' y='{ly[1]}' fill='{col}' font-size='46' font-weight='700'>{lab}</text>"
    ax = "".join(f"<text x='{X(t)}' y='596' font-size='32' fill='#b9b4ab' text-anchor='middle'>{t:g}초</text>" for t in (0, .4, .8, 1.2)) + "".join(f"<text x='130' y='{Y(d)+11}' font-size='32' fill='#b9b4ab' text-anchor='end'>{d}°</text><path d='M150 {Y(d)}H1450' stroke='#33363b' stroke-width='2'/>" for d in (0, 90, 180))
    return f"<svg viewBox='0 0 1600 610' width='1600' height='610' font-family='P' style='white-space:pre'>{ax}{out}</svg>"

LOCKS = collections.defaultdict(threading.Lock)
def shot(body, out, *a, **k):
    with LOCKS[out]: return _shot(body, out, *a, **k)      # 같은 글자판을 쓰는 장면끼리 겹쳐 그리지 않게

def _shot(body, out, cls="", css="", size=(W, H)):
    """HTML → 투명 배경 PNG"""
    if out.exists(): return out
    f = CACHE / f"{out.stem}.html"
    f.write_text(f"<!doctype html><meta charset=utf-8><style>{CSS}{css}</style><body><div class='{cls}' style='width:{size[0]}px;height:{size[1]}px;position:relative'>{body}</div>")
    prof = CACHE / f"prof-{out.stem}"
    tmp = CACHE / f"{out.stem}.tmp.png"
    subprocess.run([chrome(), "--headless=new", "--no-sandbox", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={prof}", "--default-background-color=00000000", "--virtual-time-budget=3000", f"--window-size={size[0]},{size[1]+200}", f"--screenshot={tmp}", f.as_uri()], capture_output=True, timeout=90)
    shutil.rmtree(prof, ignore_errors=True)
    if not tmp.exists(): sys.exit(f"화면 그리기 실패: {f}")
    from PIL import Image                          # 크롬은 창 높이보다 적게 그려서, 크게 찍고 자른다
    Image.open(tmp).crop((0, 0, *size)).save(out); tmp.unlink(); f.unlink(); return out

def load_stl(name):
    d = (STL / f"{name}.stl").read_bytes(); n = struct.unpack_from("<I", d, 80)[0]
    T = [struct.unpack_from("<9f", d, 84 + 50 * i + 12) for i in range(n)]
    c = [(min(t[k::3][j] for t in T for j in range(3)) + max(t[k::3][j] for t in T for j in range(3))) / 2 for k in range(3)]
    T = [tuple(t[i] - c[i % 3] for i in range(9)) for t in T]
    r = max(math.sqrt(t[i]**2 + t[i+1]**2 + t[i+2]**2) for t in T for i in (0, 3, 6))
    return [tuple(x / r for x in t) for t in T]

def draw_part(tris, ang, size, tilt=.5):
    from PIL import Image, ImageDraw
    ca, sa, ct, st = math.cos(ang), math.sin(ang), math.cos(tilt), math.sin(tilt); s = size * .47; q = []
    for t in tris:
        p = []
        for i in (0, 3, 6):
            x, y, z = t[i], t[i+1], t[i+2]
            x, y = x * ca - y * sa, x * sa + y * ca
            p.append((x, y * ct - z * st, y * st + z * ct))
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = p
        nx = (by-ay)*(cz-az)-(bz-az)*(cy-ay); ny = (bz-az)*(cx-ax)-(bx-ax)*(cz-az); nz = (bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
        if ny >= 0: continue                       # 뒷면 (카메라는 -y 쪽)
        l = math.sqrt(nx*nx+ny*ny+nz*nz) or 1
        b = .28 + .72 * max(0, (-.45*nx - .6*ny + .66*nz) / l)
        q.append((-(ay+by+cy), b, [(size/2 + v[0]*s, size/2 - v[2]*s) for v in p]))
    q.sort(key=lambda e: e[0])
    im = Image.new("RGBA", (size, size)); d = ImageDraw.Draw(im)
    for _, b, p in q:
        c = (int(255*b), int(150*b), int(70*b), 255); d.polygon(p, fill=c, outline=c)
    return im

def _frame(a):
    names, i, n, out = a
    from PIL import Image
    im = Image.new("RGB", (W, H), BG); k = len(names); cols = min(k, 3); rows = -(-k // 3)
    sz = {1: 760, 2: 420}[rows] if k > 1 else 760
    for j, nm in enumerate(names):
        p = draw_part(load_cached(nm), 2 * math.pi * i / n + j, sz)
        r, c = divmod(j, cols); cw = W / cols
        im.paste(p, (int(cw * c + (cw - sz) / 2) + (230 if k == 1 else 0), (110 if k == 1 else 90) + r * 410), p)
    im.save(f"{out}/{i:03d}.png", compress_level=1)
_S = {}
def load_cached(nm):
    if nm not in _S: _S[nm] = load_stl(nm)
    return _S[nm]

def parts_video(names):
    """STL 부품이 도는 4초 반복 영상"""
    from multiprocessing import Pool
    out = CACHE / f"parts-{key(*names, 'v1')}.mp4"
    if out.exists(): return out
    d = CACHE / out.stem; d.mkdir(exist_ok=True); n = 150
    with Pool(min(6, os.cpu_count() or 2)) as p: p.map(_frame, [(names, i, n, str(d)) for i in range(n)], chunksize=10)
    run("ffmpeg", "-v", "error", "-y", "-framerate", FPS, "-i", d / "%03d.png", "-pix_fmt", "yuv420p", "-crf", 16, out)
    shutil.rmtree(d); return out

def quiet(f, least=.25):
    """목소리 파일에서 말이 쉬는 구간 [(시작, 끝)]. 기준은 그 파일의 말소리 크기에서 정한다"""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vn", "-af", "highpass=f=90", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    x = array.array("h", raw); n = 160                       # 20ms
    e = [math.sqrt(sum(v * v for v in x[i:i+n]) / n) for i in range(0, len(x) - n + 1, n)]
    s = sorted(e); lo, hi = s[len(s) // 20], s[int(len(s) * .9)]; lim = max(hi * .06, min(lo * 3, hi * .15))
    out, a = [], None
    for i, v in enumerate(e + [1e9]):
        if v < lim and a is None: a = i
        elif v >= lim and a is not None:
            if out and a * .02 - out[-1][1] < .09: out[-1] = (out[-1][0], i * .02)      # 입소리 · 딸깍 소리는 쉬는 것으로 본다
            else: out.append((a * .02, i * .02))
            a = None
    return [(a, b) for a, b in out if b - a >= least]

def lufs(f):
    """말소리 평균 크기(LUFS)"""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "highpass=f=80,ebur128", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])

def mine(ep, kind, sid, exts):
    """내촬영/otto/12.mp4, 12@8.mp4(8초부터) 처럼 번호로 시작하는 파일 찾기"""
    for f in sorted((WORK / kind / ep).glob(f"{sid}*")):
        m = re.fullmatch(rf"{sid}(?:@([\d.]+))?", f.stem)
        if m and f.suffix.lower() in exts: return f, float(m[1] or 0)
    return None, 0

def chunks(say):
    """자막 쪼개기: 문장마다 24자 안팎으로, 줄 길이가 고르게 (한 단어만 남지 않게)"""
    out = []
    if not say: return out
    for sent in re.split(r"(?<=[.!?])\s+", say):
        w = sent.split(); k = max(1, math.ceil(len(sent) / 25)); best = None
        def cut(rest, k):
            if k == 1: yield [" ".join(rest)]; return
            for i in range(1, len(rest) - k + 2):
                for r in cut(rest[i:], k - 1): yield [" ".join(rest[:i]), *r]
        cost = lambda c: sum((len(x) - len(sent) / k) ** 2 for x in c) - sum(110 for x in c[:-1] if x[-1] in ",") + sum(60 for x in c[:-1] if re.search(r"(^| )[A-Za-z]+[가-힣]?$", x))
        out += min(cut(w, min(k, len(w))), key=cost)
    return out

def plan(ep):
    """장면별 길이 · 화면 · 목소리 결정"""
    P, t = [], 0.0
    for sc in episodes.EPISODES[ep]["scenes"]:
        v, _ = mine(ep, "내목소리", sc["id"], AUD)
        u, at = mine(ep, "내촬영", sc["id"], VID + IMG)
        talk = probe(v)["dur"] if v else len(re.sub(r"\s", "", sc["say"])) / 5.2
        dur = round((max(2.2, .15 + talk + .45) + sc.get("hold", 0)) * FPS) / FPS
        P.append(dict(sc, voice=v, user=u, at=at, talk=talk, dur=dur, t=t, rest=quiet(v) if v else [])); t += dur
    return P, t

def stamp(x, sep=","): ms = round(x * 1000); return f"{ms//3600000:02d}:{ms//60000%60:02d}:{ms//1000%60:02d}{sep}{ms%1000:03d}"
def subs(s):
    c = chunks(s["say"]); tot = sum(len(x) + 3 for x in c); t = .15; out = []
    for x in c:
        d = s["talk"] * (len(x) + 3) / tot; out.append((t, min(t + d, s["dur"]), x)); t += d
    if not s["voice"] or not c: return out
    # 목소리가 있으면: 쉬는 구간을 뺀 '말하는 시간'을 글자 수로 나누고, 가까운 쉼에 맞춘다
    T = s["talk"]; R = [(a, b) for a, b in s["rest"] if b > a]; lead = R[0][1] if R and R[0][0] < .1 else 0; tail = R[-1][0] if R and R[-1][1] > T - .1 else T
    mid = [(a, b) for a, b in R if a > lead and b < tail]; speak = tail - lead - sum(b - a for a, b in mid)
    def at(v):                                               # 말한 시간 v초 → 파일 안의 시각
        x = lead + v
        for a, b in mid:
            if x > a: x += b - a
        return x
    N = sum(len(re.sub(r"[\s.,!?]", "", x)) for x in c); k, cut = 0, [(lead, lead)]
    for x in c[:-1]:
        k += len(re.sub(r"[\s.,!?]", "", x)); g = at(speak * k / N); near = [(abs((a + b) / 2 - g) - (b - a) / 2, a, b) for a, b in mid if a > cut[-1][1]]
        near = min(near, default=None); reach = .9 if x[-1] in ".!?" else .45
        cut.append((near[1], near[2]) if near and near[0] < reach else (g, g))
    cut.append((tail, tail))
    return [(.15 + cut[i][1] - .05, min(.15 + cut[i+1][0] + .25 if cut[i+1][1] - cut[i+1][0] > .3 or i == len(c) - 1 else .15 + cut[i+1][1] - .05, s["dur"]), x) for i, x in enumerate(c)]

def ass(s, side):
    st = f"Style: D,Pretendard,{58 if side else 62},&H00FFFFFF,&H00FFFFFF,&H00141211,&H96000000,-1,0,0,0,100,100,0,0,1,6,0,2,{90 if side else 160},{760 if side else 160},{110 if side else 64},1"
    ts = lambda x: f"{int(x//3600)}:{int(x//60%60):02d}:{x%60:05.2f}"
    return f"[Script Info]\nScriptType: v4.00+\nPlayResX: {W}\nPlayResY: {H}\nWrapStyle: 0\n\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n{st}\n\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "".join(f"Dialogue: 0,{ts(a)},{ts(b)},D,,0,0,0,,{x}\n" for a, b, x in subs(s))

def scene(ep, s, opt):
    """장면 하나를 mp4로. 같은 재료면 다시 안 만든다"""
    dur, pic = s["dur"], s["pic"]; kind = pic[0]; src, at = s["user"], s["at"]
    if not src and kind in ("clip", "photo", "screen"):
        src = path(pic[1]); at = pic[2] if kind == "clip" else 0
        if not src.exists(): print(f"  ! {s['id']}번: 원본이 없어 촬영 자리로 둡니다: {src}"); src = None; s = dict(s, pic=("shoot",), shoot=s.get("shoot") or f"원본 없음: {src}"); kind = "shoot"
    tag = ""
    if not opt.final and not s["user"] and s.get("must") and kind != "shoot": tag = f"<div class=tag>임시 화면 · 촬영본 {s['id']}번으로 바뀔 자리</div>"
    out = CACHE / f"{ep}-{s['id']}-{key(json.dumps({k: str(v) for k, v in s.items() if k != 't'}, sort_keys=True), src or '', s['voice'] or '', opt.clean, tag, RENDER)}.mp4"
    if out.exists(): return out
    a, fc, n = [], [], 0
    def inp(*x):
        nonlocal n; a.extend(x); n += 1; return n - 1
    side = False; live = None
    if src:
        crop = "" if s["user"] else pic[3] if kind == "clip" and len(pic) > 3 else pic[2] if kind == "photo" and len(pic) > 2 else ""
        pr = probe(src); still = src.suffix.lower() in IMG
        fast = bool(s["user"] and s.get("fast") and not still and pr["dur"] - at > dur)   # 긴 촬영본 전체를 장면 길이로 빨리 감기
        if crop: pr["w"], pr["h"] = map(int, crop.split(":")[:2])
        side = pr["h"] > pr["w"] * .85
        i = inp("-loop", 1, "-framerate", FPS, "-t", dur, "-i", src) if still else inp("-ss", at, *(() if fast else ("-t", dur)), "-i", src)
        if s.get("live") and pr["audio"] and not still and not fast: live = i
        z = lambda w, h: f"scale={w*2}:{h*2}:force_original_aspect_ratio=increase,crop={w*2}:{h*2},zoompan=z='1+0.05*on/{dur*FPS:.0f}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={w}x{h}:fps={FPS}" if still else f"scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
        base = f"[{i}:v]" + (f"setpts=(PTS-STARTPTS)*{dur / (pr['dur'] - at):.6f}," if fast else "") + (f"setpts=(PTS-STARTPTS)/{s['speed']}," if s.get("speed") and not s["user"] else "") + (f"crop={crop}," if crop else "") + f"fps={FPS},format=yuv420p,tpad=stop_mode=clone:stop_duration={dur}"
        if kind == "screen" and not s["user"]:       # 웹 화면: 잘리지 않게 어두운 바탕 위에
            side = False
            fc += [f"{base},scale=1560:740:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:175+(740-ih)/2:color=0x111214[base]"]
            body = f"<div style='position:absolute;left:180px;top:56px'><h1>{E(s['h'])}</h1></div>"
        elif side:
            fc += [f"{base},split[p][q]", "[p]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,gblur=sigma=14,eq=brightness=-0.22:saturation=0.7,scale=1920:1080[bb]", f"[q]{z(608, 1080)}[ff]", "[bb][ff]overlay=1222:0[base]"]
            body = f"<div style='position:absolute;left:100px;top:120px;width:1060px'><h1 style='font-size:118px;line-height:1.08'>{E(s['h'])}</h1><div class=sub style='font-size:46px;color:#e6e1d8'>{E(s['sub'])}</div></div>"
        else:
            fc += [f"{base},{z(W, H)}[base]"]
            body = "<div style='position:absolute;inset:0;background:linear-gradient(#000b,#0000 26%,#0000 68%,#000c)'></div>" + f"<div style='position:absolute;left:80px;top:56px'><h1>{E(s['h'])}</h1><div class=sub style='color:#e6e1d8'>{E(s['sub'])}</div></div>"
        ov = shot(body + tag, CACHE / f"ov-{key(body, tag, CSS)}.png"); j = inp("-i", ov); fc += [f"[base][{j}:v]overlay=0:0[v0]"]
    elif kind == "parts":
        pv = parts_video(pic[1]); i = inp("-stream_loop", -1, "-t", dur, "-i", pv)
        body = f"<div style='position:absolute;left:100px;top:{70 if len(pic[1]) > 1 else 190}px;width:{1700 if len(pic[1]) > 1 else 760}px'><h1{'' if len(pic[1]) > 1 else ' style=font-size:100px'}>{E(s['h'])}</h1></div>"
        j = inp("-i", shot(body + tag, CACHE / f"ov-{key(body, tag, CSS)}.png")); fc += [f"[{i}:v]fps={FPS}[base]", f"[base][{j}:v]overlay=0:0[v0]"]
    else:
        steps = card(s, 1)[0]; imgs = [shot(card(s, m)[1] + tag, CACHE / f"cd-{key(card(s, m)[1], tag, CSS)}.png", "card") for m in range(1, steps + 1)]
        gap = min(s["talk"] * .8 / steps, 3.2)
        for m, im in enumerate(imgs): inp("-loop", 1, "-framerate", FPS, "-t", gap if m < steps - 1 else dur - gap * (steps - 1), "-i", im)
        fc += ["".join(f"[{m}:v]" for m in range(steps)) + f"concat=n={steps}:v=1,fps={FPS},fade=in:0:6:color=0x111214[v0]"]
    last = "v0"
    if not opt.clean:
        sf = CACHE / f"{out.stem}.ass"; sf.write_text(ass(s, side)); fc += [f"[v0]subtitles={sf.name}:fontsdir=fonts[v1]"]; last = "v1"
    fc += [f"[{last}]trim=duration={dur},setsar=1,format=yuv420p[v]"]
    mix = []
    sil = inp("-f", "lavfi", "-t", dur, "-i", "anullsrc=r=48000:cl=stereo"); mix.append(f"[{sil}:a]")
    if s["voice"]:
        i = inp("-i", s["voice"]); fc += [f"[{i}:a]highpass=f=80,volume={-16 - lufs(s['voice']):.2f}dB,aresample=192000,alimiter=limit=0.84:level=0,aresample=48000,aformat=channel_layouts=stereo,adelay=150:all=1[vo]"]; mix.append("[vo]")
    if live is not None:
        q = s["talk"] + .3
        m = re.search(r"mean_volume: (-?[\d.]+)", subprocess.run(["ffmpeg", "-hide_banner", "-ss", str(at), "-t", str(dur), "-i", str(src), "-af", "highpass=f=400,volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr)
        up = min(18, -24 - float(m[1])) if m else 0     # 작게 녹음된 현장음은 웅웅 소리를 빼고 키운다
        loud = f"highpass=f=400,volume={up:.1f}dB,alimiter=limit=0.6:level=0," if up > 3 else ""
        fc += [f"[{live}:a]aresample=48000,aformat=channel_layouts=stereo,{loud}volume='if(lt(t,{q}),0.3,0.9)':eval=frame[lv]"]; mix.append("[lv]")
    fc += ["".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=first,atrim=duration={dur}[a]"]
    tmp = out.with_suffix(".tmp.mp4")
    r = subprocess.run([str(x) for x in ["ffmpeg", "-v", "error", "-y", *a, "-filter_complex", ";".join(fc), "-map", "[v]", "-map", "[a]", "-r", FPS, "-c:v", "libx264", "-preset", "veryfast", "-crf", 19, "-g", 60, "-video_track_timescale", 15360, "-c:a", "aac", "-b:a", "192k", "-t", dur, tmp]], capture_output=True, text=True, cwd=CACHE)
    if r.returncode: sys.exit(f"{s['id']}번 장면 실패:\n{r.stderr[-1500:]}")
    tmp.rename(out); return out

def beat():
    """직접 합성한 배경 박자 (저작권 없음). 96 BPM, 8마디"""
    out = CACHE / "beat-v1.wav"
    if out.exists(): return out
    import random; random.seed(7); sr = 24000; spb = sr * 60 / 96; N = int(spb * 32); b = [0.0] * N
    def add(at, n, f):
        o = int(at * spb)
        for i in range(n):
            if o + i < N: b[o + i] += f(i / sr)
    roots = [55, 55, 65.41, 49]
    for bar in range(8):
        r = roots[bar % 4]
        for q in range(4): add(bar*4+q, 3600, lambda t: .0 if q in (1, 3) else .55*math.sin(2*math.pi*(48*t+9*(1-math.exp(-t*30))))*math.exp(-t*16))
        for q in (1, 3): add(bar*4+q, 2400, lambda t: .16*random.uniform(-1, 1)*math.exp(-t*26))
        for e in range(8): add(bar*4+e/2, 700, lambda t: .05*random.uniform(-1, 1)*math.exp(-t*90))
        for p in (0, 1.5, 2.5): add(bar*4+p, 9000, lambda t: .26*math.sin(2*math.pi*r*t)*math.exp(-t*5))
        for p, m in ((0, 4), (.5, 6), (1.5, 8), (3, 6)): add(bar*4+p, 12000, lambda t: .07*(math.sin(2*math.pi*r*m*t)+.3*math.sin(4*math.pi*r*m*t))*math.exp(-t*6))
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(array.array("h", [int(max(-1, min(1, x)) * 30000) for x in b]).tobytes())
    return out

def thumbs(ep, out):
    for i, t in enumerate(episodes.EPISODES[ep]["thumbs"], 1):
        k, src, *r = t["img"]; custom = next((f for f in sorted((WORK / "내촬영" / ep).glob(f"thumb{i}.*")) if f.suffix.lower() in IMG), None)
        pos = "center"
        if custom: im = custom
        elif k == "frame":
            im = CACHE / f"th-{key(src, *r)}.jpg"
            if not im.exists(): run("ffmpeg", "-v", "error", "-y", "-ss", r[0], "-i", path(src), "-frames:v", 1, "-q:v", 2, im)
        elif k == "parts":
            im = CACHE / f"th-{key(src)}.png"
            if not im.exists(): draw_part(load_stl(src), .7, 1500).resize((1000, 1000)).save(im)
        else: im = path(src)
        pr = probe(im); tall = pr["h"] >= pr["w"]; loc = CACHE / f"thsrc-{ep}{i}{im.suffix}"; shutil.copyfile(im, loc)
        fit = "right:-60px;top:20px;width:1000px;height:1040px;background-size:contain;background-repeat:no-repeat" if k == "parts" and not custom else "right:0;top:0;width:1060px;height:1080px;background-size:cover;background-position:50% 60%" if tall else "inset:0;background-size:cover"
        shade = "" if k == "parts" and not custom else f"<div style='position:absolute;inset:0;background:linear-gradient(90deg,{BG} {46 if tall else 8}%,#11121400 {72 if tall else 78}%)'></div>"
        fs = min(300, int(1120 / max(sum(1 if ord(c) > 255 else .55 for c in l) for l in t["t"].split("\n")) * 1.12))
        body = f"<div style='position:absolute;{fit};background-image:url({loc.name})'></div>{shade}<div style='position:absolute;left:70px;top:0;height:1080px;display:flex;flex-direction:column;justify-content:center;gap:40px'><div style='font-weight:900;font-size:{fs}px;line-height:1.02;letter-spacing:-.05em;color:#fff;text-shadow:0 0 40px #000,0 8px 0 #000a'>{E(t['t'])}</div><div style='align-self:flex-start;background:{ORANGE};color:#111;font-weight:900;font-size:72px;padding:12px 34px'>{E(t['s'])}</div></div>"
        o = CACHE / f"thumb-{key(body, im, CSS, 3)}.png"; shot(body, o, css=f"body{{background:{BG}}}")
        run("ffmpeg", "-v", "error", "-y", "-i", o, "-vf", "scale=1920:1080", "-q:v", 2, out / f"썸네일{i}.jpg")

def chapters(P):
    m = [(s["t"], s["ch"]) for s in P if s.get("ch")]; return "\n".join(f"{int(t)//60:02d}:{int(t)%60:02d} {c}" for t, c in m)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("ep", choices=[*episodes.EPISODES, "all"]); ap.add_argument("--final", action="store_true"); ap.add_argument("--clean", action="store_true"); ap.add_argument("--thumbs", action="store_true"); ap.add_argument("--only", help="이 번호들만 시험: 03,12")
    opt = ap.parse_args()
    for ep in episodes.EPISODES if opt.ep == "all" else [opt.ep]: build(ep, opt)

def build(ep, opt):
    e = episodes.EPISODES[ep]
    for d in ("내촬영", "내목소리", "완성"): (WORK / d / ep).mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(exist_ok=True); need_fonts(); out = WORK / "완성" / ep
    if opt.thumbs: thumbs(ep, out); print(f"{ep}: 썸네일 {len(e['thumbs'])}장 → {out}"); return
    P, total = plan(ep)
    miss = [s for s in P if s.get("must") and not s["user"]]; nov = [s["id"] for s in P if s["say"] and not s["voice"]]
    if opt.final and (miss or nov or any(s.get("todo") for s in P)):
        print(f"{ep}: 아직 완성본을 만들 수 없습니다.")
        for s in miss: print(f"  촬영 {s['id']}: {s['shoot']}")
        if nov: print("  목소리:", ", ".join(nov))
        for s in P:
            if s.get("todo"): print(f"  대사 {s['id']}: 실제 결과로 고쳐 쓰고 episodes.py에서 todo=True 지우기")
        sys.exit(1)
    if opt.only: P = [s for s in P if s["id"] in opt.only.split(",")]
    for s in P:                                   # 부품 영상은 자체 병렬이라 먼저 하나씩
        if s["pic"][0] == "parts" and not s["user"]: parts_video(s["pic"][1])
    with ThreadPoolExecutor(4) as ex: seg = list(ex.map(lambda s: scene(ep, s, opt), P))
    if opt.only: print("\n".join(map(str, seg))); return
    lst = CACHE / f"{ep}.txt"; lst.write_text("".join(f"file '{f.name}'\n" for f in seg))
    bgm = next((f for f in sorted((WORK / "내목소리").glob("bgm.*")) if f.suffix.lower() in AUD), None) or beat()
    quiet = "+".join(f"between(t,{s['t']:.2f},{s['t']+s['dur']:.2f})" for s in P if s.get("live") and (s["user"] or s["pic"][0] == "clip")) or "0"
    free = "+".join(f"between(t,{s['t']+(s['talk']+.5 if s['say'] else 0):.2f},{s['t']+s['dur']:.2f})" for s in P if not s["say"] or s.get("hold", 0) >= 3) or "0"      # 말이 없는 구간은 음악을 키운다
    name = out / (("완성본" if opt.final else "초안") + ("_자막없음" if opt.clean else "") + ".mp4")
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", 0, "-i", lst, "-stream_loop", -1, "-i", bgm, "-filter_complex",
        f"[0:a]asplit[m][k];[1:a]aresample=48000,aformat=channel_layouts=stereo,volume='if({quiet},0,if({free},0.85,0.30))':eval=frame,atrim=duration={total:.3f},afade=out:st={total-3:.3f}:d=3[b];[b][k]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=500[bd];[m][bd]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.89[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", name)
    srt, i = "", 0
    for s in P:
        for a, b, x in subs(s): i += 1; srt += f"{i}\n{stamp(s['t']+a)} --> {stamp(s['t']+b)}\n{x}\n\n"
    (out / "자막.srt").write_text(srt, encoding="utf-8-sig")
    (out / "업로드정보.txt").write_text(f"[제목 후보]\n" + "\n".join(e["titles"]) + f"\n\n[설명]\n{e['desc']}\n\n⏱ 챕터\n{chapters(P)}\n\n{e['hash']}\n\n[태그]\n{e['tags']}\n\n[고정 댓글]\n{e['pin']}\n")
    (out / "녹음대본.txt").write_text("\n\n".join(f"{s['id']}  ({s['talk']:.0f}초)\n{s['say']}" for s in P if s["say"]))
    thumbs(ep, out)
    print(f"{ep}: {name}  {int(total)//60}분 {int(total)%60}초 · 촬영 필요 {len(miss)}개 · 목소리 {sum(bool(s['voice']) for s in P)}/{sum(bool(s['say']) for s in P)}", flush=True)

if __name__ == "__main__": main()
