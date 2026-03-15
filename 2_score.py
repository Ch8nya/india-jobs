"""
2_score.py
----------
Scores each occupation in occupations.csv using an LLM on two axes:
  - ai_exposure (0-10): How much will AI reshape this occupation?
  - informality (0-10): How likely is this job performed in the informal economy?

Supports three backends (checked in this order):
  - OpenAI (OPENAI_API_KEY in .env) — fast with paid tier, uses concurrent requests
  - Google Gemini API directly (GEMINI_API_KEY in .env) — has free tier
  - OpenRouter (OPENROUTER_API_KEY in .env) — same as karpathy used

Run: uv run python 2_score.py

Resumes from partial runs (scores.json is updated incrementally).
"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

import httpx
import pandas as pd
from dotenv import load_dotenv
from tenacity import retry, stop_after_attempt, wait_exponential
from tqdm import tqdm

load_dotenv()

SCORES_FILE = "scores.json"
OCCUPATIONS_FILE = "occupations.csv"
CONCURRENCY = 20

SYSTEM_PROMPT = """You are an expert labor economist analyzing the Indian job market.
You will score occupations on two axes. Respond ONLY with valid JSON, no other text.

Return exactly this JSON structure:
{
  "ai_exposure": <integer 0-10>,
  "informality": <integer 0-10>,
  "ai_rationale": "<one sentence explaining AI exposure score>",
  "informality_rationale": "<one sentence explaining informality score>"
}

AI EXPOSURE (0-10): How much will AI (LLMs, automation, robotics) reshape this occupation over the next 10 years?
- 0-1: Minimal. Requires physical presence, manual dexterity, real-time human interaction (e.g. roofer, farmer, construction laborer)
- 2-3: Low. Mostly physical with some cognitive tasks (e.g. electrician, plumber, nurse aide)
- 4-5: Moderate. Mix of physical/cognitive, some tasks automatable (e.g. retail worker, nurse, physician)
- 6-7: High. Primarily knowledge work, human judgment still valuable (e.g. teacher, manager, accountant)
- 8-9: Very high. Screen-based digital output, highly automatable (e.g. software developer, data analyst, BPO agent, paralegal)
- 10: Maximum. Entirely automatable right now (e.g. data entry clerk, medical transcriptionist, invoice processor)

INFORMALITY (0-10): How likely is this occupation performed in India's informal economy (no contract, no social protection, irregular wages)?
- 0-2: Almost always formal (e.g. government officer, corporate IT employee, bank employee)
- 3-5: Mixed — significant presence in both sectors (e.g. retail supervisor, skilled tradesperson)
- 6-8: Predominantly informal (e.g. domestic worker, street vendor, construction worker)
- 9-10: Almost entirely informal (e.g. agricultural laborer, waste picker, roadside dhaba worker)

India-specific context: ~80% of India's workforce is informal. Even "skilled" occupations like electricians and tailors are often informal. Only government jobs, large corporate employers, and licensed professionals are reliably formal."""

USER_PROMPT_TEMPLATE = """Score this Indian occupation:

Title: {title}
NCO-2015 Code: {nco_code}
Major Group: {major_group}

Consider the Indian labor market context specifically."""


def _parse_llm_json(text: str) -> dict:
    text = text.strip().lstrip("```json").lstrip("```").rstrip("```").strip()
    return json.loads(text)


# ── OpenAI backend ──────────────────────────────────────────────────────────

def get_openai_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    return api_key


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30))
def score_with_openai(title: str, nco_code: str, major_group: str, api_key: str) -> dict:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "gpt-5-mini",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT_TEMPLATE.format(
                title=title, nco_code=nco_code, major_group=major_group
            )},
        ],
        "max_completion_tokens": 2000,
    }
    resp = httpx.post(url, headers=headers, json=payload, timeout=60)
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"]
    return _parse_llm_json(text)


# ── Gemini backend ──────────────────────────────────────────────────────────

def get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    return api_key


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30))
def score_with_gemini(title: str, nco_code: str, major_group: str, api_key: str) -> dict:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key={api_key}"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": USER_PROMPT_TEMPLATE.format(
            title=title, nco_code=nco_code, major_group=major_group
        )}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 300},
    }
    resp = httpx.post(url, json=payload, timeout=30)
    resp.raise_for_status()
    text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
    return _parse_llm_json(text)


# ── OpenRouter backend ───────────────────────────────────────────────────────

def get_openrouter_client():
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        return None
    return api_key


@retry(stop=stop_after_attempt(4), wait=wait_exponential(multiplier=1, min=2, max=30))
def score_with_openrouter(title: str, nco_code: str, major_group: str, api_key: str) -> dict:
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "google/gemini-2.5-flash-lite",
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT_TEMPLATE.format(
                title=title, nco_code=nco_code, major_group=major_group
            )},
        ],
        "temperature": 0.2,
        "max_tokens": 300,
    }
    resp = httpx.post(url, headers=headers, json=payload, timeout=30)
    resp.raise_for_status()
    text = resp.json()["choices"][0]["message"]["content"]
    return _parse_llm_json(text)


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    openai_key = get_openai_client()
    gemini_key = get_gemini_client()
    openrouter_key = get_openrouter_client()

    if openai_key:
        backend = "openai"
        api_key = openai_key
        score_fn = score_with_openai
        print(f"✓ Using OpenAI API (gpt-5-mini), concurrency={CONCURRENCY}")
    elif gemini_key:
        backend = "gemini"
        api_key = gemini_key
        score_fn = score_with_gemini
        print("✓ Using Google Gemini API")
    elif openrouter_key:
        backend = "openrouter"
        api_key = openrouter_key
        score_fn = score_with_openrouter
        print("✓ Using OpenRouter API")
    else:
        print("ERROR: No API key found.")
        print("Set OPENAI_API_KEY, GEMINI_API_KEY, or OPENROUTER_API_KEY in your .env file.")
        sys.exit(1)

    if not Path(OCCUPATIONS_FILE).exists():
        print(f"ERROR: {OCCUPATIONS_FILE} not found. Run 1_fetch_occupations.py first.")
        sys.exit(1)

    df = pd.read_csv(OCCUPATIONS_FILE)
    print(f"Loaded {len(df)} occupations from {OCCUPATIONS_FILE}")

    scores = {}
    if Path(SCORES_FILE).exists():
        with open(SCORES_FILE) as f:
            scores = json.load(f)
        print(f"Resuming: {len(scores)} already scored, {len(df) - len(scores)} remaining")

    to_score = df[~df["nco_code"].astype(str).isin(scores.keys())].copy()

    if len(to_score) == 0:
        print("All occupations already scored!")
    else:
        print(f"\nScoring {len(to_score)} occupations...\n")

        save_lock = Lock()
        failed = []

        def process_row(row):
            nco_code = str(row["nco_code"])
            title = str(row["title"])
            major_group = str(row.get("major_group", "Unknown"))
            try:
                result = score_fn(title, nco_code, major_group, api_key)
                result["ai_exposure"] = max(0, min(10, int(result["ai_exposure"])))
                result["informality"] = max(0, min(10, int(result["informality"])))
                with save_lock:
                    scores[nco_code] = result
                return nco_code, True, None
            except Exception as e:
                return nco_code, False, f"{title}: {e}"

        rows = [row for _, row in to_score.iterrows()]
        use_concurrency = CONCURRENCY if backend == "openai" else 1

        with ThreadPoolExecutor(max_workers=use_concurrency) as pool:
            futures = {pool.submit(process_row, row): row for row in rows}
            pbar = tqdm(total=len(rows), desc="Scoring")
            save_counter = 0

            for future in as_completed(futures):
                nco_code, ok, err = future.result()
                pbar.update(1)
                if not ok:
                    pbar.write(f"  ⚠ Failed: {err}")
                    failed.append(err)
                save_counter += 1
                if save_counter % 10 == 0 or save_counter == len(rows):
                    with save_lock:
                        with open(SCORES_FILE, "w") as f:
                            json.dump(scores, f, indent=2)

            pbar.close()

        # Final save
        with open(SCORES_FILE, "w") as f:
            json.dump(scores, f, indent=2)

        if failed:
            print(f"\n⚠ {len(failed)} occupations failed to score")

    # Summary stats
    print(f"\n✓ Scoring complete. {len(scores)} occupations scored.")
    ai_scores = [v["ai_exposure"] for v in scores.values()]
    inf_scores = [v["informality"] for v in scores.values()]
    if ai_scores:
        print(f"  AI Exposure — avg: {sum(ai_scores)/len(ai_scores):.1f}, "
              f"min: {min(ai_scores)}, max: {max(ai_scores)}")
    if inf_scores:
        print(f"  Informality  — avg: {sum(inf_scores)/len(inf_scores):.1f}, "
              f"min: {min(inf_scores)}, max: {max(inf_scores)}")

    print("\nHighest AI exposure:")
    top_ai = sorted(scores.items(), key=lambda x: x[1]["ai_exposure"], reverse=True)[:5]
    for code, s in top_ai:
        row = df[df["nco_code"].astype(str) == code]
        title = row["title"].values[0] if len(row) else code
        print(f"  {s['ai_exposure']}/10  {title}")

    print("\nHighest informality:")
    top_inf = sorted(scores.items(), key=lambda x: x[1]["informality"], reverse=True)[:5]
    for code, s in top_inf:
        row = df[df["nco_code"].astype(str) == code]
        title = row["title"].values[0] if len(row) else code
        print(f"  {s['informality']}/10  {title}")

    print(f"\n✓ Scores saved to {SCORES_FILE}")
    print("Next: run python 3_build_site_data.py")


if __name__ == "__main__":
    main()
