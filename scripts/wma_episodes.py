import numpy as np, pandas as pd, requests
rows, url = [], "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
params = {"assets": "btc", "metrics": "PriceUSD", "frequency": "1d", "page_size": 10000, "start_time": "2010-07-18"}
while url:
    j = requests.get(url, params=params, timeout=60).json(); rows += j["data"]; url = j.get("next_page_url"); params = None
p = pd.Series({pd.Timestamp(x["time"][:10]): float(x["PriceUSD"]) for x in rows if x.get("PriceUSD")}).sort_index()
w = p.resample("W-SUN").last(); ma = w.rolling(200).mean()
d = pd.DataFrame({"p": w, "ma": ma}).dropna()
d["below"] = d.p < d.ma
print(f"Data: {p.index[0].date()} – {p.index[-1].date()}. 200W MA tilgængelig fra {d.index[0].date()} ({len(d)} uger)")
print(f"Andel af ugerne under 200W MA: {d.below.mean()*100:.1f}% ({int(d.below.sum())} af {len(d)} uger)")
eps, cur = [], None
for t, r in d.iterrows():
    if r.below and cur is None: cur = [t]
    if not r.below and cur is not None: cur.append(t); eps.append(cur); cur = None
ongoing = cur
def info(s, e, ongoing=False):
    seg = d.loc[s:e] if ongoing else d.loc[s:e].iloc[:-1]
    wk = len(seg); low = p.loc[s:(e if not ongoing else p.index[-1])]
    lowv = low.min(); lowd = low.idxmin()
    depth = (seg.p / seg.ma - 1).min() * 100
    after = lambda days: (p[p.index >= s + pd.Timedelta(days=days)].iloc[0] / seg.p.iloc[0] - 1) * 100 if (p.index[-1] - s).days >= days else float('nan')
    return wk, seg.p.iloc[0], lowv, lowd, depth, after(182), after(365), after(730)
print("\nEpisoder (ugentlig lukning under 200W MA):")
print("start      | slut (første uge over) | uger | kurs ved start | laveste kurs (dato) | dybeste uge under MA | fald fra start til bund | +6m | +12m | +24m")
for s, e in eps:
    wk, ps, lowv, lowd, depth, a6, a12, a24 = info(s, e)
    print(f"{s.date()} | {e.date()} | {wk:>3} | {ps:>10,.0f} | {lowv:>9,.0f} ({lowd.date()}) | {depth:+5.0f}% | {(lowv/ps-1)*100:+5.0f}% | {a6:+5.0f}% | {a12:+5.0f}% | {a24:+5.0f}%")
if ongoing:
    s = ongoing[0]; wk, ps, lowv, lowd, depth, a6, a12, a24 = info(s, d.index[-1], True)
    print(f"IGANGVÆRENDE: start {s.date()}, {wk} uger indtil nu, kurs ved start {ps:,.0f}, laveste {lowv:,.0f} ({lowd.date()}), dybeste {depth:+.0f}%, nu {d.p.iloc[-1]:,.0f} vs MA {d.ma.iloc[-1]:,.0f} ({(d.p.iloc[-1]/d.ma.iloc[-1]-1)*100:+.1f}%)")
# kun episoder ≥ 2 uger
long = [(s, e) for s, e in eps if len(d.loc[s:e]) - 1 >= 2]
print(f"\nEpisoder i alt: {len(eps)}, heraf ≥2 uger: {len(long)}")
# daglig variant
dm = p.rolling(1400).mean(); dd = pd.DataFrame({"p": p, "m": dm}).dropna()
print(f"Daglig variant (1400-dages MA): {((dd.p < dd.m).mean()*100):.1f}% af dagene under")
