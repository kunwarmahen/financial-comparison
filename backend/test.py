# test_yfinance.py
import yfinance as yf
import time

symbols = ['AAPL', '^GSPC', 'BTC-USD', 'ETH-USD']

for symbol in symbols:
    try:
        print(f"Testing {symbol}...")
        ticker = yf.Ticker(symbol)
        
        # Try different methods
        print("  Method 1: Recent data")
        hist1 = ticker.history(period="5d")
        print(f"    Got {len(hist1)} rows")
        
        time.sleep(1)  # Avoid rate limiting
        
        print("  Method 2: Date range")
        hist2 = ticker.history(start="2024-01-01", end="2024-01-31")
        print(f"    Got {len(hist2)} rows")
        
        print(f"✅ {symbol} working")
        
    except Exception as e:
        print(f"❌ {symbol} failed: {e}")
    
    print("-" * 50)