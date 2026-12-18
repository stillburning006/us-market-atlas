import os
import json
import time
import warnings
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import requests
import yfinance as yf

warnings.filterwarnings("ignore")

DATA_DIR = "data"
OUTPUT_FILE = os.path.join(DATA_DIR, "breadth_data.json")

SECTOR_ETFS = {
    "XLK": "Technology",
    "XLF": "Financials",
    "XLV": "Health Care",
    "XLI": "Industrials",
    "XLE": "Energy",
    "XLY": "Consumer Disc.",
    "XLP": "Consumer Staples",
    "XLC": "Comm. Services",
    "XLB": "Materials",
    "XLU": "Utilities",
    "XLRE": "Real Estate",
}


def get_us_universe(max_tickers=1800):
    """Fetch common US equities from NASDAQ Trader symbol directories."""
    tickers = set()
    urls = [
        ("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt", "Symbol", "ETF", "Test Issue"),
        ("https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt", "ACT Symbol", "ETF", "Test Issue"),
    ]
    for url, sym_col, etf_col, test_col in urls:
        try:
            r = requests.get(url, timeout=20)
            r.raise_for_status()
            lines = r.text.splitlines()
            if len(lines) < 2:
                continue
            header = lines[0].split("|")
            sym_idx = header.index(sym_col)
            etf_idx = header.index(etf_col) if etf_col in header else -1
            test_idx = header.index(test_col) if test_col in header else -1
            for line in lines[1:]:
                if line.startswith("File Creation Time"):
                    continue
                parts = line.split("|")
                if len(parts) <= sym_idx:
                    continue
                sym = parts[sym_idx].strip()
                if not sym or not sym.isalpha() or len(sym) > 5:
                    continue
                if etf_idx != -1 and len(parts) > etf_idx and parts[etf_idx].strip() == "Y":
                    continue
                if test_idx != -1 and len(parts) > test_idx and parts[test_idx].strip() == "Y":
                    continue
                tickers.add(sym)
        except Exception as e:
            print(f"Warning fetching {url}: {e}")

    ticker_list = sorted(tickers)
    if len(ticker_list) > max_tickers:
        step = len(ticker_list) / max_tickers
        ticker_list = [ticker_list[int(i * step)] for i in range(max_tickers)]
    return ticker_list


def download_in_batches(tickers, period="15mo", batch_size=150):
    """Download OHLCV data in batches using yfinance."""
    close_frames, high_frames, low_frames, vol_frames = [], [], [], []
    for i in range(0, len(tickers), batch_size):
        batch = tickers[i : i + batch_size]
        print(f"Downloading batch {i // batch_size + 1}/{(len(tickers) - 1) // batch_size + 1} ({len(batch)} tickers)...")
        try:
            df = yf.download(
                batch,
                period=period,
                interval="1d",
                group_by="column",
                auto_adjust=True,
                threads=True,
                progress=False,
            )
            if df.empty:
                continue
            if isinstance(df.columns, pd.MultiIndex):
                if "Close" in df.columns.levels[0]:
                    close_frames.append(df["Close"])
                    high_frames.append(df["High"])
                    low_frames.append(df["Low"])
                    vol_frames.append(df["Volume"])
            else:
                sym = batch[0]
                close_frames.append(df[["Close"]].rename(columns={"Close": sym}))
                high_frames.append(df[["High"]].rename(columns={"High": sym}))
                low_frames.append(df[["Low"]].rename(columns={"Low": sym}))
                vol_frames.append(df[["Volume"]].rename(columns={"Volume": sym}))
        except Exception as e:
            print(f"Batch error: {e}")
        time.sleep(0.6)

    close = pd.concat(close_frames, axis=1)
    high = pd.concat(high_frames, axis=1)
    low = pd.concat(low_frames, axis=1)
    vol = pd.concat(vol_frames, axis=1)

    # Drop duplicate columns and sparse tickers
    close = close.loc[:, ~close.columns.duplicated()].dropna(axis=1, thresh=int(len(close) * 0.6))
    valid_cols = close.columns
    high = high.loc[:, ~high.columns.duplicated()][valid_cols]
    low = low.loc[:, ~low.columns.duplicated()][valid_cols]
    vol = vol.loc[:, ~vol.columns.duplicated()][valid_cols]

    # Drop incomplete sessions (e.g. if Yahoo Finance hasn't settled >=85% of tickers yet)
    min_valid = int(close.shape[1] * 0.85)
    valid_rows = close.notna().sum(axis=1) >= min_valid
    dropped = int((~valid_rows).sum())
    if dropped > 0:
        print(f"Dropped {dropped} incomplete session(s) with <85% ticker coverage.")
    close = close.loc[valid_rows]
    high = high.loc[close.index]
    low = low.loc[close.index]
    vol = vol.loc[close.index]

    return close, high, low, vol


def safe_list(series, decimals=2):
    return [None if pd.isna(v) or np.isinf(v) else round(float(v), decimals) for v in series]


def compute_breadth():
    print("Fetching US equity universe...")
    tickers = get_us_universe(max_tickers=1800)
    print(f"Selected {len(tickers)} US equities.")

    close, high, low, vol = download_in_batches(tickers, period="15mo", batch_size=150)
    universe_size = close.shape[1]
    print(f"Valid equities with history: {universe_size}")

    # Moving averages
    sma10 = close.rolling(10).mean()
    sma20 = close.rolling(20).mean()
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()

    valid_today = close.notna()
    total_valid = valid_today.sum(axis=1).replace(0, np.nan)

    abv10 = (close > sma10).sum(axis=1)
    blw10 = (close <= sma10).sum(axis=1)
    abv20 = (close > sma20).sum(axis=1)
    blw20 = (close <= sma20).sum(axis=1)
    abv50 = (close > sma50).sum(axis=1)
    blw50 = (close <= sma50).sum(axis=1)
    abv200 = (close > sma200).sum(axis=1)
    blw200 = (close <= sma200).sum(axis=1)

    pct10 = (abv10 / total_valid) * 100
    pct20 = (abv20 / total_valid) * 100
    pct50 = (abv50 / total_valid) * 100
    pct200 = (abv200 / total_valid) * 100

    # Returns
    ret1d = close.pct_change(1) * 100
    ret5d = close.pct_change(5) * 100
    ret21d = close.pct_change(21) * 100
    ret63d = close.pct_change(63) * 100

    up4 = (ret1d >= 4.0).sum(axis=1)
    dn4 = (ret1d <= -4.0).sum(axis=1)
    up45 = (ret1d >= 4.5).sum(axis=1)
    dn45 = (ret1d <= -4.5).sum(axis=1)
    up51 = (ret1d >= 5.1).sum(axis=1)
    dn51 = (ret1d <= -5.1).sum(axis=1)

    up10_5d = (ret5d >= 10.0).sum(axis=1)
    dn10_5d = (ret5d <= -10.0).sum(axis=1)
    up15_5d = (ret5d >= 15.0).sum(axis=1)
    up20_5d = (ret5d >= 20.0).sum(axis=1)
    dn20_5d = (ret5d <= -20.0).sum(axis=1)

    # Stockbee Market Monitor
    ratio5d = up4.rolling(5).sum() / dn4.rolling(5).sum().replace(0, np.nan)
    ratio10d = up4.rolling(10).sum() / dn4.rolling(10).sum().replace(0, np.nan)
    q25_bull = (ret63d >= 25.0).sum(axis=1)
    q25_bear = (ret63d <= -25.0).sum(axis=1)
    m25_bull = (ret21d >= 25.0).sum(axis=1)
    m25_bear = (ret21d <= -25.0).sum(axis=1)
    m50_bull = (ret21d >= 50.0).sum(axis=1)
    m50_bear = (ret21d <= -50.0).sum(axis=1)
    q25_ratio = q25_bull / q25_bear.replace(0, np.nan)

    # 34/13 monitor
    ret34_bull = (close.pct_change(34) * 100 >= 13.0).sum(axis=1)
    ret34_bear = (close.pct_change(34) * 100 <= -13.0).sum(axis=1)

    # Highs & Lows
    nh_1m = (high >= high.rolling(21).max()).sum(axis=1)
    nl_1m = (low <= low.rolling(21).min()).sum(axis=1)
    nh_3m = (high >= high.rolling(63).max()).sum(axis=1)
    nl_3m = (low <= low.rolling(63).min()).sum(axis=1)
    nh_52w = (high >= high.rolling(252, min_periods=180).max()).sum(axis=1)
    nl_52w = (low <= low.rolling(252, min_periods=180).min()).sum(axis=1)
    net_52w = nh_52w - nl_52w

    # Volumes (in Billions)
    pos_vol = vol.where(ret1d > 0, 0).sum(axis=1) / 1e9
    neg_vol = vol.where(ret1d < 0, 0).sum(axis=1) / 1e9
    bull4_vol = vol.where(ret1d >= 4.0, 0).sum(axis=1) / 1e9
    bear4_vol = vol.where(ret1d <= -4.0, 0).sum(axis=1) / 1e9

    # Volume Ratio & Spikes
    vol_sma20 = vol.rolling(20).mean().replace(0, np.nan)
    vol_ratio_mat = vol / vol_sma20
    vr_15 = (vol_ratio_mat >= 1.5).sum(axis=1)
    vr_10 = ((vol_ratio_mat >= 1.0) & (vol_ratio_mat < 1.5)).sum(axis=1)
    vr_05 = (vol_ratio_mat < 0.5).sum(axis=1)
    vol_spike = (vol_ratio_mat >= 2.0).sum(axis=1)

    # CLV Analysis
    rng = (high - low).replace(0, np.nan)
    clv = ((close - low) / rng) * 100
    clv_low = (clv <= 30).sum(axis=1)
    clv_mid = ((clv > 30) & (clv < 50)).sum(axis=1)
    clv_high = (clv >= 50).sum(axis=1)

    # Up/Down close %
    adv_pct = ((ret1d > 0).sum(axis=1) / total_valid) * 100
    dec_pct = ((ret1d < 0).sum(axis=1) / total_valid) * 100

    # Momentum Dashboards (10d, 20d, 50d net breadth oscillators)
    mom10 = pct10 - 50.0
    mom20 = pct20 - 50.0
    mom50 = pct50 - 50.0
    sma5_m10 = mom10.rolling(5).mean()
    sma5_m20 = mom20.rolling(5).mean()
    sma5_m50 = mom50.rolling(5).mean()

    # Hamma Mswing Score (composite momentum 0-100)
    mswing = (pct10 * 0.4 + pct20 * 0.35 + pct50 * 0.25)
    mswing_sma5 = mswing.rolling(5).mean()

    # 10-Day Cumulative Rate of Change (10-DCR)
    dcr10_20ma = pct20.diff(10)
    dcr10_50ma = pct50.diff(10)
    dcr10_4pct = (up4 - dn4).rolling(10).sum()

    # Sector ETFs + S&P 500
    etf_tickers = list(SECTOR_ETFS.keys()) + ["^GSPC"]
    etf_df = yf.download(etf_tickers, period="15mo", interval="1d", auto_adjust=True, progress=False)["Close"]
    sector_rankings = {}
    for label, days in [("1W", 5), ("15D", 15), ("1M", 21), ("3M", 63)]:
        items = []
        for sym, name in SECTOR_ETFS.items():
            if sym in etf_df.columns:
                s = etf_df[sym].dropna()
                if len(s) > days:
                    chg = (s.iloc[-1] / s.iloc[-1 - days] - 1) * 100
                    items.append({"ticker": sym, "name": name, "ret": round(float(chg), 2)})
        items.sort(key=lambda x: x["ret"], reverse=True)
        sector_rankings[label] = items

    # S&P 500 Current vs Previous Year (aligned on last 252 trading days)
    spx = etf_df["^GSPC"].dropna() if "^GSPC" in etf_df.columns else pd.Series(dtype=float)

    # Keep last 252 trading days for JSON
    tail_n = min(252, len(close))
    dates = [d.strftime("%Y-%m-%d") for d in close.index[-tail_n:]]

    spx_aligned = spx.reindex(close.index[-tail_n:]).ffill()
    spx_prev = spx.shift(252).reindex(close.index[-tail_n:]).ffill()

    payload = {
        "updated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "latest_session": dates[-1],
        "universe_size": int(universe_size),
        "dates": dates,
        "series": {
            "abv10": safe_list(abv10.tail(tail_n), 0),
            "blw10": safe_list(blw10.tail(tail_n), 0),
            "abv20": safe_list(abv20.tail(tail_n), 0),
            "blw20": safe_list(blw20.tail(tail_n), 0),
            "abv50": safe_list(abv50.tail(tail_n), 0),
            "blw50": safe_list(blw50.tail(tail_n), 0),
            "abv200": safe_list(abv200.tail(tail_n), 0),
            "blw200": safe_list(blw200.tail(tail_n), 0),
            "pct10": safe_list(pct10.tail(tail_n), 1),
            "pct20": safe_list(pct20.tail(tail_n), 1),
            "pct50": safe_list(pct50.tail(tail_n), 1),
            "pct200": safe_list(pct200.tail(tail_n), 1),
            "up4": safe_list(up4.tail(tail_n), 0),
            "dn4": safe_list(dn4.tail(tail_n), 0),
            "up45": safe_list(up45.tail(tail_n), 0),
            "dn45": safe_list(dn45.tail(tail_n), 0),
            "up51": safe_list(up51.tail(tail_n), 0),
            "dn51": safe_list(dn51.tail(tail_n), 0),
            "up10_5d": safe_list(up10_5d.tail(tail_n), 0),
            "dn10_5d": safe_list(dn10_5d.tail(tail_n), 0),
            "up15_5d": safe_list(up15_5d.tail(tail_n), 0),
            "up20_5d": safe_list(up20_5d.tail(tail_n), 0),
            "dn20_5d": safe_list(dn20_5d.tail(tail_n), 0),
            "pos_vol": safe_list(pos_vol.tail(tail_n), 2),
            "neg_vol": safe_list(neg_vol.tail(tail_n), 2),
            "bull4_vol": safe_list(bull4_vol.tail(tail_n), 2),
            "bear4_vol": safe_list(bear4_vol.tail(tail_n), 2),
            "nh_1m": safe_list(nh_1m.tail(tail_n), 0),
            "nl_1m": safe_list(nl_1m.tail(tail_n), 0),
            "nh_3m": safe_list(nh_3m.tail(tail_n), 0),
            "nl_3m": safe_list(nl_3m.tail(tail_n), 0),
            "nh_52w": safe_list(nh_52w.tail(tail_n), 0),
            "nl_52w": safe_list(nl_52w.tail(tail_n), 0),
            "net_52w": safe_list(net_52w.tail(tail_n), 0),
            "ratio5d": safe_list(ratio5d.tail(tail_n), 2),
            "ratio10d": safe_list(ratio10d.tail(tail_n), 2),
            "q25_bull": safe_list(q25_bull.tail(tail_n), 0),
            "q25_bear": safe_list(q25_bear.tail(tail_n), 0),
            "m25_bull": safe_list(m25_bull.tail(tail_n), 0),
            "m25_bear": safe_list(m25_bear.tail(tail_n), 0),
            "m50_bull": safe_list(m50_bull.tail(tail_n), 0),
            "m50_bear": safe_list(m50_bear.tail(tail_n), 0),
            "q25_ratio": safe_list(q25_ratio.tail(tail_n), 2),
            "ret34_bull": safe_list(ret34_bull.tail(tail_n), 0),
            "ret34_bear": safe_list(ret34_bear.tail(tail_n), 0),
            "adv_pct": safe_list(adv_pct.tail(tail_n), 1),
            "dec_pct": safe_list(dec_pct.tail(tail_n), 1),
            "clv_low": safe_list(clv_low.tail(tail_n), 0),
            "clv_mid": safe_list(clv_mid.tail(tail_n), 0),
            "clv_high": safe_list(clv_high.tail(tail_n), 0),
            "mswing": safe_list(mswing.tail(tail_n), 1),
            "mswing_sma5": safe_list(mswing_sma5.tail(tail_n), 1),
            "mom10": safe_list(mom10.tail(tail_n), 1),
            "sma5_m10": safe_list(sma5_m10.tail(tail_n), 1),
            "mom20": safe_list(mom20.tail(tail_n), 1),
            "sma5_m20": safe_list(sma5_m20.tail(tail_n), 1),
            "mom50": safe_list(mom50.tail(tail_n), 1),
            "sma5_m50": safe_list(sma5_m50.tail(tail_n), 1),
            "dcr10_20ma": safe_list(dcr10_20ma.tail(tail_n), 1),
            "dcr10_50ma": safe_list(dcr10_50ma.tail(tail_n), 1),
            "dcr10_4pct": safe_list(dcr10_4pct.tail(tail_n), 0),
            "vr_15": safe_list(vr_15.tail(tail_n), 0),
            "vr_10": safe_list(vr_10.tail(tail_n), 0),
            "vr_05": safe_list(vr_05.tail(tail_n), 0),
            "vol_spike": safe_list(vol_spike.tail(tail_n), 0),
            "spx_curr": safe_list(spx_aligned, 2),
            "spx_prev": safe_list(spx_prev, 2),
        },
        "sector_rankings": sector_rankings,
    }

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(payload, f)
    print(f"Saved {OUTPUT_FILE} successfully (latest session: {dates[-1]}).")


if __name__ == "__main__":
    compute_breadth()
