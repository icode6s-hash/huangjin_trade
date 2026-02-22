import requests
import pandas as pd
from datetime import datetime
from ta.trend import MACD
from ta.momentum import RSIIndicator
from ta.trend import SMAIndicator

def get_realtime_gold_indicators():
    print(f"Fetching REAL-TIME indicators for Gold (XAU)...")
    print(f"Current System Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 50)

    try:
        # 1. Fetch Price Candles (K-lines)
        # Using Binance Public API for PAXG/USDT (Gold-backed Token)
        # Why? 
        # - It provides FREE, REAL-TIME 1-minute/1-hour candle data.
        # - It correlates almost 1:1 with Spot Gold (XAU/USD).
        # - Traditional Forex APIs (OANDA, FXCM) require paid keys for real-time candles.
        # - Yahoo Finance often delays data by 15-20 mins.
        
        # Interval: 1h (1 Hour Candles) - Good for intraday trend
        url = "https://api.binance.com/api/v3/klines"
        params = {
            "symbol": "PAXGUSDT",
            "interval": "1h", # 1 Hour candles
            "limit": 100      # Last 100 candles
        }
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if not data or len(data) < 50:
            print("Error: Not enough data from Binance API.")
            return

        # 2. Convert to DataFrame
        # Binance Klines: [Open Time, Open, High, Low, Close, Volume, ...]
        df = pd.DataFrame(data, columns=[
            "open_time", "open", "high", "low", "close", "volume", 
            "close_time", "quote_asset_volume", "trades", 
            "taker_buy_base", "taker_buy_quote", "ignore"
        ])
        
        df["date"] = pd.to_datetime(df["open_time"], unit='ms')
        df.set_index("date", inplace=True)
        
        # Convert numeric columns
        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col])

        # 3. Calculate Indicators
        # MACD (12, 26, 9)
        macd = MACD(close=df["close"], window_slow=26, window_fast=12, window_sign=9)
        df["MACD"] = macd.macd()
        df["MACD_Signal"] = macd.macd_signal()
        df["MACD_Diff"] = macd.macd_diff()

        # RSI (14)
        rsi = RSIIndicator(close=df["close"], window=14)
        df["RSI"] = rsi.rsi()
        
        # SMA (Simple Moving Average)
        sma50 = SMAIndicator(close=df["close"], window=50)
        df["SMA_50"] = sma50.sma_indicator()
        
        # 4. Get Latest Candle
        latest = df.iloc[-1]
        prev = df.iloc[-2]
        
        print(f"Data Source: Binance (PAXG/USDT - Gold Token)")
        print(f"Timeframe:   1 Hour (Real-time)")
        print(f"Latest Time: {latest.name.strftime('%Y-%m-%d %H:%M:%S')} (UTC)")
        print(f"Close Price: ${latest['close']:.2f}")
        print("-" * 50)
        print("Technical Indicators (1H):")
        print(f"RSI (14):       {latest['RSI']:.2f}")
        print(f"MACD (12,26,9):  {latest['MACD']:.4f}")
        print(f"Signal Line:    {latest['MACD_Signal']:.4f}")
        print(f"Histogram:      {latest['MACD_Diff']:.4f}")
        print("-" * 50)
        
        # 5. Analysis
        print("Real-time Analysis Summary:")
        
        # RSI
        if latest['RSI'] > 70:
            print("- RSI: Overbought (>70) - Potential Pullback/Sell")
        elif latest['RSI'] < 30:
            print("- RSI: Oversold (<30) - Potential Bounce/Buy")
        else:
            print("- RSI: Neutral (30-70)")

        # MACD
        if latest['MACD_Diff'] > 0 and prev['MACD_Diff'] <= 0:
            print("- MACD: **Bullish Crossover** (Buy Signal) just happened!")
        elif latest['MACD_Diff'] < 0 and prev['MACD_Diff'] >= 0:
            print("- MACD: **Bearish Crossover** (Sell Signal) just happened!")
        elif latest['MACD_Diff'] > 0:
            if latest['MACD_Diff'] > prev['MACD_Diff']:
                print("- MACD: Bullish Momentum Increasing")
            else:
                print("- MACD: Bullish Momentum Weakening")
        else:
            if latest['MACD_Diff'] < prev['MACD_Diff']:
                print("- MACD: Bearish Momentum Increasing")
            else:
                print("- MACD: Bearish Momentum Weakening")

        # Trend (SMA 50)
        if latest['close'] > latest['SMA_50']:
             print("- Trend: Price > 50 SMA (Short-term Up Trend)")
        else:
             print("- Trend: Price < 50 SMA (Short-term Down Trend)")

        print("-" * 50)
        print("Note: PAXG/USDT is used as a real-time proxy for XAU/USD.")
        print("Prices may vary slightly from Spot Gold but trends are identical.")

    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    get_realtime_gold_indicators()
