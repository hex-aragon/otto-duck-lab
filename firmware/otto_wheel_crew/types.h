// types.h — 아두이노가 함수 원형을 맨 위에 만들어서, 함수 인자로 쓰는 enum은 따로 둔다
#pragma once
#include <Arduino.h>

enum Action : uint8_t {
  ACT_HOME, ACT_WALK_FWD, ACT_WALK_BACK, ACT_TURN_LEFT, ACT_TURN_RIGHT, ACT_UPDOWN, ACT_SWING,
  ACT_MOONWALK_LEFT, ACT_MOONWALK_RIGHT, ACT_TIPTOE, ACT_BOUNCE, ACT_WAVE, ACT_TWIST, ACT_SHUFFLE,
  ACT_POSE_L, ACT_POSE_R, ACT_KICK, ACT_COUNT
};
enum Mode : uint8_t { M_OFF, M_GUARD, M_FOLLOW, M_LINE, M_REACT, M_COUNT };
