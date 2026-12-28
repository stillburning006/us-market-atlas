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

ALIASES = {
    "NIFTY HEALTHCARE": "NIFTY HEALTHCARE INDEX",
    "NIFTY OIL & GAS": "NIFTY OIL & GAS",
    "NIFTY FINANCIAL SERVICES EX-BANK": "NIFTY FINANCIAL SERVICES EX BANK",
    "NIFTY500 HEALTHCARE": "NIFTY500 HEALTHCARE",
}

YAHOO_MAP = {
    "Nifty Auto": "^CNXAUTO",
    "Nifty Bank": "^NSEBANK",
    "Nifty Consumer Durables": "CONSUMBEES.NS",
    "Nifty Financial Services": "FINIETF.NS",
    "Nifty Financial Services 25/50": "FINIETF.NS",
    "Nifty Financial Services Ex-Bank": "FINIETF.NS",
    "Nifty FMCG": "^CNXFMCG",
    "Nifty Healthcare": "HEALTHIETF.NS",
    "Nifty IT": "^CNXIT",
    "Nifty Media": "NIFTY_MEDIA.NS",
    "Nifty Metal": "^CNXMETAL",
    "Nifty Oil & Gas": "OILIETF.NS",
    "Nifty Pharma": "^CNXPHARMA",
    "Nifty Private Bank": "PVTBANIETF.NS",
    "Nifty PSU Bank": "^CNXPSUBANK",
    "Nifty Realty": "^CNXREALTY",
    "Nifty MidSmall Healthcare": "HEALTHIETF.NS",
    "Nifty500 Healthcare": "HEALTHIETF.NS",
    "Nifty REITs & Realty": "^CNXREALTY",
    "Nifty Capital Markets": "HDFCMOMENT.NS",
    "Nifty Commodities": "COMMOIETF.NS",
    "Nifty CPSE": "CPSEETF.NS",
    "Nifty Energy": "^CNXENERGY",
    "Nifty India Defence": "MODEFENCE.NS",
    "Nifty India Infrastructure & Logistics": "INFRAIETF.NS",
    "Nifty India Manufacturing": "MAKEINDIA.NS",
    "Nifty MidSmall India Consumption": "^CNXCONSUM",
    "Nifty MNC": "^CNXMNC",
    "Nifty PSE": "^CNXPSE",
}

BASKET_MAP = {
    "Nifty Media": ["SUNTV.NS", "ZEEL.NS", "PVRINOX.NS", "NETWORK18.NS"],
    "Nifty Capital Goods": ["LT.NS", "SIEMENS.NS", "ABB.NS", "CGPOWER.NS"],
    "Nifty Cement": ["ULTRACEMCO.NS", "AMBUJACEM.NS", "SHREECEM.NS", "DALBHARAT.NS"],
    "Nifty Chemicals": ["SRF.NS", "PIDILITIND.NS", "DEEPAKNTR.NS", "NAVINFLUOR.NS"],
    "Nifty Commercial & Transport Services": ["CONCOR.NS", "DELHIVERY.NS", "INDIGO.NS", "ADANIPORTS.NS"],
    "Nifty Construction": ["LT.NS", "NCC.NS", "KNRC.NS", "KEC.NS"],
    "Nifty Consumer Services": ["TRENT.NS", "ETERNAL.NS", "DMART.NS", "INDHOTEL.NS"],
    "Nifty Hospitals": ["APOLLOHOSP.NS", "MAXHEALTH.NS", "FORTIS.NS", "NH.NS"],
    "Nifty Housing Finance": ["LICHSGFIN.NS", "PNBHOUSING.NS", "CANFINHOME.NS", "AAVAS.NS"],
    "Nifty Insurance": ["HDFCLIFE.NS", "SBILIFE.NS", "ICICIPRULI.NS", "ICICIGI.NS"],
    "Nifty Power": ["NTPC.NS", "POWERGRID.NS", "TATAPOWER.NS", "JSWENERGY.NS"],
    "Nifty Retail": ["TRENT.NS", "DMART.NS", "ABFRL.NS", "V2RETAIL.NS"],
    "Nifty Small Finance Banks & Microfinance Institutions": ["AUBANK.NS", "EQUITASBNK.NS", "UJJIVANSFB.NS", "CREDITACC.NS"],
    "Nifty Sugar & Ethanol": ["BALRAMCHIN.NS", "TRIVENI.NS", "EIDPARRY.NS", "RENUKA.NS"],
    "Nifty Telecommunications": ["BHARTIARTL.NS", "INDUSTOWER.NS", "TATACOMM.NS", "HFCL.NS"],
    "Nifty AI Catalysts": ["TCS.NS", "INFY.NS", "PERSISTENT.NS", "TATAELXSI.NS"],
    "Nifty Conglomerate 50": ["RELIANCE.NS", "LT.NS", "GRASIM.NS", "ADANIENT.NS"],
    "Nifty Core Housing": ["ULTRACEMCO.NS", "ASIANPAINT.NS", "HAVELLS.NS", "ASTRAL.NS"],
    "Nifty Housing": ["DLF.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "ULTRACEMCO.NS"],
    "Nifty India Defence Equal Weight": ["HAL.NS", "BEL.NS", "MAZDOCK.NS", "COCHINSHIP.NS"],
    "Nifty India Internet": ["ETERNAL.NS", "NAUKRI.NS", "POLICYBZR.NS", "NYKAA.NS"],
    "Nifty India New Age Consumption": ["ETERNAL.NS", "NYKAA.NS", "DMART.NS", "TRENT.NS"],
    "Nifty IPO": ["POLICYBZR.NS", "NYKAA.NS", "DELHIVERY.NS", "KFINTECH.NS"],
    "Nifty Mobility": ["MARUTI.NS", "TATAMOTORS.NS", "M&M.NS", "EICHERMOT.NS"],
    "Nifty Non-Cyclical Consumer": ["HINDUNILVR.NS", "ITC.NS", "NESTLEIND.NS", "BRITANNIA.NS"],
    "Nifty Rural": ["M&M.NS", "HEROMOTOCO.NS", "COROMANDEL.NS", "ESCORTS.NS"],
    "Nifty Transportation & Logistics": ["INDIGO.NS", "ADANIPORTS.NS", "CONCOR.NS", "BLUEDART.NS"],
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


def fetch_yahoo_ohlc(symbol: str, cache: dict):
    """Returns tuple of (closes, highs) aligned by trading day."""
    if not symbol:
        return [], []
    if symbol in cache:
        return cache[symbol]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        quote = data["chart"]["result"][0]["indicators"]["quote"][0]
        raw_c = quote.get("close", [])
        raw_h = quote.get("high", [])
        closes, highs = [], []
        for c, h in zip(raw_c, raw_h):
            if isinstance(c, (int, float)):
                closes.append(c)
                highs.append(h if isinstance(h, (int, float)) else c)
        cache[symbol] = (closes, highs)
        time.sleep(0.15)
        return closes, highs
    except Exception:
        cache[symbol] = ([], [])
        return [], []


def calc_metrics_from_ohlc(closes, highs):
    out = {
        "1D": None, "1W": None, "1M": None, "3M": None, "6M": None,
        "DIST_3M_HIGH": None, "DIST_52W_HIGH": None,
    }
    if len(closes) < 2:
        return out
    latest = closes[-1]
    lookbacks = {"1D": 1, "1W": 5, "1M": 21, "3M": 63, "6M": 126}
    for k, lb in lookbacks.items():
        idx = len(closes) - 1 - lb
        if idx >= 0 and closes[idx] > 0:
            out[k] = (latest - closes[idx]) / closes[idx] * 100.0

    # Distance from 3-month high (last ~63 trading sessions)
    h_3m = max(highs[-63:]) if highs else None
    if h_3m and h_3m > 0:
        out["DIST_3M_HIGH"] = (latest - h_3m) / h_3m * 100.0

    # Distance from 52-week high (full 1-year window)
    h_52w = max(highs) if highs else None
    if h_52w and h_52w > 0:
        out["DIST_52W_HIGH"] = (latest - h_52w) / h_52w * 100.0

    return out


def fetch_basket_metrics(symbols, cache):
    keys = ["1D", "1W", "1M", "3M", "6M", "DIST_3M_HIGH", "DIST_52W_HIGH"]
    agg = {k: [] for k in keys}
    for sym in symbols:
        closes, highs = fetch_yahoo_ohlc(sym, cache)
        m = calc_metrics_from_ohlc(closes, highs)
        for k, v in m.items():
            if v is not None:
                agg[k].append(v)
    return {k: (sum(v) / len(v) if v else None) for k, v in agg.items()}


def norm(name: str) -> str:
    return " ".join(name.upper().replace("-", " ").split())


def fmt_pct(val):
    return f"{val:.2f}%" if val is not None else ""


def pct_from_ago(last, ago):
    try:
        last_f, ago_f = float(last), float(ago)
        if ago_f > 0:
            return (last_f - ago_f) / ago_f * 100.0
    except (TypeError, ValueError):
        pass
    return None


def main():
    items = fetch_nse_all_indices()
    by_name = {norm(item.get("index", "") or item.get("indexSymbol", "")): item for item in items}
    yahoo_cache = {}

    rows = [[
        "DESCRIPTION", "INDEX", "1 D RET%", "1W RET%", "1M RET%",
        "3M RET%", "6M RET%", "DIST 3M HIGH%", "DIST 52W HIGH%",
    ]]
    filled_full = 0

    for category, display_name in INDICES:
        vals = {
            "1D": None, "1W": None, "1M": None, "3M": None, "6M": None,
            "DIST_3M_HIGH": None, "DIST_52W_HIGH": None,
        }

        # Tier 1: NSE allIndices (exact official 1D/1W/1M + yearHigh if present)
      
        item = by_name.get(norm(display_name))
        if not item and display_name.upper() in ALIASES:
            item = by_name.get(norm(ALIASES[display_name.upper()]))
        if item:
            last = item.get("last")
            p_1d = item.get("percentChange")
            vals["1D"] = float(p_1d) if p_1d is not None else None
            vals["1W"] = pct_from_ago(last, item.get("oneWeekAgoVal"))
            vals["1M"] = pct_from_ago(last, item.get("oneMonthAgoVal"))
            vals["DIST_52W_HIGH"] = pct_from_ago(last, item.get("yearHigh"))

        # Tier 2: Yahoo Finance index/ETF proxy (fills 3M/6M and missing high distances)
        yf_sym = YAHOO_MAP.get(display_name, "")
        if yf_sym and any(v is None for v in vals.values()):
            closes, highs = fetch_yahoo_ohlc(yf_sym, yahoo_cache)
            y_m = calc_metrics_from_ohlc(closes, highs)
            for k in vals:
                if vals[k] is None and y_m[k] is not None:
                    vals[k] = y_m[k]

        # Tier 3: Equal-weight bellwether stock basket (fills remaining niche sub-groups)
        basket = BASKET_MAP.get(display_name)
        if basket and any(v is None for v in vals.values()):
            b_m = fetch_basket_metrics(basket, yahoo_cache)
            for k in vals:
                if vals[k] is None and b_m[k] is not None:
                    vals[k] = b_m[k]
 # Sanity guard: 3M high cannot be higher than 52W high,
        # so DIST 3M HIGH% can never be more negative than DIST 52W HIGH%.
        if vals["DIST_3M_HIGH"] is not None and vals["DIST_52W_HIGH"] is not None:
            if vals["DIST_3M_HIGH"] < vals["DIST_52W_HIGH"]:
                vals["DIST_3M_HIGH"] = vals["DIST_52W_HIGH"]
        if all(v is not None for v in vals.values()):
            filled_full += 1

        rows.append([
            category,
            display_name,
            fmt_pct(vals["1D"]),
            fmt_pct(vals["1W"]),
            fmt_pct(vals["1M"]),
            fmt_pct(vals["3M"]),
            fmt_pct(vals["6M"]),
            fmt_pct(vals["DIST_3M_HIGH"]),
            fmt_pct(vals["DIST_52W_HIGH"]),
        ])

    with open("nifty_returns.csv", "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerows(rows)

    print(f"Wrote nifty_returns.csv: {filled_full}/{len(INDICES)} rows fully populated (all 7 metrics).")


if __name__ == "__main__":
    main()
