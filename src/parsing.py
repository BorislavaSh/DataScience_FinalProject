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


ps_raw = pd.read_csv(DATA + "virtwave-playstation-statistics.csv")

check_ps = get_group(ps_raw, "PS5 consoles shipped since launch (cumulative sell-in)")
print(check_ps)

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


def ps5_fy(raw, group, value_name):
    # Generic parser for groups whose metric label is just "FY2021".
    rows = get_group(raw, group)
    rows["fiscal_year"] = rows["label"].str.extract(r"FY(\d{4})", expand=False).astype(int)
    return rows.rename(columns={"number": value_name})[["fiscal_year", value_name]]


# Xboxp parser
def xbox_quarter(rows):
    rows["fiscal_year"] = 2000 + rows["label"].str.extract(r"FY(\d{2})", expand=False).astype(int)
    rows["fiscal_q"] = rows["label"].str.extract(r"Q(\d)", expand=False).astype(int)
    rows["quarter"] = [
        fiscal_to_calendar_quarter(fy, q, start_month=7, named_by="end")
        for fy, q in zip(rows["fiscal_year"], rows["fiscal_q"])
    ]
    return rows

