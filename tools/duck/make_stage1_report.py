"""make_stage1_report.py — 1단계 측정 원본(JSON · CSV)으로 설명 보고서 HTML 만들기.

  python3 tools/duck/make_stage1_report.py
  → docs/next/open-duck-mini/1단계-측정-보고서.html

그래프 · 표 숫자는 모두 시험결과/ 폴더의 파일에서 직접 계산한다 (손으로 옮겨 적지 않음).
"""
import csv, glob, html, json, math, os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "docs", "next", "open-duck-mini")
R = os.path.join(D, "시험결과")
OUT = os.path.join(D, "1단계-측정-보고서.html")
STEP_DEG = 360 / 4096
RAD = 2 * math.pi / 4096

# 측정 묶음: (파일 이름 조각, 이름, 색)
RUNS = [
    ("232320-speed-id1-r85_50-factory", "C001 · 공장(85=50)", "#d23b2f"),
    ("232342-speed-id1-r85_0", "C001 · 85=0", "#e3a008"),
    ("233454-speed-id1-r85_250-C044", "C044 · 공장(85=250)", "#2a6fdb"),
    ("233507-speed-id1-r85_0-C044", "C044 · 85=0", "#2f7d4f"),
]
INVALID = "232251-speed-id1-r85_50-factory"   # 읽기 30ms 간격이라 버린 첫 측정

# Feetech STS 메모리 표(SMS_STS) 기준 이름. 71 이후는 공개 표에 설명이 없어 커뮤니티 이름만.
NAMES = {
    0: ("펌웨어 주 버전", "EEPROM", "읽기 전용"), 1: ("펌웨어 부 버전", "EEPROM", "읽기 전용"),
    3: ("서보 주 버전", "EEPROM", "읽기 전용"), 4: ("서보 부 버전", "EEPROM", "읽기 전용"),
    5: ("ID (서보 번호)", "EEPROM", "★ 오늘 1 → 22 · 23으로 바꿈"),
    6: ("통신 속도", "EEPROM", "0 = 1,000,000 bps"), 7: ("응답 지연", "EEPROM", "×2µs"),
    8: ("응답 수준", "EEPROM", "1 = 모든 명령에 대답"),
    9: ("최소 각도 (낮은 바이트)", "EEPROM", "9~10번 합쳐 0"), 10: ("최소 각도 (높은 바이트)", "EEPROM", ""),
    11: ("최대 각도 (낮은 바이트)", "EEPROM", "11~12번 합쳐 4095 = 360°"), 12: ("최대 각도 (높은 바이트)", "EEPROM", ""),
    13: ("최대 온도", "EEPROM", "℃, 넘으면 보호"), 14: ("최대 전압", "EEPROM", "×0.1V, 넘으면 보호"),
    15: ("최소 전압", "EEPROM", "×0.1V"), 16: ("최대 토크 (낮은)", "EEPROM", "16~17 합쳐 1000 = 100%"),
    17: ("최대 토크 (높은)", "EEPROM", ""), 18: ("위상 설정", "EEPROM", "비트 묶음(방향 등)"),
    19: ("보호 동작 조건", "EEPROM", "비트 묶음"), 20: ("LED 경고 조건", "EEPROM", "비트 묶음"),
    21: ("위치 P 게인", "EEPROM", "클수록 세게 따라감"), 22: ("위치 D 게인", "EEPROM", ""), 23: ("위치 I 게인", "EEPROM", ""),
    24: ("최소 출발 힘 (낮은)", "EEPROM", ""), 25: ("최소 출발 힘 (높은)", "EEPROM", ""),
    26: ("시계 방향 불감대", "EEPROM", "스텝"), 27: ("반시계 방향 불감대", "EEPROM", "스텝"),
    28: ("보호 전류 (낮은)", "EEPROM", "28~29 합친 값"), 29: ("보호 전류 (높은)", "EEPROM", ""),
    30: ("각도 분해능", "EEPROM", ""), 31: ("위치 오프셋 (낮은)", "EEPROM", "영점 보정"), 32: ("위치 오프셋 (높은)", "EEPROM", ""),
    33: ("동작 모드", "EEPROM", "0 = 위치 모드"), 34: ("보호 토크", "EEPROM", ""), 35: ("보호 시간", "EEPROM", ""),
    36: ("과부하 토크", "EEPROM", ""), 37: ("속도 P 게인", "EEPROM", ""), 38: ("과전류 보호 시간", "EEPROM", ""),
    39: ("속도 I 게인", "EEPROM", ""),
    40: ("토크 켜기", "RAM", "1 = 힘 줌, 0 = 힘 뺌"), 41: ("가속도", "RAM", "0 = 제한 없음"),
    42: ("목표 위치 (낮은)", "RAM", "★ 여기에 써서 움직임"), 43: ("목표 위치 (높은)", "RAM", ""),
    44: ("목표 시간 (낮은)", "RAM", ""), 45: ("목표 시간 (높은)", "RAM", ""),
    46: ("목표 속도 (낮은)", "RAM", "0 = 최대"), 47: ("목표 속도 (높은)", "RAM", ""),
    48: ("토크 제한 (낮은)", "RAM", "48~49 합쳐 1000 = 100%"), 49: ("토크 제한 (높은)", "RAM", ""),
    55: ("EEPROM 잠금", "RAM", "★ 0으로 풀고 쓰고 1로 잠금"),
    56: ("현재 위치 (낮은)", "RAM", "★ 측정 때 계속 읽은 칸"), 57: ("현재 위치 (높은)", "RAM", ""),
    58: ("현재 속도 (낮은)", "RAM", ""), 59: ("현재 속도 (높은)", "RAM", ""),
    60: ("현재 부하 (낮은)", "RAM", ""), 61: ("현재 부하 (높은)", "RAM", ""),
    62: ("현재 전압", "RAM", "×0.1V"), 63: ("현재 온도", "RAM", "℃"), 64: ("비동기 쓰기 표시", "RAM", ""),
    65: ("상태 (오류 비트)", "RAM", "0 = 오류 없음"), 66: ("움직이는 중", "RAM", ""),
    67: ("현재 목표 위치 (낮은)", "RAM", "값으로 보아 추정"), 68: ("현재 목표 위치 (높은)", "RAM", ""),
    69: ("현재 전류 (낮은)", "RAM", ""), 70: ("현재 전류 (높은)", "RAM", ""),
    85: ("최대 가속도 (커뮤니티 이름)", "EEPROM", "★ 오늘 0으로 바꿈. 공식 표에 없음"),
    86: ("가속도 배수 (커뮤니티 이름)", "EEPROM", "rustypot 이름. 확인 필요"),
}


def f1(pat):
    m = [p for p in sorted(glob.glob(os.path.join(R, "*"))) if pat in os.path.basename(p)]
    return m


def load_curve(stem):
    csvp = [p for p in f1(stem) if p.endswith(".csv")][0]
    rows = [r for r in csv.DictReader(open(csvp, encoding="utf-8")) if r["rep"] == "1" and r["dir"] == "up"]
    t = [float(r["t_s"]) for r in rows]
    p = [int(r["pos_step"]) for r in rows]
    return t, p


def velocity(t, p, win=0.015):
    out, j = [], 0
    for i in range(len(t)):
        while j < len(t) and t[j] - t[i] < win:
            j += 1
        if j >= len(t):
            break
        out.append(((t[i] + t[j]) / 2, (p[j] - p[i]) * RAD / (t[j] - t[i])))
    return out


def accel_time_ms(stem):
    """6번 움직임 각각: 명령 뒤 속도가 그 움직임 최고 속도의 90%에 처음 닿은 시각(ms), 가운데 값."""
    csvp = [p for p in f1(stem) if p.endswith(".csv")][0]
    groups = {}
    for r in csv.DictReader(open(csvp, encoding="utf-8")):
        groups.setdefault((r["rep"], r["dir"]), ([], []))
        groups[(r["rep"], r["dir"])][0].append(float(r["t_s"]))
        groups[(r["rep"], r["dir"])][1].append(int(r["pos_step"]))
    out = []
    for t, p in groups.values():
        v = [(a, abs(b)) for a, b in velocity(t, p)]
        top = max(b for _, b in v)
        out.append(next(a for a, b in v if b >= 0.9 * top) * 1000)
    out.sort()
    return round(out[len(out) // 2])


def svg_chart(series, ylab, ymin, ymax, yticks, xmax=1.2, h=300, hline=None):
    W, H, L, B, T = 860, h, 60, 40, 30
    X = lambda x: L + x / xmax * (W - L - 20)
    Y = lambda y: H - B - (y - ymin) / (ymax - ymin) * (H - B - T)
    g = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(ylab)}">']
    for yv in yticks:
        g.append(f'<line x1="{L}" x2="{W-20}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="#e3e6e1"/>'
                 f'<text x="{L-8}" y="{Y(yv)+4:.1f}" class="ax" text-anchor="end">{yv:g}</text>')
    for i in range(0, int(xmax * 10) + 1, 2):
        xv = i / 10
        g.append(f'<line x1="{X(xv):.1f}" x2="{X(xv):.1f}" y1="{T}" y2="{H-B}" stroke="#eef0ec"/>'
                 f'<text x="{X(xv):.1f}" y="{H-B+18}" class="ax" text-anchor="middle">{int(xv*1000)}</text>')
    g.append(f'<text x="{(W+L)/2}" y="{H-4}" class="ax" text-anchor="middle">명령 보낸 뒤 시간 (ms)</text>')
    g.append(f'<text x="14" y="16" class="ax">{html.escape(ylab)}</text>')
    if hline:
        yv, lab = hline
        g.append(f'<line x1="{L}" x2="{W-20}" y1="{Y(yv):.1f}" y2="{Y(yv):.1f}" stroke="#5d6869" stroke-dasharray="6 5"/>'
                 f'<text x="{W-24}" y="{Y(yv)-6:.1f}" class="ax" text-anchor="end">{html.escape(lab)}</text>')
    for name, col, pts in series:
        step = max(1, len(pts) // 400)
        d = " ".join(f"{X(x):.1f},{Y(min(max(y, ymin), ymax)):.1f}" for x, y in pts[::step] if x <= xmax)
        g.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="2.4"/>')
    g.append("</svg>")
    leg = "".join(f'<span><i style="background:{c}"></i>{html.escape(n)}</span>' for n, c, _ in series)
    return "".join(g) + f'<div class="legend">{leg}</div>'


def main():
    infos = {"C001": json.load(open(f1("232231-info")[0])), "C044": json.load(open(f1("233440-info")[0]))}
    backs = {"C001": json.load(open(f1("232234-backup")[0]))["registers"],
             "C044": json.load(open(f1("233441-backup")[0]))["registers"]}
    res = []
    pos_series, vel_series = [], []
    for stem, name, col in RUNS:
        js = json.load(open([p for p in f1(stem) if p.endswith(".json")][0]))
        runs = js["runs"]
        med = lambda k: sorted(r[k] for r in runs if r[k] is not None)[len(runs) // 2]
        res.append((name, col, js["info"]["max_accel_85"], js["median_peak_rad_s"], med("first_move_ms"),
                    med("rise_10_90_ms"), med("reach_90_ms"), med("sample_ms"), js["volt_after_V"],
                    sum(r["samples"] for r in runs), accel_time_ms(stem), os.path.basename([p for p in f1(stem) if p.endswith(".csv")][0])))
        t, p = load_curve(stem)
        p0 = p[0]
        pos_series.append((name, col, [(a, (b - p0) * STEP_DEG) for a, b in zip(t, p)]))
        vel_series.append((name, col, velocity(t, p)))
    bad = json.load(open([p for p in f1(INVALID) if p.endswith(".json")][0]))

    pos_svg = svg_chart(pos_series, "움직인 각도 (°)", 0, 190, [0, 45, 90, 135, 180], hline=(180, "목표 180°"))
    vel_svg = svg_chart(vel_series, "속도 (rad/s)", 0, 8, [0, 2, 4, 5.24, 6, 8], hline=(5.24, "정책이 가정한 5.24 rad/s"))

    # 레지스터 표
    rows = []
    for a in range(0, 87):
        k = str(a)
        v1, v2 = backs["C001"].get(k), backs["C044"].get(k)
        nm, area, note = NAMES.get(a, ("(이름 미확인)", "—", "공개 표에 설명 없음"))
        diff = ' class="diff"' if v1 != v2 else ""
        rows.append(f"<tr{diff}><td class='n'>{a}</td><td>{html.escape(nm)}</td><td>{area}</td>"
                    f"<td class='n'>{v1}</td><td class='n'>{v2}</td><td class='small'>{html.escape(note)}</td></tr>")
    reg_table = "\n".join(rows)

    res_rows = "\n".join(
        f"<tr><td><i class='dot' style='background:{c}'></i>{html.escape(n)}</td><td class='n'>{r85}</td><td class='n'><b>{pk}</b></td>"
        f"<td class='n'>{fm}</td><td class='n'><b>{acc}</b></td><td class='n'>{rise}</td><td class='n'>{r90}</td><td class='n'>{sm}</td><td class='n'>{v}</td>"
        f"<td class='n'>{ns:,}</td><td class='small'>{html.escape(fn)}</td></tr>"
        for n, c, r85, pk, fm, rise, r90, sm, v, ns, acc, fn in res)

    def info_row(label, key, fmt=lambda x: x):
        return f"<tr><td>{label}</td><td class='n'>{fmt(infos['C001'][key])}</td><td class='n'>{fmt(infos['C044'][key])}</td></tr>"
    info_rows = "".join([
        f"<tr><td>펌웨어 (0 · 1번)</td><td class='n'>{infos['C001']['fw_major']}.{infos['C001']['fw_minor']}</td><td class='n'>{infos['C044']['fw_major']}.{infos['C044']['fw_minor']}</td></tr>",
        f"<tr><td>서보 버전 (3 · 4번)</td><td class='n'>{infos['C001']['servo_major']}.{infos['C001']['servo_minor']}</td><td class='n'>{infos['C044']['servo_major']}.{infos['C044']['servo_minor']}</td></tr>",
        info_row("받은 전압 (62번)", "volt_V", lambda x: f"{x} V"),
        info_row("최대 전압 설정 (14번)", "max_volt_V", lambda x: f"<b>{x} V</b>"),
        info_row("최대 온도 (13번)", "max_temp", lambda x: f"{x} ℃"),
        info_row("현재 온도 (63번)", "temp", lambda x: f"{x} ℃"),
        info_row("동작 모드 (33번)", "mode"),
        f"<tr><td>P / D / I (21~23번)</td><td class='n'>{infos['C001']['p_gain']} / {infos['C001']['d_gain']} / {infos['C001']['i_gain']}</td><td class='n'>{infos['C044']['p_gain']} / {infos['C044']['d_gain']} / {infos['C044']['i_gain']}</td></tr>",
        info_row("가속도 (41번)", "accel"),
        info_row("최대 가속도 (85번) 공장값", "max_accel_85", lambda x: f"<b>{x}</b>"),
    ])

    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage1_report_template.html"), encoding="utf-8").read()
    out = (tpl.replace("{{POS_SVG}}", pos_svg).replace("{{VEL_SVG}}", vel_svg).replace("{{REG_TABLE}}", reg_table)
           .replace("{{RES_ROWS}}", res_rows).replace("{{INFO_ROWS}}", info_rows)
           .replace("{{BAD_PEAK}}", str(bad["median_peak_rad_s"]))
           .replace("{{BAD_MS}}", str(bad["runs"][0]["sample_ms"])))
    open(OUT, "w", encoding="utf-8").write(out)
    print("written", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
