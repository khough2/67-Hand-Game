import cv2
import numpy as np
from game_state import GameState, UPGRADES

# ── palette ─────────────────────────────────────────────────────────────────
WHITE    = (240, 240, 240)
GOLD     = (30,  210, 255)
GREEN    = (60,  220, 100)
DIM      = (110, 110, 110)
RED      = (60,   60, 220)
DARK     = (18,   18,  18)
COMBO_COLORS = [
    (200, 200, 200),   # none
    (80,  220, 120),   # x1.5  (5+)
    (60,  200, 255),   # x2    (15+)
    (40,  100, 255),   # x3    (30+)
    (20,   40, 255),   # x5    (50+)
]

def _combo_tier(combo):
    if combo < 5:  return 0
    if combo < 15: return 1
    if combo < 30: return 2
    if combo < 50: return 3
    return 4

def _alpha_rect(frame, x, y, w, h, color, alpha=0.60):
    roi = frame[y:y+h, x:x+w]
    rect = np.full_like(roi, color)
    cv2.addWeighted(rect, alpha, roi, 1-alpha, 0, roi)
    frame[y:y+h, x:x+w] = roi

def render_hud(frame, gs: GameState):
    fh, fw = frame.shape[:2]

    # ── top bar ──────────────────────────────────────────────────────────
    _alpha_rect(frame, 0, 0, fw, 72, DARK, 0.75)

    # Big rep counter
    cv2.putText(frame, f"{int(gs.points):,}",
                (20, 52), cv2.FONT_HERSHEY_DUPLEX, 1.6, GOLD, 2)
    cv2.putText(frame, "67s",
                (20 + len(f"{int(gs.points):,}") * 22, 50),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, DIM, 1)

    # Stats row
    stats = (f"Total: {int(gs.total_earned):,}   "
             f"+{gs.points_per_rep}/rep   "
             f"auto +{gs.auto_points_per_sec():.0f}/s")
    cv2.putText(frame, stats, (fw//2 - 160, 48),
                cv2.FONT_HERSHEY_SIMPLEX, 0.52, (180,180,180), 1)

    # ── combo display ────────────────────────────────────────────────────
    tier  = _combo_tier(gs.combo)
    ccol  = COMBO_COLORS[tier]
    mult_labels = ["", "x1.5", "x2", "x3", "x5"]

    if gs.combo > 0:
        combo_txt = f"COMBO  {gs.combo}"
        cv2.putText(frame, combo_txt, (fw//2 - 80, fh//2 - 20),
                    cv2.FONT_HERSHEY_DUPLEX, 1.4, ccol, 3, cv2.LINE_AA)
        if tier > 0:
            cv2.putText(frame, mult_labels[tier],
                        (fw//2 - 30, fh//2 + 30),
                        cv2.FONT_HERSHEY_DUPLEX, 1.0, ccol, 2, cv2.LINE_AA)

    # ── upgrade shop ─────────────────────────────────────────────────────
    panel_w = 290
    px      = fw - panel_w - 8
    py      = 80
    row_h   = 78

    for i, upg in enumerate(UPGRADES):
        uid     = upg["id"]
        owned   = gs.owned[uid]
        cost    = gs.upgrade_cost(uid)
        can_buy = gs.points >= cost
        ry      = py + i * row_h

        bg  = (40, 60, 40) if can_buy else (45, 35, 35)
        _alpha_rect(frame, px, ry, panel_w, row_h - 3, bg, 0.80)
        bc  = GREEN if can_buy else DIM
        cv2.rectangle(frame, (px, ry), (px+panel_w, ry+row_h-3), bc, 1)

        nc = WHITE if can_buy else DIM
        cv2.putText(frame, upg["name"],
                    (px+10, ry+22), cv2.FONT_HERSHEY_DUPLEX, 0.62, nc, 1)
        cv2.putText(frame, upg["description"],
                    (px+10, ry+41), cv2.FONT_HERSHEY_SIMPLEX, 0.43, DIM, 1)
        cc = GOLD if can_buy else RED
        cv2.putText(frame, f"{cost:,} 67s   owned: {owned}",
                    (px+10, ry+60), cv2.FONT_HERSHEY_SIMPLEX, 0.45, cc, 1)
        cv2.putText(frame, f"[{i+1}]",
                    (px+panel_w-34, ry+22), cv2.FONT_HERSHEY_SIMPLEX, 0.58, bc, 1)

    # ── zone guide lines ─────────────────────────────────────────────────
    up_y   = int(0.40 * fh)
    down_y = int(0.60 * fh)
    gw     = fw - panel_w - 20
    cv2.line(frame, (0, up_y),   (gw, up_y),   GREEN, 1, cv2.LINE_AA)
    cv2.line(frame, (0, down_y), (gw, down_y), RED,   1, cv2.LINE_AA)
    cv2.putText(frame, "RAISE \u2191", (6, up_y-6),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, GREEN, 1)
    cv2.putText(frame, "LOWER \u2193", (6, down_y+18),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, RED, 1)

    # ── max combo badge ──────────────────────────────────────────────────
    if gs.max_combo > 0:
        cv2.putText(frame, f"best combo: {gs.max_combo}",
                    (fw - panel_w - 160, fh - 12),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, DIM, 1)

    # ── hint bar ─────────────────────────────────────────────────────────
    _alpha_rect(frame, 0, fh-28, fw - panel_w - 10, 28, DARK, 0.6)
    cv2.putText(frame,
                "Raise & lower hands to earn 67s  |  1-5 buy upgrades  |  Q quit",
                (8, fh-10), cv2.FONT_HERSHEY_SIMPLEX, 0.42, DIM, 1)

    return frame


def show_rep_flash(frame, points_earned: int, combo_mult: float):
    if points_earned <= 0:
        return frame
    h, w = frame.shape[:2]
    txt  = f"+{int(points_earned)}"
    col  = (60, 220, 100) if combo_mult <= 1 else (20, 180, 255)
    cv2.putText(frame, txt,
                (w//2 - len(txt)*20, h//2 - 80),
                cv2.FONT_HERSHEY_DUPLEX, 2.2, col, 4, cv2.LINE_AA)
    if combo_mult > 1:
        cv2.putText(frame, f"x{combo_mult:.1f} COMBO!",
                    (w//2 - 100, h//2 - 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, col, 2, cv2.LINE_AA)
    return frame