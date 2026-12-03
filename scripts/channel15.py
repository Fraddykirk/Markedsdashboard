import numpy as np, pandas as pd, requests, math
rows, url = [], "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
params = {"assets": "btc", "metrics": "PriceUSD", "frequency": "1d", "page_size": 10000, "start_time": "2010-07-18"}
while url:
    j = requests.get(url, params=params, timeout=60).json(); rows += j["data"]; url = j.get("next_page_url"); params = None
p = pd.Series({pd.Timestamp(x["time"][:10]): float(x["PriceUSD"]) for x in rows if x.get("PriceUSD")}).sort_index()
end = p.index[-1]; now = p.iloc[-1]
print(f"Seneste: {end.date()} kurs {now:,.0f}")
def chan(years):
    s = p[p.index > end - pd.DateOffset(years=years)]
    t = np.array([(d - s.index[0]).days / 365.25 for d in s.index]); y = np.log(s.values)
    b, a = np.polyfit(t, y, 1); res = y - (a + b*t); sd = res.std()
    tr = math.exp(a + b*t[-1]); z = res[-1] / sd
    lv = {k: tr*math.exp(k*sd) for k in (-2, -1, 0, 1, 2)}
    # hvor ofte under -1σ / -2σ, og minimum
    print(f"\n== {years} år ({s.index[0].date()} – {end.date()}) ==")
    print(f"Trendvækst p.a. {(math.exp(b)-1)*100:.1f}%   σ (log) {sd:.3f} → 1σ = ×{math.exp(sd):.2f}")
    print(f"Position nu: {z:+.2f} σ  (kurs {now:,.0f} vs trend {tr:,.0f}, {(now/tr-1)*100:+.0f}%)")
    print("Niveauer i dag: " + "  ".join(f"{k:+d}σ: {v:,.0f}" for k, v in lv.items()))
    zz = res / sd
    print(f"Andel af dagene under -1σ: {np.mean(zz < -1)*100:.1f}%, under -2σ: {np.mean(zz < -2)*100:.1f}%; laveste {zz.min():+.2f}σ ({s.index[zz.argmin()].date()}), højeste {zz.max():+.2f}σ ({s.index[zz.argmax()].date()})")
    for b_ in ["2015-01-14", "2018-12-15", "2020-03-12", "2022-11-21"]:
        bt = pd.Timestamp(b_)
        if bt in s.index: print(f"   Bund {b_}: {zz[s.index.get_loc(bt)]:+.2f}σ")
for y in (10, 15):
    chan(y)
# power law (log-log siden genesis) til sammenligning
g = pd.Timestamp("2009-01-03"); s = p[p.index > end - pd.DateOffset(years=15)]
x = np.log(np.array([(d - g).days for d in s.index])); y = np.log(s.values)
b, a = np.polyfit(x, y, 1); res = y - (a + b*x); sd = res.std(); tr = math.exp(a + b*x[-1])
print(f"\n== Til sammenligning: power law (log-log), 15 år ==\nPosition nu {res[-1]/sd:+.2f} σ, trend {tr:,.0f}, -1σ {tr*math.exp(-sd):,.0f}, -2σ {tr*math.exp(-2*sd):,.0f}, σ {sd:.3f}, eksponent {b:.2f}")
