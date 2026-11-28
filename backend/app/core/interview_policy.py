"""Deterministic interview routing thresholds, independent of model grading."""

FOLLOW_UP_MIN_SCORE = 3
FOLLOW_UP_MAX_SCORE = 6
DIFFICULTY_DOWN_THRESHOLD = 3
DIFFICULTY_UP_THRESHOLD = 7


def is_follow_up_score(score: int) -> bool:
    return FOLLOW_UP_MIN_SCORE <= score <= FOLLOW_UP_MAX_SCORE
