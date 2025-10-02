import pandas as pd

def kpi_cards(df):
    if df.empty: return {"fail_rate":0,"median_precip":0,"avg_sort_delay":0,"avg_tenure":0}
    return {
        "fail_rate": 1.0,
        "median_precip": df["median_precip"].iloc[0],
        "avg_sort_delay": df["avg_sort_delay"].iloc[0],
        "avg_tenure": df["avg_tenure"].iloc[0],
    }

def bin_precip(v):
    if v<=2: return "0-2mm"
    if v<=5: return "2-5mm"
    if v<=10: return "5-10mm"
    return "10mm+"
