import csv
import time
import urllib.request
import urllib.parse
import http.cookiejar
import json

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

# Yahoo Finance tickers (official index symbols + liquid NSE ETF proxies) for 3M & 6M returns
YAHOO_MAP = {
    "Nifty Auto": "^CNXAUTO",
    "Nifty Bank": "^NSEBANK",
    "Nifty Consumer Durables": "CONSUMBEES.NS",
    "Nifty Financial Services": "FINIETF.NS",
    "Nifty Financial Services 25/50": "^CNXFIN",
    "Nifty Financial Services Ex-Bank": "FINIETF.NS",
    "Nifty FMCG": "^CNXFMCG",
    "Nifty Healthcare": "HEALTHIETF.NS",
    "Nifty IT": "^CNXIT",
    "Nifty Media": "^CNXMEDIA",
    "Nifty Metal": "^CNXMETAL",
    "Nifty Oil & Gas": "OILIETF.NS",
    "Nifty Pharma": "^CNXPHARMA",
    "Nifty Private Bank": "PVTBANIETF.NS",
    "Nifty PSU Bank": "^CNXPSUBANK",
    "Nifty Realty": "^CNXREALTY",
    "Nifty Commodities": "^CNXCMDT",
    "Nifty CPSE": "CPSEETF.NS",
    "Nifty Energy": "^CNXENERGY",
    "Nifty India Defence": "MODEFENCE.NS",
    "Nifty India Manufacturing": "MAKEINDIA.NS",
    "Nifty MidSmall India Consumption": "^CNXCONSUM",
    "Nifty MNC": "^CNXMNC",
    "Nifty PSE": "^CNXPSE",
    "Nifty Capital Markets": "HDFCMOMENT.NS",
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


def fetch_nse_all_indices():
    for base in ["https://www.nseindia.in", "https://www.nseindia.com"]:
        opener = build_opener()
        try:
            with opener.open(urllib.request.Request(base, headers={"Referer": base + "/"}), timeout=15):
                pass
            time.sleep(1.5)
            api_url = f"{base}/api/allIndices"
            with opener.open(urllib.request.Request(api_url, headers={"Referer": f"{base}/market-data/live-market-indices"}), timeout=20) as resp:
                items = json.loads(resp.read().decode("utf-8")).get("data", [])
                if items:
                    print(f"NSE allIndices: fetched {len(items)} indices from {base}")
                    return items
        except Exception as e:
            print(f"NSE attempt failed on {base}: {e}")
    return []


def fetch_yahoo_3m_6m(symbol: str):
    if not symbol:
        return "", ""
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        closes = [c for c in data["chart"]["result"][0]["indicators"]["quote"][0]["close"] if isinstance(c, (int, float))]
        if len(closes) < 64:
            return "", ""
        latest = closes[-1]
        r_3m = f"{(latest - closes[-64]) / closes[-64] * 100:.2f}%"
        r_6m = f"{(latest - closes[-127]) / closes[-127] * 100:.2f}%" if len(closes) >= 127 else ""
        return r_3m, r_6m
    except Exception as e:
        print(f"Yahoo 3M/6M skipped for {symbol}: {e}")
        return "", ""


def norm(name: str) -> str:
    return " ".join(name.upper().replace("-", " ").split())


def pct_from_ago(last, ago):
    try:
        last_f, ago_f = float(last), float(ago)
        if ago_f > 0:
            return f"{(last_f - ago_f) / ago_f * 100:.2f}%"
    except (TypeError, ValueError):
        pass
    return ""


def main():
    items = fetch_nse_all_indices()
    by_name = {norm(item.get("index", "") or item.get("indexSymbol", "")): item for item in items}

    rows = [["DESCRIPTION", "INDEX", "1 D RET%", "1W RET%", "1M RET%", "3M RET%", "6M RET%"]]
    nse_ok = 0
    yf_ok = 0

    for category, display_name in INDICES:
        item = by_name.get(norm(display_name))
        if not item and display_name.upper() in ALIASES:
            item = by_name.get(norm(ALIASES[display_name.upper()]))

        r_1d = r_1w = r_1m = ""
        if item:
            nse_ok += 1
            last = item.get("last")
            p_1d = item.get("percentChange")
            r_1d = f"{float(p_1d):.2f}%" if p_1d is not None else ""
            r_1w = pct_from_ago(last, item.get("oneWeekAgoVal"))
            r_1m = pct_from_ago(last, item.get("oneMonthAgoVal"))

        r_3m, r_6m = fetch_yahoo_3m_6m(YAHOO_MAP.get(display_name, ""))
        if r_3m or r_6m:
            yf_ok += 1
            time.sleep(0.2)

        rows.append([category, display_name, r_1d, r_1w, r_1m, r_3m, r_6m])

    with open("nifty_returns.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    print(f"Wrote nifty_returns.csv: NSE 1D/1W/1M for {nse_ok}/55, Yahoo 3M/6M for {yf_ok}/55.")


if __name__ == "__main__":
    main()
