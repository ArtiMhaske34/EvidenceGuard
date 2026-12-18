"""Context and constraint ablations. Train on four synthetic job families only."""
import json
from statistics import mean

from beyondmatch.core.matching import Candidate, eligibility, lexical, local_model
from evaluate_scale import DATA, OUT, ndcg, render
from evidenceguard import evidence_profile, match_requirement, requirements
from recruitment import context_factor, contextual_document, contextual_query, attributed_text, catalog, constraint_review, project_text, retrieval_text, review_score, score_findings


def fit(x, y):
    import numpy as np
    # Regularized binary logistic regression for substantive technical relevance.
    w = np.zeros(x.shape[1])
    for _ in range(1200):
        residual = 1/(1+np.exp(-(x @ w))) - y
        gradient = x.T @ residual / len(y)
        gradient[1:] += .002*w[1:]
        w -= .8*gradient
    return w


def run():
    import numpy as np
    model = local_model()
    if model is None:
        raise RuntimeError("Local MiniLM is required")
    people = [Candidate(**p) for p in json.loads((DATA/"candidates.json").read_text())]
    labels = json.loads((DATA/"provisional_labels.json").read_text())
    profiles = [evidence_profile(render(vars(p))) for p in people]
    docs = [retrieval_text(p) for p in profiles]
    projects = [project_text(p) for p in profiles]
    jobs, lines = zip(*catalog()[3:])
    reqs = [requirements(text) for text in lines]
    queries = [" ".join(r["target"] for r in group if r["kind"]=="technical") for group in reqs]
    def dense(queries, documents):
        vectors = model.encode(documents+queries, normalize_embeddings=True,batch_size=32)
        n = len(documents)
        return (vectors[n:] @ vectors[:n].T).clip(0,1)
    legacy = dense(queries, docs)
    raw = dense([job.description for job in jobs],projects)
    attributed = [attributed_text(p) for p in profiles]
    isolated = dense([job.description for job in jobs],attributed)
    isolated[:,[not t.strip() for t in attributed]] = 0
    documents = [contextual_document(p) for p in profiles]
    context = dense([contextual_query(job.description, query) for job,query in zip(jobs,queries)],documents)
    context[:,[not t.strip() for t in documents]] = 0
    raw_context = context.copy()
    context *= np.array([context_factor(p) for p in profiles])
    cache = {skill:[match_requirement(requirements(skill)[0],p)["status"] for p in profiles]
             for skill in {req["target"] for group in reqs for req in group}}
    def features(j, ids):
        kw = lexical(queries[j],[docs[i] for i in ids])
        ev = [score_findings([dict(r,status=cache[r["target"]][i]) for r in reqs[j]]) for i in ids]
        return np.column_stack((np.ones(len(ids)),kw,legacy[j,ids],context[j,ids],ev))
    def grade(j,i):
        return labels[jobs[j].id][people[i].id]
    train = np.vstack([features(j,range(200)) for j in range(40)])
    y = np.array([grade(j,i)>=2 for j in range(40) for i in range(200)],dtype=float)
    w = fit(train,y)
    report = dict(features=["intercept","tfidf","skill_dense","reviewed_context_dense","evidence"],
                  weights=w.tolist(),training_pairs=len(y),training_positives=int(y.sum()))
    for split, js, ids in [("reserved",range(40,60),range(200,300)),("pooled",range(60),range(300))]:
        rows = {}
        for j in js:
            job = jobs[j]
            x = features(j,ids)
            _,kw,old,new,ev = x.T
            role = dict(years=job.years,budget=job.budget,mode=job.mode,location=job.location,stage=job.stage)
            reviews = []
            grades, eligible = [], []
            for i in ids:
                p = people[i]
                person = dict(years=max(p.years,p.project_years if job.projects else 0),budget=p.salary,
                              mode=p.dealbreakers,location=p.dealbreakers,stage=p.dealbreakers)
                reviews.append(constraint_review(role,person))
                grades.append(grade(j,i))
                eligible.append(0 if eligibility(p,job)[0] else grades[-1])
            base = .65*ev+.35*(kw+old)/2
            contextual = .65*ev+.35*(kw+new)/2
            learned = 1/(1+np.exp(-(x @ w)))
            for name, scores in dict(lexical=kw,skill_dense=old,project_dense=raw[j,ids],attributed_dense=isolated[j,ids],context_dense=raw_context[j,ids],reviewed_dense=new,
                                     evidence=base,context_evidence=contextual,logistic=learned).items():
                for adjusted in ([False,True] if name in {"evidence","context_evidence","logistic"} else [False]):
                    values = [float(review_score(s,r) if adjusted else s) for s,r in zip(scores,reviews)]
                    order = sorted(range(len(ids)),key=lambda i:-values[i])
                    rows.setdefault(name+("_review" if adjusted else ""),[]).append(dict(
                        job=job.id,technical=ndcg(order,grades,values),eligible=ndcg(order,eligible,values),
                        conflicts=sum(bool(reviews[i]["conflicts"]) for i in order[:5]),
                        top5=[people[ids[i]].id for i in order[:5]]))
        report[split] = {name:dict(technical=mean(r["technical"] for r in records),
            eligible=mean(r["eligible"] for r in records if r["eligible"] is not None),
            conflicts=sum(r["conflicts"] for r in records),jobs=records) for name,records in rows.items()}
    test = np.vstack([features(j,range(200,300)) for j in range(40,60)])
    truth = np.array([grade(j,i)>=2 for j in range(40,60) for i in range(200,300)])
    prediction = test @ w >= 0
    report["classification"] = dict(tp=int(sum(prediction & truth)),fp=int(sum(prediction & ~truth)),
                                     fn=int(sum(~prediction & truth)),tn=int(sum(~prediction & ~truth)))
    return report


if __name__ == "__main__":
    result = run()
    from report_paths import rerun
    destination = rerun((OUT/"context-ranking.json"))
    destination.write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    for name,row in result["reserved"].items():
        print(name, row["technical"], row["eligible"],row["conflicts"])
