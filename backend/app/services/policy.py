# -*- coding: utf-8 -*-
"""加分/专项资格的生效口径。

只有审核状态为 ``approved`` 的加分才参与推荐位次测算；专项资格通过后随结果展示。
一分一段未收录加分后分数时，回退原始位次，并在结果里标注数据口径。
"""
from app.services import score_segment


def approved_bonus(profile) -> int:
    if getattr(profile, 'bonus_review_status', None) != 'approved':
        return 0
    try:
        value = int(getattr(profile, 'bonus_points', 0) or 0)
    except (TypeError, ValueError):
        return 0
    return max(0, min(20, value))


def approved_special_programs(profile) -> list[str]:
    if getattr(profile, 'special_review_status', None) != 'approved':
        return []
    return list(getattr(profile, 'special_programs', None) or [])


def effective_rank(profile):
    """返回 (用于推荐比对的位次, 生效加分, 位次口径说明)。"""
    bonus = approved_bonus(profile)
    base_rank = int(getattr(profile, 'rank', 0) or 0)
    if not bonus:
        return base_rank, 0, '原始位次'
    try:
        segment = score_segment.query(profile.province, profile.exam_year, int(profile.score) + bonus)
    except Exception:
        segment = None
    if segment and segment.get('rank_estimate'):
        return int(segment['rank_estimate']), bonus, '按一分一段的加分后参考位次'
    return base_rank, bonus, '原始位次（加分后分数未收录）'


def summary(profile) -> dict:
    rank_used, bonus, source = effective_rank(profile)
    return {
        'bonus_points': bonus,
        'bonus_type': getattr(profile, 'bonus_type', 'none') if bonus else 'none',
        'bonus_status': getattr(profile, 'bonus_review_status', 'none'),
        'special_programs': approved_special_programs(profile),
        'special_status': getattr(profile, 'special_review_status', 'none'),
        'rank_used': rank_used,
        'rank_source': source,
    }
