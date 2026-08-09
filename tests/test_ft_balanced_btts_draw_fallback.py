from exact_score import ft_profile_diagnostics, rank_exact_scores_ft


ST_PAULI_FURTH = {
    "Goals scored per game": {"home": 1.20, "away": 1.40},
    "Goals conceded per game": {"home": 1.80, "away": 1.30},
    "Clean sheets": {"home": 10, "away": 20},
    "Team scored": {"home": 80, "away": 70},
    "Team scored twice": {"home": 40, "away": 40},
    "Win": {"home": 30, "away": 40},
    "Draw": {"home": 30, "away": 10},
    "Lose": {"home": 40, "away": 50},
    "Team win first half": {"home": 30, "away": 30},
    "Team draw at half time": {"home": 40, "away": 50},
    "Team lost first half": {"home": 30, "away": 20},
    "Both Teams to Score": {"home": 80, "away": 60},
    "BTTS in first-half": {"home": 10, "away": 10},
    "Win and BTTS": {"home": 30, "away": 30},
    "Draw and BTTS": {"home": 20, "away": 0},
    "Lose and BTTS": {"home": 30, "away": 30},
    "Match total goals 0": {"home": 10, "away": 10},
    "Match total goals 1": {"home": 0, "away": 20},
    "Match total goals 2": {"home": 10, "away": 0},
    "Match total goals 3": {"home": 50, "away": 40},
    "Match total goals 4": {"home": 20, "away": 20},
    "Under 1.5 goals": {"home": 10, "away": 30},
    "Under 2.5 goals": {"home": 20, "away": 30},
    "Under 3.5 goals": {"home": 70, "away": 70},
    "Over 1.5 goals": {"home": 90, "away": 70},
    "Over 2.5 goals": {"home": 80, "away": 70},
    "Over 3.5 goals": {"home": 30, "away": 30},
    "Over 0.5 goals at half-time": {"home": 70, "away": 50},
    "Over 1.5 goals at half-time": {"home": 20, "away": 20},
    "Over 2.5 goals at half-time": {"home": 0, "away": 10},
}


def test_balanced_btts_profile_retains_only_one_one_as_total_two_fallback():
    diagnostics = ft_profile_diagnostics(ST_PAULI_FURTH)["selection"]
    picks = rank_exact_scores_ft(ST_PAULI_FURTH, limit=3)
    scores = [pick.score for pick in picks]
    assert diagnostics["goal_total"] == 3
    assert diagnostics["goal_totals"] == [3]
    assert diagnostics["retained_balanced_btts_draw_fallback"] is True
    assert "1:1" in scores
    assert "2:0" not in scores
    assert "0:2" not in scores


def test_balanced_btts_draw_fallback_rejects_high_clean_sheet_profile():
    stats = {key: dict(value) for key, value in ST_PAULI_FURTH.items()}
    stats["Clean sheets"] = {"home": 30, "away": 20}
    diagnostics = ft_profile_diagnostics(stats)["selection"]
    assert diagnostics["retained_balanced_btts_draw_fallback"] is False
