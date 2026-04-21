import cv2
import mediapipe as mp


class HandTracker:
    WRIST = 9

    def __init__(self, up_threshold=0.40, down_threshold=0.60, max_hands=2):
        self.up_threshold    = up_threshold
        self.down_threshold  = down_threshold
        self._states         = {}
        self.reps_this_frame = 0

        self.mp_hands = mp.solutions.hands
        self.mp_draw  = mp.solutions.drawing_utils
        self.hands    = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=max_hands,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6,
        )

    def process(self, frame):
        self.reps_this_frame = 0
        h, w = frame.shape[:2]

        rgb     = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        active_ids = set()

        if results.multi_hand_landmarks:
            for idx, (lm, handedness) in enumerate(
                zip(results.multi_hand_landmarks, results.multi_handedness)
            ):
                label   = handedness.classification[0].label
                hand_id = f"{label}_{idx}"
                active_ids.add(hand_id)

                # Draw skeleton
                self.mp_draw.draw_landmarks(
                    frame, lm, self.mp_hands.HAND_CONNECTIONS
                )

                # Gesture state machine
                wrist_y    = lm.landmark[self.WRIST].y
                prev_state = self._states.get(hand_id, "neutral")
                new_state  = prev_state

                if wrist_y < self.up_threshold:
                    new_state = "up"
                elif wrist_y > self.down_threshold:
                    if prev_state == "up":
                        self.reps_this_frame += 1
                    new_state = "down"

                self._states[hand_id] = new_state

                cx = int(lm.landmark[self.WRIST].x * w)
                cy = int(lm.landmark[self.WRIST].y * h)
                color = (0, 255, 0) if new_state == "up" else (0, 100, 255)
                cv2.circle(frame, (cx, cy), 10, color, -1)
                cv2.putText(frame, f"{label}: {new_state}",
                            (cx - 30, cy - 15),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

        for g in set(self._states) - active_ids:
            self._states.pop(g, None)

        return frame, self.reps_this_frame

    def release(self):
        self.hands.close()