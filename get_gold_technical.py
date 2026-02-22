import requests
import pandas as pd
from datetime import datetime
import time
from ta.trend import MACD
from ta.momentum import RSIIndicator

def get_gold_technical_analysis():
    print(f"Fetching historical data for Technical Analysis...")
    print(f"Source: freegoldapi.com (Daily Closing Prices)")
    print("-" * 50)

    try:
        # 1. Fetch historical data
        url = "https://freegoldapi.com/data/latest.json"
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        data = response.json()

        # 2. Convert to Pandas DataFrame
        df = pd.DataFrame(data)
        
        # Filter out very old dates to avoid Pandas timestamp overflow (limit to 1900+)
        # The error was "Out of bounds nanosecond timestamp: 1258-01-01"
        df['date_str'] = df['date']
        df = df[df['date_str'] > '1950-01-01'].copy()
        
        df['date'] = pd.to_datetime(df['date'])
        df.set_index('date', inplace=True)
        df.sort_index(inplace=True)
        
        # Rename 'price' to 'close' for standardization
        df.rename(columns={'price': 'close'}, inplace=True)
        
        # Ensure we have enough data
        if len(df) < 50:
            print("Not enough historical data for indicators.")
            return

        # 3. Calculate Indicators using 'ta' library
        # MACD (12, 26, 9)
        macd = MACD(close=df["close"], window_slow=26, window_fast=12, window_sign=9)
        df["MACD"] = macd.macd()
        df["MACD_Signal"] = macd.macd_signal()
        df["MACD_Diff"] = macd.macd_diff()

        # RSI (14)
        rsi = RSIIndicator(close=df["close"], window=14)
        df["RSI"] = rsi.rsi()
        
        # SMA / EMA
        df['SMA_50'] = df['close'].rolling(window=50).mean()
        df['SMA_200'] = df['close'].rolling(window=200).mean()

        # 4. Get Latest Valid Data
        # Filter for recent years to avoid printing ancient history
        recent_df = df.tail(5)
        latest = recent_df.iloc[-1]

        print(f"Date: {latest.name.strftime('%Y-%m-%d')}")
        print(f"Close Price: ${latest['close']:.2f}")
        print("-" * 50)
        print("Technical Indicators (Daily):")
        print(f"RSI (14):      {latest['RSI']:.2f}")
        print(f"MACD (12,26,9): {latest['MACD']:.4f}")
        print(f"Signal Line:   {latest['MACD_Signal']:.4f}")
        print(f"Histogram:     {latest['MACD_Diff']:.4f}")
        print("-" * 50)
        if not pd.isna(latest['SMA_50']):
            print(f"SMA 50:        ${latest['SMA_50']:.2f}")
        if not pd.isna(latest['SMA_200']):
            print(f"SMA 200:       ${latest['SMA_200']:.2f}")
        print("-" * 50)

        # 5. Simple Signal Analysis
        print("Analysis Summary:")
        
        # RSI Analysis
        if latest['RSI'] > 70:
            print("- RSI: Overbought (>70) - Potential Sell")
        elif latest['RSI'] < 30:
            print("- RSI: Oversold (<30) - Potential Buy")
        else:
            print("- RSI: Neutral")

        # MACD Analysis
        if latest['MACD_Diff'] > 0 and recent_df.iloc[-2]['MACD_Diff'] <= 0:
            print("- MACD: Bullish Crossover (Buy Signal)")
        elif latest['MACD_Diff'] < 0 and recent_df.iloc[-2]['MACD_Diff'] >= 0:
            print("- MACD: Bearish Crossover (Sell Signal)")
        elif latest['MACD_Diff'] > 0:
             print("- MACD: Bullish Trend")
        else:
             print("- MACD: Bearish Trend")

        # Trend Analysis
        if not pd.isna(latest['SMA_50']):
            if latest['close'] > latest['SMA_50']:
                print("- Trend: Price above SMA 50 (Short-term Bullish)")
            else:
                print("- Trend: Price below SMA 50 (Short-term Bearish)")
            
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    get_gold_technical_analysis()
