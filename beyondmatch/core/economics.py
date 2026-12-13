"""Hypothetical recruitment funnel and inference arithmetic."""
from math import isfinite


def validate(values, rates=()):
    if any(not isfinite(v) or v < 0 for v in values):
        raise ValueError("Inputs must be finite and nonnegative.")
    if any(not 0 <= rate <= 1 for rate in rates):
        raise ValueError("Rates must be in [0, 1].")


def funnel(colleges, students, registration, activation, introductions, hiring, demand,
           salary, fee, acquisition, servicing, refunds):
    validate((colleges, students, demand, salary, acquisition, servicing),
             (registration, activation, introductions, hiring, fee, refunds))
    registered = colleges*students*registration
    activated = registered*activation
    introduced = activated*introductions
    placed = min(introduced*hiring, demand)
    gross = placed*salary*fee
    net = gross*(1-refunds)
    return {
        "Registrations": registered, "Activations": activated, "Introductions": introduced,
        "Placements": placed, "Acquisition cost / registration": acquisition/registered if registered else None,
        "Acquisition cost / activation": acquisition/activated if activated else None,
        "Cost / placement": (acquisition+servicing)/placed if placed else None,
        "Gross revenue": gross, "Refund-adjusted revenue": net,
        "Contribution": net-acquisition-servicing,
    }


def inference(candidates, jobs, requests, input_tokens, output_tokens, input_price, output_price,
              embedding_price, cache_hit, shortlist, infrastructure):
    validate((candidates, jobs, requests, input_tokens, output_tokens, input_price,
              output_price, embedding_price, shortlist, infrastructure), (cache_hit,))
    rows = []
    for route, reviews, embedded, hosted in (
        ("Keyword", 0, False, False), ("Local embeddings", 0, True, False),
        ("Hosted embeddings", 0, True, True), ("LLM only", candidates, False, False),
        ("Hybrid + LLM", min(shortlist,candidates), True, True),
    ):
        for cached in (False, True):
            misses = requests * (1-cache_hit if cached else 1)
            calls = misses*reviews
            encodes = candidates+jobs+misses if embedded else 0
            tokens = calls*(input_tokens+output_tokens)+encodes*input_tokens
            api = (calls*(input_tokens*input_price+output_tokens*output_price) +
                   (encodes*input_tokens*embedding_price if hosted else 0))/1_000_000
            total = api+infrastructure
            rows.append(dict(route=route, cached=cached, model_calls=calls+encodes,
                             tokens=tokens, inference=api, monthly=total,
                             per_request=total/requests if requests else None))
    by_route = {(row["route"], row["cached"]): row["monthly"] for row in rows}
    for row in rows:
        row["cache_savings"] = by_route[(row["route"],False)]-row["monthly"]
        row["routing_savings"] = by_route[("LLM only",row["cached"])]-row["monthly"]
    return rows
