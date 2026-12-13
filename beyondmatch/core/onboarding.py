"""Stop onboarding using predicted ranking stability, then evaluate against held-out answers."""
from collections import Counter
from dataclasses import replace
from itertools import product
from math import log2
from statistics import mean

from core.intelligence import FIELDS, opportunity_relevance, recommendations


def answer_choices(jobs):
    return {field: [value for value, _ in Counter(getattr(job, field) for job in jobs
                                                  if getattr(job, field)).most_common(6)]
            for field in FIELDS}


def eligible_top(profile, jobs, weights, technical, k):
    return tuple(row["id"] for row in recommendations(profile, jobs, weights, technical)
                 if row["eligible"])[:k]


def question_plan(profile, jobs, weights, k, *, skipped=(), technical=None,
                  choices=None, confidence=.8, strategy="adaptive"):
    choices = answer_choices(jobs) if choices is None else choices
    if technical is None:
        technical = opportunity_relevance(profile, jobs)
    remaining = [field for field in FIELDS if choices[field] and field not in skipped
                 and getattr(profile, field) is None]
    outcomes = [
        (answers, eligible_top(replace(profile, **dict(zip(remaining, answers))), jobs, weights, technical, k))
        for answers in product(*(choices[field] for field in remaining))
    ]
    counts = Counter(ranking for _, ranking in outcomes)
    predicted, frequency = min(counts.items(), key=lambda item: (-item[1], item[0]))
    result = {"prediction": predicted, "confidence": frequency/len(outcomes), "field": None}
    if not remaining or result["confidence"] >= confidence:
        return result

    def entropy(position):
        groups = {answer: Counter() for answer in choices[remaining[position]]}
        for answers, ranking in outcomes:
            groups[answers[position]][ranking] += 1
        return -sum(count/len(outcomes)*log2(count/group.total())
                    for group in groups.values() for count in group.values())

    entropies = [entropy(i) for i in range(len(remaining))]
    index = min(range(len(remaining)), key=entropies.__getitem__) if strategy == "adaptive" else 0
    field = remaining[index]
    return {**result, "field": field, "options": choices[field], "fixed_field": remaining[0],
            "remaining_uncertainty": entropies[index]}


def onboarding(candidates, jobs, weights, k, confidence=.8):
    choices = answer_choices(jobs)
    rows = []
    for candidate in candidates:
        known = tuple(field for field in FIELDS if getattr(candidate, field) is not None and choices[field])
        if not known:
            continue
        technical = opportunity_relevance(candidate, jobs)
        target = eligible_top(candidate, jobs, weights, technical, k)
        if not target:
            continue
        masked = replace(candidate, **dict.fromkeys(known))
        skipped = set(FIELDS) - set(known)
        for strategy in ("adaptive", "fixed"):
            current = masked
            asked = []
            while True:
                plan = question_plan(current, jobs, weights, k, skipped=skipped, technical=technical,
                                     choices=choices, confidence=confidence, strategy=strategy)
                field = plan["field"]
                if field is None:
                    break
                asked.append(field)
                current = replace(current, **{field: getattr(candidate, field)})
            predicted = eligible_top(current, jobs, weights, technical, k)
            rows.append({"candidate": candidate.id, "strategy": strategy, "questions": len(asked),
                         "questions_asked": asked, "exact_top_k": predicted == target,
                         "top_k_overlap": len(set(predicted) & set(target))/len(target),
                         "stop_confidence": plan["confidence"]})
    summary = []
    for strategy in ("adaptive", "fixed"):
        subset = [row for row in rows if row["strategy"] == strategy]
        if subset:
            summary.append({"strategy": strategy, "profiles": len(subset),
                            "mean questions": mean(row["questions"] for row in subset),
                            "exact top K": mean(row["exact_top_k"] for row in subset),
                            "mean top K overlap": mean(row["top_k_overlap"] for row in subset)})
    return {"summary": summary, "results": rows, "confidence": confidence}
