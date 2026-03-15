# AI Exposure of the Indian Job Market

Analyzing how susceptible every occupation in India's economy is to AI and automation, using data from the National Classification of Occupations 2015 (NCO-2015) and the Periodic Labour Force Survey (PLFS).

**Inspired by [karpathy/jobs](https://github.com/karpathy/jobs)**

## What's different from the US version

- Uses **NCO-2015** (India's ~1,000+ occupation classification) instead of BLS OOH
- Adds a second scoring axis: **Informality** (how likely the occupation is performed in the informal economy)
- IT/BPO sector is highlighted as a distinct category given India's unique exposure
- Employment data from PLFS

## Pipeline

1. **`1_fetch_occupations.py`** — Downloads the NCO-2015 CSV (pre-parsed by Giles Dickenson-Jones) and cleans it into a working occupation list
2. **`2_score.py`** — Sends each occupation to an LLM (Gemini Flash via OpenRouter, or Gemini API directly) to score:
   - `ai_exposure` (0–10): How much will AI reshape this occupation?
   - `informality` (0–10): How likely is this job performed in the informal economy?
3. **`3_build_site_data.py`** — Merges occupation data and scores into `site/data.json`
4. **`site/index.html`** — Interactive treemap visualization

## Setup

```bash
# Install uv if you don't have it
curl -LsSf https://astral.sh/uv/install.sh | sh

# Install dependencies
uv sync
```

Create a `.env` file with your API key. You can use either:

**Option A: Google Gemini directly (recommended, has free tier)**
```
GEMINI_API_KEY=your_key_here
```
Get a free key at: https://aistudio.google.com/app/apikey

**Option B: OpenRouter (same as karpathy used)**
```
OPENROUTER_API_KEY=your_key_here
```

## Usage

```bash
# Step 1: Fetch and clean the occupation list
uv run python 1_fetch_occupations.py

# Step 2: Score AI exposure + informality (uses LLM API, takes ~30-60 min for full run)
uv run python 2_score.py

# Step 3: Build the site data
uv run python 3_build_site_data.py

# Step 4: Serve locally
cd site && python -m http.server 8000
# Open http://localhost:8000
```

## Scoring rubric

### AI Exposure (0–10)
- **0–1**: Physical, manual, real-time human presence required (e.g. construction laborer, farmer)
- **2–3**: Mostly physical with some cognitive elements (e.g. electrician, nurse aide)
- **4–5**: Mix of physical and knowledge work (e.g. retail, healthcare)
- **6–7**: Primarily knowledge work, some human judgment (e.g. teacher, manager)
- **8–9**: Fully screen-based, digital output (e.g. software developer, data analyst, BPO agent)
- **10**: Entirely automatable today (e.g. data entry, transcription)

### Informality (0–10)
- **0–2**: Almost always formal sector (e.g. government jobs, corporate IT)
- **3–5**: Mixed (e.g. retail, construction supervision)
- **6–8**: Predominantly informal (e.g. domestic workers, street vendors)
- **9–10**: Almost entirely informal (e.g. agricultural laborers, waste pickers)

## Data sources

- **Occupation list**: NCO-2015 CSV by [Giles Dickenson-Jones](https://www.gilesd-j.com/2025/11/28/indias-2015-national-classification-of-occupations-data-file/)
- **Employment data**: PLFS 2022-23 (Ministry of Statistics)
- **Scoring**: Google Gemini Flash
