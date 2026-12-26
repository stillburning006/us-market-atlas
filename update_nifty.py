import csv
import urllib.request
import json
import time

# Maps your Google Sheet's "DESCRIPTION" and "INDEX" names to Yahoo Finance tickers.
# Newer/niche NSE sub-group indices without a Yahoo Finance ticker will be left blank cleanly.
INDICES = [
    # Core Sectoral
    ("Core Sectoral", "Nifty Auto", "^CNXAUTO"),
    ("Core Sectoral", "Nifty Bank", "^NSEBANK"),
    ("Core Sectoral", "Nifty Consumer Durables", "NIFTY_CONSR_DURBL.NS"),
    ("Core Sectoral", "Nifty Financial Services", "^CNXFIN"),
    ("Core Sectoral", "Nifty Financial Services 25/50", "NIFTY_FIN_SRV25_50.NS"),
    ("Core Sectoral", "Nifty Financial Services Ex-Bank", "^CNXFIN"),
    ("Core Sectoral", "Nifty FMCG", "^CNXFMCG"),
    ("Core Sectoral", "Nifty Healthcare", "NIFTY_HEALTHCARE.NS"),
    ("Core Sectoral", "Nifty IT", "^CNXIT"),
    ("Core Sectoral", "Nifty Media", "^CNXMEDIA"),
    ("Core Sectoral", "Nifty Metal", "^CNXMETAL"),
    ("Core Sectoral", "Nifty Oil & Gas", "NIFTY_OIL_AND_GAS.NS"),
    ("Core Sectoral", "Nifty Pharma", "^CNXPHARMA"),
    ("Core Sectoral", "Nifty Private Bank", "NIFTY_PVT_BANK.NS"),
    ("Core Sectoral", "Nifty PSU Bank", "^CNXPSUBANK"),
    ("Core Sectoral", "Nifty Realty", "^CNXREALTY"),

    # Specialized Sectoral & Sub-Group
    ("Specialized Sectoral & Sub-Group", "Nifty Capital Goods", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Cement", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Chemicals", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Commercial & Transport Services", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Construction", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Consumer Services", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Hospitals", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Housing Finance", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Insurance", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty MidSmall Healthcare", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Power", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty REITs & Realty", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Retail", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Small Finance Banks & Microfinance Institutions", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Sugar & Ethanol", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty Telecommunications", ""),
    ("Specialized Sectoral & Sub-Group", "Nifty500 Healthcare", ""),

    # Thematic & Sub-Sector
    ("Thematic & Sub-Sector", "Nifty AI Catalysts", ""),
    ("Thematic & Sub-Sector", "Nifty Capital Markets", "HDFCMOMENT.NS"),
    ("Thematic & Sub-Sector", "Nifty Commodities", "^CNXCMDT"),
    ("Thematic & Sub-Sector", "Nifty Conglomerate 50", ""),
    ("Thematic & Sub-Sector", "Nifty Core Housing", ""),
    ("Thematic & Sub-Sector", "Nifty CPSE", "CPSE.NS"),
    ("Thematic & Sub-Sector", "Nifty Energy", "^CNXENERGY"),
    ("Thematic & Sub-Sector", "Nifty Housing", ""),
    ("Thematic & Sub-Sector", "Nifty India Defence", "MODEFENCE.NS"),
    ("Thematic & Sub-Sector", "Nifty India Defence Equal Weight", ""),
    ("Thematic & Sub-Sector", "Nifty India Infrastructure & Logistics", ""),
    ("Thematic & Sub-Sector", "Nifty India Internet", ""),
    ("Thematic & Sub-Sector", "Nifty India Manufacturing", "MAKEINDIA.NS"),
    ("Thematic & Sub-Sector", "Nifty India New Age Consumption", ""),
    ("Thematic & Sub-Sector", "Nifty IPO", ""),
    ("Thematic & Sub-Sector", "Nifty MidSmall India Consumption", "^CNXCONSUM"),
    ("Thematic & Sub-Sector", "Nifty MNC", "^CNXMNC"),
    ("Thematic & Sub-Sector", "Nifty Mobility", ""),
    ("Thematic & Sub-Sector", "Nifty Non-Cyclical Consumer", ""),
    ("Thematic & Sub-Sector", "Nifty PSE", "^CNXPSE"),
    ("Thematic & Sub-Sector", "Nifty Rural", ""),
    ("Thematic & Sub-Sector", "Nifty Transportation & Logistics", ""),
]


def fetch_returns(symbol: str):
    if not symbol:
        return ["", "", "", "", ""]
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?range=1y&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        closes = data["chart"]["result"][0]["indicators"]["quote"][0]["close"]
        closes = [c for c in closes if isinstance(c, (int, float))]
        if len(closes) < 2:
            return ["", "", "", "", ""]

        latest = closes[-1]

        def pct(days_back: int) -> str:
            idx = len(closes) - 1 - days_back
            if idx < 0 or not closes[idx]:
                return ""
            val = (latest - closes[idx]) / closes[idx] * 100
            return f"{val:.2f}%"

        return [pct(1), pct(5), pct(21), pct(63), pct(126)]
    except Exception as e:
        print(f"Skipping {symbol}: {e}")
        return ["", "", "", "", ""]


def main():
    rows = [["DESCRIPTION", "INDEX", "1 D RET%", "1W RET%", "1M RET%", "3M RET%", "6M RET%"]]
    for category, name, ticker in INDICES:
        rets = fetch_returns(ticker)
        rows.append([category, name] + rets)
        if ticker:
            time.sleep(0.25)

    with open("nifty_returns.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print(f"Wrote nifty_returns.csv with {len(rows) - 1} indices.")


if __name__ == "__main__":
    import urllib.parse
    main()
