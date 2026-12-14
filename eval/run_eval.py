"""Score the solver on a labelled question file.

Runs inside the Kaggle notebook (GPU). questions.json items:
{"id", "kind", "question", "options": {"A": ...}, "answer": ["A"], "book_page": 70}

Usage: run_eval(solver, questions, label) -> dict, also printed.
"""

from collections import defaultdict


def run_eval(solver, questions: list[dict], label: str = "") -> dict:
    by_kind = defaultdict(lambda: [0, 0])
    page_hit = [0, 0]
    seconds = []
    wrong = []
    rows = []
    for q in questions:
        out = solver.answer(q["question"], q["options"], q.get("kind"))
        ok = sorted(out["answer"]) == sorted(q["answer"])
        by_kind[q["kind"]][0] += ok
        by_kind[q["kind"]][1] += 1
        seconds.append(out["seconds"])
        rows.append({"id": q["id"], "got": out["answer"], "want": q["answer"], "probs": out["probs"],
                     "method": out["method"], "seconds": out["seconds"]})
        if q.get("book_page") is not None:
            page_hit[1] += 1
            page_hit[0] += any(abs(s["book_page"] - q["book_page"]) <= 1 for s in out["sources"])
        if not ok:
            wrong.append({"id": q["id"], "got": out["answer"], "want": q["answer"], "probs": out["probs"]})
    total = sum(v[1] for v in by_kind.values())
    correct = sum(v[0] for v in by_kind.values())
    report = {
        "label": label,
        "accuracy": round(correct / total, 3) if total else None,
        "by_kind": {k: f"{v[0]}/{v[1]}" for k, v in by_kind.items()},
        "page_recall": f"{page_hit[0]}/{page_hit[1]}",
        "max_seconds": max(seconds, default=0),
        "mean_seconds": round(sum(seconds) / max(len(seconds), 1), 1),
        "wrong": wrong,
    }
    print(report)
    report["rows"] = rows
    return report
