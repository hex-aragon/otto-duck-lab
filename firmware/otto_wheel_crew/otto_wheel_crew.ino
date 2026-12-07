/*
 * otto_wheel_crew — 바퀴 오또(영현 자율주행 오또) 펌웨어. OTTO CREW 웹(web/otto-crew.html)이 보내는 명령을 그대로 알아듣는다.
 *
 * 걷는 오또(firmware/otto_nano_walk)와 명령 · 대답 형식을 맞췄다. 웹은 고치지 않는다.
 * 원래 올라가 있던 AutoDrivingRobot_Crew 펌웨어는 backup/에 통째로 떠 둠 (되돌리는 법은 README.md).
 *
 * 하드웨어 (원래 펌웨어를 읽어서 알아낸 것):
 *   바퀴   연속회전 서보  왼쪽 D9 · 오른쪽 D10      고개  서보 D11 (90 정면, 클수록 왼쪽)
 *   초음파 Trig D7 · Echo D8                       바닥 센서  A0(왼) · A1(오른), 50 아래 = 반사 적음
 *   블루투스 모듈  소프트시리얼 RX D2 · TX D12 (9600)   USB 시리얼 9600도 같은 명령
 *   도트 표정 · 부저 없음 → e(표정) · n(음) · z(소리)는 조용히 무시
 *
 * 명령 (줄 끝 \n):
 *   w b l r [주기 수]          앞 · 뒤 · 왼쪽 돌기 · 오른쪽 돌기 (기본 4주기)
 *   u s m k [주기 수]          위아래(앞뒤 흔들) · 좌우 흔들 · 문워크 · 까치발(잔걸음)
 *   dn <동작 번호> <ms>        크루 웹 춤: 1 앞 2 뒤 3 왼 4 오 5 updown 6 swing 7 문워크L 8 문워크R
 *                              9 tiptoe 10 bounce 11 wave 12 twist 13 shuffle 14 pose_l 15 pose_r 16 kick
 *   bpm <n>   p <ms>   a <0~100>   show   v <10~100>  바퀴 최고 속도 상한 (EEPROM, 기본 10 — USB 전원용, 고개도 같이 작게)
 *   x · h  멈춤(차렷)          off  서보 힘 빼기          wheels on|off  바퀴 끄고 고개만
 *   mode off|guard|follow|line|react    dist  거리 · 바닥 센서
 *   dbg [on|off]  전압 대답    safe …  (받기만, 항상 천천히 출발)    i  하드웨어 정보
 */
#include <Servo.h>
#include <SoftwareSerial.h>
#include <EEPROM.h>
#include "types.h"

// ── 핀 ──
static const uint8_t WHEEL_L = 9, WHEEL_R = 10, HEAD = 11;
static const uint8_t US_TRIG = 7, US_ECHO = 8;
static const uint8_t LINE_L = A0, LINE_R = A1;
static const uint8_t BT_RX = 2, BT_TX = 12;

// ── 바퀴 보정: 원래 펌웨어 값 그대로 (멈춤점 왼 90 · 오른 88, 오른쪽은 거꾸로 달려 있음) ──
static inline int wheelAngleL(int v) { return 90 + (long)v * 30 / 100; }
static inline int wheelAngleR(int v) { return 88 - v / 4; }

static const int16_t RAMP_PER_TICK = 3;    // 20ms마다 바퀴 속도 최대 변화 (갑자기 켜서 전류가 몰리는 것 막기)
static const int16_t HEAD_PER_TICK = 3;    // 20ms마다 고개 최대 변화 (도)
// 바퀴 최고 속도 상한 % (v 명령, EEPROM 저장). USB 전원만 쓸 때는 낮게: 기본 10 (소리 거의 안 남)
static const uint8_t EE_VMAX_ADDR = 42, EE_VMAX_MAGIC = 0x5C, VMAX_DEFAULT = 10;
uint8_t vmaxPct = VMAX_DEFAULT;

Servo wl, wr, head;
SoftwareSerial bt(BT_RX, BT_TX);

// 대답은 마지막으로 명령을 보낸 쪽(USB 또는 블루투스)으로만. 처음 켤 때는 둘 다.
Stream *replyTo = &Serial;
class Both : public Print {
 public:
  bool all = false;
  size_t write(uint8_t c) override {
    if (all) { Serial.write(c); bt.write(c); return 1; }
    return replyTo->write(c);
  }
} out;

// ── 동작 ──

// 크루 웹 ACTIONS 배열과 같은 순서 · 같은 이름 (웹의 🕺 춤 시험이 "bounce" 글자를 찾음)
const char N0[] PROGMEM = "home", N1[] PROGMEM = "walk_fwd", N2[] PROGMEM = "walk_back", N3[] PROGMEM = "turn_left",
           N4[] PROGMEM = "turn_right", N5[] PROGMEM = "updown", N6[] PROGMEM = "swing", N7[] PROGMEM = "moonwalk_left",
           N8[] PROGMEM = "moonwalk_right", N9[] PROGMEM = "tiptoe", N10[] PROGMEM = "bounce", N11[] PROGMEM = "wave",
           N12[] PROGMEM = "twist", N13[] PROGMEM = "shuffle", N14[] PROGMEM = "pose_l", N15[] PROGMEM = "pose_r",
           N16[] PROGMEM = "kick";
const char *const ACTION_NAMES[ACT_COUNT] PROGMEM = { N0, N1, N2, N3, N4, N5, N6, N7, N8, N9, N10, N11, N12, N13, N14, N15, N16 };
void printActName(uint8_t a) { out.print((const __FlashStringHelper *)pgm_read_ptr(&ACTION_NAMES[a])); }

const char *const MODE_NAMES[M_COUNT] = { "off", "guard", "follow", "line", "react" };

uint16_t periodMs = 1000;   // 한 주기 = 2박
uint8_t  ampPct = 100;      // 세기
bool     wheelsOn = true;
Mode     mode = M_OFF;

Action   curAct = ACT_HOME;
uint32_t actStart = 0, actDuration = 0, lastTick = 0;

// 목표 → 지금 (천천히 따라감)
int16_t tgtF = 0, tgtT = 0, tgtHead = 90;   // 앞뒤 · 회전(+ 오른쪽) · 고개 각도
int16_t curL = 0, curR = 0, curHead = 90;
bool    servosOff = false;

// ── 전압 (otto_nano_walk/debug.h와 같은 방법: 내부 1.1V를 AVcc 기준으로 재서 거꾸로 계산) ──
uint8_t bootResetFlags __attribute__((section(".noinit")));
void grabResetFlags() __attribute__((naked, used, section(".init0")));
void grabResetFlags() { __asm__ __volatile__("sts bootResetFlags, r2\n"); }
static const uint8_t EE_BOOT_ADDR = 40;   // 40~41번지: 켠 횟수 (원래 펌웨어 EEPROM과 겹치지 않게 뒤쪽)
uint16_t vccNow = 0, vccMin = 0xFFFF;
uint16_t readVcc() {
  ADMUX = _BV(REFS0) | 0x0E;
  delay(2);
  ADCSRA |= _BV(ADSC);
  while (bit_is_set(ADCSRA, ADSC)) {}
  uint16_t r = ADC;
  return r ? (uint16_t)(1125300UL / r) : 0;
}
void sampleVcc() { vccNow = readVcc(); if (vccNow && vccNow < vccMin) vccMin = vccNow; }

// ── 서보 ──
void writeWheels(int16_t l, int16_t r) {
  if (!wheelsOn) { l = r = 0; }
  if (l == 0 && r == 0) {   // 멈출 땐 힘을 빼서 슬금슬금 가지 않게 (원래 펌웨어와 같음)
    if (wl.attached()) wl.detach();
    if (wr.attached()) wr.detach();
    return;
  }
  if (!wl.attached()) wl.attach(WHEEL_L);
  if (!wr.attached()) wr.attach(WHEEL_R);
  wl.write(wheelAngleL(l));
  wr.write(wheelAngleR(r));
}
void writeHead(int16_t a) {
  if (!head.attached()) head.attach(HEAD);
  head.write(constrain(a, 2, 178));
}
static inline int16_t stepTo(int16_t cur, int16_t tgt, int16_t maxStep) {
  return cur + constrain(tgt - cur, -maxStep, maxStep);
}
// 20ms마다: 목표 앞뒤 · 회전 → 왼 · 오른 바퀴, 천천히 따라가기
void tickServos() {
  if (servosOff) return;
  int16_t tl = (long)constrain(tgtF + tgtT, -100, 100) * vmaxPct / 100, tr = (long)constrain(tgtF - tgtT, -100, 100) * vmaxPct / 100;
  int16_t nl = stepTo(curL, tl, RAMP_PER_TICK), nr = stepTo(curR, tr, RAMP_PER_TICK);
  if (nl != curL || nr != curR || ((nl || nr) && !wl.attached())) { curL = nl; curR = nr; writeWheels(curL, curR); }
  int16_t nh = stepTo(curHead, tgtHead, HEAD_PER_TICK);
  if (nh != curHead || !head.attached()) { curHead = nh; writeHead(curHead); }
}
void drive(int16_t f, int16_t t, int16_t h) {   // 세기(a) 적용
  tgtF = (long)f * ampPct / 100;
  tgtT = (long)t * ampPct / 100;
  tgtHead = 90 + (long)(h - 90) * ampPct / 100 * max(vmaxPct, (uint8_t)20) / 100;   // 고개도 상한 따라 작게 (최소 20%)
  servosOff = false;
}
void stopAll() { curAct = ACT_HOME; drive(0, 0, 90); }

// 사각파: 주기 w ms 동안 앞 절반 +1, 뒤 절반 -1 (앞뒤로 같은 만큼 → 제자리)
static inline int8_t sqw(uint32_t t, uint32_t w) { return (t % w) < w / 2 ? 1 : -1; }
// 사인 (-100~100)
static inline int16_t snw(uint32_t t, uint32_t w) { return (int16_t)(100.0f * sin(6.2831853f * (float)(t % w) / w)); }

// 동작마다 목표 (춤은 앞뒤 · 좌우가 같은 만큼이라 무대 밖으로 안 나감)
void actionTarget(Action a, uint32_t t) {
  uint32_t P = periodMs, beat = P / 2;
  switch (a) {
    case ACT_WALK_FWD:       drive(100, 0, 90); break;
    case ACT_WALK_BACK:      drive(-100, 0, 90); break;
    case ACT_TURN_LEFT:      drive(0, -100, 115); break;   // 제자리 돌기는 바퀴 둘이 같이 세게 → 고개는 조금만
    case ACT_TURN_RIGHT:     drive(0, 100, 65); break;
    case ACT_UPDOWN:         drive(50 * sqw(t, beat), 0, 90); break;                          // 박마다 앞 · 뒤
    case ACT_SWING:          drive(0, (int32_t)snw(t, P) * 40 / 100, 90 + (int32_t)snw(t, P) * 40 / 100); break;   // 고개 · 몸 좌우
    case ACT_MOONWALK_LEFT:  drive(45 * sqw(t, beat), -25 * sqw(t, beat), 130); break;   // 앞뒤로 미끄러지며 왼쪽 보기 (제자리)
    case ACT_MOONWALK_RIGHT: drive(45 * sqw(t, beat), 25 * sqw(t, beat), 50); break;
    case ACT_TIPTOE:         drive(35 * sqw(t, beat / 2), 0, 90); break;                       // 잔걸음
    case ACT_BOUNCE: {                                                                       // 박 앞부분에 툭 · 툭
      uint32_t ph = t % beat;
      drive(ph < beat / 4 ? 70 : ph < beat / 2 ? -70 : 0, 0, 90);
    } break;
    case ACT_WAVE:           drive(0, (int32_t)snw(t + P / 4, P) * 50 / 100, 90 + (int32_t)snw(t, P) * 45 / 100); break;
    case ACT_TWIST:          drive(0, 80 * sqw(t, beat), 90 - 35 * sqw(t, beat)); break;        // 박마다 좌우로 비틀기
    case ACT_SHUFFLE:        drive(40 * sqw(t, beat), 40 * sqw(t, beat), 90 + 25 * sqw(t, beat)); break;
    case ACT_POSE_L:         drive(0, 0, 140); break;
    case ACT_POSE_R:         drive(0, 0, 40); break;
    case ACT_KICK: {                                                                         // 앞으로 툭 차고 돌아오기
      uint32_t ph = t % P;
      drive(ph < P / 5 ? 100 : ph < 2 * P / 5 ? -100 : 0, 0, 90);
    } break;
    default: drive(0, 0, 90);
  }
}

void startAction(Action a, uint32_t ms, uint8_t times) {
  mode = M_OFF;
  curAct = a;
  actStart = millis();
  actDuration = constrain(ms, 100UL, 60000UL);
  out.print(F("> ")); printActName(a);
  out.print(F(" x")); out.print(times); out.print(F(", 주기 ")); out.print(periodMs); out.println(F("ms"));
}

void tickAction() {
  if (curAct == ACT_HOME) return;
  uint32_t t = millis() - actStart;
  if (t >= actDuration) { stopAll(); out.println(F("> 끝, 차렷")); return; }
  actionTarget(curAct, t);
}

// ── 센서 ──
uint16_t readCm() {
  digitalWrite(US_TRIG, LOW); delayMicroseconds(2);
  digitalWrite(US_TRIG, HIGH); delayMicroseconds(10);
  digitalWrite(US_TRIG, LOW);
  uint32_t us = pulseIn(US_ECHO, HIGH, 25000UL);
  return us ? us / 58 : 0;
}

uint32_t nextSense = 0, reactUntil = 0;
void tickMode() {
  if (mode == M_OFF || millis() < nextSense) return;
  nextSense = millis() + 60;
  if (mode == M_LINE) {   // 원래 펌웨어와 같은 규칙
    int l = analogRead(LINE_L), r = analogRead(LINE_R);
    if (l >= 50 && r >= 50)  drive(80, 0, 90);
    else if (l >= 50)        drive(0, -70, 120);
    else if (r >= 50)        drive(0, 70, 60);
    else                     drive(0, 0, 90);
    return;
  }
  uint16_t d = readCm();
  if (mode == M_GUARD) {
    if (d && d < 20) { drive(-60, -60, 130); nextSense = millis() + 600; }   // 막히면 뒤로 돌며 비켜 가기
    else drive(70, 0, 90);
  } else if (mode == M_FOLLOW) {
    if (!d || d > 50)  drive(0, 0, 90);
    else if (d < 12)   drive(-50, 0, 90);
    else if (d > 20)   drive(50, 0, 90);
    else               drive(0, 0, 90);
  } else if (mode == M_REACT) {
    if (millis() < reactUntil) { uint32_t t = reactUntil - millis(); drive(0, 70 * sqw(t, 500), 90 - 40 * sqw(t, 500)); }
    else if (d && d < 10) { out.println(F("> 반가워!")); reactUntil = millis() + 2000; }
    else drive(0, 0, 90);
  }
}

// ── 명령 ──
void show() {
  out.print(F("주기 ")); out.print(periodMs); out.print(F("ms, 세기 ")); out.print(ampPct);
  out.print(F("%, 모드 ")); out.print(MODE_NAMES[mode]); out.print(F(", 바퀴 ")); out.print(wheelsOn ? F("켬") : F("끔")); out.print(F(", 최고 속도 ")); out.print(vmaxPct); out.println('%');
}

void handle(char *line) {
  char *cmd = strtok(line, " ");
  if (!cmd) return;
  char *a1 = strtok(nullptr, " "), *a2 = strtok(nullptr, " ");
  uint8_t n = a1 ? constrain(atoi(a1), 1, 20) : 4;

  // 크루 웹이 늘 보내지만 바퀴 오또엔 없는 것: 조용히 무시 (대답이 많으면 9600bps가 막힘)
  if (!strcmp(cmd, "e") || !strcmp(cmd, "n") || !strcmp(cmd, "z") || !strcmp(cmd, "mute") || !strcmp(cmd, "unmute") ||
      !strcmp(cmd, "eco") || !strcmp(cmd, "watch")) return;

  if (!strcmp(cmd, "x") || !strcmp(cmd, "h")) { mode = M_OFF; stopAll(); out.println(F("> 차렷")); return; }
  if (!strcmp(cmd, "off")) {
    mode = M_OFF; curAct = ACT_HOME; tgtF = tgtT = 0; curL = curR = 0; servosOff = true;
    wl.detach(); wr.detach(); head.detach(); out.println(F("> 서보 힘 뺌")); return;
  }
  if (!strcmp(cmd, "dn") && a1) {   // dn <동작 번호> <ms>: 차렷 없이 다음 동작
    int ai = atoi(a1);
    if (ai <= ACT_HOME || ai >= ACT_COUNT) return;
    startAction((Action)ai, a2 ? (uint32_t)atol(a2) : periodMs, 1);
    return;
  }
  if (!strcmp(cmd, "bpm") && a1) {
    periodMs = constrain(120000L / max(atoi(a1), 1), 400L, 3000L);
    out.print(F("> BPM ")); out.print(a1); out.print(F(", 주기 ")); out.print(periodMs); out.println(F("ms")); return;
  }
  if (!strcmp(cmd, "p") && a1) { periodMs = constrain(atoi(a1), 400, 3000); show(); return; }
  if (!strcmp(cmd, "a") && a1) { ampPct = constrain(atoi(a1), 0, 100); return; }   // 크루가 동작마다 보냄 → 대답 없음
  if (!strcmp(cmd, "show")) { show(); return; }
  if (!strcmp(cmd, "v") && a1) {   // v <10~100>  바퀴 최고 속도 상한 (EEPROM 저장)
    vmaxPct = constrain(atoi(a1), 10, 100); EEPROM.update(EE_VMAX_ADDR, EE_VMAX_MAGIC); EEPROM.update(EE_VMAX_ADDR + 1, vmaxPct);
    show(); return;
  }
  if (!strcmp(cmd, "safe")) { out.println(F("> 안전: 바퀴 오또는 늘 천천히 출발")); return; }
  if (!strcmp(cmd, "dbg")) {
    sampleVcc();
    out.print(F("> 디버그 기록 끔, 지금 전압 ")); out.print(vccNow); out.print(F("mV, 최저 ")); out.print(vccMin); out.println(F("mV"));
    return;
  }
  if (!strcmp(cmd, "i")) {
    out.println(F("> otto_wheel_crew: 바퀴 D9(왼) D10(오른) · 고개 D11 · 초음파 D7/D8 · 바닥 A0/A1 · BT D2/D12"));
    return;
  }
  if (!strcmp(cmd, "wheels") && a1) {
    wheelsOn = strcmp(a1, "off") != 0;
    if (!wheelsOn) { curL = curR = 0; writeWheels(0, 0); }
    out.println(wheelsOn ? F("> 바퀴 켬") : F("> 바퀴 끔, 고개만 움직여요")); return;
  }
  if (!strcmp(cmd, "mode") && a1) {
    for (uint8_t i = 0; i < M_COUNT; i++) if (!strcmp(a1, MODE_NAMES[i])) {
      stopAll(); mode = (Mode)i; out.print(F("> 센서 모드 ")); out.println(MODE_NAMES[i]); return;
    }
    out.println(F("? mode off | guard | follow | line | react")); return;
  }
  if (!strcmp(cmd, "dist")) {
    uint16_t d = readCm();
    out.print(F("거리 ")); out.print(d); out.print(F("cm, 바닥 왼 ")); out.print(analogRead(LINE_L));
    out.print(F(" / 오른 ")); out.println(analogRead(LINE_R)); return;
  }
  uint32_t dur = (uint32_t)n * periodMs;
  if      (!strcmp(cmd, "w")) startAction(ACT_WALK_FWD, dur, n);
  else if (!strcmp(cmd, "b")) startAction(ACT_WALK_BACK, dur, n);
  else if (!strcmp(cmd, "l")) startAction(ACT_TURN_LEFT, dur, n);
  else if (!strcmp(cmd, "r")) startAction(ACT_TURN_RIGHT, dur, n);
  else if (!strcmp(cmd, "u")) startAction(ACT_UPDOWN, dur, n);
  else if (!strcmp(cmd, "s")) startAction(ACT_SWING, dur, n);
  else if (!strcmp(cmd, "m")) startAction(ACT_MOONWALK_LEFT, dur, n);
  else if (!strcmp(cmd, "k")) startAction(ACT_TIPTOE, dur, n);
  else out.println(F("? 명령: w b l r u s m k x off dn bpm p a show mode dist wheels v dbg i"));
}

// USB · 블루투스 각각 한 줄씩 모으기
char bufU[48], bufB[48];
uint8_t lenU = 0, lenB = 0;
void readPort(Stream &s, char *buf, uint8_t &len) {
  while (s.available()) {
    char c = s.read();
    if (c == '\n' || c == '\r') {
      if (len) { buf[len] = 0; replyTo = &s; handle(buf); len = 0; }
    } else if (len < 47) buf[len++] = c;
  }
}

void setup() {
  Serial.begin(9600);
  bt.begin(9600);
  pinMode(US_TRIG, OUTPUT); pinMode(US_ECHO, INPUT);
  pinMode(LINE_L, INPUT); pinMode(LINE_R, INPUT);
  writeHead(90);

  uint16_t boots = EEPROM.read(EE_BOOT_ADDR) | (EEPROM.read(EE_BOOT_ADDR + 1) << 8);
  if (boots == 0xFFFF) boots = 0;
  boots++;
  EEPROM.update(EE_BOOT_ADDR, boots & 0xFF); EEPROM.update(EE_BOOT_ADDR + 1, boots >> 8);
  uint8_t rst = bootResetFlags | MCUSR; MCUSR = 0;
  readVcc(); sampleVcc();
  if (EEPROM.read(EE_VMAX_ADDR) == EE_VMAX_MAGIC) vmaxPct = constrain(EEPROM.read(EE_VMAX_ADDR + 1), 10, 100);

  out.all = true;
  out.println(F("otto_wheel_crew 준비 (바퀴 오또). 크루 명령(w b l r x dn bpm mode ...)을 받아요"));
  out.print(F("#B boot=")); out.print(boots); out.print(F(" rst=")); out.print(rst, HEX); out.print(F(" vcc=")); out.println(vccNow);
  out.all = false;
}

void loop() {
  readPort(Serial, bufU, lenU);
  readPort(bt, bufB, lenB);
  uint32_t now = millis();
  if (now - lastTick >= 20) {   // 50Hz
    lastTick = now;
    tickAction();
    tickMode();
    tickServos();
  }
}
