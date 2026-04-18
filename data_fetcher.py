"""Data fetcher module — pulls stock data from NSE/BSE via multiple sources."""
import datetime
import pandas as pd
import yfinance as yf
from config import NIFTY_50_SAMPLE, DEFAULT_LOOKBACK_DAYS


def get_stock_history(symbol: str, days: int = DEFAULT_LOOKBACK_DAYS) -> pd.DataFrame:
    """Fetch historical OHLCV data for an NSE stock using yfinance.

    Args:
        symbol: NSE stock symbol (e.g., 'RELIANCE')
        days: Number of days of history to fetch

    Returns:
        DataFrame with Date, Open, High, Low, Close, Volume columns
    """
    ticker = yf.Ticker(f"{symbol}.NS")
    end = datetime.date.today()
    start = end - datetime.timedelta(days=days)
    df = ticker.history(start=str(start), end=str(end))
    if df.empty:
        # Try BSE suffix
        ticker = yf.Ticker(f"{symbol}.BO")
        df = ticker.history(start=str(start), end=str(end))
    df = df.reset_index()
    df = df[["Date", "Open", "High", "Low", "Close", "Volume"]]
    return df


def get_stock_info(symbol: str) -> dict:
    """Get company info — sector, market cap, PE, book value, etc."""
    ticker = yf.Ticker(f"{symbol}.NS")
    info = ticker.info
    return {
        "symbol": symbol,
        "name": info.get("longName", symbol),
        "sector": info.get("sector", "N/A"),
        "industry": info.get("industry", "N/A"),
        "market_cap": info.get("marketCap", 0),
        "pe_ratio": info.get("trailingPE", 0),
        "pb_ratio": info.get("priceToBook", 0),
        "dividend_yield": info.get("dividendYield", 0),
        "52w_high": info.get("fiftyTwoWeekHigh", 0),
        "52w_low": info.get("fiftyTwoWeekLow", 0),
        "current_price": info.get("currentPrice", info.get("regularMarketPrice", 0)),
        "book_value": info.get("bookValue", 0),
        "roe": info.get("returnOnEquity", 0),
        "debt_to_equity": info.get("debtToEquity", 0),
        "revenue": info.get("totalRevenue", 0),
        "profit_margin": info.get("profitMargins", 0),
        "free_cashflow": info.get("freeCashflow", 0),
        "promoter_holdings": info.get("heldPercentInsiders", 0),
        "institutional_holdings": info.get("heldPercentInstitutions", 0),
    }


def get_multiple_stocks_info(symbols: list[str] | None = None) -> pd.DataFrame:
    """Fetch info for multiple stocks and return as DataFrame."""
    if symbols is None:
        symbols = NIFTY_50_SAMPLE
    records = []
    for sym in symbols:
        try:
            info = get_stock_info(sym)
            records.append(info)
        except Exception:
            continue
    return pd.DataFrame(records)


def get_stock_financials(symbol: str) -> dict:
    """Get quarterly/annual financial statements."""
    ticker = yf.Ticker(f"{symbol}.NS")
    result = {}
    if ticker.quarterly_financials is not None and not ticker.quarterly_financials.empty:
        result["quarterly_pnl"] = ticker.quarterly_financials.to_dict()
    if ticker.quarterly_balance_sheet is not None and not ticker.quarterly_balance_sheet.empty:
        result["quarterly_balance_sheet"] = ticker.quarterly_balance_sheet.to_dict()
    if ticker.quarterly_cashflow is not None and not ticker.quarterly_cashflow.empty:
        result["quarterly_cashflow"] = ticker.quarterly_cashflow.to_dict()
    return result


def search_stocks(query: str) -> list[dict]:
    """Search for stocks by name or symbol."""
    query_lower = query.lower()
    results = []
    for sym in NIFTY_50_SAMPLE:
        try:
            info = get_stock_info(sym)
            if query_lower in sym.lower() or query_lower in info.get("name", "").lower():
                results.append(info)
        except Exception:
            continue
    return results
