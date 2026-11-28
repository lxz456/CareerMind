"""One integer scoring scale for model output, live feedback and saved reports."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def interview_score(value) -> int:
    try:
        score = Decimal(str(value))
        if not score.is_finite():
            raise ValueError("面试评分必须为有限数字")
        return max(1, min(10, int(score.quantize(Decimal('1'), rounding=ROUND_HALF_UP))))
    except (InvalidOperation, TypeError) as exc:
        raise ValueError("面试评分必须为数字") from exc
