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