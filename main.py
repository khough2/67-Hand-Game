"""
67 Hand Game
-------------
Raise and lower your hands to earn 67s.
Build combos for multipliers. Buy upgrades to go viral.

Controls:
  Raise + lower hand  →  earn 67s
  1 / 2 / 3 / 4 / 5  →  buy upgrades
  Q or ESC            →  quit
"""

import cv2
from hand_tracker import HandTracker
from game_state   import GameState, UPGRADES
from ui           import render_hud, show_rep_flash


def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam. Try changing VideoCapture(0) to (1).")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    tracker = HandTracker(up_threshold=0.40, down_threshold=0.60, max_hands=2)
    gs      = GameState()

    flash_frames  = 0
    flash_pts     = 0
    flash_mult    = 1.0

    print("67 Hand Game started! Press Q or ESC to quit.")

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Failed to grab frame.")
            break

        frame = cv2.flip(frame, 1)

        # ── hand tracking ────────────────────────────────────────────────
        frame, reps = tracker.process(frame)

        # ── game logic ───────────────────────────────────────────────────
        prev_pts = gs.points
        gs.add_reps(reps)
        gs.tick()

        if reps > 0:
            flash_frames = 18
            flash_pts    = int(gs.points - prev_pts + gs._calc_auto_points())
            flash_mult   = gs.combo_multiplier

        # ── render ───────────────────────────────────────────────────────
        render_hud(frame, gs)

        if flash_frames > 0:
            show_rep_flash(frame, flash_pts, flash_mult)
            flash_frames -= 1

        cv2.imshow("67 Hand Game", frame)

        # ── input ────────────────────────────────────────────────────────
        key = cv2.waitKey(1) & 0xFF

        if key in (ord('q'), ord('Q'), 27):
            break

        for i, upg in enumerate(UPGRADES):
            if key == ord(str(i + 1)):
                bought = gs.buy_upgrade(upg["id"])
                if bought:
                    print(f"  Purchased: {upg['name']}")
                else:
                    print(f"  Need {gs.upgrade_cost(upg['id']):,} 67s for {upg['name']}")

    tracker.release()
    cap.release()
    cv2.destroyAllWindows()
    print(f"\nFinal score : {int(gs.total_earned):,} total 67s")
    print(f"Best combo  : {gs.max_combo}")
    print(f"Manual reps : {gs.manual_reps}")


if __name__ == "__main__":
    main()