"""每天抓 Open-Meteo 預報，寫進 index.html 的 WEATHER 區塊。

行程裡每一天的城市（bos / nyc）直接從 index.html 的 days 資料讀，
所以之後改行程不用動這支程式。預報只到 16 天後，還沒出來的日子先空著，
已經過去的日子保留最後一次抓到的數字。
"""
import json, re, sys, urllib.request, datetime as dt

HTML = "index.html"
TRIP_YEAR = 2026  # 7–12 月算 2026，1–6 月算 2027，跟網頁裡的規則一樣
PLACES = {
    "bos": (42.3601, -71.0589),   # 波士頓
    "nyc": (40.7128, -74.0060),   # 紐約
}
START, END = "/*WEATHER_START*/", "/*WEATHER_END*/"

def iso(d):
    m, dd = map(int, d.split("/"))
    return dt.date(TRIP_YEAR if m >= 7 else TRIP_YEAR + 1, m, dd).isoformat()

def fetch(lat, lon):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"
           "&timezone=America%%2FNew_York&forecast_days=16&past_days=2" % (lat, lon))
    with urllib.request.urlopen(url, timeout=30) as r:
        d = json.load(r)["daily"]
    out = {}
    for i, t in enumerate(d["time"]):
        hi, lo = d["temperature_2m_max"][i], d["temperature_2m_min"][i]
        if hi is None or lo is None:
            continue
        pop = d["precipitation_probability_max"][i]
        out[t] = {"hi": round(hi), "lo": round(lo),
                  "pop": None if pop is None else int(pop),
                  "code": d["weather_code"][i]}
    return out

def main():
    s = open(HTML, encoding="utf-8").read()
    a, b = s.index(START) + len(START), s.index(END)
    old = json.loads(s[a:b])
    days = re.findall(r'"?d"?\s*:\s*"(\d{1,2}/\d{1,2})"[^{}]*?"?city"?\s*:\s*"(\w+)"', s)
    if not days:
        sys.exit("找不到行程日期")
    cache = {}
    new_days = dict(old.get("days", {}))
    for d, city in days:
        if city not in PLACES:
            continue
        if city not in cache:
            cache[city] = fetch(*PLACES[city])
        w = cache[city].get(iso(d))
        if w:
            new_days[d] = w
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    new = {"updated": now.strftime("%m/%d %H:%M"), "days": new_days}
    s = s[:a] + json.dumps(new, ensure_ascii=False, separators=(",", ":")) + s[b:]
    open(HTML, "w", encoding="utf-8").write(s)
    print("updated", len(new_days), "days")

if __name__ == "__main__":
    main()
