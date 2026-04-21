import time

UPGRADES = [
    {
        "id": "better_form",
        "name": "Better Form",
        "description": "+1 rep point each purchase",
        "base_cost": 10,
        "cost_scale": 1.6,
    },
    {
        "id": "hype_man",
        "name": "Hype Man",
        "description": "Crowd counts +2 / sec for you",
        "base_cost": 75,
        "cost_scale": 1.8,
    },
    {
        "id": "stadium",
        "name": "Stadium",
        "description": "Packed crowd +10 / sec",
        "base_cost": 400,
        "cost_scale": 2.0,
    },
    {
        "id": "viral_clip",
        "name": "Viral Clip",
        "description": "Internet does +50 / sec",
        "base_cost": 2000,
        "cost_scale": 2.2,
    },
    {
        "id": "combo_extend",
        "name": "Combo Extender",
        "description": "Combo window +0.5s each",
        "base_cost": 150,
        "cost_scale": 1.7,
    },
]

# How long (seconds) between reps before combo resets
BASE_COMBO_WINDOW = 2.0


class GameState:
    def __init__(self):
        self.points: float      = 0.0
        self.total_earned: float = 0.0
        self.manual_reps: int   = 0

        self.owned: dict = {u["id"]: 0 for u in UPGRADES}

        # Combo system
        self.combo: int          = 0
        self.max_combo: int      = 0
        self._last_rep_time: float = 0.0

        # Auto tick
        self._last_auto_tick = time.time()
        self._auto_interval  = 1.0

        self._points_per_rep = 1

    # ------------------------------------------------------------------ #
    def add_reps(self, reps: int):
        if reps <= 0:
            return

        now = time.time()
        window = BASE_COMBO_WINDOW + self.owned.get("combo_extend", 0) * 0.5

        if self._last_rep_time and (now - self._last_rep_time) <= window:
            self.combo += reps
        else:
            self.combo = reps  # reset

        self._last_rep_time = now
        if self.combo > self.max_combo:
            self.max_combo = self.combo

        combo_mult = self._combo_multiplier()
        earned = reps * self._points_per_rep * combo_mult
        self.points       += earned
        self.total_earned += earned
        self.manual_reps  += reps

    def tick(self):
        """Auto-clicker tick + combo decay check."""
        now = time.time()

        # Decay combo if window expired
        window = BASE_COMBO_WINDOW + self.owned.get("combo_extend", 0) * 0.5
        if self._last_rep_time and (now - self._last_rep_time) > window:
            self.combo = 0

        # Auto points
        if now - self._last_auto_tick >= self._auto_interval:
            self._last_auto_tick = now
            auto = self._calc_auto_points()
            self.points       += auto
            self.total_earned += auto

    def buy_upgrade(self, upgrade_id: str) -> bool:
        upg = next((u for u in UPGRADES if u["id"] == upgrade_id), None)
        if upg is None:
            return False
        cost = self.upgrade_cost(upgrade_id)
        if self.points < cost:
            return False
        self.points -= cost
        self.owned[upgrade_id] += 1
        self._recalculate()
        return True

    # ------------------------------------------------------------------ #
    def upgrade_cost(self, upgrade_id: str) -> int:
        upg = next((u for u in UPGRADES if u["id"] == upgrade_id), None)
        if upg is None:
            return 0
        n = self.owned[upgrade_id]
        return int(upg["base_cost"] * (upg["cost_scale"] ** n))

    def _recalculate(self):
        self._points_per_rep = 1 + self.owned.get("better_form", 0)

    def _calc_auto_points(self) -> float:
        return (
            self.owned.get("hype_man",   0) * 2
          + self.owned.get("stadium",    0) * 10
          + self.owned.get("viral_clip", 0) * 50
        )

    def auto_points_per_sec(self) -> float:
        return self._calc_auto_points()

    def _combo_multiplier(self) -> float:
        if self.combo < 5:   return 1.0
        if self.combo < 15:  return 1.5
        if self.combo < 30:  return 2.0
        if self.combo < 50:  return 3.0
        return 5.0

    @property
    def combo_multiplier(self) -> float:
        return self._combo_multiplier()

    @property
    def points_per_rep(self) -> int:
        return self._points_per_rep