"""
1_fetch_occupations.py
----------------------
Downloads the NCO-2015 occupation list (pre-parsed CSV by Giles Dickenson-Jones)
and cleans it into occupations.csv for use in the scoring step.

Run: uv run python 1_fetch_occupations.py
"""

import io
import sys
import pandas as pd
import httpx

NCO_CSV_URL = "http://gilesd-j.com/shared_resources/blogs/251128_India_NOC/250614%20-%202015%20NCO%20Draft%20Data%20Table.csv"

# IT/BPO occupations to flag (NCO unit group codes starting with these, or title keywords)
IT_BPO_KEYWORDS = [
    "software", "programmer", "developer", "data entry", "bpo", "call centre",
    "call center", "transcri", "analyst", "systems", "network", "database",
    "information technology", "computer", "web ", "cyber", "cloud",
    "technical support", "help desk", "back office", "processing clerk",
]

# Major group labels from NCO-2015 (first digit of NCO code)
MAJOR_GROUPS = {
    "1": "Managers",
    "2": "Professionals",
    "3": "Technicians & Associate Professionals",
    "4": "Clerical Support Workers",
    "5": "Service & Sales Workers",
    "6": "Skilled Agricultural, Forestry & Fishery Workers",
    "7": "Craft & Related Trades Workers",
    "8": "Plant & Machine Operators & Assemblers",
    "9": "Elementary Occupations",
    "0": "Armed Forces",
}


def download_csv(url: str) -> pd.DataFrame:
    print(f"Downloading NCO-2015 CSV from:\n  {url}")
    try:
        resp = httpx.get(url, follow_redirects=True, timeout=60)
        resp.raise_for_status()
    except httpx.HTTPError as e:
        print(f"\nERROR: Could not download CSV: {e}")
        print("The URL may have changed. Check:")
        print("  https://www.gilesd-j.com/2025/11/28/indias-2015-national-classification-of-occupations-data-file/")
        print("\nFalling back to a minimal built-in occupation list...")
        return build_fallback_df()

    try:
        df = pd.read_csv(io.StringIO(resp.text))
        print(f"Downloaded {len(df)} rows, columns: {list(df.columns)}")
        return df
    except Exception as e:
        print(f"ERROR parsing CSV: {e}")
        return build_fallback_df()


def build_fallback_df() -> pd.DataFrame:
    """
    A minimal representative sample of Indian occupations if the download fails.
    Covers all 9 major groups + IT/BPO prominently.
    """
    rows = [
        # Managers
        {"nco_code": "1111.00", "title": "Legislator", "major_group": "1"},
        {"nco_code": "1120.00", "title": "Managing Director / Chief Executive", "major_group": "1"},
        {"nco_code": "1211.00", "title": "Finance Manager", "major_group": "1"},
        {"nco_code": "1212.00", "title": "Human Resource Manager", "major_group": "1"},
        {"nco_code": "1221.00", "title": "Sales and Marketing Manager", "major_group": "1"},
        {"nco_code": "1330.00", "title": "Information and Communications Technology Manager", "major_group": "1"},
        # Professionals
        {"nco_code": "2111.00", "title": "Physicist", "major_group": "2"},
        {"nco_code": "2131.00", "title": "Biologist", "major_group": "2"},
        {"nco_code": "2141.00", "title": "Industrial Engineer", "major_group": "2"},
        {"nco_code": "2143.00", "title": "Civil Engineer", "major_group": "2"},
        {"nco_code": "2151.00", "title": "Electrical Engineer", "major_group": "2"},
        {"nco_code": "2166.00", "title": "Graphic Designer", "major_group": "2"},
        {"nco_code": "2211.00", "title": "Physician (General)", "major_group": "2"},
        {"nco_code": "2221.00", "title": "Nurse Professional", "major_group": "2"},
        {"nco_code": "2310.00", "title": "University Teacher", "major_group": "2"},
        {"nco_code": "2320.00", "title": "Vocational Education Teacher", "major_group": "2"},
        {"nco_code": "2330.00", "title": "Secondary School Teacher", "major_group": "2"},
        {"nco_code": "2341.00", "title": "Primary School Teacher", "major_group": "2"},
        {"nco_code": "2411.00", "title": "Accountant", "major_group": "2"},
        {"nco_code": "2421.00", "title": "Lawyer / Advocate", "major_group": "2"},
        {"nco_code": "2511.00", "title": "Systems Analyst", "major_group": "2"},
        {"nco_code": "2512.00", "title": "Software Developer", "major_group": "2"},
        {"nco_code": "2513.00", "title": "Web Developer", "major_group": "2"},
        {"nco_code": "2521.00", "title": "Database Designer / Administrator", "major_group": "2"},
        {"nco_code": "2522.00", "title": "Systems Administrator", "major_group": "2"},
        {"nco_code": "2529.00", "title": "ICT Security Specialist", "major_group": "2"},
        {"nco_code": "2611.00", "title": "Paralegal / Legal Associate", "major_group": "2"},
        # Technicians
        {"nco_code": "3112.00", "title": "Civil Engineering Technician", "major_group": "3"},
        {"nco_code": "3114.00", "title": "Electrical Engineering Technician", "major_group": "3"},
        {"nco_code": "3122.00", "title": "Manufacturing Supervisor", "major_group": "3"},
        {"nco_code": "3212.00", "title": "Medical Laboratory Technician", "major_group": "3"},
        {"nco_code": "3221.00", "title": "Nursing Associate Professional", "major_group": "3"},
        {"nco_code": "3311.00", "title": "Securities Dealer / Broker", "major_group": "3"},
        {"nco_code": "3312.00", "title": "Insurance Agent", "major_group": "3"},
        {"nco_code": "3321.00", "title": "Trade Broker", "major_group": "3"},
        {"nco_code": "3351.00", "title": "Customs / Border Inspector", "major_group": "3"},
        {"nco_code": "3511.00", "title": "ICT Operations Technician", "major_group": "3"},
        {"nco_code": "3512.00", "title": "ICT User Support Technician / Help Desk", "major_group": "3"},
        {"nco_code": "3514.00", "title": "Web Technician", "major_group": "3"},
        # Clerical
        {"nco_code": "4110.00", "title": "General Office Clerk", "major_group": "4"},
        {"nco_code": "4120.00", "title": "Secretary / Keyboard Operator", "major_group": "4"},
        {"nco_code": "4131.00", "title": "Typist / Data Entry Clerk", "major_group": "4"},
        {"nco_code": "4132.00", "title": "Data Entry Operator (Computer)", "major_group": "4"},
        {"nco_code": "4211.00", "title": "Bank Teller", "major_group": "4"},
        {"nco_code": "4225.00", "title": "Travel Consultant", "major_group": "4"},
        {"nco_code": "4226.00", "title": "Receptionist", "major_group": "4"},
        {"nco_code": "4229.00", "title": "BPO / Call Centre Agent", "major_group": "4"},
        {"nco_code": "4312.00", "title": "Payroll Clerk", "major_group": "4"},
        {"nco_code": "4321.00", "title": "Inventory / Stock Clerk", "major_group": "4"},
        # Service & Sales
        {"nco_code": "5111.00", "title": "Flight Attendant", "major_group": "5"},
        {"nco_code": "5120.00", "title": "Cook", "major_group": "5"},
        {"nco_code": "5131.00", "title": "Waiter / Waitress", "major_group": "5"},
        {"nco_code": "5141.00", "title": "Hairdresser / Barber", "major_group": "5"},
        {"nco_code": "5151.00", "title": "Building Caretaker / Watchman", "major_group": "5"},
        {"nco_code": "5161.00", "title": "Astrologer / Fortune Teller", "major_group": "5"},
        {"nco_code": "5169.00", "title": "Domestic Worker / House Help", "major_group": "5"},
        {"nco_code": "5211.00", "title": "Street Vendor / Hawker", "major_group": "5"},
        {"nco_code": "5221.00", "title": "Shop Owner / Retail Trader", "major_group": "5"},
        {"nco_code": "5230.00", "title": "Cashier / Checkout Operator", "major_group": "5"},
        {"nco_code": "5311.00", "title": "Child Care Worker", "major_group": "5"},
        {"nco_code": "5321.00", "title": "Health Care Assistant", "major_group": "5"},
        {"nco_code": "5411.00", "title": "Firefighter", "major_group": "5"},
        {"nco_code": "5412.00", "title": "Police Officer", "major_group": "5"},
        {"nco_code": "5414.00", "title": "Security Guard", "major_group": "5"},
        # Agricultural
        {"nco_code": "6111.00", "title": "Crop Farmer (Subsistence)", "major_group": "6"},
        {"nco_code": "6112.00", "title": "Vegetable / Horticulture Farmer", "major_group": "6"},
        {"nco_code": "6121.00", "title": "Livestock Farmer", "major_group": "6"},
        {"nco_code": "6130.00", "title": "Crop & Animal Farmer (Mixed)", "major_group": "6"},
        {"nco_code": "6210.00", "title": "Forestry Worker", "major_group": "6"},
        {"nco_code": "6221.00", "title": "Fisherman / Fisher", "major_group": "6"},
        # Craft
        {"nco_code": "7111.00", "title": "House Builder / Construction Worker", "major_group": "7"},
        {"nco_code": "7113.00", "title": "Stonemason / Tile Setter", "major_group": "7"},
        {"nco_code": "7121.00", "title": "Roofer", "major_group": "7"},
        {"nco_code": "7131.00", "title": "Painter / Plasterer", "major_group": "7"},
        {"nco_code": "7211.00", "title": "Moulder / Welder", "major_group": "7"},
        {"nco_code": "7221.00", "title": "Blacksmith / Hammer Smith", "major_group": "7"},
        {"nco_code": "7231.00", "title": "Motor Vehicle Mechanic", "major_group": "7"},
        {"nco_code": "7311.00", "title": "Precision Instrument Maker", "major_group": "7"},
        {"nco_code": "7411.00", "title": "Electrician", "major_group": "7"},
        {"nco_code": "7421.00", "title": "Electronics Mechanic", "major_group": "7"},
        {"nco_code": "7431.00", "title": "Tailor / Dressmaker", "major_group": "7"},
        {"nco_code": "7511.00", "title": "Baker / Confectioner", "major_group": "7"},
        {"nco_code": "7512.00", "title": "Butcher / Fish Monger", "major_group": "7"},
        {"nco_code": "7531.00", "title": "Weaver / Textile Worker", "major_group": "7"},
        {"nco_code": "7536.00", "title": "Cobbler / Shoe Maker", "major_group": "7"},
        {"nco_code": "7549.00", "title": "Handicraft Worker", "major_group": "7"},
        # Machine Operators
        {"nco_code": "8111.00", "title": "Mining / Quarrying Machine Operator", "major_group": "8"},
        {"nco_code": "8121.00", "title": "Metal Processing Plant Operator", "major_group": "8"},
        {"nco_code": "8131.00", "title": "Chemical Processing Plant Operator", "major_group": "8"},
        {"nco_code": "8141.00", "title": "Rubber / Plastics Products Machine Operator", "major_group": "8"},
        {"nco_code": "8151.00", "title": "Paper Products Machine Operator", "major_group": "8"},
        {"nco_code": "8161.00", "title": "Power Plant Operator", "major_group": "8"},
        {"nco_code": "8171.00", "title": "Automated Assembly Line Operator", "major_group": "8"},
        {"nco_code": "8211.00", "title": "Garment / Textile Machine Operator", "major_group": "8"},
        {"nco_code": "8311.00", "title": "Locomotive Driver / Train Operator", "major_group": "8"},
        {"nco_code": "8321.00", "title": "Car / Taxi Driver / Auto Rickshaw Driver", "major_group": "8"},
        {"nco_code": "8322.00", "title": "Bus / Truck Driver", "major_group": "8"},
        {"nco_code": "8341.00", "title": "Agricultural Equipment Operator (Tractor)", "major_group": "8"},
        {"nco_code": "8350.00", "title": "Ship / Boat Deck Officer", "major_group": "8"},
        # Elementary
        {"nco_code": "9111.00", "title": "Domestic Cleaner / Helper", "major_group": "9"},
        {"nco_code": "9112.00", "title": "Helper / Handyman", "major_group": "9"},
        {"nco_code": "9121.00", "title": "Laundry / Ironing Worker", "major_group": "9"},
        {"nco_code": "9122.00", "title": "Vehicle Cleaner / Washer", "major_group": "9"},
        {"nco_code": "9211.00", "title": "Agricultural Labourer", "major_group": "9"},
        {"nco_code": "9212.00", "title": "Plantation Labourer", "major_group": "9"},
        {"nco_code": "9213.00", "title": "Fishery Labourer", "major_group": "9"},
        {"nco_code": "9311.00", "title": "Mining Labourer", "major_group": "9"},
        {"nco_code": "9312.00", "title": "Construction / Building Labourer", "major_group": "9"},
        {"nco_code": "9321.00", "title": "Packer / Hand Packer", "major_group": "9"},
        {"nco_code": "9331.00", "title": "Delivery / Courier Worker", "major_group": "9"},
        {"nco_code": "9332.00", "title": "Porter / Loader", "major_group": "9"},
        {"nco_code": "9333.00", "title": "Sweeper / Sanitation Worker", "major_group": "9"},
        {"nco_code": "9334.00", "title": "Waste Picker / Rag Picker", "major_group": "9"},
        {"nco_code": "9411.00", "title": "Fast Food Preparer", "major_group": "9"},
        {"nco_code": "9412.00", "title": "Street Food Vendor / Dhaba Worker", "major_group": "9"},
        {"nco_code": "9510.00", "title": "Street Sweeper / Road Cleaner", "major_group": "9"},
        {"nco_code": "9520.00", "title": "Newspaper / Flyer Distributor", "major_group": "9"},
    ]
    print(f"Using fallback occupation list with {len(rows)} occupations.")
    return pd.DataFrame(rows)


def clean_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize the NCO CSV into a consistent schema."""
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    print(f"Columns after normalization: {list(df.columns)}")

    # Try to find the title column
    title_col = next(
        (c for c in df.columns if "title" in c or "occupation" in c or "name" in c),
        None
    )
    code_col = next(
        (c for c in df.columns if "code" in c or "nco" in c),
        None
    )

    if not title_col or not code_col:
        print(f"WARNING: Could not auto-detect title/code columns. Columns: {list(df.columns)}")
        df = df.rename(columns={df.columns[0]: "nco_code", df.columns[1]: "title"})
    else:
        df = df.rename(columns={title_col: "title", code_col: "nco_code"})

    # Drop rows with no title
    df = df[df["title"].notna() & (df["title"].str.strip() != "")]
    df["nco_code"] = df["nco_code"].astype(str).str.strip()

    # ── Clean titles ──
    # Collapse embedded newlines and runs of whitespace into a single space
    df["title"] = (
        df["title"]
        .str.replace(r"[\n\r]+", " ", regex=True)
        .str.replace(r"\s{2,}", " ", regex=True)
        .str.strip()
        .str.replace(r"\.$", "", regex=True)   # trailing periods
    )

    # Fix known typos from the source data
    TYPO_FIXES = {
        "Special Needs Teachersq": "Special Needs Teachers",
        "Air Conditioning and Refrigeration Mechanics3": "Air Conditioning and Refrigeration Mechanics",
        "Generalist MedicalPractitioners, Allopathic": "Generalist Medical Practitioners, Allopathic",
    }
    df["title"] = df["title"].replace(TYPO_FIXES)

    # ── Filter out bad rows ──
    # Drop rows where nco_code is "0.0" (parsing artifacts, not real occupations)
    n_before = len(df)
    df = df[df["nco_code"] != "0.0"].copy()
    n_dropped_zero = n_before - len(df)
    if n_dropped_zero:
        print(f"Dropped {n_dropped_zero} rows with nco_code=0.0 (parsing artifacts)")

    # Keep only unit-level occupations: 4-digit codes (with optional decimal)
    # This filters out group headers like "311.0" (3-digit) 
    is_unit = df["nco_code"].str.match(r"^\d{4}[\d.]*$", na=False)
    n_before = len(df)
    df = df[is_unit].copy()
    print(f"Kept {len(df)} unit-level occupations (removed {n_before - len(df)} group/sub-group headers)")

    # Derive major group from first digit of nco_code
    df["major_group_code"] = df["nco_code"].str.extract(r"^(\d)").fillna("9")
    df["major_group"] = df["major_group_code"].map(MAJOR_GROUPS).fillna("Elementary Occupations")

    # Flag IT/BPO
    title_lower = df["title"].str.lower()
    df["is_it_bpo"] = title_lower.apply(
        lambda t: any(kw in t for kw in IT_BPO_KEYWORDS)
    )

    # ── Deduplicate ──
    # Many codes appear multiple times with slight title variations (newline vs no-newline).
    # Keep the first occurrence per nco_code (after cleaning, duplicates are identical or near-identical).
    n_before = len(df)
    df = df.drop_duplicates(subset=["nco_code"], keep="first").reset_index(drop=True)
    n_deduped_code = n_before - len(df)

    # Also deduplicate by normalized title (catch remaining near-dupes across different codes)
    n_before = len(df)
    df = df.drop_duplicates(subset=["title"], keep="first").reset_index(drop=True)
    n_deduped_title = n_before - len(df)

    if n_deduped_code or n_deduped_title:
        print(f"Deduplicated: {n_deduped_code} by nco_code, {n_deduped_title} by title")

    return df[["nco_code", "title", "major_group", "is_it_bpo"]].copy()


def main():
    df_raw = download_csv(NCO_CSV_URL)
    df = clean_df(df_raw)

    print(f"\n✓ Final occupation list: {len(df)} occupations")
    print(f"  IT/BPO flagged: {df['is_it_bpo'].sum()}")
    print(f"\nMajor group breakdown:")
    for grp, cnt in df["major_group"].value_counts().items():
        print(f"  {grp}: {cnt}")

    out_path = "occupations.csv"
    df.to_csv(out_path, index=False)
    print(f"\n✓ Saved to {out_path}")

    # Show a sample
    print("\nSample (first 10):")
    print(df.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
