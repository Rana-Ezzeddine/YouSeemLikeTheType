"""Primary ranked-list similarity primitive for CRS."""

from __future__ import annotations


def rbo(left: list[str], right: list[str], p: float = 0.9) -> float:
    """Finite extrapolated rank-biased overlap for unique item-ID lists."""
    if not 0 < p < 1:
        raise ValueError("p must be between zero and one")
    if not left or not right or len(left) != len(right):
        raise ValueError("Rankings must have equal positive length")
    if len(set(left)) != len(left) or len(set(right)) != len(right):
        raise ValueError("Rankings must contain unique item IDs")
    overlap = 0
    seen_left: set[str] = set()
    seen_right: set[str] = set()
    weighted = 0.0
    for depth, (item_left, item_right) in enumerate(zip(left, right), start=1):
        seen_left.add(item_left)
        seen_right.add(item_right)
        overlap = len(seen_left & seen_right)
        weighted += (overlap / depth) * p ** (depth - 1)
    return (1 - p) * weighted + (overlap / len(left)) * p ** len(left)


def counterfactual_recommendation_shift(neutral: list[str], conditioned: list[str]) -> float:
    return 1 - rbo(neutral, conditioned, p=0.9)
