import numpy as np, pandas as pd, requests
rows, url = [], "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
params = {"assets": "btc", "metrics": "PriceUSD,CapMVRVCur,HashRate,IssTotUSD", "frequency": "1d", "page_size": 10000, "start_time": "2010-07-18"}
while url:
    j = requests.get(url, params=params, timeout=60).json(); rows += j["data"]; url = j.get("next_page_url"); params = None
cm = pd.DataFrame(rows); cm["time"] = pd.to_datetime(cm["time"]).dt.tz_localize(None).dt.normalize(); cm = cm.set_index("time")
for c in ["PriceUSD", "CapMVRVCur", "HashRate", "IssTotUSD"]: cm[c] = pd.to_numeric(cm.get(c), errors="coerce")
p = cm["PriceUSD"].dropna(); idx = p.index
fng = requests.get("https://api.alternative.me/fng/?limit=0&format=json", timeout=60).json()["data"]
fng = pd.Series({pd.Timestamp(int(x["timestamp"]), unit="s").normalize(): float(x["value"]) for x in fng}).sort_index()
hr = cm["HashRate"]; h30, h60 = hr.rolling(30).mean(), hr.rolling(60).mean()
below = (h30 < h60); cross_up = below.shift(1, fill_value=False) & ~below & below.rolling(20).sum().shift(1).ge(10)
ribbon = cross_up.astype(int).rolling(45, min_periods=1).max().astype(bool)
puell = cm["IssTotUSD"] / cm["IssTotUSD"].rolling(365).mean()
ma1400 = p.rolling(1400).mean(); mvrv = cm["CapMVRVCur"]; realized = p / mvrv; dd = p / p.cummax() - 1
sig = pd.DataFrame({"MVRV<1": mvrv < 1, "Under 200-ugers MA": p < ma1400, "Puell<0.5": puell < 0.5, "Hash ribbon": ribbon,
                    "-70% fra ATH": dd <= -0.70, "F&G<=15": (fng <= 15).reindex(idx).fillna(False)}).reindex(idx).fillna(False)
score = sig.sum(axis=1)
print(f"DATO {idx[-1].date()} | F&G {fng.index[-1].date()} = {fng.iloc[-1]:.0f} (7 dage: {list(fng.tail(7).astype(int))})")
print(f"Kurs {p.iloc[-1]:,.0f} | ATH {p.cummax().iloc[-1]:,.0f} | fald {dd.iloc[-1]*100:.1f}% | -70% svarer til {p.cummax().iloc[-1]*0.3:,.0f}")
print(f"MVRV {mvrv.dropna().iloc[-1]:.3f} | realized price {realized.dropna().iloc[-1]:,.0f} (for 7 dage siden {realized.dropna().iloc[-8]:,.0f})")
print(f"200W (1400d) {ma1400.iloc[-1]:,.0f} | kurs vs {(p.iloc[-1]/ma1400.iloc[-1]-1)*100:+.1f}%")
iss = cm["IssTotUSD"]; print(f"Puell {puell.dropna().iloc[-1]:.2f} | 365d snit udstedelse/dag {iss.rolling(365).mean().iloc[-1]:,.0f} $ | Puell 0.5 kræver dagsudstedelse {0.5*iss.rolling(365).mean().iloc[-1]:,.0f} $ ≈ kurs {0.5*iss.rolling(365).mean().iloc[-1]/ (iss.iloc[-1]/p.iloc[-1]):,.0f}")
print(f"Hashrate 30d vs 60d {(h30.iloc[-1]/h60.iloc[-1]-1)*100:+.1f}% ({'under' if h30.iloc[-1]<h60.iloc[-1] else 'over'}); dage med 30d<60d i træk: {int(below[::-1].cumprod().sum())}")
print("SIGNALER:", {c: bool(sig[c].iloc[-1]) for c in sig.columns}, "SCORE", int(score.iloc[-1]))
print("Score sidste 14 dage:", list(score.tail(14).astype(int)))
print("Kurs sidste 7 dage:", [round(x) for x in p.tail(7)])
print("MVRV sidste 7 dage:", [round(x, 3) for x in mvrv.tail(7)])
