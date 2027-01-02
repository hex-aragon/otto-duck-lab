#!/usr/bin/env python3
"""원테이크 녹음 파일 하나를 대본 줄마다 잘라 내목소리/<편>/01.wav … 로 넣는다.

  ~/.cache/hexlab-yt/venv/bin/python take.py otto 녹음.m4a
말소리를 글자로 바꿔(faster-whisper, 내 컴퓨터에서 실행) 대본과 맞춘다. 같은 줄을 여러 번 읽었으면 마지막 것을 쓴다.
"""
import difflib, re, shutil, subprocess, sys, time
from pathlib import Path
from build import WORK, run, probe, quiet, AUD
from episodes import EPISODES
from prompter import READ

def norm(t):
    for a, b in READ: t = t.replace(b, a)
    return re.sub(r"[^0-9a-z가-힣]", "", t.lower())

def pieces(src):
    """말소리 덩어리 [(시작, 끝, 글자)]. 0.45초 넘게 쉬면 나눈다"""
    import numpy as np
    from faster_whisper import WhisperModel
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    wav = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    seg, _ = WhisperModel("small", device="cpu", compute_type="int8").transcribe(wav, language="ko", word_timestamps=True, condition_on_previous_text=False, vad_filter=True, vad_parameters=dict(min_silence_duration_ms=450, speech_pad_ms=150))
    out = []
    for s in seg:
        for w in s.words:
            if out and w.start - out[-1][1] < .45: out[-1] = (out[-1][0], w.end, out[-1][2] + w.word)
            else: out.append((w.start, w.end, w.word))
    return out

def match(lines, P, most=14):
    """대본 순서를 지키며 줄마다 가장 비슷한 연속 덩어리 고르기. 버려진 덩어리 = 틀린 테이크"""
    n, m = len(lines), len(P); txt = [norm(p[2]) for p in P]
    B = [[0.0] * (m + 1) for _ in range(n + 1)]; W = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        L = norm(lines[i - 1])
        for j in range(m + 1):
            best, why = B[i - 1][j], "없음"
            if j and B[i][j - 1] > best: best, why = B[i][j - 1], "버림"
            for a in range(j - 1, max(-1, j - 1 - most), -1):
                x = "".join(txt[a:j])
                if len(x) > len(L) * 1.8 + 6: break
                r = difflib.SequenceMatcher(None, L, x, autojunk=False).ratio()
                v = B[i - 1][a] + (r * r * len(L) + a * 1e-3 if r > .45 else 0)     # 비슷하면 나중에 읽은 것
                if r > .45 and v > best: best, why = v, (a, r)
            B[i][j], W[i][j] = best, why
    R, i, j = [None] * n, n, m
    while i:
        w = W[i][j]
        if w == "버림": j -= 1
        elif w == "없음": i -= 1
        else: R[i - 1] = (w[0], j, w[1]); i, j = i - 1, w[0]
    return R

def main():
    ep, src = sys.argv[1], Path(sys.argv[2]); S = [s for s in EPISODES[ep]["scenes"] if s["say"]]
    d = WORK / "내목소리" / ep; d.mkdir(parents=True, exist_ok=True); dur = probe(src)["dur"]
    P = pieces(src); R = match([s["say"] for s in S], P); bad = []
    old = [f for f in d.iterdir() if f.is_file() and f.suffix.lower() in AUD]
    if old and any(R):                                    # 전에 넣은 것은 지우지 않고 옮겨 둔다
        b = d / f"이전_{time.strftime('%m%d_%H%M%S')}"; b.mkdir(); src2 = b / src.name
        for f in old: shutil.move(f, b / f.name)
        if not src.exists(): src = src2
    rest = quiet(src, .3)
    def gap(t):                                           # 줄이 바뀌는 곳 = 그 근처에서 길게 쉰 곳 (멀면 덜 믿는다)
        c = [(a, b) for a, b in rest if b > t - 1.6 and a < t + 1.6]; return max(c, key=lambda x: x[1] - x[0] - 1.2 * max(x[0] - t, t - x[1], 0), default=(t, t))
    for s, r in zip(S, R):
        if not r: bad.append(s["id"]); print(f"{s['id']}  못 찾음    대본: {s['say'][:40]}"); continue
        a, b = P[r[0]][0], P[r[1] - 1][1]; lo = P[r[0] - 1][1] if r[0] else 0; hi = P[r[1]][0] if r[1] < len(P) else dur
        a, b = max(0, gap((lo + a) / 2)[1] - .15), min(dur, gap((b + hi) / 2)[0] + .25)
        keep, x = [], a                                   # 줄 안에서 너무 오래 쉰 곳은 0.6초로 줄인다
        for p, q in rest:
            if p > a + .3 and q < b - .3 and q - p > .6: keep.append((x, p + .3)); x = q - .3
        keep.append((x, b)); cut = "+".join(f"between(t,{p-a:.3f},{q-a:.3f})" for p, q in keep)
        run("ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-t", f"{b-a:.3f}", "-i", src, "-af", f"aselect='{cut}',asetpts=N/SR/TB", "-ac", 1, "-ar", 48000, d / f"{s['id']}.wav")
        if r[2] < .75: bad.append(s["id"])
        print(f"{s['id']}  {a:6.1f}~{b:6.1f}초  일치 {r[2]*100:3.0f}%  {'확인! ' + ''.join(p[2] for p in P[r[0]:r[1]]) if r[2] < .75 else ''}")
    print(f"{ep}: {sum(map(bool, R))}/{len(S)}줄 넣음" + (f" · 들어 보거나 다시 녹음할 줄: {', '.join(bad)}" if bad else " · 모두 잘 맞음"))

if __name__ == "__main__": main()
