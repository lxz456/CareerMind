"""Supported interview modes and the question categories they use."""
from typing import Literal, get_args

InterviewType = Literal["hr", "technical", "mixed"]
INTERVIEW_TYPES = get_args(InterviewType)
MIXED_INTERVIEW_TYPES = ("hr", "technical")
TYPE_TO_CATEGORY = {"hr": "behavioral", "technical": "technical", "mixed": None}
QUESTION_CATEGORIES = ("behavioral", "technical")
