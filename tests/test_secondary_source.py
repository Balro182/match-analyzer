import pytest

from secondary_source import analyze_secondary_source_text, goal_band, parse_secondary_source


SAMPLE_HOME_OVER = """1 x 2 +2.5 -2.5 B1 B2
Wszystkie mecze 40 29 32 60 41 79 75
Ostatnie 10 meczów 40 35 25 55 45 85 80
Wszystkie mecze (dom vs wyjazd) 46 29 25 64 36 83 75
Ostatnie 10 meczów (dom vs wyjazd) 45 30 25 65 35 80 85
"""

SAMPLE_AWAY_WIN = """1\tx\t2\t+2.5\t-2.5\tB1\tB2
Wszystkie mecze\t41\t25\t34\t56\t45\t79\t74
Ostatnie 10 meczów\t45\t15\t40\t65\t35\t70\t85
Wszystkie mecze (dom vs wyjazd)\t39\t30\t31\t59\t41\t76\t78
Ostatnie 10 meczów (dom vs wyjazd)\t25\t20\t55\t55\t45\t65\t95
"""

SAMPLE_BTTS_NO = """1 x 2 +2.5 -2.5 B1 B2
Wszystkie mecze 42 28 31 52 49 80 58
Ostatnie 10 meczów 55 20 25 55 45 85 60
Wszystkie mecze (dom vs wyjazd) 45 23 32 51 49 85 55
Ostatnie 10 meczów (dom vs wyjazd) 55 15 30 55 45 90 60
"""

SAMPLE_NEUTRAL_TOTAL = """1 x 2 +2.5 -2.5 B1 B2
Wszystkie mecze 37 23 40 53 48 73 75
Ostatnie 10 meczów 20 30 50 45 55 70 85
Wszystkie mecze (dom vs wyjazd) 44 25 31 51 49 75 69
Ostatnie 10 meczów (dom vs wyjazd) 40 30 30 55 45 85 75
"""


def test_parser_accepts_pasted_table_with_header() -> None:
    rows = parse_secondary_source(SAMPLE_HOME_OVER)

    assert set(rows) == {"all", "last10", "home_away_all", "home_away_last10"}
    assert rows["home_away_last10"]["1"] == 45
    assert rows["last10"]["B2"] == 80


def test_weighted_values_use_frozen_10_15_30_45_weights() -> None:
    analysis = analyze_secondary_source_text(SAMPLE_HOME_OVER)

    assert analysis.weighted["1"] == pytest.approx(44.05)
    assert analysis.weighted["X"] == pytest.approx(30.35)
    assert analysis.weighted["2"] == pytest.approx(25.70)
    assert analysis.weighted["O2.5"] == pytest.approx(62.70)
    assert analysis.weighted["U2.5"] == pytest.approx(37.40)
    assert analysis.weighted["B1"] == pytest.approx(81.55)
    assert analysis.weighted["B2"] == pytest.approx(80.25)
    assert analysis.outcome == "1"
    assert analysis.total == "Over 2.5"


def test_neutral_total_requires_neither_side_to_reach_55_percent() -> None:
    analysis = analyze_secondary_source_text(SAMPLE_NEUTRAL_TOTAL)

    assert analysis.weighted["O2.5"] == pytest.approx(52.05)
    assert analysis.weighted["U2.5"] == pytest.approx(47.95)
    assert analysis.total == "NEUTRAL"
    assert analysis.profile.endswith("+ NEUTRAL")
    assert analysis.candidates[0] == "1:1"


def test_goal_band_uses_original_secondary_source_scale() -> None:
    assert goal_band(60) == "0"
    assert goal_band(61) == "1"
    assert goal_band(76) == "1"
    assert goal_band(77) == "2"
    assert goal_band(83) == "2"
    assert goal_band(84) == "3"
    assert goal_band(94) == "3"
    assert goal_band(95) == "4+"


def test_btts_is_yes_when_both_weighted_team_signals_leave_zero_band() -> None:
    analysis = analyze_secondary_source_text(SAMPLE_HOME_OVER)

    assert analysis.btts == "TAK"


def test_btts_is_no_when_one_weighted_team_signal_is_in_zero_band() -> None:
    analysis = analyze_secondary_source_text(SAMPLE_BTTS_NO)

    assert analysis.weighted["B2"] <= 60
    assert analysis.btts == "NIE"


def test_known_away_profile_keeps_1_2_as_main_candidate() -> None:
    analysis = analyze_secondary_source_text(SAMPLE_AWAY_WIN)

    assert analysis.outcome == "2"
    assert analysis.candidates[0] == "1:2"


def test_missing_row_is_rejected_instead_of_silently_reweighted() -> None:
    incomplete = "\n".join(SAMPLE_HOME_OVER.strip().splitlines()[:-1])

    with pytest.raises(ValueError, match="Brakuje wierszy"):
        parse_secondary_source(incomplete)
