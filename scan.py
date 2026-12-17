import json, time, urllib.request
from datetime import datetime, timezone

SYMBOLS = ["BTCUSDT", "ETHUSDT", "PAXGUSDT"]
API = "https://data-api.binance.vision/api/v3/klines?symbol={}&interval=15m&limit=300"

def get_candles(symbol):
    req = urllib.request.Request(API.format(symbol), headers={"User-Agent": "radar"})
    with urllib.request.urlopen(req, timeout=20) as r:
        rows = json.load(r)
    now = time.time() * 1000
    return [{"time": k[0] // 1000, "open": float(k[1]), "high": float(k[2]),
             "low": float(k[3]), "close": float(k[4])} for k in rows if k[6] < now]

def ema(values, n):
    out, k = values[0], 2 / (n + 1)
    for v in values[1:]:
        out = v * k + out * (1 - k)
    return out

def rsi(c, n=14):
    d = [b - a for a, b in zip(c, c[1:])]
    up = sum(max(x, 0) for x in d[:n]) / n
    dn = sum(max(-x, 0) for x in d[:n]) / n
    for x in d[n:]:
        up = (up * (n - 1) + max(x, 0)) / n
        dn = (dn * (n - 1) + max(-x, 0)) / n
    return 100.0 if dn == 0 else 100 - 100 / (1 + up / dn)

def zones(candles, w=5):
    """قمم وقيعان محلية، نجمعو القراب من بعضاهم في منطقة وحدة."""
    pivots = []
    for i in range(w, len(candles) - w):
        part = candles[i - w:i + w + 1]
        if candles[i]["high"] == max(x["high"] for x in part):
            pivots.append(candles[i]["high"])
        if candles[i]["low"] == min(x["low"] for x in part):
            pivots.append(candles[i]["low"])
    atr = sum(x["high"] - x["low"] for x in candles[-50:]) / 50
    groups = []
    for p in sorted(pivots):
        if groups and p - groups[-1][0] <= atr:
            groups[-1].append(p)
        else:
            groups.append([p])
    levels = [(sum(g) / len(g), len(g)) for g in groups if len(g) >= 2]
    price = candles[-1]["close"]
    support = sorted((l for l in levels if l[0] < price), reverse=True)[:2]
    resistance = sorted(l for l in levels if l[0] > price)[:2]
    return support, resistance

def make_plan(up, support, resistance, atr):
    """دخول عند المنطقة، ستوب وراها، هدف عند المنطقة المقابلة."""
    if not support or not resistance:
        return None
    entry, target = (support[0][0], resistance[0][0]) if up else (resistance[0][0], support[0][0])
    stop = entry - atr if up else entry + atr
    ratio = abs(target - entry) / abs(entry - stop)
    if ratio < 1.5:
        return None
    return {"side": "شراء" if up else "بيع", "entry": round(entry, 2),
            "stop": round(stop, 2), "target": round(target, 2), "ratio": round(ratio, 1)}

def analyze(symbol):
    c = get_candles(symbol)
    closes = [x["close"] for x in c]
    s, r = zones(c)
    atr = sum(x["high"] - x["low"] for x in c[-50:]) / 50
    up = ema(closes, 20) > ema(closes, 50)
    return {"symbol": symbol, "candles": c, "price": closes[-1],
            "trend": "صاعد" if up else "هابط",
            "plan": make_plan(up, s, r, atr),
            "rsi": round(rsi(closes), 1),
            "support": [round(x[0], 2) for x in s],
            "resistance": [round(x[0], 2) for x in r]}

def main():
    results = []
    for s in SYMBOLS:
        try:
            results.append(analyze(s))
        except Exception as e:
            print(s, "error:", e)
    if not results:
        raise SystemExit("ما قدرناش نجيبو البيانات")
    out = {"time": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"), "results": results}
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False)

if __name__ == "__main__":
    main()
