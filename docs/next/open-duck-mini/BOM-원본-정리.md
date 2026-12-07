# Open Duck Mini v2 원본 BOM 정리 (2026-12-08 읽음)

출처: 원본 README의 BOM 구글 시트 (https://docs.google.com/spreadsheets/d/1gq4iWWHEJVgAA_eemkTEsshXqrYlFxXAPwO515KpCJc) CSV로 읽음. 가격은 시트의 유로 값 그대로, 링크는 생략.

| 구분 | 부품 (시트 표기) | 수량 | 단가 € | 비고 (시트 Comment 요약) |
|---|---|---|---|---|
| 전원 | 18650 cell | 2 | 5 | 용량 큰 것, 저자는 3000mAh 30A (Molicel P30B 링크) |
| 전원 | 18650 cell holder | 1 | 4.99 | |
| 전원 | 2S BMS | 1 | 8.4 | |
| 전원 | 5V regulator (UBEC) | 1 | 4 | |
| 전원 | Small power switch | 1 | 4.49 | |
| 전원 | usb-c charger | 1 | 9.99 | |
| 전원 | 2.1mm barrel jack | 2 | 1 | |
| 전원 | XT15? XT30? | 1쌍 | 0.5~8 | |
| 제어 | IMU (BNO055) | 1 | 40 | 더 싼 대안 찾는 중 |
| 제어 | Raspberry pi zero 2w | 1 | 26.08 | |
| 제어 | SD card | 1 | 10 | |
| 제어 | Servo control board (Waveshare bus servo adapter A) | 1 | 5 | ✅ 보유 |
| 제어 | **Feetech 7.4v STS 3215** | **14** | 14 | "7.4V 버전, 19kg.cm라고도 부름" = C001 |
| 제어 | Feet contact switches (SS-10) | 4 | 1 | |
| 제어 | 9g servos | 2 | 3.33 | (안테나 등 표정용으로 보임) |
| 기타 | 3D printing M3 inserts | 1봉 | 5.99 | 크기 표기 없음 |
| 기타 | Standard PLA | 약 500g | 20 | |
| 기타 | TPU | 조금 | 0 | 발바닥 |
| 기타 | Cable sheath | 1 | 9 | |
| 기타 | micro usb ↔ usb-c 15cm / 50cm | 각 1 | 7 / 6 | |
| 기타 | Bearing | 3 | 3.5 | 크기 표기 없음 |
| 표정 | 프로젝터 반사판 · 스피커 · LED · 마이크 · 눈 확산판 · 앰프 · 파이 카메라 | | | 선택 |

시트 합계: 398.1 € (표정 부품 포함 432.34 €). 나사는 시트에 없음(조립 안내에 M3×6 등 일부만 나옴).

## 2단계(왼다리, PC로 구동)에 필요한 것만
- STS3215 C001 × 4 (+예비 1) — C044 교환되면 × 3 (+1)
- 3D 출력물: 왼다리 분량 (2단계-준비.html 4장)
- M3 열 인서트 + 납땜 인두(인서트 박는 용도), M3 나사(M3×6 등, CAD로 수량 확인)
- 벤치 전원 (BOM에 없음 — 배터리 대신 시험용) + 보드 나사 단자로 가는 전선
- 지금 필요 없음: 파이 · SD · IMU · 배터리 관련 · 표정 부품 (3단계 이후)
