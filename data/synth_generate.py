import numpy as np, pandas as pd
from datetime import datetime, timedelta
import random, os

np.random.seed(42); random.seed(42)

days = 60
routes_per_day = 60
drivers = 120
start = datetime.today().date() - timedelta(days=days)
stations = ["STN-A","STN-B"]
lanes = ["L1","L2","L3","L4"]

def weather_row(day):
    base = np.random.beta(2,5)
    storm = 1 if np.random.rand()<0.2 and day.weekday() in (4,5) else 0
    precip = round((base*3)+(15*storm*np.random.rand()),2)
    wind = round(np.random.uniform(2,30) + (20*storm*np.random.rand()),2)
    snow = round(max(0, np.random.normal(0.5 if storm else 0, 0.8)),2)
    temp = round(np.random.uniform(15,95) - (10*storm*np.random.rand()),1)
    return precip, wind, snow, temp, storm

def capacity_row(day):
    vans_avail = int(np.random.normal(58, 4))
    callouts = max(0, int(np.random.normal(3,2)))
    planned = routes_per_day
    launched = max(0, min(planned, planned - max(0, callouts - 1)))
    return vans_avail, callouts, planned, launched

driver_df = pd.DataFrame({
    "driver_id": [f"D{str(i).zfill(4)}" for i in range(drivers)],
    "tenure_weeks": np.random.randint(1, 40, drivers),
    "avg_pace": np.random.normal(18, 3, drivers).round(2),
    "rescue_rate": np.clip(np.random.normal(0.15, 0.07, drivers),0,1).round(3),
    "safety_incidents": np.random.poisson(0.1, drivers)
})

deliveries, routes, shifts, capacities, weathers, rescues = [], [], [], [], [], []

for d in range(days):
    day = start + timedelta(days=d)
    precip, wind, snow, temp, storm = weather_row(day)
    vans_avail, callouts, planned, launched = capacity_row(day)

    weathers.append({"date": str(day), "station_zip":"80538", "precip_mm":precip, "wind_mph":wind, "snow_cm":snow, "temp_f":temp, "storm_flag":bool(storm)})
    capacities.append({"date": str(day), "vans_available":vans_avail, "callouts":callouts, "routes_planned":planned, "routes_launched":launched})

    for r in range(routes_per_day):
        route_id = f"R{day.strftime('%m%d')}-{r:03d}"
        driver_id = random.choice(driver_df["driver_id"].tolist())
        station = random.choice(stations)
        lane = random.choice(lanes)
        sort_delay_min = max(0, int(np.random.normal(10 + 20*storm, 8)))
        sort_delay_flag = sort_delay_min > 25

        stops = int(np.random.normal(145, 25))
        packages = int(stops * np.random.uniform(1.05, 1.35))

        # risk features
        new_driver = (driver_df.loc[driver_df.driver_id==driver_id,"tenure_weeks"].iloc[0] < 6)
        capacity_short = vans_avail < planned
        rescue_happened = np.random.rand() < (0.12 + 0.15*storm + 0.08*capacity_short)
        rts_fail_prob = 0.08 + 0.12*storm + 0.08*sort_delay_flag + 0.06*new_driver + 0.05*rescue_happened + 0.06*capacity_short + min(0.12, precip/50.0)
        rts_on_time = np.random.rand() > rts_fail_prob
        fail_reason = "" if rts_on_time else random.choice(["weather","late_sort","capacity","rescues","rookie","unknown"])

        routes.append({"route_id":route_id, "driver_id":driver_id})
        shifts.append({"route_id":route_id, "date":str(day), "station_lane":lane, "sort_delay_min":sort_delay_min, "van_id":f"V{np.random.randint(1,100):03d}"})
        deliveries.append({"date":str(day), "route_id":route_id, "driver_id":driver_id, "stops":stops, "packages":packages, "rts_on_time":rts_on_time, "fail_reason":fail_reason})
        if rescue_happened:
            to_route = f"{route_id}-B"  # synthetic split
            rescues.append({"event_id":f"X{route_id}", "from_route":route_id, "to_route":to_route, "stops_transferred":int(np.random.normal(18,6)), "time_min":int(np.random.normal(45,15))})

# write CSVs
os.makedirs("data", exist_ok=True)
pd.DataFrame(deliveries).to_csv("data/deliveries.csv", index=False)
driver_df.to_csv("data/drivers.csv", index=False)
pd.DataFrame(shifts).to_csv("data/shifts.csv", index=False)
pd.DataFrame(capacities).to_csv("data/capacity.csv", index=False)
pd.DataFrame(weathers).to_csv("data/weather.csv", index=False)
pd.DataFrame(rescues).to_csv("data/rescues.csv", index=False)
print("Synthetic CSVs written to ./data")
