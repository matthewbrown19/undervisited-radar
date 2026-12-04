"""Forecast eligible Roblox breakouts from one mounted snapshot per test."""

import json
import math
import os
from collections import Counter, namedtuple
from pathlib import Path
from statistics import median

# Logistic coefficients in the order of the feature vectors below.
LAUNCH = (-.24859, 1.56687, 1.45532, 1.67766, -.69316,
          -1.16721, 1.30486, -.53754, -.16526, -1.11103)
LONGER = (-.67676, 1.89622, 1.40290, .85703, .19449, -.90238, .92237,
          .82236, -2.24928, -3.62163, -.22749, 1.64306, -.98204, .29099, -.58603)
CENTERS = ((-.02073695, .04266320), (-.00727273, .09846427),
           (.00235189, .14647370), (.02655110, .21994868))
SCALES = (.00167959, .01137645)
EMPTY_THRESHOLD = .163609
History = namedtuple("History", "n slope growth start end scatter")


def number(value, default=0):
    if isinstance(value, (int, float)) and math.isfinite(value) and value >= 0:
        return value
    return default


def history(days):
    # Trim pre-release padding. Keep genuine zero days inside the history.
    first = next((i for i, value in enumerate(days) if value), len(days))
    logs = [math.log1p(v) for v in days[first:]]
    n = len(logs)
    if not n:
        return None
    mid = (n - 1) / 2
    mean = sum(logs) / n
    ss = n * (n * n - 1) / 12
    cross = sum((i - mid) * y for i, y in enumerate(logs))
    slope = cross / (ss or 1)
    growth = cross / (ss + 3)
    scatter = math.sqrt(sum((y - mean - (i - mid) * slope) ** 2
                            for i, y in enumerate(logs)) / n)
    return History(n, slope, growth, mean - mid * growth, mean + mid * growth, scatter)


def week_forecast(drift, speed):
    distances = [((drift - d) / SCALES[0]) ** 2 + ((speed - s) / SCALES[1]) ** 2
                 for d, s in CENTERS]
    nearest = min(distances)
    weights = [math.exp((nearest - d) / 2) for d in distances]
    total = sum(weights)
    # Below the week's minimum breakout count, another pick cannot dilute DCG.
    minimum = sum(w * k for w, k in zip(weights, (0, 2, 4, 10))) / total
    return sum(weights[1:]) / total, int(minimum + .5)


def probability(h, visits, age, game, speed):
    demand = h.end - math.log((100000 - visits) / 30)
    fav = min(.2, number(game.get("favorites"), .06 * visits) / max(1, visits)) / .06
    session = min(45, number(game.get("avg_session_min"), 15)) / 15
    quality = (fav + session) / 2 - 1
    balance = (fav - session) / 2
    climate = 10 * speed - 1

    # A few rising days can exaggerate growth relative to the rest of the platform.
    limit = speed + .04
    growth = min(h.growth, limit + max(0, h.growth - limit) * h.n / 14)
    trend = max(-2, min(3, growth * 10))
    if h.n <= 4:
        weights = LAUNCH
        features = (1, demand, climate, quality, max(0, quality - .4),
                    max(0, h.start - 6.6), max(-1, min(1, trend)), h.n / 4,
                    balance, max(0, h.end - 7.1))
    else:
        weights = LONGER
        spike = min(2, max(0, h.scatter - .25))
        rising = max(0, trend)
        features = (1, demand, trend, quality, balance, max(0, quality - .4),
                    climate, rising * min(.55, quality), spike, rising * spike,
                    min(1, max(0, (age - 45) / 20)), min(0, trend),
                    max(0, h.end - 7), max(0, h.end - 6), 1 / h.n)
    score = sum(w * x for w, x in zip(weights, features))
    return 1 / (1 + math.exp(-max(-700, score)))


def rank(snapshot):
    records = snapshot.get("games") if isinstance(snapshot, dict) else None
    if not isinstance(records, list):
        return []
    games = [g for g in records if isinstance(g, dict) and isinstance(g.get("id"), str)
             and g["id"]]
    occurrences = Counter(g["id"] for g in games)
    established, growing, candidates = [], [], []
    for game in games:
        visits = number(game.get("visits"), None)
        daily = game.get("daily_visits")
        if visits is None or occurrences[game["id"]] != 1 or not isinstance(daily, list):
            continue
        age = max(1, int(number(game.get("days_since_release"), len(daily))))
        days = [number(v) for v in daily[-min(14, age):]]
        h = history(days)
        if h is None:
            continue
        if age >= 70 and h.n >= 7 and all(days):
            established.append(h.slope)
        if visits < 25000:
            candidates.append((game["id"], h, visits, age, game))
            if 10 <= age <= 60 and h.n >= 10 and h.scatter <= .25:
                growing.append(h.growth)

    drift = median(established) if len(established) >= 5 else 0
    speed = sorted(growing)[int(.95 * (len(growing) - 1))] if len(growing) >= 10 else .15
    active, minimum = week_forecast(drift, speed)
    ranked = [(active * probability(h, visits, age, g, speed), key)
              for key, h, visits, age, g in candidates]
    ranked.sort(key=lambda pair: (-pair[0], pair[1]))
    if not ranked or ranked[0][0] < EMPTY_THRESHOLD:
        return []
    size = min(10, max(1, minimum, math.floor(math.fsum(p for p, _ in ranked))))
    return [key for _, key in ranked[:size]]


def main():
    input_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    output_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    for path in sorted(input_dir.glob("*.in")):
        picks = rank(json.loads(path.read_text(encoding="utf-8-sig")))
        answer = json.dumps({"ranked": picks}, separators=(",", ":")) + "\n"
        (output_dir / path.with_suffix(".out").name).write_bytes(answer.encode("utf-8"))


if __name__ == "__main__":
    main()
