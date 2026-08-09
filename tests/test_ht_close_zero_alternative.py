from exact_score import ht_profile_diagnostics, rank_exact_scores_ht


def _rakow_hammarby_stats():
    return {
        "Goals scored per game": {"home": 2.0, "away": 1.3},
        "Goals conceded per game": {"home": 0.9, "away": 1.4},
        "Team scored twice": {"home": 70, "away": 30},
        "Team win first half": {"home": 30, "away": 30},
        "Team draw at half time": {"home": 20, "away": 40},
        "Team lost first half": {"home": 50, "away": 30},
        "BTTS in first-half": {"home": 0, "away": 20},
        "Over 0.5 goals at half-time": {"home": 80, "away": 60},
        "Over 1.5 goals at half-time": {"home": 20, "away": 30},
        "Over 2.5 goals at half-time": {"home": 0, "away": 20},
    }


def test_close_zero_ht_alternative_is_retained_at_boundary():
    stats = _rakow_hammarby_stats()
    profile = ht_profile_diagnostics(stats)["selection"]
    assert profile["goal_bucket"] == "1"
    assert profile["goal_buckets"] == ["0", "1"]
    assert profile["retained_close_zero_alternative"] is True
    assert "0:0" in [pick.score for pick in rank_exact_scores_ht(stats, limit=3)]


def test_close_zero_ht_alternative_requires_minimum_zero_share():
    stats = _rakow_hammarby_stats()
    stats["Over 0.5 goals at half-time"] = {"home": 90, "away": 70}  # P0 = 20%, P1 = 55%
    profile = ht_profile_diagnostics(stats)["selection"]
    assert profile["goal_buckets"] == ["1"]
    assert profile["retained_close_zero_alternative"] is False


def test_close_zero_ht_alternative_requires_gap_at_most_15pp():
    stats = _rakow_hammarby_stats()
    stats["Over 0.5 goals at half-time"] = {"home": 82, "away": 62}  # P0 = 28%, P1 = 47%, gap 19pp
    profile = ht_profile_diagnostics(stats)["selection"]
    assert profile["goal_buckets"] == ["1"]
    assert profile["retained_close_zero_alternative"] is False
