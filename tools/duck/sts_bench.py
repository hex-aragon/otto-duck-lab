"""sts_bench.py — STS3215 서보 1단계 책상 시험 (Open Duck Mini v2 준비).

Waveshare Bus Servo Adapter (A) 같은 USB 버스 서보 보드에 STS3215를 꽂고,
Runtime 설치 없이 pyserial만으로 ID 설정 · 레지스터 백업 · 속도 측정을 한다.

  python tools\\duck\\sts_bench.py ports                       # COM 포트 목록
  python tools\\duck\\sts_bench.py COM5 scan                   # 꽂힌 서보 ID 찾기
  python tools\\duck\\sts_bench.py COM5 info  --id 1           # 펌웨어 · 전압 · 설정 보기
  python tools\\duck\\sts_bench.py COM5 backup --id 1          # 레지스터 0~90 저장 (바꾸기 전에 꼭)
  python tools\\duck\\sts_bench.py COM5 setid --id 1 --new 22  # ID 바꾸기 (서보 하나만 꽂고)
  python tools\\duck\\sts_bench.py COM5 speed --id 22          # 무부하 최고 속도 · 지연 측정
  python tools\\duck\\sts_bench.py COM5 set85 --id 22 --value 0  # 레지스터 85(최대 가속도) 바꾸기
  python tools\\duck\\sts_bench.py COM5 move --ids 22,23 --deg 180   # 여러 서보를 같은 각도로 (0~360°, 180=가운데)
  python tools\\duck\\sts_bench.py COM5 check --ids 20,21,22,23,24   # 다리 5개 상태 한 표로 (관문 2 전)
  python tools\\duck\\sts_bench.py COM5 flex  --ids 20,21,22,23,24   # 관문 2: 5분 굽혔다 펴기, 60℃·걸림 자동 판정
  python tools\\duck\\sts_bench.py selftest                    # 하드웨어 없이 패킷 계산 확인

결과(JSON · CSV)는 docs/next/open-duck-mini/시험결과/ 에 쌓인다.
주의: 혼에 아무것도 달지 말 것(무부하). 전원은 7.4V 이하. 전원 켠 채 선 꽂고 빼지 않기.
"""
import argparse, json, math, os, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "docs", "next", "open-duck-mini", "시험결과")

# ── STS3215 레지스터 (Feetech SMS/STS 표, 리틀 엔디언) ──────────────────
REG = {  # 이름: (주소, 바이트 수)
    "fw_major": (0, 1), "fw_minor": (1, 1), "servo_major": (3, 1), "servo_minor": (4, 1),
    "id": (5, 1), "baud": (6, 1), "min_angle": (9, 2), "max_angle": (11, 2),
    "max_temp": (13, 1), "max_volt": (14, 1), "min_volt": (15, 1), "max_torque": (16, 2),
    "p_gain": (21, 1), "d_gain": (22, 1), "i_gain": (23, 1), "offset": (31, 2), "mode": (33, 1),
    "torque_enable": (40, 1), "accel": (41, 1), "goal_pos": (42, 2), "goal_time": (44, 2),
    "goal_speed": (46, 2), "torque_limit": (48, 2), "lock": (55, 1),
    "pos": (56, 2), "speed": (58, 2), "load": (60, 2), "volt": (62, 1), "temp": (63, 1),
    "moving": (66, 1), "current": (69, 2),
    "max_accel_85": (85, 1),  # 1바이트! 2바이트로 쓰면 86번까지 덮어씀 (rustypot PR #129)
}
STEPS = 4096                      # 한 바퀴 = 4096 스텝
RAD_PER_STEP = 2 * math.pi / STEPS
BAUDS = {0: 1000000, 1: 500000, 2: 250000, 3: 128000, 4: 115200, 5: 76800, 6: 57600, 7: 38400}


def checksum(body):
    return (~sum(body)) & 0xFF


def packet(sid, instr, params=b""):
    body = bytes([sid, len(params) + 2, instr]) + bytes(params)
    return b"\xff\xff" + body + bytes([checksum(body)])


def signed15(v):  # STS: 15번째 비트가 방향(부호)
    return -(v & 0x7FFF) if v & 0x8000 else v


class Bus:
    PING, READ, WRITE = 1, 2, 3

    def __init__(self, port, baud=1000000):
        import serial
        self.s = serial.Serial(port, baud, timeout=0.02)

    def close(self):
        self.s.close()

    def _txrx(self, sid, instr, params=b"", want=True):
        self.s.reset_input_buffer()
        self.s.write(packet(sid, instr, params))
        if not want or sid == 0xFE:
            return None
        return self._read_reply(sid)

    def _read_reply(self, sid):
        # read(64)는 64바이트가 올 때까지 timeout만큼 기다려 느리다(샘플 30ms).
        # 도착한 만큼만 바로 읽어 응답 한 번을 1~2ms 안에 끝낸다.
        buf, end = b"", time.perf_counter() + 0.05
        while time.perf_counter() < end:
            n = self.s.in_waiting
            if not n:
                continue
            buf += self.s.read(n)
            i = buf.find(b"\xff\xff")
            if i >= 0 and len(buf) >= i + 4:
                n = buf[i + 3]
                if len(buf) >= i + 4 + n:
                    pkt = buf[i + 2:i + 4 + n]          # ID LEN ERR PARAMS CHK
                    if checksum(pkt[:-1]) != pkt[-1] or pkt[0] != sid:
                        return None
                    return pkt[2], pkt[3:-1]            # (오류 바이트, 데이터)
        return None

    def ping(self, sid):
        return self._txrx(sid, self.PING) is not None

    def read(self, sid, addr, n, tries=3):
        for _ in range(tries):  # 건전지 전압이 낮으면 응답을 가끔 놓친다 → 다시 묻기
            r = self._txrx(sid, self.READ, bytes([addr, n]))
            if r is not None and len(r[1]) == n:
                return r[1]
            time.sleep(0.005)
        raise IOError(f"ID {sid} 주소 {addr} 읽기 실패")

    def write(self, sid, addr, data, tries=3):
        for _ in range(tries):  # 같은 값을 다시 써도 안전하다
            r = self._txrx(sid, self.WRITE, bytes([addr]) + bytes(data))
            if sid == 0xFE or r is not None:
                return
            time.sleep(0.01)
        raise IOError(f"ID {sid} 주소 {addr} 쓰기 응답 없음")

    def get(self, sid, name):
        a, n = REG[name]
        d = self.read(sid, a, n)
        return d[0] if n == 1 else d[0] | d[1] << 8

    def set(self, sid, name, value):
        a, n = REG[name]
        self.write(sid, a, [value & 0xFF] if n == 1 else [value & 0xFF, value >> 8 & 0xFF])

    def eeprom(self, sid, name, value):
        """EEPROM 값은 잠금(55) 풀고 쓰고 다시 잠가야 전원을 꺼도 남는다."""
        self.set(sid, "lock", 0)
        self.set(sid, name, value)
        new_id = value if name == "id" else sid
        time.sleep(0.02)
        self.set(new_id, "lock", 1)


# ── 명령들 ─────────────────────────────────────────────────────────────
def save(name, obj):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, time.strftime("%Y%m%d-%H%M%S-") + name)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, indent=2))
    print(f"  저장: {os.path.relpath(path, ROOT)}")
    return path


def cmd_ports(_):
    from serial.tools import list_ports
    for p in list_ports.comports():
        print(f"{p.device:8} {p.description}  (VID:PID {p.vid and hex(p.vid)}:{p.pid and hex(p.pid)})")
    print("Bus Servo Adapter (A)를 꽂았다 뺐다 하면서 새로 생기는 포트를 찾으세요.")


def cmd_scan(a):
    bus = Bus(a.port, a.baud)
    found = [i for i in range(0, 254) if bus.ping(i)]
    print(f"{a.baud}bps에서 찾은 ID: {found or '없음'}")
    if not found:
        print("  → 전원(6~7.4V) 켰는지, 점퍼가 B(USB)인지, 선 방향이 맞는지 확인. 다른 속도는 --baud 로.")
    bus.close()
    return found


def read_info(bus, sid):
    info = {}
    for k in ["fw_major", "fw_minor", "servo_major", "servo_minor", "id", "baud", "min_angle",
              "max_angle", "max_temp", "max_volt", "min_volt", "max_torque", "p_gain", "d_gain",
              "i_gain", "offset", "mode", "accel", "max_accel_85", "torque_limit", "pos", "volt",
              "temp", "current"]:
        info[k] = bus.get(sid, k)
    info["volt_V"] = info["volt"] / 10
    info["max_volt_V"] = info["max_volt"] / 10
    info["baud_bps"] = BAUDS.get(info["baud"])
    info["pos_deg"] = round(signed15(info["pos"]) * 360 / STEPS, 1)
    return info


def cmd_info(a):
    bus = Bus(a.port, a.baud)
    info = read_info(bus, a.id)
    bus.close()
    print(f"ID {a.id}: 펌웨어 {info['fw_major']}.{info['fw_minor']} · 서보 {info['servo_major']}.{info['servo_minor']}")
    print(f"  전압 {info['volt_V']}V (최대 설정 {info['max_volt_V']}V) · 온도 {info['temp']}℃ · 위치 {info['pos_deg']}°")
    print(f"  모드 {info['mode']} (0=위치) · P/D/I {info['p_gain']}/{info['d_gain']}/{info['i_gain']}")
    print(f"  가속도(41) {info['accel']} · 최대 가속도(85) {info['max_accel_85']} · 각도 제한 {info['min_angle']}~{info['max_angle']}")
    if a.save:
        save(f"info-id{a.id}.json", info)
    return info


def cmd_backup(a):
    bus = Bus(a.port, a.baud)
    dump = {}
    for addr in range(0, 91):
        try:
            dump[addr] = bus.read(a.id, addr, 1)[0]
        except IOError:
            dump[addr] = None
    bus.close()
    print(f"ID {a.id} 레지스터 0~90 읽음 (실패 {sum(v is None for v in dump.values())}개)")
    save(f"backup-id{a.id}.json", {"id": a.id, "registers": dump})


def cmd_setid(a):
    bus = Bus(a.port, a.baud)
    found = [i for i in range(0, 254) if bus.ping(i)]
    if found != [a.id]:
        bus.close()
        sys.exit(f"버스에서 찾은 ID {found}. 서보를 하나만 꽂고, 그 ID가 --id({a.id})와 같아야 합니다.")
    bus.set(a.id, "torque_enable", 0)
    bus.eeprom(a.id, "id", a.new)
    time.sleep(0.05)
    ok = any(bus.ping(a.new) or time.sleep(0.05) for _ in range(5))  # 바꾼 직후 잠깐 응답이 늦다
    bus.close()
    print(f"ID {a.id} → {a.new}: {'성공 ✅' if ok else '응답 없음 ❌ (전원 껐다 켜고 scan 해 보세요)'}")


def cmd_set85(a):
    bus = Bus(a.port, a.baud)
    before = bus.get(a.id, "max_accel_85")
    bus.set(a.id, "torque_enable", 0)
    bus.eeprom(a.id, "max_accel_85", a.value)
    after = bus.get(a.id, "max_accel_85")
    bus.close()
    print(f"ID {a.id} 레지스터 85: {before} → {after}")


def move_and_sample(bus, sid, goal, dur):
    """목표 위치 명령을 보내고 dur초 동안 (시간, 위치) 기록."""
    t0 = time.perf_counter()
    # 42~47: 목표 위치(2) · 시간(2)=0 · 속도(2)
    bus.write(sid, 42, [goal & 0xFF, goal >> 8, 0, 0, 0, 0])
    samples = []
    while (t := time.perf_counter() - t0) < dur:
        try:
            samples.append((t, signed15(bus.get(sid, "pos"))))
        except IOError:
            pass
    return samples


def analyze(samples, start, goal):
    span = goal - start
    d = lambda p: (p - start) / span      # 0 → 1 진행률
    t_move = next((t for t, p in samples if d(p) > 0.02), None)
    t10 = next((t for t, p in samples if d(p) >= 0.1), None)
    t90 = next((t for t, p in samples if d(p) >= 0.9), None)
    # 최고 속도: 약 15ms 창으로 기울기 계산 (샘플 잡음 줄이기)
    best = 0.0
    for i in range(len(samples)):
        for j in range(i + 1, len(samples)):
            if samples[j][0] - samples[i][0] >= 0.015:
                v = abs(samples[j][1] - samples[i][1]) * RAD_PER_STEP / (samples[j][0] - samples[i][0])
                best = max(best, v)
                break
    dt = [b[0] - a[0] for a, b in zip(samples, samples[1:])]
    return {
        "peak_rad_s": round(best, 2), "peak_rpm": round(best * 60 / (2 * math.pi), 1),
        "first_move_ms": t_move and round(t_move * 1000), "rise_10_90_ms": t10 and t90 and round((t90 - t10) * 1000),
        "reach_90_ms": t90 and round(t90 * 1000), "final_deg": round(samples[-1][1] * 360 / STEPS, 1) if samples else None,
        "samples": len(samples), "sample_ms": round(sum(dt) / len(dt) * 1000, 2) if dt else None,
    }


def cmd_speed(a):
    bus = Bus(a.port, a.baud)
    sid = a.id
    info = read_info(bus, sid)
    if info["mode"] != 0:
        bus.close()
        sys.exit(f"모드가 {info['mode']}입니다. 위치 모드(0)에서만 측정합니다.")
    lo = int(STEPS / 2 - a.angle / 360 * STEPS / 2)
    hi = int(STEPS / 2 + a.angle / 360 * STEPS / 2)
    print(f"ID {sid}: 펌웨어 {info['fw_major']}.{info['fw_minor']} · {info['volt_V']}V · 85번={info['max_accel_85']} · 41번={info['accel']}")
    print(f"  {a.angle}° 왕복 {a.reps}번 ({lo}↔{hi} 스텝). 혼에 아무것도 없는지 확인하세요.")
    try:
        bus.set(sid, "accel", 0)                       # 41번 0 = 가속 제한 없음
        bus.set(sid, "torque_enable", 1)
        move_and_sample(bus, sid, lo, 1.0)             # 시작 자리로
        runs, rows = [], ["rep,dir,t_s,pos_step"]
        for r in range(a.reps):
            for start, goal, name in ((lo, hi, "up"), (hi, lo, "down")):
                s = move_and_sample(bus, sid, goal, a.dur)
                res = analyze(s, start, goal); res["dir"] = name
                runs.append(res)
                rows += [f"{r},{name},{t:.5f},{p}" for t, p in s]
                print(f"  {r + 1}-{name:4}: 최고 {res['peak_rad_s']} rad/s ({res['peak_rpm']} rpm) · "
                      f"첫 움직임 {res['first_move_ms']}ms · 90% 도달 {res['reach_90_ms']}ms · 샘플 {res['sample_ms']}ms")
        volt_loaded = bus.get(sid, "volt") / 10
    finally:
        bus.set(sid, "torque_enable", 0)               # 끝나면 힘 빼기
        bus.close()
    peak = sorted(r["peak_rad_s"] for r in runs)[len(runs) // 2]
    print(f"\n  중앙값 최고 속도 {peak} rad/s  (정책 가정 5.24 · 이슈 #48 C001 실측 약 2.7)")
    result = {"id": sid, "label": a.label, "info": info, "angle_deg": a.angle, "volt_after_V": volt_loaded,
              "median_peak_rad_s": peak, "runs": runs, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    tag = f"speed-id{sid}-r85_{info['max_accel_85']}" + (f"-{a.label}" if a.label else "")
    save(tag + ".json", result)
    save(tag + ".csv", "\n".join(rows) + "\n")


def cmd_move(a):
    """여러 서보를 같은 목표 각도로 보내고, --hold초 뒤 도착 위치를 보여 준 다음 힘을 뺀다."""
    ids = [int(x) for x in a.ids.split(",")]
    goal = max(0, min(4095, round(a.deg / 360 * STEPS)))
    bus = Bus(a.port, a.baud)
    try:
        for i in ids:
            bus.set(i, "accel", 0)
            bus.set(i, "torque_enable", 1)
        for i in ids:
            bus.write(i, 42, [goal & 0xFF, goal >> 8, 0, 0, 0, 0])
        time.sleep(a.hold)
        for i in ids:
            p = signed15(bus.get(i, "pos"))
            print(f"ID {i}: 목표 {a.deg}° → 현재 {p * 360 / STEPS:.1f}° · {bus.get(i, 'volt') / 10}V · {bus.get(i, 'temp')}℃")
    finally:
        for i in ids:
            try:
                bus.set(i, "torque_enable", 0)
            except IOError:
                pass
        bus.close()


LEG_NAMES = {0: "hip_yaw", 1: "hip_roll", 2: "hip_pitch", 3: "knee", 4: "ankle"}   # ID 끝자리 (20~24, 10~14)


def joint_name(sid):
    side = {1: "오른", 2: "왼"}.get(sid // 10, "")
    return f"{side} {LEG_NAMES.get(sid % 10, '?')}".strip() if side else f"ID{sid}"


def cmd_check(a):
    """다리 서보 여러 개를 한 번에 확인: 응답 · 전압 · 온도 · 위치 · 85번 · 모드."""
    ids = [int(x) for x in a.ids.split(",")]
    bus = Bus(a.port, a.baud)
    rows, bad = [], []
    print(f"{'ID':>3} {'관절':12} {'전압':>6} {'온도':>5} {'위치':>7} {'85번':>5} {'모드':>4}")
    for i in ids:
        if not bus.ping(i):
            print(f"{i:>3} {joint_name(i):12} 응답 없음 ❌")
            bad.append(f"ID {i} 응답 없음")
            rows.append({"id": i, "ok": False})
            continue
        v, t = bus.get(i, "volt") / 10, bus.get(i, "temp")
        pos = round(signed15(bus.get(i, "pos")) * 360 / STEPS, 1)
        r85, mode = bus.get(i, "max_accel_85"), bus.get(i, "mode")
        print(f"{i:>3} {joint_name(i):12} {v:>5}V {t:>4}℃ {pos:>6}° {r85:>5} {mode:>4}")
        if r85 != 0: bad.append(f"ID {i} 85번={r85} (0으로: set85 --id {i} --value 0)")
        if mode != 0: bad.append(f"ID {i} 모드={mode} (위치 모드 0이어야 함)")
        if t >= 50: bad.append(f"ID {i} 이미 {t}℃ — 식힌 뒤 시험")
        if not 6.0 <= v <= 8.0: bad.append(f"ID {i} 전압 {v}V (6.0~8.0V 밖)")
        rows.append({"id": i, "ok": True, "joint": joint_name(i), "volt_V": v, "temp_C": t,
                     "pos_deg": pos, "r85": r85, "mode": mode})
    bus.close()
    print("\n" + ("모두 정상 ✅ → flex 시험으로" if not bad else "확인할 것:\n  - " + "\n  - ".join(bad)))
    if a.save:
        save("check-" + "_".join(map(str, ids)) + ".json", {"rows": rows, "problems": bad})
    return bad


def flex_target(center, amp, t, period, ramp=2.0):
    """가운데(center)에서 ±amp 만큼 사인파로 굽혔다 펴기. 처음 ramp초는 진폭을 천천히 키운다."""
    k = min(1.0, t / ramp) if ramp > 0 else 1.0
    return center + k * amp * math.sin(2 * math.pi * t / period)


def cmd_flex(a):
    """관문 2: 지금 자세를 가운데로 두고 --amp° 만큼 --minutes분 굽혔다 펴기.
    60℃ 이상, 목표와 실제가 --err° 넘게 0.5초 이상 벌어짐(걸림), 응답 끊김이면 바로 멈추고 힘을 뺀다."""
    ids = [int(x) for x in a.ids.split(",")]
    amp = a.amp / 360 * STEPS
    err_lim = a.err / 360 * STEPS
    bus = Bus(a.port, a.baud)
    centers, log, peak_t, peak_i = {}, ["t_s,id,goal_step,pos_step,temp_C,volt_V,current_raw,load_raw"], {}, {}
    reason, t0, stuck_since = None, None, {}
    try:
        for i in ids:
            if not bus.ping(i):
                sys.exit(f"ID {i} 응답 없음. 먼저 check 로 확인하세요.")
            centers[i] = signed15(bus.get(i, "pos"))
            bus.set(i, "accel", 0)
            bus.set(i, "torque_limit", a.torque)          # RAM 값: 전원 끄면 원래대로
            bus.write(i, 42, [centers[i] & 0xFF, centers[i] >> 8 & 0xFF, 0, 0, 0, 0])
            bus.set(i, "torque_enable", 1)
            peak_t[i], peak_i[i] = bus.get(i, "temp"), 0
        print(f"관문 2 시작: {ids} · ±{a.amp}° · 주기 {a.period}s · {a.minutes}분 · 토크 제한 {a.torque}/1000")
        print("  멈추려면 Ctrl+C (힘은 자동으로 빠짐). 다리 근처에 손 두지 마세요.")
        t0 = time.perf_counter()
        next_stat, total = 0.0, a.minutes * 60
        while (t := time.perf_counter() - t0) < total:
            goal = {}
            for i in ids:
                g = int(round(flex_target(centers[i], amp, t, a.period)))
                g = max(0, min(4095, g))
                goal[i] = g
                bus.write(i, 42, [g & 0xFF, g >> 8 & 0xFF, 0, 0, 0, 0])
            for i in ids:
                p = signed15(bus.get(i, "pos"))
                if abs(p - goal[i]) > err_lim:
                    stuck_since.setdefault(i, t)
                    if t - stuck_since[i] > 0.5:
                        reason = f"걸림: ID {i}({joint_name(i)}) 목표와 {abs(p - goal[i]) * 360 / STEPS:.1f}° 차이가 0.5초 넘게"
                else:
                    stuck_since.pop(i, None)
                log_row = [f"{t:.3f}", i, goal[i], p]
                if t >= next_stat:
                    tc, v, cur = bus.get(i, "temp"), bus.get(i, "volt") / 10, bus.get(i, "current")
                    load = bus.get(i, "load") & 0x3FF
                    peak_t[i], peak_i[i] = max(peak_t[i], tc), max(peak_i[i], cur)
                    log_row += [tc, v, cur, load]
                    if tc >= a.max_temp:
                        reason = f"과열: ID {i}({joint_name(i)}) {tc}℃ ≥ {a.max_temp}℃"
                else:
                    log_row += ["", "", "", ""]
                log.append(",".join(map(str, log_row)))
            if t >= next_stat:
                temps = " ".join(f"{i}:{peak_t[i]}℃" for i in ids)
                print(f"  {int(t // 60)}분 {int(t % 60):02d}초  최고 온도 {temps}")
                next_stat += 10.0
            if reason:
                break
            time.sleep(0.01)
    except KeyboardInterrupt:
        reason = "사용자가 Ctrl+C로 멈춤"
    except IOError as e:
        reason = f"통신 끊김: {e}"
    finally:
        for i in ids:
            try:
                bus.set(i, "torque_enable", 0)
                bus.set(i, "torque_limit", 1000)
            except IOError:
                pass
        bus.close()
    ran = round(time.perf_counter() - t0, 1) if t0 else 0
    passed = reason is None and ran >= a.minutes * 60 - 1
    print(f"\n{'관문 2 통과 ✅' if passed else '관문 2 실패 ❌ — ' + str(reason)}  ({ran}초)")
    for i in ids:
        print(f"  ID {i} {joint_name(i):12} 최고 {peak_t[i]}℃ · 최대 전류 약 {peak_i[i] * 6.5 / 1000:.2f}A")
    summary = {"ids": ids, "amp_deg": a.amp, "period_s": a.period, "minutes": a.minutes, "torque_limit": a.torque,
               "ran_s": ran, "passed": passed, "stop_reason": reason,
               "peak_temp_C": peak_t, "peak_current_A": {i: round(peak_i[i] * 6.5 / 1000, 2) for i in ids},
               "centers_deg": {i: round(c * 360 / STEPS, 1) for i, c in centers.items()},
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    tag = "flex-" + "_".join(map(str, ids)) + (f"-{a.label}" if a.label else "")
    save(tag + ".json", summary)
    save(tag + ".csv", "\n".join(log) + "\n")
    return passed


def cmd_selftest(_):
    assert packet(1, 1) == bytes.fromhex("ffff010201fb"), packet(1, 1).hex()          # PING ID1
    assert packet(1, 2, bytes([56, 2])) == bytes.fromhex("ffff0104023802be")          # 위치 읽기
    assert signed15(0x8005) == -5 and signed15(5) == 5
    fake = [(i * 0.002, int(1024 + min(1, max(0, (i - 10) / 100)) * 2048)) for i in range(200)]
    r = analyze(fake, 1024, 3072)
    assert 15 <= r["first_move_ms"] <= 30, r
    assert abs(r["peak_rad_s"] - 2048 * RAD_PER_STEP / 0.2) < 0.3, r                  # 180°/0.2s ≈ 15.7
    assert flex_target(2048, 100, 0, 2) == 2048                                       # 시작은 가운데
    assert abs(flex_target(2048, 100, 2.5, 2) - 2148) < 1e-6                          # 진폭 다 키운 뒤 꼭대기
    assert abs(flex_target(2048, 100, 0.5, 2) - 2073) < 1e-6                          # 처음 2초는 천천히
    assert joint_name(23) == "왼 knee" and joint_name(10) == "오른 hip_yaw"
    print("selftest 통과 ✅", r)


def main():
    try:  # 한글 윈도우 콘솔(cp949)에서 이모지가 오류 내지 않게
        sys.stdout.reconfigure(errors="replace")
    except AttributeError:
        pass
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", help="COM 포트 (예: COM5) 또는 ports / selftest")
    ap.add_argument("cmd", nargs="?", choices=["scan", "info", "backup", "setid", "set85", "speed", "move", "check", "flex"])
    ap.add_argument("--baud", type=int, default=1000000)
    ap.add_argument("--id", type=int, default=1)
    ap.add_argument("--new", type=int, help="setid: 새 ID")
    ap.add_argument("--value", type=int, help="set85: 새 값 (0~254)")
    ap.add_argument("--angle", type=float, default=180, help="speed: 왕복 각도 (기본 180°)")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--dur", type=float, default=2.0, help="speed: 한 번 움직일 때 기록 시간(초)")
    ap.add_argument("--label", default="", help="결과 파일 이름표 (예: C001-7.4V)")
    ap.add_argument("--ids", default="20,21,22,23,24", help="move · check · flex: 서보 번호들 (기본 왼다리 20~24)")
    ap.add_argument("--deg", type=float, default=180, help="move: 목표 각도 0~360 (180 = 가운데)")
    ap.add_argument("--hold", type=float, default=1.5, help="move: 힘을 주고 있을 시간(초)")
    ap.add_argument("--save", action="store_true", help="info · check: JSON으로 저장")
    ap.add_argument("--amp", type=float, default=10, help="flex: 굽히는 폭 ±도 (기본 10°, 처음엔 작게)")
    ap.add_argument("--period", type=float, default=2.0, help="flex: 한 번 굽혔다 펴는 시간(초)")
    ap.add_argument("--minutes", type=float, default=5, help="flex: 시험 시간(분, 관문 2는 5)")
    ap.add_argument("--torque", type=int, default=500, help="flex: 토크 제한 0~1000 (기본 500 = 절반)")
    ap.add_argument("--err", type=float, default=12, help="flex: 이만큼(°) 못 따라가면 걸림으로 판정")
    ap.add_argument("--max-temp", type=int, default=60, help="flex: 이 온도(℃) 이상이면 멈춤")
    a = ap.parse_args()
    if a.port in ("ports", "selftest"):
        return {"ports": cmd_ports, "selftest": cmd_selftest}[a.port](a)
    if not a.cmd:
        ap.error("명령이 필요합니다 (scan/info/backup/setid/set85/speed/move/check/flex)")
    if a.cmd == "setid" and a.new is None or a.cmd == "set85" and a.value is None:
        ap.error("setid는 --new, set85는 --value 가 필요합니다")
    {"scan": cmd_scan, "info": cmd_info, "backup": cmd_backup, "setid": cmd_setid,
     "set85": cmd_set85, "speed": cmd_speed, "move": cmd_move, "check": cmd_check, "flex": cmd_flex}[a.cmd](a)


if __name__ == "__main__":
    main()
