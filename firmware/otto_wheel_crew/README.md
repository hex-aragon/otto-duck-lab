# otto_wheel_crew — 바퀴 오또용 크루 펌웨어

영현 바퀴 오또(자율주행)가 OTTO CREW 웹(`web/otto-crew.html`)에 **웹 수정 없이** 붙도록 새로 만든 펌웨어.
걷는 오또 펌웨어(`firmware/otto_nano_walk`)는 건드리지 않았다.

## 하드웨어 (원래 펌웨어 바이너리를 읽어서 알아냄)

| 부품 | 핀 | 비고 |
|---|---|---|
| 왼쪽 바퀴 (연속회전 서보) | D9 | 멈춤 90, `90 + 속도×0.3` |
| 오른쪽 바퀴 (연속회전 서보) | D10 | 멈춤 88, `88 − 속도/4` (거꾸로 달림) |
| 고개 서보 | D11 | 90 정면, 클수록 왼쪽 |
| 초음파 | Trig D7 · Echo D8 | |
| 바닥 센서 | A0 왼 · A1 오른 | 50 기준 |
| 블루투스 모듈 | 소프트시리얼 RX D2 · TX D12, 9600 | USB 시리얼 9600도 같은 명령 |
| 도트 · 부저 | 없음 | `e` · `n` · `z`는 조용히 무시 |

## 크루 웹과 맞춘 것

- `dn <번호> <ms>` 번호 = 크루 `ACTIONS` 순서, 대답 `> bounce x1, 주기 …ms` (🕺 춤 시험 통과)
- `e <표정>` 받아도 안 움직임 (원래 펌웨어는 위아래 1초 움직였음)
- `dbg` → `지금 전압 ####mV` (크루에 전압 표시), 켤 때 `#B boot=… vcc=…`
- 바퀴 속도는 20ms마다 최대 3씩만 바뀜 → 갑자기 전류가 몰려 재부팅되던 것 줄이기
- `v <10~100>` 바퀴 최고 속도 상한 (EEPROM 저장, 기본 10% — USB 전원만 쓸 때 소리 · 전류 줄이기, 고개도 같이 작게). 건전지 달면 `v 100`
- 춤 동작은 앞뒤 · 좌우가 같은 만큼이라 제자리에서 춤춤

## 올리기 (Nano 새 부트로더)

```
arduino-cli compile --fqbn arduino:avr:nano:cpu=atmega328 firmware/otto_wheel_crew
arduino-cli upload  --fqbn arduino:avr:nano:cpu=atmega328 -p COM23 firmware/otto_wheel_crew
```

## 원래 펌웨어(AutoDrivingRobot_Crew)로 되돌리기

`backup/`에 2026-12-04에 떠 둔 원본 플래시 · EEPROM이 있다.

```
avrdude -C <avrdude.conf> -p atmega328p -c arduino -P COM23 -b 115200 ^
  -U flash:w:backup/AutoDrivingRobot_Crew_flash.hex:i -U eeprom:w:backup/AutoDrivingRobot_Crew_eeprom.hex:i
```

(avrdude는 `%LOCALAPPDATA%\Arduino15\packages\arduino\tools\avrdude\8.0.0-arduino1\` 안에 있음)
