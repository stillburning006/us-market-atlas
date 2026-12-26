import csv
import time
import urllib.request
import urllib.parse
import http.cookiejar
import json
from datetime import datetime, timedelta

# Complete list matching your Google Sheet tab exactly
INDICES = [
    ("Core Sectoral", "Nifty Auto"),
    ("Core Sectoral", "Nifty Bank"),
    ("Core Sectoral", "Nifty Consumer Durables"),
    ("Core Sectoral", "Nifty Financial Services"),
    ("Core Sectoral", "Nifty Financial Services 25/50"),
    ("Core Sectoral", "Nifty Financial Services Ex-Bank"),
    ("Core Sectoral", "Nifty FMCG"),
    ("Core Sectoral", "Nifty Healthcare"),
    ("Core Sectoral", "Nifty IT"),
    ("Core Sectoral", "Nifty Media"),
    ("Core Sectoral", "Nifty Metal"),
    ("Core Sectoral", "Nifty Oil & Gas"),
    ("Core Sectoral", "Nifty Pharma"),
    ("Core Sectoral", "Nifty Private Bank"),
    ("Core Sectoral", "Nifty PSU Bank"),
    ("Core Sectoral", "Nifty Realty"),

    ("Specialized Sectoral & Sub-Group", "Nifty Capital Goods"),
    ("Specialized Sectoral & Sub-Group", "Nifty Cement"),
    ("Specialized Sectoral & Sub-Group", "Nifty Chemicals"),
    ("Specialized Sectoral & Sub-Group", "Nifty Commercial & Transport Services"),
    ("Specialized Sectoral & Sub-Group", "Nifty Construction"),
    ("Specialized Sectoral & Sub-Group", "Nifty Consumer Services"),
    ("Specialized Sectoral & Sub-Group", "Nifty Hospitals"),
    ("Specialized Sectoral & Sub-Group", "Nifty Housing Finance"),
    ("Specialized Sectoral & Sub-Group", "Nifty Insurance"),
    ("Specialized Sectoral & Sub-Group", "Nifty MidSmall Healthcare"),
    ("Specialized Sectoral & Sub-Group", "Nifty Power"),
    ("Specialized Sectoral & Sub-Group", "Nifty REITs & Realty"),
    ("Specialized Sectoral & Sub-Group", "Nifty Retail"),
    ("Specialized Sectoral & Sub-Group", "Nifty Small Finance Banks & Microfinance Institutions"),
    ("Specialized Sectoral & Sub-Group", "Nifty Sugar & Ethanol"),
    ("Specialized Sectoral & Sub-Group", "Nifty Telecommunications"),
    ("Specialized Sectoral & Sub-Group", "Nifty500 Healthcare"),

    ("Thematic & Sub-Sector", "Nifty AI Catalysts"),
    ("Thematic & Sub-Sector", "Nifty Capital Markets"),
    ("Thematic & Sub-Sector", "Nifty Commodities"),
    ("Thematic & Sub-Sector", "Nifty Conglomerate 50"),
    ("Thematic & Sub-Sector", "Nifty Core Housing"),
    ("Thematic & Sub-Sector", "Nifty CPSE"),
    ("Thematic & Sub-Sector", "Nifty Energy"),
    ("Thematic & Sub-Sector", "Nifty Housing"),
    ("Thematic & Sub-Sector", "Nifty India Defence"),
    ("Thematic & Sub-Sector", "Nifty India Defence Equal Weight"),
    ("Thematic & Sub-Sector", "Nifty India Infrastructure & Logistics"),
    ("Thematic & Sub-Sector", "Nifty India Internet"),
    ("Thematic & Sub-Sector", "Nifty India Manufacturing"),
    ("Thematic & Sub-Sector", "Nifty India New Age Consumption"),
    ("Thematic & Sub-Sector", "Nifty IPO"),
    ("Thematic & Sub-Sector", "Nifty MidSmall India Consumption"),
    ("Thematic & Sub-Sector", "Nifty MNC"),
    ("Thematic & Sub-Sector", "Nifty Mobility"),
    ("Thematic & Sub-Sector", "Nifty Non-Cyclical Consumer"),
    ("Thematic & Sub-Sector", "Nifty PSE"),
    ("Thematic & Sub-Sector", "Nifty Rural"),
    ("Thematic & Sub-Sector", "Nifty Transportation & Logistics"),
]

# Name aliases for slight NSE API spelling differences
ALIASES = {
    "NIFTY HEALTHCARE": "NIFTY HEALTHCARE INDEX",
    "NIFTY OIL & GAS": "NIFTY OIL & GAS",
    "NIFTY FINANCIAL SERVICES EX-BANK": "NIFTY FINANCIAL SERVICES EX BANK",
    "NIFTY500 HEALTHCARE": "NIFTY500 HEALTHCARE",
}


def build_opener():
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
        ("Accept", "application/json, text/plain, */*"),
        ("Accept-Language", "en-US,en;q=0.9"),
    ]
    return opener


def init_session_and_all_indices():
    domains = ["https://www.nseindia.in", "https://www.nseindia.com"]
    last_err = None

    for base in domains:
        opener = build_opener()
        try:
            req_home = urllib.request.Request(base, headers={"Referer": base + "/"})
            with opener.open(req_home, timeout=15):
                pass
            time.sleep(1.5)

            api_url = f"{base}/api/allIndices"
            req_api = urllib.request.Request(api_url, headers={"Referer": f"{base}/market-data/live-market-indices"})
            with opener.open(req_api, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                items = payload.get("data", [])
                if items:
                    print(f"Connected to {base} — fetched {len(items)} indices from allIndices")
                    return opener, base, items
        except Exception as e:
            last_err = e
            print(f"Attempt failed on {base}: {e}")
            time.sleep(1.0)

    raise RuntimeError(f"Could not fetch NSE allIndices API: {last_err}")


def fetch_historical_3m_6m(opener, base, index_type_name):
    """Fetches ~200 days of daily closes from NSE historical API to compute 3M (63 sessions) & 6M (126 sessions)."""
    end_dt = datetime.now()
    start_dt = end_dt - timedelta(days=205)
    from_str = start_dt.strftime("%d-%m-%Y")
    to_str = end_dt.strftime("%d-%m-%Y")

    encoded_type = urllib.parse.quote(index_type_name)
    url = f"{base}/api/historical/indicesHistory?indexType={encoded_type}&from={from_str}&to={to_str}"
    headers = {"Referer": f"{base}/reports-indices-historical-index-data"}

    try:
        req = urllib.request.Request(url, headers=headers)
        with opener.open(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        records = payload.get("data", {}).get("indexCloseOnlineRecords", [])
        if not records:
            return "", ""

        # Sort chronologically by timestamp field
        records.sort(key=lambda r: r.get("EOD_TIMESTAMP", ""), reverse=False)
        closes = []
        for r in records:
            val = r.get("EOD_CLOSE_INDEX_VAL")
            if isinstance(val, (int, float)) and val > 0:
                closes.append(val)

        if len(closes) < 20:
            return "", ""

        latest = closes[-1]

        def pct(days_back):
            idx = len(closes) - 1 - days_back
            if idx < 0 or closes[idx] <= 0:
                return ""
            return f"{(latest - closes[idx]) / closes[idx] * 100:.2f}%"

        r_3m = pct(63) if len(closes) > 63 else ""
        r_6m = pct(126) if len(closes) > 126 else ""
        return r_3m, r_6m
    except Exception as e:
        print(f"History fetch skipped for {index_type_name}: {e}")
        return "", ""


def norm(name: str) -> str:
    return " ".join(name.upper().replace("-", " ").split())


def pct_from_ago(last, ago):
    try:
        last_f = float(last)
        ago_f = float(ago)
        if ago_f > 0:
            return f"{(last_f - ago_f) / ago_f * 100:.2f}%"
    except (TypeError, ValueError):
        pass
    return ""


def main():
    opener, base, items = init_session_and_all_indices()
    by_name = {}
    for item in items:
        key = norm(item.get("index", "") or item.get("indexSymbol", ""))
        if key:
            by_name[key] = item

    rows = [["DESCRIPTION", "INDEX", "1 D RET%", "1W RET%", "1M RET%", "3M RET%", "6M RET%"]]
    matched = 0
    hist_ok = 0

    for category, display_name in INDICES:
        key = norm(display_name)
        item = by_name.get(key)
        if not item:
            alias = ALIASES.get(display_name.upper())
            if alias:
                item = by_name.get(norm(alias))

        if item:
            matched += 1
            last = item.get("last")
            p_1d = item.get("percentChange")
            r_1d = f"{float(p_1d):.2f}%" if p_1d is not None else ""
            r_1w = pct_from_ago(last, item.get("oneWeekAgoVal"))
            r_1m = pct_from_ago(last, item.get("oneMonthAgoVal"))

            # Use NSE's exact index string when querying historical data
            nse_name = item.get("index") or item.get("indexSymbol") or display_name.upper()
            r_3m, r_6m = fetch_historical_3m_6m(opener, base, nse_name)
            if r_3m or r_6m:
                hist_ok += 1

            rows.append([category, display_name, r_1d, r_1w, r_1m, r_3m, r_6m])
            time.sleep(0.6)  # Gentle pause to avoid NSE rate-limiting
        else:
            rows.append([category, display_name, "", "", "", "", ""])

    with open("nifty_returns.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    print(f"Wrote nifty_returns.csv: matched {matched}/{len(INDICES)} indices, historical 3M/6M populated for {hist_ok}.")


if __name__ == "__main__":
    main()
