import yfinance as yf
import pandas as pd
import re

class StocksUtils:
    
        
    def get_ticker_data(ticker:str, period:str | None = "6mo", interval:str | None = "1d") -> pd.DataFrame:
        """
        Fetch historical data for a stock symbol from Yahoo Finance.


        Args:
            ticker (str): ticker sign
            period (str | None, optional): time period ("1mo", "2d", "1y", "max"). Defaults to "6mo".
            interval (str | None, optional): candle interval ("1d", "10m", "3h"). Defaults to "1d".

        Returns:
            pd.DataFrame: table of ticker data (Open, High, Low, Close, Volume)
        """
        
        tickr = yf.Ticker(ticker=ticker)
        df = tickr.history(period=period, interval=interval)
        # TODO throw exeption
        return df

    def is_valid_ticker(ticker: str) -> bool:
        ticker = ticker.strip().upper()
        if not re.fullmatch(r"[A-Z]{1,5}", ticker):
            return False
        return ticker_exists(ticker)


def ticker_exists(ticker: str) -> bool:
    try:
        data = yf.Ticker(ticker).history(period="1d")
        return not data.empty
    except Exception:
        return False