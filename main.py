"""Rank games by their chance of reaching 100,000 visits in the next 30 days."""

import json
import math
import os
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from statistics import median


# Intercept first, followed by the columns in Candidate.features.
LAUNCH_WEIGHTS = (
    -0.248593808, 1.566872122, 1.455316899, 1.677657329, -0.693160693,
    -1.167207352, 1.304860480, -0.537538420, -0.165258323, -1.111031691,
)
HISTORY_WEIGHTS = (
    -0.676765340, 1.896214535, 1.402894016, 0.857036978, 0.194487778,
    -0.902388052, 0.922368304, 0.822355459, -2.249254558, -3.621635535,
    -0.227496317, 1.643078130, -0.982023473, 0.290982818, -0.586002025,
)

# Mean drift, mean upper growth and minimum shortlist size for each week kind.
WEEK_KINDS = (
    (-0.020736952, 0.042663201, 0),  # empty
    (-0.007272726, 0.098464274, 2),  # quiet
    (0.002351892, 0.146473698, 4),   # normal
    (0.026551099, 0.219948676, 10),  # viral
)
DRIFT_SD = 0.00167959
GROWTH_SD = 0.01137645
CONFIDENCE_THRESHOLD = 0.163609


@dataclass(frozen=True)
class Trend:
    days: int
    slope: float
    growth: float
    first_level: float
    last_level: float
    scatter: float

    @classmethod
    def from_counts(cls, counts):
        first = next((i for i, count in enumerate(counts) if count > 0), len(counts))
        if first == len(counts):
            return None
        levels = [math.log1p(v) for v in counts[first:]]
        n = len(levels)
        center = (n - 1) / 2
        mean = math.fsum(levels) / n
        centered = [(i - center, level - mean) for i, level in enumerate(levels)]
        xx = math.fsum(x * x for x, _ in centered)
        xy = math.fsum(x * y for x, y in centered)
        slope = xy / xx if xx else 0.0
        growth = xy / (xx + 3)
        # Measure spikes against the unshrunk line so steady growth has low scatter.
        scatter = math.sqrt(math.fsum((y - slope * x) ** 2 for x, y in centered) / n)
        return cls(n, slope, growth, mean - center * growth, mean + center * growth, scatter)


@dataclass(frozen=True)
class Candidate:
    game_id: str
    visits: int
    age: int
    trend: Trend
    quality: float
    balance: float

    def features(self, upper_growth):
        h = self.trend
        demand = h.last_level - math.log((100_000 - self.visits) / 30)
        climate = 10 * upper_growth - 1
        # Discount growth above the week's upper range in proportion to missing days.
        excess = max(0.0, h.growth - (upper_growth + 0.04))
        growth = h.growth - excess * (14 - h.days) / 14
        trend = min(3.0, max(-2.0, 10 * growth))
        high_quality = max(0.0, self.quality - 0.4)
        if h.days <= 4:
            return (
                1, demand, climate, self.quality, high_quality,
                max(0.0, h.first_level - 6.6), min(1.0, max(-1.0, trend)),
                h.days / 4, self.balance, max(0.0, h.last_level - 7.1),
            )
        spike = min(2.0, max(0.0, h.scatter - 0.25))
        rising = max(0.0, trend)
        return (
            1, demand, trend, self.quality, self.balance, high_quality, climate,
            rising * min(0.55, self.quality), spike, rising * spike,
            min(1.0, max(0.0, (self.age - 45) / 20)), min(0.0, trend),
            max(0.0, h.last_level - 7), max(0.0, h.last_level - 6), 1 / h.days,
        )


def analyze(games):
    """Compute week signals before filtering out established, high-visit games."""
    records = [g for g in games if isinstance(g, dict) and isinstance(g.get("id"), str)]
    occurrences = Counter(g["id"] for g in records)
    established = []
    growth_sample = []
    candidates = []
    for game in records:
        game_id = game["id"]
        visits = game.get("visits")
        daily = game.get("daily_visits")
        if not game_id or occurrences[game_id] != 1 or not isinstance(daily, list):
            continue
        if type(visits) is not int or visits < 0:
            continue
        age = game.get("days_since_release", len(daily))
        window = daily[-min(14, max(1, age)):]
        h = Trend.from_counts(window)
        if h is None:
            continue
        if age >= 70 and h.days >= 7 and all(window):
            established.append(h.slope)
        if visits >= 25_000:
            continue
        if 10 <= age <= 60 and h.days >= 10 and h.scatter <= 0.25:
            growth_sample.append(h.growth)
        share = game.get("favorites", 0.06 * visits) / max(1, visits)
        favorites = min(0.2, share) / 0.06
        session = min(45.0, game.get("avg_session_min", 15)) / 15
        candidates.append(Candidate(game_id, visits, age, h, (favorites + session) / 2 - 1,
                                    (favorites - session) / 2))

    drift = median(established) if len(established) >= 5 else 0.0
    upper_growth = 0.15
    if len(growth_sample) >= 10:
        growth_sample.sort()
        upper_growth = growth_sample[math.floor(0.95 * (len(growth_sample) - 1))]
    return candidates, drift, upper_growth


def week_estimate(drift, upper_growth):
    distances = [
        ((drift - d) / DRIFT_SD) ** 2 + ((upper_growth - g) / GROWTH_SD) ** 2
        for d, g, _ in WEEK_KINDS
    ]
    nearest = min(distances)
    weights = [math.exp(-0.5 * (distance - nearest)) for distance in distances]
    total = math.fsum(weights)
    active_probability = math.fsum(weights[1:]) / total
    lower_bound = math.fsum(w * kind[2] for w, kind in zip(weights, WEEK_KINDS)) / total
    return active_probability, math.floor(lower_bound + 0.5)


def rank(games):
    candidates, drift, upper_growth = analyze(games)
    active_probability, minimum = week_estimate(drift, upper_growth)
    predictions = []
    for game in candidates:
        weights = LAUNCH_WEIGHTS if game.trend.days <= 4 else HISTORY_WEIGHTS
        log_odds = math.sumprod(weights, game.features(upper_growth))
        probability = 1 / (1 + math.exp(-log_odds))
        predictions.append((probability * active_probability, game.game_id))
    predictions.sort(key=lambda item: (-item[0], item[1]))
    if not predictions or predictions[0][0] < CONFIDENCE_THRESHOLD:
        return []
    expected_hits = math.fsum(p for p, _ in predictions)
    size = min(10, max(1, minimum, math.floor(expected_hits)))
    return [game_id for _, game_id in predictions[:size]]


def main():
    source = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    destination = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    destination.mkdir(parents=True, exist_ok=True)
    for src in sorted(source.glob("*.in")):
        if src.is_file():
            games = json.loads(src.read_bytes())["games"]
            answer = json.dumps({"ranked": rank(games)}, separators=(",", ":"))
            (destination / (src.stem + ".out")).write_bytes((answer + "\n").encode("utf-8"))


if __name__ == "__main__":
    main()
