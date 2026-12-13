"""
Evaluate the group formation engine against the two baselines named in the project
document: random grouping and friends-based grouping.

Metrics (per class, averaged over many simulated classes):
  * weak-topic coverage rate  - share of each group's weak topics that a groupmate is strong in
  * member coverage rate      - share of students whose own weak topics are ALL covered by groupmates
  * balance                   - std-dev of average mastery across groups (lower = more balanced)

"Friends-based" is modelled as the way friend groups really form: students with similar
profiles end up together, so we sort by overall mastery and cut consecutive groups.
The simulation uses synthetic classes (no real student data is touched).

Run from backend/:   PYTHONPATH=. python ml/evaluate_groups.py
"""
import random
import statistics

from ml.group_matcher import calculate_group_coverage, form_balanced_study_groups

TOPICS = [f"Topic {i}" for i in range(1, 13)]


def make_class(rng, n):
    students = []
    for i in range(n):
        ability = rng.random()
        weak, strong = [], []
        for t in TOPICS:
            score = min(1.0, max(0.0, rng.gauss(ability, 0.28)))
            if score < 0.4:
                weak.append(t)
            elif score >= 0.7:
                strong.append(t)
        students.append({"id": i, "weak_topics": weak, "strong_topics": strong,
                         "mastery": ability})
    return students


def split(students, sizes):
    out, i = [], 0
    for s in sizes:
        out.append(students[i:i + s])
        i += s
    return out


def sizes_like(groups):
    return [len(g) for g in groups]


def member_coverage(groups):
    ok = total = 0
    for g in groups:
        for s in g:
            others = [m for m in g if m["id"] != s["id"]]
            strong = set().union(*[set(m["strong_topics"]) for m in others]) if others else set()
            if not s["weak_topics"]:
                continue
            total += 1
            ok += set(s["weak_topics"]) <= strong
    return 100.0 * ok / max(total, 1)


def score(groups):
    cov = [calculate_group_coverage(g)["coverage_rate"] for g in groups]
    avgs = [statistics.mean(s["mastery"] for s in g) for g in groups]
    return (statistics.mean(cov), member_coverage(groups),
            statistics.pstdev(avgs) if len(avgs) > 1 else 0.0)


def main(runs=200, seed=7):
    rng = random.Random(seed)
    totals = {"Engine": [], "Random": [], "Friends (similar profiles)": []}
    for _ in range(runs):
        students = make_class(rng, rng.choice([12, 15, 20, 24, 30]))
        engine = form_balanced_study_groups(students)
        if not engine:
            continue
        engine_groups = [g["members"] if isinstance(g, dict) and "members" in g else g
                         for g in engine]
        sizes = sizes_like(engine_groups)
        shuffled = students[:]
        rng.shuffle(shuffled)
        friends = sorted(students, key=lambda s: s["mastery"])
        totals["Engine"].append(score(engine_groups))
        totals["Random"].append(score(split(shuffled, sizes)))
        totals["Friends (similar profiles)"].append(score(split(friends, sizes)))

    print(f"Simulated {runs} classes (12-30 students, {len(TOPICS)} topics)\n")
    print(f"{'Method':<30}{'Weak-topic coverage %':>24}{'Students fully covered %':>26}{'Group imbalance (sd)':>22}")
    for name, rows in totals.items():
        c, m, b = (statistics.mean(r[i] for r in rows) for i in range(3))
        print(f"{name:<30}{c:>24.1f}{m:>26.1f}{b:>22.3f}")
    return totals


if __name__ == "__main__":
    main()
