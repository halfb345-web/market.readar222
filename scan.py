import json, urllib.request
from datetime import datetime, timezone

SYMBOLS = ["BTCUSDT", "ETHUSDT", "PAXGUSDT"]  # PAXG: a token that roughly tracks gold
URL = "https://data-api.binance.vision/api/v3/klines?symbol={}&interval=15m&limit=200"

def ema(values, n):
    e, k = values[0], 2 / (n + 1)
    for v in values[1:]:
        e = v * k + e * (1 - k)
    return e

rows = []
for s in SYMBOLS:
    with urllib.request.urlopen(URL.format(s), timeout=20) as r:
        candles = json.load(r)[:-1]  # drop the candle that is still open
    close = [float(c[4]) for c in candles]
    trend = "صاعد" if ema(close, 20) > ema(close, 50) else "هابط"
    rows.append({"symbol": s, "close": close[-1], "trend": trend})

now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
with open("data.json", "w", encoding="utf-8") as f:
    json.dump({"time": now, "rows": rows}, f, ensure_ascii=False)
