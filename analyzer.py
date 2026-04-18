"""Stock analysis engine — technical + fundamental analysis."""
import pandas as pd
import numpy as np
from config import MOVING_AVERAGE_WINDOWS, RSI_PERIOD


# ── Technical Analysis ──────────────────────────────────────────────

def add_moving_averages(df: pd.DataFrame) -> pd.DataFrame:
    """Add SMA columns for configured windows."""
    for window in MOVING_AVERAGE_WINDOWS:
        df[f"SMA_{window}"] = df["Close"].rolling(window=window).mean()
    return df


def add_rsi(df: pd.DataFrame, period: int = RSI_PERIOD) -> pd.DataFrame:
    """Add Relative Strength Index."""
    delta = df["Close"].diff()
    gain = delta.where(delta > 0, 0).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df["RSI"] = 100 - (100 / (1 + rs))
    return df


def add_macd(df: pd.DataFrame) -> pd.DataFrame:
    """Add MACD, Signal line, and Histogram."""
    ema12 = df["Close"].ewm(span=12, adjust=False).mean()
    ema26 = df["Close"].ewm(span=26, adjust=False).mean()
    df["MACD"] = ema12 - ema26
    df["MACD_Signal"] = df["MACD"].ewm(span=9, adjust=False).mean()
    df["MACD_Hist"] = df["MACD"] - df["MACD_Signal"]
    return df


def add_bollinger_bands(df: pd.DataFrame, window: int = 20) -> pd.DataFrame:
    """Add Bollinger Bands."""
    sma = df["Close"].rolling(window=window).mean()
    std = df["Close"].rolling(window=window).std()
    df["BB_Upper"] = sma + (std * 2)
    df["BB_Middle"] = sma
    df["BB_Lower"] = sma - (std * 2)
    return df


def add_all_technicals(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all technical indicators."""
    df = add_moving_averages(df)
    df = add_rsi(df)
    df = add_macd(df)
    df = add_bollinger_bands(df)
    return df


# ── Fundamental Analysis ────────────────────────────────────────────

def score_fundamentals(info: dict) -> dict:
    """Score a stock on fundamental parameters (0-100)."""
    scores = {}

    # PE Ratio score — lower is better (for value investing)
    pe = info.get("pe_ratio", 0) or 0
    if 0 < pe <= 15:
        scores["pe_score"] = 90
    elif 15 < pe <= 25:
        scores["pe_score"] = 70
    elif 25 < pe <= 40:
        scores["pe_score"] = 50
    elif pe > 40:
        scores["pe_score"] = 30
    else:
        scores["pe_score"] = 0

    # ROE score — higher is better
    roe = (info.get("roe", 0) or 0) * 100
    if roe >= 20:
        scores["roe_score"] = 90
    elif roe >= 15:
        scores["roe_score"] = 75
    elif roe >= 10:
        scores["roe_score"] = 60
    elif roe > 0:
        scores["roe_score"] = 40
    else:
        scores["roe_score"] = 10

    # Debt to Equity — lower is better
    de = info.get("debt_to_equity", 0) or 0
    if de <= 0.5:
        scores["debt_score"] = 90
    elif de <= 1:
        scores["debt_score"] = 70
    elif de <= 2:
        scores["debt_score"] = 50
    else:
        scores["debt_score"] = 30

    # Profit Margin — higher is better
    margin = (info.get("profit_margin", 0) or 0) * 100
    if margin >= 20:
        scores["margin_score"] = 90
    elif margin >= 10:
        scores["margin_score"] = 70
    elif margin >= 5:
        scores["margin_score"] = 50
    else:
        scores["margin_score"] = 30

    # Promoter Holdings — higher shows confidence
    promoter = (info.get("promoter_holdings", 0) or 0) * 100
    if promoter >= 60:
        scores["promoter_score"] = 90
    elif promoter >= 40:
        scores["promoter_score"] = 70
    elif promoter >= 20:
        scores["promoter_score"] = 50
    else:
        scores["promoter_score"] = 30

    # Overall score (weighted average)
    weights = {
        "pe_score": 0.20,
        "roe_score": 0.25,
        "debt_score": 0.20,
        "margin_score": 0.20,
        "promoter_score": 0.15,
    }
    scores["overall"] = sum(scores[k] * weights[k] for k in weights)

    return scores


def generate_technical_signal(df: pd.DataFrame) -> dict:
    """Generate buy/sell/hold signal from technical indicators."""
    if df.empty or len(df) < 50:
        return {"signal": "INSUFFICIENT_DATA", "reasons": []}

    latest = df.iloc[-1]
    signals = []
    bullish = 0
    bearish = 0

    # SMA crossover
    if pd.notna(latest.get("SMA_20")) and pd.notna(latest.get("SMA_50")):
        if latest["SMA_20"] > latest["SMA_50"]:
            signals.append("SMA 20 above SMA 50 (Bullish)")
            bullish += 1
        else:
            signals.append("SMA 20 below SMA 50 (Bearish)")
            bearish += 1

    # RSI
    if pd.notna(latest.get("RSI")):
        rsi = latest["RSI"]
        if rsi < 30:
            signals.append(f"RSI {rsi:.1f} — Oversold (Bullish)")
            bullish += 1
        elif rsi > 70:
            signals.append(f"RSI {rsi:.1f} — Overbought (Bearish)")
            bearish += 1
        else:
            signals.append(f"RSI {rsi:.1f} — Neutral")

    # MACD
    if pd.notna(latest.get("MACD_Hist")):
        if latest["MACD_Hist"] > 0:
            signals.append("MACD Histogram positive (Bullish)")
            bullish += 1
        else:
            signals.append("MACD Histogram negative (Bearish)")
            bearish += 1

    # Bollinger Bands
    if pd.notna(latest.get("BB_Lower")) and pd.notna(latest.get("BB_Upper")):
        if latest["Close"] <= latest["BB_Lower"]:
            signals.append("Price at Lower Bollinger Band (Bullish)")
            bullish += 1
        elif latest["Close"] >= latest["BB_Upper"]:
            signals.append("Price at Upper Bollinger Band (Bearish)")
            bearish += 1

    if bullish > bearish:
        signal = "BUY"
    elif bearish > bullish:
        signal = "SELL"
    else:
        signal = "HOLD"

    return {
        "signal": signal,
        "bullish_count": bullish,
        "bearish_count": bearish,
        "reasons": signals,
    }


def analyze_stock(symbol: str, history_df: pd.DataFrame, info: dict) -> dict:
    """Full analysis combining technical and fundamental."""
    tech_df = add_all_technicals(history_df.copy())
    tech_signal = generate_technical_signal(tech_df)
    fund_scores = score_fundamentals(info)

    # 52-week position
    current = info.get("current_price", 0) or 0
    high_52 = info.get("52w_high", 0) or 0
    low_52 = info.get("52w_low", 0) or 0
    range_52w = high_52 - low_52 if high_52 > low_52 else 1
    position_52w = ((current - low_52) / range_52w) * 100

    return {
        "symbol": symbol,
        "name": info.get("name", symbol),
        "sector": info.get("sector", "N/A"),
        "current_price": current,
        "technical_signal": tech_signal,
        "fundamental_scores": fund_scores,
        "52w_position_pct": round(position_52w, 1),
        "market_cap_cr": round(info.get("market_cap", 0) / 1e7, 0),
        "pe_ratio": info.get("pe_ratio", 0),
        "roe_pct": round((info.get("roe", 0) or 0) * 100, 1),
        "debt_to_equity": info.get("debt_to_equity", 0),
        "technical_data": tech_df,
    }
