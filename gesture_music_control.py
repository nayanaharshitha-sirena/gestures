import cv2
import mediapipe as mp
import time
import subprocess
import math
from collections import deque

# ------------------ MediaPipe setup ------------------
mp_hands = mp.solutions.hands
draw = mp.solutions.drawing_utils
hands = mp_hands.Hands(
    max_num_hands=1,
    min_detection_confidence=0.75,
    min_tracking_confidence=0.75
)

# ------------------ Camera ------------------
cap = cv2.VideoCapture(0)

# ------------------ Gesture timing ------------------
GESTURE_DELAY = 2.0        # delay for discrete gestures
last_gesture_time = 0

# ------------------ Volume calibration ------------------
MIN_PINCH = 40     # fingers very close
MAX_PINCH = 160    # fingers far apart
last_volume = -1

# ------------------ Swipe tracking ------------------
swipe_positions = deque(maxlen=6)

# ------------------ Helper functions ------------------
def detect_fingers(hand):
    tips = [8, 12, 16, 20]
    return [hand.landmark[t].y < hand.landmark[t-2].y for t in tips]

def pinch_distance(hand, w, h):
    x1, y1 = int(hand.landmark[4].x * w), int(hand.landmark[4].y * h)
    x2, y2 = int(hand.landmark[8].x * w), int(hand.landmark[8].y * h)
    return math.hypot(x2 - x1, y2 - y1)

print("🎵 Ultimate Gesture Music Controller Activated")

# ================== MAIN LOOP ==================
while True:
    ok, frame = cap.read()
    if not ok:
        break

    h, w, _ = frame.shape
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(rgb)

    now = time.time()

    if result.multi_hand_landmarks:
        for hand in result.multi_hand_landmarks:
            draw.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

            fingers = detect_fingers(hand)
            d = pinch_distance(hand, w, h)

            # ==================================================
            # 🔊 VOLUME CONTROL (Thumb + Index ONLY, continuous)
            # ==================================================
            if fingers == [True, False, False, False]:
                d = max(MIN_PINCH, min(d, MAX_PINCH))
                volume = int((d - MIN_PINCH) / (MAX_PINCH - MIN_PINCH) * 100)

                if abs(volume - last_volume) >= 3:
                    subprocess.run(
                        ["osascript", "-e", f"set volume output volume {volume}"]
                    )
                    print(f"🔊 VOLUME {volume}")
                    last_volume = volume

                continue  # prevent other gestures

            # ⛔ Delay lock for discrete gestures
            if now - last_gesture_time < GESTURE_DELAY:
                continue

            # ==================================================
            # 🖐 PAUSE (Open palm)
            # ==================================================
            if fingers == [True, True, True, True]:
                subprocess.run(
                    ["osascript", "-e", 'tell application "Music" to pause']
                )
                print("🖐 PAUSE")
                last_gesture_time = now

            # ==================================================
            # ✊ PLAY (Fist)
            # ==================================================
            elif fingers == [False, False, False, False]:
                subprocess.run(
                    ["osascript", "-e", 'tell application "Music" to play']
                )
                print("✊ PLAY")
                last_gesture_time = now

            # ==================================================
            # 🔇 MUTE / UNMUTE (Peace sign)
            # ==================================================
            elif fingers == [True, True, False, False]:
                subprocess.run([
                    "osascript", "-e",
                    'set volume output muted not (output muted of (get volume settings))'
                ])
                print("🔇 MUTE / UNMUTE")
                last_gesture_time = now

            # ==================================================
            # 📤 SHARE (Strong OK pinch)
            # ==================================================
            elif d < 30:
                subprocess.run(
                    ["osascript", "-e", 'tell application "Music" to share current track']
                )
                print("📤 SHARE")
                last_gesture_time = now

            # ==================================================
            # 👉 / 👈 SWIPE (Next / Previous)
            # ==================================================
            cx = int(hand.landmark[9].x * w)
            swipe_positions.append(cx)

            if len(swipe_positions) == 6:
                movement = swipe_positions[-1] - swipe_positions[0]

                if movement > 80:
                    subprocess.run(
                        ["osascript", "-e", 'tell application "Music" to next track']
                    )
                    print("👉 NEXT")
                    last_gesture_time = now
                    swipe_positions.clear()

                elif movement < -80:
                    subprocess.run(
                        ["osascript", "-e", 'tell application "Music" to previous track']
                    )
                    print("👈 PREVIOUS")
                    last_gesture_time = now
                    swipe_positions.clear()

    cv2.imshow("Gesture Music Control", frame)
    if cv2.waitKey(1) & 0xFF == 27:
        break

cap.release()
cv2.destroyAllWindows()