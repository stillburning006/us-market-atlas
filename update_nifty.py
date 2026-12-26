import csv
import time
import urllib.request
import urllib.error
import http.cookiejar
import json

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


def fetch_all_indices():
    domains = ["https://www.nseindia.in", "https://www.nseindia.com"]
    last_err = None

    for base in domains:
        opener = build_opener()
        try:
            # 1. Warm up session cookies on homepage
            req_home = urllib.request.Request(base, headers={"Referer": base + "/"})
            with opener.open(req_home, timeout=15):
                pass
            time.sleep(1.5)

            # 2. Fetch /api/allIndices
            api_url = f"{base}/api/allIndices"
            req_api = urllib.request.Request(api_url, headers={"Referer": f"{base}/market-data/live-market-indices"})
            with opener.open(req_api, timeout=20) as resp:
                raw = resp.read().decode("utf-8")
                payload = json.loads(raw)
                items = payload.get("data", [])
                if items:
                    print(f"Fetched {len(items)} indices from {api_url}")
                    return items
        except Exception as e:
            last_err = e
            print(f"Attempt failed on {base}: {e}")
            time.sleep(1.0)

    raise RuntimeError(f"Could not fetch NSE allIndices API: {last_err}")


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
    items = fetch_all_indices()
    by_name = {}
    for item in items:
        key = norm(item.get("index", "") or item.get("indexSymbol", ""))
        if key:
            by_name[key] = item

    rows = [["DESCRIPTION", "INDEX", "1 D RET%", "1W RET%", "1M RET%", "3M RET%", "6M RET%"]]
    matched = 0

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
            r_3m = ""  # allIndices provides 1D/1W/1M/1Y natively
            r_6m = ""
            rows.append([category, display_name, r_1d, r_1w, r_1m, r_3m, r_6m])
        else:
            rows.append([category, display_name, "", "", "", "", ""])

    with open("nifty_returns.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    print(f"Wrote nifty_returns.csv: matched {matched}/{len(INDICES)} indices.")


if __name__ == "__main__":
    main()
