from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable

METRICS = ("1", "X", "2", "O2.5", "U2.5", "B1", "B2")
SECONDARY_SOURCE_WEIGHTS = {
    "all": 0.10,
    "last10": 0.15,
    "home_away_all": 0.30,
    "home_away_last10": 0.45,
}
ROW_LABELS = {
    "all": "Wszystkie mecze",
    "last10": "Ostatnie 10 meczów",
    "home_away_all": "Wszystkie mecze (dom vs wyjazd)",
    "home_away_last10": "Ostatnie 10 meczów (dom vs wyjazd)",
}


@dataclass(frozen=True)
class SecondarySourceAnalysis:
    weighted: dict[str, float]
    spread: dict[str, float]
    goal_bands: dict[str, str]
    outcome: str
    total: str
    btts: str
    profile: str
    candidates: tuple[str, ...]


def _normalize(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(char for char in value if not unicodedata.combining(char))
    return " ".join(value.casefold().replace("–", "-").split())


def _row_key(label: str) -> str | None:
    normalized = _normalize(label)
    has_home_away = "dom vs wyjazd" in normalized
    has_last10 = "ostatnie 10" in normalized
    if has_home_away and has_last10:
        return "home_away_last10"
    if has_home_away and "wszystkie" in normalized:
        return "home_away_all"
    if has_last10:
        return "last10"
    if "wszystkie" in normalized:
        return "all"
    return None


def parse_secondary_source(text: str) -> dict[str, dict[str, float]]:
    """Parse the four-row alternative source table pasted from the UI/source."""
    rows: dict[str, dict[str, float]] = {}
    number_pattern = re.compile(r"(?<![\w.])[+-]?\d+(?:[.,]\d+)?")
    for raw_line in text.splitlines():
        line = raw_line.strip().strip("|")
        if not line:
            continue
        matches = list(number_pattern.finditer(line))
        if len(matches) < 7:
            continue
        value_matches = matches[-7:]
        values = [float(match.group(0).replace(",", ".")) for match in value_matches]
        label = line[: value_matches[0].start()].strip(" \t|:-")
        key = _row_key(label)
        if key is None:
            continue
        rows[key] = dict(zip(METRICS, values, strict=True))

    missing = [ROW_LABELS[key] for key in SECONDARY_SOURCE_WEIGHTS if key not in rows]
    if missing:
        raise ValueError("Brakuje wierszy: " + ", ".join(missing))
    return rows


def goal_band(value: float) -> str:
    if value <= 60:
        return "0"
    if value <= 76:
        return "1"
    if value <= 83:
        return "2"
    if value <= 94:
        return "3"
    return "4+"


def _btts_signal(weighted: dict[str, float]) -> str:
    """Independent BTTS signal based only on the secondary source B1/B2 bands."""
    return "TAK" if weighted["B1"] > 60 and weighted["B2"] > 60 else "NIE"


def _total_signal(weighted: dict[str, float]) -> str:
    """Require a meaningful 55% edge before labeling the secondary-source total."""
    if weighted["O2.5"] >= 55:
        return "Over 2.5"
    if weighted["U2.5"] >= 55:
        return "Under 2.5"
    return "NEUTRAL"


def _mirror_score(score: str) -> str:
    home, away = score.split(":", 1)
    return f"{away}:{home}"


def _directional_candidates(
    *,
    favorite: str,
    favorite_prob: float,
    outsider_prob: float,
    draw_prob: float,
    over: float,
    under: float,
    favorite_b: float,
    outsider_b: float,
) -> tuple[str, ...]:
    margin = favorite_prob - outsider_prob
    b_gap = favorite_b - outsider_b

    # Low-total matches with only a small directional edge and both teams above
    # the zero-goal band retain 1:1 as the main alternative.
    if under >= 55:
        if margin <= 12 and draw_prob >= 25 and favorite_b > 60 and outsider_b > 60:
            scores = ("1:1", "1:0", "2:0", "2:1")
        elif outsider_b <= 60:
            scores = ("1:0", "2:0", "0:0", "2:1")
        else:
            scores = ("1:0", "1:1", "2:0", "2:1")
    elif over >= 58:
        if favorite_b >= 84 and b_gap >= 12 and margin >= 18:
            scores = ("3:0", "2:1", "3:1", "2:0")
        elif favorite_b >= 80 and outsider_b >= 77 and margin >= 10:
            scores = ("3:1", "2:1", "2:2", "3:2")
        else:
            scores = ("2:1", "3:1", "3:0", "2:0")
    else:
        if outsider_b > 60:
            scores = ("2:1", "2:0", "1:1", "1:0")
        else:
            scores = ("2:0", "1:0", "2:1", "3:0")

    if favorite == "2":
        return tuple(_mirror_score(score) for score in scores)
    return scores


def _candidate_scores(weighted: dict[str, float]) -> tuple[str, ...]:
    home = weighted["1"]
    draw = weighted["X"]
    away = weighted["2"]
    over = weighted["O2.5"]
    under = weighted["U2.5"]
    b1 = weighted["B1"]
    b2 = weighted["B2"]

    balanced = abs(home - away) <= 5 and draw >= 25 and abs(b1 - b2) <= 5
    if balanced:
        if under >= 55:
            return ("1:1", "0:0", "2:1", "1:2")
        if over >= 55:
            return ("1:1", "2:2", "2:1", "1:2")
        return ("1:1", "2:1", "1:2", "0:0")

    if draw >= max(home, away) and draw >= 35:
        if under >= 55:
            return ("1:1", "0:0", "2:2", "1:0")
        return ("1:1", "2:2", "2:1", "1:2")

    if home >= away:
        return _directional_candidates(
            favorite="1",
            favorite_prob=home,
            outsider_prob=away,
            draw_prob=draw,
            over=over,
            under=under,
            favorite_b=b1,
            outsider_b=b2,
        )
    return _directional_candidates(
        favorite="2",
        favorite_prob=away,
        outsider_prob=home,
        draw_prob=draw,
        over=over,
        under=under,
        favorite_b=b2,
        outsider_b=b1,
    )


def analyze_secondary_source(rows: dict[str, dict[str, float]]) -> SecondarySourceAnalysis:
    weighted = {
        metric: sum(rows[row][metric] * weight for row, weight in SECONDARY_SOURCE_WEIGHTS.items())
        for metric in METRICS
    }
    spread = {
        metric: max(rows[row][metric] for row in SECONDARY_SOURCE_WEIGHTS)
        - min(rows[row][metric] for row in SECONDARY_SOURCE_WEIGHTS)
        for metric in METRICS
    }

    outcome_key = max(("1", "X", "2"), key=lambda metric: weighted[metric])
    total = _total_signal(weighted)
    balanced = abs(weighted["1"] - weighted["2"]) <= 5 and weighted["X"] >= 25 and abs(weighted["B1"] - weighted["B2"]) <= 5
    if balanced:
        profile = "BALANCED"
    elif outcome_key == "X":
        profile = "DRAW"
    else:
        profile = f"DIRECTIONAL {outcome_key}"
    profile += " + HIGH" if weighted["O2.5"] >= 55 else " + LOW" if weighted["U2.5"] >= 55 else " + NEUTRAL"

    return SecondarySourceAnalysis(
        weighted=weighted,
        spread=spread,
        goal_bands={"B1": goal_band(weighted["B1"]), "B2": goal_band(weighted["B2"])},
        outcome=outcome_key,
        total=total,
        btts=_btts_signal(weighted),
        profile=profile,
        candidates=_candidate_scores(weighted),
    )


def analyze_secondary_source_text(text: str) -> SecondarySourceAnalysis:
    return analyze_secondary_source(parse_secondary_source(text))


def rows_for_display(analysis: SecondarySourceAnalysis) -> Iterable[dict[str, object]]:
    labels = {
        "1": "1",
        "X": "X",
        "2": "2",
        "O2.5": "+2.5",
        "U2.5": "-2.5",
        "B1": "B1",
        "B2": "B2",
    }
    for metric in METRICS:
        yield {
            "Sygnał": labels[metric],
            "Wartość ważona": round(analysis.weighted[metric], 1),
            "Rozrzut pp": round(analysis.spread[metric], 1),
            "Klasa": analysis.goal_bands.get(metric, ""),
        }
