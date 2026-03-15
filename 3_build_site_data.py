"""
3_build_site_data.py
--------------------
Merges occupations.csv and scores.json into site/data.json
for the frontend treemap visualization.

Run: uv run python 3_build_site_data.py
"""

import json
from pathlib import Path

import pandas as pd

OCCUPATIONS_FILE = "occupations.csv"
SCORES_FILE = "scores.json"
OUTPUT_FILE = "site/data.json"


def main():
    # Load data
    df = pd.read_csv(OCCUPATIONS_FILE)
    print(f"Loaded {len(df)} occupations")

    with open(SCORES_FILE) as f:
        scores = json.load(f)
    print(f"Loaded {len(scores)} scores")

    # Merge
    records = []
    missing = 0

    for _, row in df.iterrows():
        nco_code = str(row["nco_code"])
        score = scores.get(nco_code)

        if score is None:
            missing += 1
            continue

        records.append({
            "nco_code": nco_code,
            "title": row["title"],
            "major_group": row["major_group"],
            "is_it_bpo": bool(row.get("is_it_bpo", False)),
            "ai_exposure": score["ai_exposure"],
            "informality": score["informality"],
            "ai_rationale": score.get("ai_rationale", ""),
            "informality_rationale": score.get("informality_rationale", ""),
        })

    print(f"Merged: {len(records)} records ({missing} missing scores skipped)")

    # Compute summary stats
    ai_scores = [r["ai_exposure"] for r in records]
    avg_ai = sum(ai_scores) / len(ai_scores) if ai_scores else 0

    output = {
        "meta": {
            "total_occupations": len(records),
            "avg_ai_exposure": round(avg_ai, 2),
            "source": "NCO-2015 (Ministry of Labour & Employment, India)",
            "scoring_model": "Google Gemini Flash",
        },
        "occupations": records,
    }

    # Write
    Path("site").mkdir(exist_ok=True)
    with open(OUTPUT_FILE, "w") as f:
        json.dump(output, f, separators=(",", ":"))  # compact

    size_kb = Path(OUTPUT_FILE).stat().st_size / 1024
    print(f"\n✓ Written to {OUTPUT_FILE} ({size_kb:.1f} KB)")
    print(f"  Total occupations: {len(records)}")
    print(f"  Avg AI exposure: {avg_ai:.2f}/10")
    print(f"\nNext: cd site && python -m http.server 8000")
    print("Then open: http://localhost:8000")


if __name__ == "__main__":
    main()
