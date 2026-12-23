"""Recipie retrieval for YumOver:

Recipes and the ingredient taxonomy come in as arguments, a ranked list goes out.
The strategy is the overlap scored with Jaccard.
"""

from dataclasses import dataclass

K = 3
MIN_MATCH = 1
MAX_MISSING = 1  # with only one ingredient in common, a recipe is kept if at most this many are missing
MAX_MISSING_GEMINI = 4  # a recipe missing more than this is too far for Gemini to adapt, so it is dropped
QUESTION_SIZE = 6  # how many extras the question offers


@dataclass(frozen=True)
class Index:
    """Everithing retrieval needs."""

    staples: frozenset[str]
    derived_of: dict[str, frozenset[str]]
    recipe_keys: dict[int, frozenset[str]]


@dataclass(frozen=True)
class Match:
    """One recipe the pantry can reach"""

    recipe_id: int
    score: float
    matched: frozenset[str]
    missing: frozenset[str]


def build_index(recipes: list[dict], ingredients: list[dict]) -> Index:
    staples = frozenset(i["key"] for i in ingredients if i["is_staple"])

    derived: dict[str, set[str]] = {}
    for i in ingredients:
        if i["derives_from"]:
            derived.setdefault(i["derives_from"], set()).add(i["key"])

    recipe_keys = {
        r["id"]: frozenset(m["key"] for m in r["ingredients"]) - staples
        for r in recipes
    }

    return Index(
        staples=staples,
        derived_of={base: frozenset(d) for base, d in derived.items()},
        recipe_keys=recipe_keys,
    )


def written(index: Index, pantry: list[str]) -> frozenset[str]:
    """Non-staple keys the user actually put in the pantry."""
    return frozenset(k for k in pantry if k not in index.staples)


def reach(index: Index, pantry: list[str]) -> frozenset[str]:
    """Everything the pantry can supply, including what it turns into."""
    have = written(index, pantry)
    out = set(have)
    for key in have:
        out |= index.derived_of.get(key, frozenset())
    return frozenset(out)


def score_jaccard(matched: frozenset, needed: frozenset, have: frozenset) -> float:
    union = needed | have
    return len(matched) / len(union) if union else 0.0


def score_leftovers(used_count: int, missing_count: int) -> float:
    return (used_count * used_count) / (1 + missing_count)


def count_used_leftovers(
    index: Index, pantry: list[str], needed: frozenset[str]
) -> int:
    used_count = 0

    for leftover in pantry:
        supplied = reach(index, [leftover])
        matched = needed & supplied
        if matched:
            used_count += 1

    return used_count


def retrieve(
    index: Index,
    pantry: list[str],
    also_have: tuple[str, ...] = (),
    k: int = K,
    min_match: int = MIN_MATCH,
) -> list[Match]:
    """Up to k recipes, best first."""
    pantry_with_extras = pantry + list(also_have)
    have = written(index, pantry_with_extras)
    available = reach(index, pantry_with_extras)
    from_pantry = reach(index, pantry)

    rows = []
    for recipe_id, needed in index.recipe_keys.items():
        matched = needed & available
        missing = needed - available
        if len(matched) < min_match:
            continue
        if len(matched) == 1 and len(missing) > MAX_MISSING:
            continue
        if len(missing) > MAX_MISSING_GEMINI:
            continue
        if not needed & from_pantry:
            continue
        rows.append(
            Match(
                recipe_id=recipe_id,
                score=score_jaccard(matched, needed, have),
                matched=matched,
                missing=missing,
            )
        )

    rows.sort(key=lambda m: (-m.score, len(m.missing), m.recipe_id))
    return rows[:k]


def suggest_extras(index: Index, pantry: list[str], also_have: list[str]) -> list[str]:
    available = reach(index, pantry + list(also_have))
    scores = {}

    for needed in index.recipe_keys.values():
        used_count = count_used_leftovers(index, pantry, needed)

        if used_count == 0:
            continue
        missing = needed - available
        recipe_score = score_leftovers(used_count, len(missing))

        for ingredient in missing:
            scores[ingredient] = scores.get(ingredient, 0) + recipe_score

    ordered = sorted(scores, key=lambda ingredient: (-scores[ingredient], ingredient))
    return ordered[:QUESTION_SIZE]
