from flask import Flask, render_template, jsonify, request
import requests
import pandas as pd
import yfinance as yf
from datetime import datetime
from ta.trend import MACD, SMAIndicator
from ta.momentum import RSIIndicator
from ta.volatility import BollingerBands
import time

import math

def safe_float(val):
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f):
            return None
        return f
    except:
        return None

app = Flask(__name__)

def fetch_gold_data(interval="1h"):
    try:
        # Map frontend intervals to Yahoo Finance intervals
        # Frontend: 1m, 5m, 15m, 30m, 1h, 1d
        # Yahoo: 1m, 2m, 5m, 15m, 30m, 60m, 90m, 1h, 1d, 5d, 1wk, 1mo, 3mo
        
        yf_interval = interval
        period = "1mo" # Default period
        
        if interval == "1m":
            period = "5d" # Max 7 days for 1m
        elif interval == "5m":
            period = "1mo" # Max 60 days for 5m
        elif interval == "15m":
            period = "1mo" # Max 60 days
        elif interval == "30m":
            period = "1mo" # Max 60 days
        elif interval == "1h":
            period = "6mo" # Max 730 days
        elif interval == "1d":
            period = "2y" # Unlimited
            
        print(f"Fetching data from Yahoo Finance (GC=F), interval={yf_interval}, period={period}")
        
        ticker = yf.Ticker("GC=F")
        df = ticker.history(period=period, interval=yf_interval)
        
        if df.empty:
            print("Yahoo Finance data is empty.")
            return None
            
        # Reset index to get Date/Datetime as a column
        df.reset_index(inplace=True)
        
        # Rename columns to match our internal format
        # Yahoo: Date/Datetime, Open, High, Low, Close, Volume, Dividends, Stock Splits
        # We need: time (timestamp), open, high, low, close, volume
        
        # Determine time column name (it varies by interval)
        time_col = "Date" if "Date" in df.columns else "Datetime"
        
        df.rename(columns={
            time_col: "open_time",
            "Open": "open",
            "High": "high",
            "Low": "low",
            "Close": "close",
            "Volume": "volume"
        }, inplace=True)
        
        # Convert timestamp to milliseconds for consistency with previous logic (if needed)
        # But actually we just need 'time' as unix seconds for Lightweight Charts
        
        # Convert datetime to unix timestamp (seconds)
        # Note: Yahoo timestamps are timezone-aware (usually EST/EDT for COMEX)
        df['time'] = df['open_time'].apply(lambda x: int(x.timestamp()))
        
        # Drop timezone info to avoid issues
        # df['date'] = pd.to_datetime(df['open_time']).dt.tz_localize(None)
        
        # Ensure we have enough data
        if len(df) < 50:
            return None

        # Calculate Indicators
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
        
        # Bollinger Bands (20, 2)
        bb = BollingerBands(close=df["close"], window=20, window_dev=2)
        df["BB_Upper"] = bb.bollinger_hband()
        df["BB_Middle"] = bb.bollinger_mavg()
        df["BB_Lower"] = bb.bollinger_lband()
        
        return df
    except Exception as e:
        print(f"Error fetching data from Yahoo: {e}")
        return None

def analyze_signals(latest, prev):
    signals = []
    
    # RSI Analysis
    if latest['RSI'] > 70:
        signals.append({"type": "sell", "msg": f"RSI 超买 (>70): {latest['RSI']:.2f}", "strength": "高"})
    elif latest['RSI'] < 30:
        signals.append({"type": "buy", "msg": f"RSI 超卖 (<30): {latest['RSI']:.2f}", "strength": "高"})
    else:
        # Add neutral RSI info
        signals.append({"type": "info", "msg": f"RSI 中性: {latest['RSI']:.2f}", "strength": "低"})
    
    # MACD Analysis
    if latest['MACD_Diff'] > 0 and prev['MACD_Diff'] <= 0:
        signals.append({"type": "buy", "msg": "MACD 金叉 (买入信号)", "strength": "强"})
    elif latest['MACD_Diff'] < 0 and prev['MACD_Diff'] >= 0:
        signals.append({"type": "sell", "msg": "MACD 死叉 (卖出信号)", "strength": "强"})
    else:
        # Add MACD Status
        status = "多头趋势" if latest['MACD_Diff'] > 0 else "空头趋势"
        signals.append({"type": "info", "msg": f"MACD {status} (Diff: {latest['MACD_Diff']:.4f})", "strength": "中"})
    
    # Trend Analysis
    if latest['close'] > latest['SMA_50']:
        signals.append({"type": "buy", "msg": f"价格在 SMA 50 之上 (看涨) - 偏离: {(latest['close']-latest['SMA_50']):.2f}", "strength": "中"})
    else:
        signals.append({"type": "sell", "msg": f"价格在 SMA 50 之下 (看跌) - 偏离: {(latest['SMA_50']-latest['close']):.2f}", "strength": "中"})
        
    # Bollinger Bands Analysis
    if latest['close'] > latest['BB_Upper']:
        signals.append({"type": "sell", "msg": "价格突破布林带上轨 (超买)", "strength": "高"})
    elif latest['close'] < latest['BB_Lower']:
        signals.append({"type": "buy", "msg": "价格跌破布林带下轨 (超卖)", "strength": "高"})
        
    return signals

@app.route('/')
def index():
    return render_template('index.html')

def analyze_fractals(df):
    """
    Bill Williams Fractals to identify Tops and Bottoms
    """
    fractals = []
    # Need at least 5 bars for a fractal (2 left, 1 middle, 2 right)
    for i in range(2, len(df) - 2):
        row = df.iloc[i]
        prev1 = df.iloc[i-1]
        prev2 = df.iloc[i-2]
        next1 = df.iloc[i+1]
        next2 = df.iloc[i+2]
        
        # Bullish Fractal (Bottom)
        if (row['low'] < prev1['low'] and 
            row['low'] < prev2['low'] and 
            row['low'] < next1['low'] and 
            row['low'] < next2['low']):
            fractals.append({
                "time": int(row['time']),
                "price": float(row['low']),
                "type": "bottom",
                "volume": float(row['volume'])
            })
            
        # Bearish Fractal (Top)
        if (row['high'] > prev1['high'] and 
            row['high'] > prev2['high'] and 
            row['high'] > next1['high'] and 
            row['high'] > next2['high']):
            fractals.append({
                "time": int(row['time']),
                "price": float(row['high']),
                "type": "top",
                "volume": float(row['volume'])
            })
            
    return fractals

def fetch_real_xau_price():
    """
    Fetch real-time XAU/USD price from gold-api.com
    """
    try:
        url = "https://api.gold-api.com/price/XAU"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, timeout=2, headers=headers)
        if response.status_code == 200:
            data = response.json()
            return data.get('price')
    except:
        return None
    return None

@app.route('/api/data')
def get_data():
    interval = request.args.get('interval', '1h')
    
    # Map Chinese/UI terms to Binance intervals if necessary, or just pass through valid ones
    # Valid Binance: 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w, 1M
    
    df = fetch_gold_data(interval)
    if df is None:
        return jsonify({"error": "Failed to fetch data"}), 500
    
    # Fetch real XAU price
    real_price = fetch_real_xau_price()
    
    # Prepare data for frontend
    # Convert timestamps to unix timestamp (seconds) and cast to int (safe python int)
    # df['time'] = (df['open_time'] / 1000).astype(int) # REMOVED: Yahoo already has 'time' column as seconds
    
    # Calculate Fractals BEFORE filling NaNs (though minimal impact)
    fractals = analyze_fractals(df)

    # Fill NaN values with None for JSON serialization
    df = df.where(pd.notnull(df), None)
    
    latest = df.iloc[-1]
    prev = df.iloc[-2]
    
    print(f"DEBUG: Fetched {len(df)} candles. Latest close: {latest['close']}")

    current_signals = analyze_signals(latest, prev)
    
    # Calculate historical markers for the chart
    markers = []
    # ... existing markers logic ...
    
    # Merge Fractal Markers
    for f in fractals:
        if f['type'] == 'top':
            markers.append({
                "time": f['time'],
                "position": "aboveBar",
                "color": "#e91e63", # Pink for Top
                "shape": "circle",
                "text": "顶",
                "reason": f"局部高点 (成交量: {f['volume']:.2f})"
            })
        elif f['type'] == 'bottom':
            markers.append({
                "time": f['time'],
                "position": "belowBar",
                "color": "#9c27b0", # Purple for Bottom
                "shape": "circle",
                "text": "底",
                "reason": f"局部低点 (成交量: {f['volume']:.2f})"
            })

    # Sort markers by time
    markers.sort(key=lambda x: x['time'])

    for i in range(50, len(df)): # Start after SMA50 is valid
        curr = df.iloc[i]
        prev_candle = df.iloc[i-1]
        
        # Simple MACD Crossover for markers
        if curr['MACD_Diff'] > 0 and prev_candle['MACD_Diff'] <= 0:
            markers.append({
                "time": int(curr['time']),
                "position": "belowBar",
                "color": "#26a69a",
                "shape": "arrowUp",
                "text": "买入",
                "reason": f"MACD金叉 (DIFF: {curr['MACD_Diff']:.4f})"
            })
        elif curr['MACD_Diff'] < 0 and prev_candle['MACD_Diff'] >= 0:
            markers.append({
                "time": int(curr['time']),
                "position": "aboveBar",
                "color": "#ef5350",
                "shape": "arrowDown",
                "text": "卖出",
                "reason": f"MACD死叉 (DIFF: {curr['MACD_Diff']:.4f})"
            })
    
    print(f"DEBUG: Generated {len(markers)} markers.")
    
    
    chart_data = []
    for index, row in df.iterrows():
        # Use .item() to ensure native python types, avoiding numpy int64/float64 JSON errors
        chart_data.append({
            "time": int(row['time']),
            "open": float(row['open']),
            "high": float(row['high']),
            "low": float(row['low']),
            "close": float(row['close']),
            "volume": float(row['volume']),
            "macd": safe_float(row['MACD']),
            "macd_signal": safe_float(row['MACD_Signal']),
            "macd_hist": safe_float(row['MACD_Diff']),
            "rsi": safe_float(row['RSI']),
            "sma50": safe_float(row['SMA_50']),
            "bb_upper": safe_float(row['BB_Upper']),
            "bb_middle": safe_float(row['BB_Middle']),
            "bb_lower": safe_float(row['BB_Lower'])
        })
        
    response_data = {
        "current_price": float(latest['close']),
        "official_price": float(real_price) if real_price else None,
        "change_percent": float(((latest['close'] - df.iloc[0]['open']) / df.iloc[0]['open']) * 100), # Approximate change over period
        "high": float(df['high'].max()),
        "low": float(df['low'].min()),
        "open": float(latest['open']), # Current candle open
        "volume": float(latest['volume']),
        "chart_data": chart_data,
        "zigzag_data": fractals, # Send fractal points for frontend ZigZag line
        "signals": current_signals,
        "markers": markers,
        "last_updated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    return jsonify(response_data)

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
