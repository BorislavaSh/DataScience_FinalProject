# Parsing helpers for the XBOX and PS5 files and the Kaggle games file.
import numpy as np
import pandas as pd
import re
import sys
sys.path.append("..")
DATA = "../data/raw/"

unicode_minus = "−"
em_dash = " — "

def to_number(text):
    # Convert text to a float.

    if pd.isna(text):
        return np.nan
    clean = str(text).replace(unicode_minus, "-").replace(",", "")
    reg_match = re.search(r"[-+]?\d+(?:\.\d+)?", clean)
    return float(reg_match.group()) if reg_match else np.nan


def split_timeframes(text):
    #Split "FY2020 — Q3 (Oct–Dec)" into "('FY2020', 'Q3 (Oct–Dec)')"

    split_text = str(text).split(em_dash, 1)
    return (split_text[0], split_text[1]) if len(split_text) == 2 else (split_text[0], "")


def get_group(raw_file, group_name):
   # Return the rows of one group with period/item split and a numeric column.
    rows = raw_file[raw_file["group"] == group_name].copy()
    labels = rows["metric"].apply(split_timeframes)
    rows["label"] = [a for a, _ in labels]
    rows["item"] = [b for _, b in labels]
    rows["number"] = rows["value"].apply(to_number)
    return rows.reset_index(drop=True)


def fiscal_to_calendar_quarter(fis_year, fis_qrt, start_month, named_by="start"):
   # Return the calendar quarter of a fiscal quarter.

    start_year = fis_year if named_by == "start" else fis_year - 1
    months = start_year * 12 + (start_month - 1) + 3 * (fis_qrt - 1)
    year, qrt_index = divmod(months, 12)
    return pd.Period(year=year, quarter=qrt_index // 3 + 1, freq="Q")


# PS5 file parser
def ps5_ship_quarterly(raw):
    # PS5 shipments
    rows = get_group(raw, "PS5 consoles shipped by quarter")
    rows = rows[rows["item"].str.startswith("Q")].copy()
    rows["fiscal_year"] = rows["label"].str.extract(r"FY(\d{4})", expand=False).astype(int)
    rows["fiscal_q"] = rows["item"].str.extract(r"Q(\d)", expand=False).astype(int)
    rows["quarter"] = [
        fiscal_to_calendar_quarter(fy, q, start_month=4, named_by="start")
        for fy, q in zip(rows["fiscal_year"], rows["fiscal_q"])
    ]
    rows = rows.rename(columns={"number": "units_m"})
    rows = rows.dropna(subset=["units_m"])       # pre-launch and not-yet-reported
    return rows[["quarter", "fiscal_year", "fiscal_q", "units_m"]].reset_index(drop=True)


def parse_fy(raw, group, value_name):
    # Generic parser for groups whose metric label is just "FY2021".
    rows = get_group(raw, group)
    rows["fiscal_year"] = rows["label"].str.extract(r"FY(\d{4})", expand=False).astype(int)
    return rows.rename(columns={"number": value_name})[["fiscal_year", value_name]]

def ps5_ps4_cumulative(raw):
    # PS4 and PS5 cumulative shipments (millions) by years since launch.

    rows = get_group(raw, "PS4 vs PS5 cumulative shipments by year since launch")
    rows = rows[rows["item"].str.contains(r"PS[45] \(cumulative\)")].copy()
    rows["console"] = rows["item"].str.extract(r"(PS[45])", expand=False)
    rows["years_since_launch"] = rows["label"].str.extract(r"Year (\d)", expand=False).astype(float)
    rows.loc[rows["label"].str.contains("one quarter"), "years_since_launch"] = 6.25
    rows.loc[rows["label"].str.contains("two quarters"), "years_since_launch"] = 6.5
    return rows.pivot(index="years_since_launch", columns="console", values="number")


def parse_ps_plus(raw):
    # PS Plus subscribers (millions) with the calendar month they refer to.

    rows = get_group(raw, "PlayStation Plus subscribers as published by Sony")
    rows["fiscal_year"] = rows["label"].str.extract(r"FY(\d{4})", expand=False).astype(int)
    month_number = {"Jun": 6, "Sep": 9, "Dec": 12, "Mar": 3}
    rows["date"] = [
        pd.Timestamp(year=fy + (1 if m == "Mar" else 0), month=month_number[m], day=1)
        for fy, m in zip(rows["fiscal_year"], rows["item"])
    ]
    return rows.rename(columns={"number": "ps_plus_m"})[["date", "ps_plus_m"]]



# Xboxp parser ---------------------------------------------------------
def xbox_quarter(rows):
    rows["fiscal_year"] = 2000 + rows["label"].str.extract(r"FY(\d{2})", expand=False).astype(int)
    rows["fiscal_q"] = rows["label"].str.extract(r"Q(\d)", expand=False).astype(int)
    rows["quarter"] = [
        fiscal_to_calendar_quarter(fy, q, start_month=7, named_by="end")
        for fy, q in zip(rows["fiscal_year"], rows["fiscal_q"])
    ]
    return rows

def parse_xbox_quarterly_revenue(raw):
    # Xbox revenue per Microsoft fiscal quarter, in billions of US dollars.
    rows = get_group(raw, "Xbox revenue by quarter, July 2022 – September 2026")
    rows = xbox_quarter(rows)
    rows["marked_with_asterisk"] = rows["value"].str.contains(r"\*", regex=True)
    rows = rows.rename(columns={"number": "revenue_bn"})
    return rows[["quarter", "fiscal_year", "fiscal_q", "revenue_bn",
                 "marked_with_asterisk"]].reset_index(drop=True)


def parse_xbox_growth_quarterly(raw):
    # Year-on-year growth (%) of Xbox revenue
    rows = get_group(
        raw, "Year-on-year growth in Xbox revenue, content and services, and hardware, by quarter")
    rows = rows[rows["item"].isin(["Xbox revenue", "Content and services", "Hardware"])].copy()
    rows = xbox_quarter(rows)
    wide = rows.pivot(index="quarter", columns="item", values="number")
    return wide.rename(columns={
        "Xbox revenue": "total_yoy_pct",
        "Content and services": "content_yoy_pct",
        "Hardware": "hardware_yoy_pct",
    })


def parse_game_pass(raw):
    # Game Pass subscriber announcements (millions; '10M+' is read as 10).
    rows = get_group(raw, "Xbox Game Pass subscribers as announced by Microsoft, 2020–2024")
    rows["date"] = pd.to_datetime(rows["label"], format="mixed")
    return rows.rename(columns={"number": "game_pass_m"})[["date", "game_pass_m"]]

def load_games(path):
    # Load the Kaggle games file; a blank subscription means 'None'.
    games = pd.read_csv(path)
    games["Subscription_Service"] = games["Subscription_Service"].fillna("None")
    return games

ps_raw = pd.read_csv(DATA + "virtwave-playstation-statistics.csv")
xbox_raw = pd.read_csv(DATA + "virtwave-xbox-statistics.csv")
check_ps = get_group(ps_raw, "PS5 consoles shipped since launch (cumulative sell-in)")
print(check_ps)


ps5_q = ps5_ship_quarterly(ps_raw)                              # PS5 shipments per quarter (millions)
gns = parse_fy(ps_raw, "Game & Network Services segment sales", "gns_sales_bn_yen")
trajectory = ps5_ps4_cumulative(ps_raw)                  # PS4 vs PS5 cumulative
print(trajectory)
xbox_rev_q = parse_xbox_quarterly_revenue(xbox_raw)               # Xbox revenue per quarter (billion USD)
xbox_fy = parse_fy(xbox_raw, "Xbox (Gaming) revenue by Microsoft fiscal year, FY2019–FY2026", "xbox_rev_bn")
xbox_growth_q = parse_xbox_growth_quarterly(xbox_raw)             # year-on-year growth in percent

print("PS5 quarters parsed:", len(ps5_q), "| Xbox revenue quarters:", len(xbox_rev_q), "| Xbox growth quarters:", len(xbox_growth_q))

ps_plus = parse_ps_plus(ps_raw)
game_pass = parse_game_pass(xbox_raw)

print(f"PS Plus: {ps_plus}, Game Pass: {game_pass}")

games = load_games(DATA + "xbox_playstation_games_dataset.csv")

print(games.shape)