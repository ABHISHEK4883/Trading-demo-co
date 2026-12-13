import pandas as pd
import yfinance as yf

def fetch_history(ticker, interval="5m"):
    try:
        period = "5d" if interval in ("5m","15m") else "1mo"
        df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=False, threads=False)
        if df is None or df.empty:
            return pd.DataFrame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df = df.rename(columns=str.lower)
        needed = ["open","high","low","close","volume"]
        if not all(c in df.columns for c in needed):
            return pd.DataFrame()
        return df[needed].dropna()
    except Exception:
        return pd.DataFrame()

def add_indicators(df):
    x = df.copy()
    x["ema9"] = x["close"].ewm(span=9, adjust=False).mean()
    x["ema21"] = x["close"].ewm(span=21, adjust=False).mean()
    delta = x["close"].diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, pd.NA)
    x["rsi"] = 100 - (100 / (1 + rs))
    typical = (x["high"] + x["low"] + x["close"]) / 3
    date_key = pd.Series(x.index.date, index=x.index)
    cum_pv = (typical * x["volume"]).groupby(date_key).cumsum()
    cum_vol = x["volume"].groupby(date_key).cumsum().replace(0, pd.NA)
    x["vwap"] = cum_pv / cum_vol
    x["vol_avg20"] = x["volume"].rolling(20).mean()
    x["volume_ratio"] = x["volume"] / x["vol_avg20"].replace(0, pd.NA)
    return x.dropna()

def analyze_symbol(symbol, raw):
    if raw is None or len(raw) < 30:
        return None
    x = add_indicators(raw)
    if x.empty:
        return None
    last = x.iloc[-1]
    bullish = last.close > last.vwap and last.ema9 > last.ema21 and last.rsi >= 50 and last.rsi <= 70 and last.volume_ratio >= 1
    bearish = last.close < last.vwap and last.ema9 < last.ema21 and last.rsi <= 50 and last.rsi >= 30 and last.volume_ratio >= 1
    signal = "LONG CANDIDATE" if bullish else ("SHORT CANDIDATE" if bearish else "NO SETUP")
    return {
        "symbol": symbol, "signal": signal, "close": float(last.close),
        "vwap": float(last.vwap), "ema9": float(last.ema9),
        "ema21": float(last.ema21), "rsi": float(last.rsi),
        "volume_ratio": float(last.volume_ratio), "candle_time": str(x.index[-1])
    }

def scan_universe(tickers, interval="5m"):
    rows = []
    for ticker in tickers:
        raw = fetch_history(ticker, interval)
        symbol = ticker.replace(".NS","")
        result = analyze_symbol(symbol, raw)
        if result:
            rows.append(result)
    return pd.DataFrame(rows)
