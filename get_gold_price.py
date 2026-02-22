import requests
import yfinance as yf
from datetime import datetime
import sys
import time

def get_gold_price():
    print(f"Fetching London Gold (XAU/USD) price...")
    print(f"Current System Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-" * 50)
    
    # Method 1: gold-api.com (Real-time Spot Price)
    try:
        url = "https://api.gold-api.com/price/XAU"
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, timeout=10, headers=headers)
        response.raise_for_status()
        data = response.json()
        
        price = data.get('price')
        currency = data.get('currency', 'USD')
        updated_at = data.get('updatedAt') # Check for timestamp field
        
        if price:
            print(f"Source: Gold-API.com")
            print(f"Price: ${price:.2f} {currency}")
            if updated_at:
                print(f"Last Updated: {updated_at}")
            return
            
    except Exception as e:
        print(f"Method 1 (Gold-API.com) failed: {e}")
        print("Trying alternative method...")
        print("-" * 50)

    # Method 2: freegoldapi.com (Historical/Delayed)
    try:
        url = "https://freegoldapi.com/data/latest.json"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if isinstance(data, list) and len(data) > 0:
            latest = data[-1]
            price = latest.get('price')
            date_str = latest.get('date')
            source = latest.get('source')
            
            print(f"Source: freegoldapi.com ({source})")
            print(f"Date: {date_str}")
            print(f"Price: ${price:.2f} USD")
            return
            
    except Exception as e:
        print(f"Method 2 (freegoldapi) failed: {e}")
        print("Trying alternative method...")
        print("-" * 50)

    # Method 3: yfinance (Yahoo Finance - Delayed 15-20 mins usually)
    try:
        # Try Gold Spot (XAUUSD=X) first
        ticker = "XAUUSD=X"
        stock = yf.Ticker(ticker)
        data = stock.history(period="1d")
        
        if not data.empty:
            price = data['Close'].iloc[-1]
            currency = stock.info.get('currency', 'USD')
            print(f"Source: Yahoo Finance ({ticker})")
            print(f"Price: {price:.2f} {currency}")
            return
            
        # Try Gold Futures (GC=F) if Spot fails
        ticker = "GC=F"
        stock = yf.Ticker(ticker)
        data = stock.history(period="1d")
        
        if not data.empty:
            price = data['Close'].iloc[-1]
            currency = stock.info.get('currency', 'USD')
            print(f"Source: Yahoo Finance ({ticker})")
            print(f"Price: {price:.2f} {currency}")
            return
            
        print("Could not fetch data from Yahoo Finance.")
        
    except Exception as e:
        print(f"Method 3 (yfinance) failed: {e}")

if __name__ == "__main__":
    get_gold_price()
