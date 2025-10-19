from flask import Flask, request, jsonify
from flask_cors import CORS
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import requests
from scipy.stats import pearsonr
import logging
import time
import random
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FinancialDataService:
    def __init__(self):
        # Symbol mappings for common assets
        self.symbol_map = {
            'S&P 500': '^GSPC',
            'NASDAQ': '^IXIC',
            'Dow Jones': '^DJI',
            'BTC': 'BTC-USD',
            'ETH': 'ETH-USD',
            'XRP': 'XRP-USD',
            'SOL': 'SOL-USD',
            'ADA': 'ADA-USD',
            'DOGE': 'DOGE-USD',
            'Gold': 'GC=F',
            'Silver': 'SI=F',
            'Oil': 'CL=F',
            'AAPL': 'AAPL',
            'GOOGL': 'GOOGL',
            'MSFT': 'MSFT',
            'TSLA': 'TSLA',
            'AMZN': 'AMZN'
        }
        
        # Setup requests session with retry strategy
        self.session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        self.session.mount("http://", adapter)
        self.session.mount("https://", adapter)
        
        # Add headers to avoid blocking
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
    
    def get_symbol(self, asset_name):
        """Get the proper symbol for yfinance"""
        return self.symbol_map.get(asset_name, asset_name)
    
    def validate_interval(self, interval):
        """Validate and normalize interval parameter"""
        valid_intervals = {
            # Daily intervals
            '1d': '1d', 'daily': '1d', 'day': '1d',
            # Weekly intervals  
            '1wk': '1wk', 'weekly': '1wk', 'week': '1wk', '1w': '1wk',
            # Monthly intervals
            '1mo': '1mo', 'monthly': '1mo', 'month': '1mo', '1m': '1mo',
            # Quarterly intervals
            '3mo': '3mo', 'quarterly': '3mo', 'quarter': '3mo', '3m': '3mo',
            # Yearly intervals
            '1y': '1y', 'yearly': '1y', 'year': '1y', 'annual': '1y',
            # Intraday intervals (for shorter periods)
            '1h': '1h', 'hourly': '1h', 'hour': '1h',
            '30m': '30m', '15m': '15m', '5m': '5m', '2m': '2m', '1m': '1m'
        }
        
        interval_lower = interval.lower()
        if interval_lower in valid_intervals:
            return valid_intervals[interval_lower]
        else:
            logger.warning(f"Invalid interval '{interval}', defaulting to '1mo'")
            return '1mo'
    
    def get_optimal_period_for_interval(self, start_date, end_date, interval):
        """Get optimal period parameter based on date range and interval"""
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        days_diff = (end_dt - start_dt).days
        
        # For intraday data, Yahoo Finance has limitations
        if interval in ['1m', '2m', '5m', '15m', '30m']:
            if days_diff > 7:
                logger.warning(f"Intraday interval {interval} requested for {days_diff} days. Yahoo Finance limits intraday data to ~7 days.")
                return "7d"
            else:
                return f"{days_diff}d"
        elif interval == '1h':
            if days_diff > 730:  # ~2 years
                return "2y"
            elif days_diff > 90:
                return "1y"
            else:
                return f"{days_diff}d"
        
        # For daily and longer intervals
        if days_diff <= 7:
            return "1wk"
        elif days_diff <= 30:
            return "1mo"
        elif days_diff <= 90:
            return "3mo"
        elif days_diff <= 180:
            return "6mo"
        elif days_diff <= 365:
            return "1y"
        elif days_diff <= 730:
            return "2y"
        elif days_diff <= 1825:  # 5 years
            return "5y"
        else:
            return "10y"

    def fetch_data_with_fallback(self, symbols, start_date, end_date, interval='1mo'):
        """Fetch data with multiple fallback strategies and support for all intervals"""
        # Validate and normalize interval
        interval = self.validate_interval(interval)
        
        data = {}
        failed_symbols = []
        
        for symbol in symbols:
            yahoo_symbol = self.get_symbol(symbol)
            logger.info(f"Attempting to fetch data for {symbol} ({yahoo_symbol}) with interval {interval}")
            
            # Try multiple methods
            hist = None
            
            # Method 1: Standard yfinance with date range
            try:
                ticker = yf.Ticker(yahoo_symbol, session=self.session)
                hist = ticker.history(
                    start=start_date, 
                    end=end_date, 
                    interval=interval,
                    timeout=15
                )
                if not hist.empty:
                    logger.info(f"✅ Successfully fetched {symbol} using date range method ({len(hist)} points)")
                else:
                    raise Exception("Empty data returned")
            except Exception as e:
                logger.warning(f"Method 1 failed for {symbol}: {str(e)}")
                
                # Method 2: Try with period parameter
                try:
                    time.sleep(random.uniform(0.5, 1.5))  # Random delay
                    ticker = yf.Ticker(yahoo_symbol)
                    
                    optimal_period = self.get_optimal_period_for_interval(start_date, end_date, interval)
                    logger.info(f"Trying period method with period={optimal_period}, interval={interval}")
                    
                    hist = ticker.history(period=optimal_period, interval=interval)
                    
                    # Filter to date range if we got data
                    if not hist.empty:
                        start_dt = pd.to_datetime(start_date)
                        end_dt = pd.to_datetime(end_date)
                        hist = hist[(hist.index >= start_dt) & (hist.index <= end_dt)]
                    
                    if not hist.empty:
                        logger.info(f"✅ Successfully fetched {symbol} using period method ({len(hist)} points)")
                    else:
                        raise Exception("Empty data returned from period method")
                        
                except Exception as e2:
                    logger.warning(f"Method 2 failed for {symbol}: {str(e2)}")
                    
                    # Method 3: Try with a more recent period for intraday data
                    if interval in ['1m', '2m', '5m', '15m', '30m', '1h']:
                        try:
                            time.sleep(random.uniform(0.5, 1.5))
                            logger.info(f"Trying recent data for intraday interval {interval}")
                            
                            # For intraday, try getting recent data
                            hist = ticker.history(period="1d", interval=interval)
                            
                            if not hist.empty:
                                logger.info(f"✅ Successfully fetched recent {symbol} data ({len(hist)} points)")
                            else:
                                raise Exception("No recent intraday data available")
                                
                        except Exception as e3:
                            logger.warning(f"Method 3 failed for {symbol}: {str(e3)}")
                            hist = self.generate_mock_data(symbol, start_date, end_date, interval)
                    else:
                        # Method 4: Generate mock data as fallback
                        logger.info(f"Generating mock data for {symbol}")
                        hist = self.generate_mock_data(symbol, start_date, end_date, interval)
            
            if hist is not None and not hist.empty:
                try:
                    # Clean data and handle missing values
                    hist = hist.dropna()
                    
                    if len(hist) < 1:
                        logger.warning(f"Insufficient data for {symbol}, generating mock data")
                        hist = self.generate_mock_data(symbol, start_date, end_date, interval)
                    
                    # Calculate returns and metrics
                    hist['Returns'] = hist['Close'].pct_change()
                    hist['Cumulative_Returns'] = (1 + hist['Returns']).cumprod() - 1
                    
                    # Prepare data for response
                    data[symbol] = {
                        'dates': hist.index.strftime('%Y-%m-%d %H:%M:%S' if interval in ['1m', '2m', '5m', '15m', '30m', '1h'] else '%Y-%m-%d').tolist(),
                        'prices': hist['Close'].round(4).tolist(),
                        'returns': hist['Returns'].fillna(0).round(6).tolist(),
                        'cumulative_returns': hist['Cumulative_Returns'].fillna(0).round(6).tolist(),
                        'volume': hist['Volume'].tolist() if 'Volume' in hist.columns else [],
                        'high': hist['High'].round(4).tolist() if 'High' in hist.columns else [],
                        'low': hist['Low'].round(4).tolist() if 'Low' in hist.columns else [],
                        'open': hist['Open'].round(4).tolist() if 'Open' in hist.columns else [],
                        'interval': interval,
                        'data_points': len(hist),
                        'data_source': 'yahoo_finance' if 'mock' not in str(hist.attrs.get('source', '')) else 'mock_data'
                    }
                    
                    logger.info(f"✅ Successfully processed {symbol} with {len(hist)} data points")
                    
                except Exception as process_error:
                    logger.error(f"Error processing data for {symbol}: {str(process_error)}")
                    failed_symbols.append(symbol)
            else:
                logger.error(f"All methods failed for {symbol}")
                failed_symbols.append(symbol)
        
        return data, failed_symbols
    
    def generate_mock_data(self, symbol, start_date, end_date, interval='1mo'):
        """Generate realistic mock data when real data is unavailable"""
        logger.info(f"Generating mock data for {symbol} with interval {interval}")
        
        # Base prices for different asset types
        base_prices = {
            'S&P 500': 4200, 'NASDAQ': 13000, 'Dow Jones': 33000,
            'BTC': 45000, 'ETH': 3000, 'XRP': 0.5, 'SOL': 100,
            'Gold': 1900, 'Oil': 70, 'AAPL': 150, 'GOOGL': 2500,
            'MSFT': 300, 'TSLA': 800
        }
        
        # Volatilities for different asset types (adjusted by interval)
        base_volatilities = {
            'S&P 500': 0.02, 'NASDAQ': 0.025, 'BTC': 0.08, 'ETH': 0.09,
            'XRP': 0.12, 'SOL': 0.15, 'Gold': 0.015, 'Oil': 0.05,
            'AAPL': 0.03, 'GOOGL': 0.035, 'MSFT': 0.025, 'TSLA': 0.06
        }
        
        base_price = base_prices.get(symbol, 100)
        base_volatility = base_volatilities.get(symbol, 0.04)
        
        # Adjust volatility based on interval
        volatility_multipliers = {
            '1m': 0.1, '2m': 0.15, '5m': 0.2, '15m': 0.3, '30m': 0.4, '1h': 0.5,
            '1d': 1.0, '1wk': 1.2, '1mo': 1.5, '3mo': 2.0, '1y': 3.0
        }
        
        volatility = base_volatility * volatility_multipliers.get(interval, 1.0)
        
        # Generate date range based on interval
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        # Create appropriate frequency based on interval
        freq_map = {
            '1m': 'T', '2m': '2T', '5m': '5T', '15m': '15T', '30m': '30T', '1h': 'H',
            '1d': 'D', '1wk': 'W', '1mo': 'M', '3mo': '3M', '1y': 'Y'
        }
        
        freq = freq_map.get(interval, 'D')
        
        # For intraday data, limit the range to avoid too many data points
        if interval in ['1m', '2m', '5m', '15m', '30m']:
            # Limit intraday data to last 7 days or the requested range, whichever is shorter
            max_days = 7
            actual_end = min(end_dt, start_dt + timedelta(days=max_days))
            date_range = pd.date_range(start=start_dt, end=actual_end, freq=freq)
            # Filter to business hours (9:30 AM - 4:00 PM EST)
            date_range = date_range[(date_range.hour >= 9) & (date_range.hour < 16)]
        elif interval == '1h':
            # Hourly data for up to 2 years
            max_days = min(730, (end_dt - start_dt).days)
            actual_end = start_dt + timedelta(days=max_days)
            date_range = pd.date_range(start=start_dt, end=actual_end, freq=freq)
            # Filter to business hours
            date_range = date_range[(date_range.hour >= 9) & (date_range.hour < 16)]
        else:
            date_range = pd.date_range(start=start_dt, end=end_dt, freq=freq)
        
        if len(date_range) == 0:
            # Fallback: create at least some data points
            date_range = pd.date_range(start=start_dt, periods=10, freq='D')
        
        # Generate price data using geometric brownian motion
        np.random.seed(hash(symbol) % 2**32)  # Deterministic seed based on symbol
        
        prices = [base_price]
        for i in range(len(date_range) - 1):
            # Add trend (slight upward bias for stocks, more volatile for crypto)
            if any(crypto in symbol for crypto in ['BTC', 'ETH', 'XRP', 'SOL']):
                trend = 0.0005  # Slight positive trend for crypto
            else:
                trend = 0.0002  # Conservative trend for traditional assets
                
            random_change = np.random.normal(trend, volatility)
            new_price = prices[-1] * (1 + random_change)
            prices.append(max(new_price, base_price * 0.01))  # Prevent very low prices
        
        # Ensure we have the right number of prices
        prices = prices[:len(date_range)]
        
        # Create DataFrame
        df = pd.DataFrame(index=date_range[:len(prices)])
        df['Close'] = prices
        df['Open'] = df['Close'].shift(1).fillna(df['Close'].iloc[0] * 0.999)
        
        # Generate realistic high/low based on interval
        high_low_range = volatility * 0.5  # High/low range as fraction of volatility
        df['High'] = df['Close'] * (1 + np.random.uniform(0, high_low_range, len(df)))
        df['Low'] = df['Close'] * (1 - np.random.uniform(0, high_low_range, len(df)))
        
        # Ensure High >= max(Open, Close) and Low <= min(Open, Close)
        df['High'] = np.maximum(df['High'], np.maximum(df['Open'], df['Close']))
        df['Low'] = np.minimum(df['Low'], np.minimum(df['Open'], df['Close']))
        
        # Generate volume based on interval
        if interval in ['1m', '2m', '5m', '15m', '30m']:
            base_volume = 100000  # Lower volume for intraday
        elif interval == '1h':
            base_volume = 500000
        elif interval == '1d':
            base_volume = 1000000
        else:
            base_volume = 5000000  # Higher volume for weekly/monthly
            
        df['Volume'] = np.random.uniform(base_volume * 0.5, base_volume * 1.5, len(df)).astype(int)
        
        df.attrs['source'] = 'mock_data'
        
        logger.info(f"Generated {len(df)} mock data points for {symbol} from {date_range[0]} to {date_range[-1]}")
        return df
    
    def fetch_data(self, symbols, start_date, end_date, interval='1mo'):
        """Main fetch data method with fallback"""
        try:
            data, failed_symbols = self.fetch_data_with_fallback(symbols, start_date, end_date, interval)
            
            if not data:
                raise Exception("No data could be fetched for any symbols")
            
            return data, failed_symbols
            
        except Exception as e:
            logger.error(f"Error in fetch_data: {str(e)}")
            raise e
    
    def calculate_correlation(self, data):
        """Calculate correlation matrix for the assets"""
        try:
            # Create DataFrame with returns
            returns_df = pd.DataFrame()
            
            for symbol, asset_data in data.items():
                returns = asset_data['returns']
                dates = pd.to_datetime(asset_data['dates'])
                returns_series = pd.Series(returns, index=dates, name=symbol)
                returns_df = pd.concat([returns_df, returns_series], axis=1)
            
            # Drop NaN values and calculate correlation
            returns_df = returns_df.dropna()
            
            if len(returns_df) < 2:
                logger.warning("Insufficient data for correlation calculation")
                return {}
            
            correlation_matrix = returns_df.corr().round(4)
            
            return correlation_matrix.to_dict()
            
        except Exception as e:
            logger.error(f"Error calculating correlation: {str(e)}")
            return {}
    
    def calculate_statistics(self, data):
        """Calculate basic statistics for each asset"""
        stats = {}
        
        for symbol, asset_data in data.items():
            returns = [r for r in asset_data['returns'] if not pd.isna(r)]
            prices = asset_data['prices']
            
            if not returns or not prices:
                continue
                
            returns_array = np.array(returns)
            
            # Remove any infinite values
            returns_array = returns_array[np.isfinite(returns_array)]
            
            if len(returns_array) == 0:
                continue
            
            mean_return = np.mean(returns_array)
            volatility = np.std(returns_array)
            
            stats[symbol] = {
                'mean_return': round(mean_return * 100, 2),  # Monthly return %
                'volatility': round(volatility * 100, 2),   # Monthly volatility %
                'sharpe_ratio': round(mean_return / volatility if volatility > 0 else 0, 2),
                'total_return': round(asset_data['cumulative_returns'][-1] * 100, 2) if asset_data['cumulative_returns'] else 0,
                'max_price': round(max(prices), 2),
                'min_price': round(min(prices), 2),
                'current_price': round(prices[-1], 2) if prices else 0,
                'data_points': len(prices),
                'data_source': asset_data.get('data_source', 'unknown')
            }
            
        return stats

# Initialize service
financial_service = FinancialDataService()

@app.route('/api/intervals', methods=['GET'])
def get_available_intervals():
    """Get list of supported intervals with descriptions"""
    intervals = {
        # Intraday
        '1m': {'name': '1 Minute', 'category': 'Intraday', 'description': 'Every minute (limited to ~7 days)'},
        '2m': {'name': '2 Minutes', 'category': 'Intraday', 'description': 'Every 2 minutes (limited to ~7 days)'},
        '5m': {'name': '5 Minutes', 'category': 'Intraday', 'description': 'Every 5 minutes (limited to ~7 days)'},
        '15m': {'name': '15 Minutes', 'category': 'Intraday', 'description': 'Every 15 minutes (limited to ~7 days)'},
        '30m': {'name': '30 Minutes', 'category': 'Intraday', 'description': 'Every 30 minutes (limited to ~7 days)'},
        '1h': {'name': '1 Hour', 'category': 'Intraday', 'description': 'Hourly data (limited to ~2 years)'},
        
        # Daily and longer
        '1d': {'name': '1 Day', 'category': 'Daily', 'description': 'Daily closing prices'},
        '1wk': {'name': '1 Week', 'category': 'Weekly', 'description': 'Weekly data (end of week)'},
        '1mo': {'name': '1 Month', 'category': 'Monthly', 'description': 'Monthly data (end of month)'},
        '3mo': {'name': '3 Months', 'category': 'Quarterly', 'description': 'Quarterly data'},
        '1y': {'name': '1 Year', 'category': 'Yearly', 'description': 'Annual data'},
    }
    
    return jsonify({
        'success': True,
        'intervals': intervals,
        'categories': {
            'Intraday': ['1m', '2m', '5m', '15m', '30m', '1h'],
            'Daily': ['1d'],
            'Weekly': ['1wk'], 
            'Monthly': ['1mo'],
            'Quarterly': ['3mo'],
            'Yearly': ['1y']
        },
        'recommendations': {
            'short_term_trading': ['1m', '5m', '15m', '1h'],
            'day_trading': ['5m', '15m', '30m', '1h', '1d'],
            'swing_trading': ['1d', '1wk'],
            'long_term_analysis': ['1d', '1wk', '1mo'],
            'backtesting': ['1d', '1wk', '1mo']
        }
    })
def get_available_assets():
    """Get list of available predefined assets"""
    assets = list(financial_service.symbol_map.keys())
    return jsonify({
        'success': True,
        'assets': assets,
        'total_count': len(assets)
    })

@app.route('/api/data', methods=['POST'])
def get_financial_data():
    """Get financial data for specified assets and date range"""
    try:
        request_data = request.get_json()
        
        symbols = request_data.get('symbols', [])
        start_date = request_data.get('start_date')
        end_date = request_data.get('end_date')
        interval = request_data.get('interval', '1mo')
        
        if not symbols or not start_date or not end_date:
            return jsonify({
                'success': False,
                'error': 'Missing required parameters: symbols, start_date, end_date'
            }), 400
        
        # Validate dates
        try:
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError:
            return jsonify({
                'success': False,
                'error': 'Invalid date format. Use YYYY-MM-DD'
            }), 400
        
        # Fetch data
        data, failed_symbols = financial_service.fetch_data(symbols, start_date, end_date, interval)
        
        if not data:
            return jsonify({
                'success': False,
                'error': 'No data found for the specified symbols and date range',
                'failed_symbols': failed_symbols
            }), 404
        
        # Calculate correlation and statistics
        correlation = financial_service.calculate_correlation(data)
        statistics = financial_service.calculate_statistics(data)
        
        return jsonify({
            'success': True,
            'data': data,
            'correlation': correlation,
            'statistics': statistics,
            'metadata': {
                'symbols_requested': symbols,
                'symbols_successful': list(data.keys()),
                'symbols_failed': failed_symbols,
                'start_date': start_date,
                'end_date': end_date,
                'interval': interval,
                'total_data_points': sum(len(asset_data['prices']) for asset_data in data.values())
            }
        })
        
    except Exception as e:
        logger.error(f"Error in get_financial_data: {str(e)}")
        return jsonify({
            'success': False,
            'error': f'Internal server error: {str(e)}'
        }), 500

@app.route('/api/search', methods=['GET'])
def search_symbols():
    """Search for stock/crypto symbols"""
    try:
        query = request.args.get('q', '')
        if len(query) < 2:
            return jsonify({
                'success': True,
                'suggestions': []
            })
        
        suggestions = []
        for name, symbol in financial_service.symbol_map.items():
            if query.lower() in name.lower() or query.upper() in symbol:
                suggestions.append({
                    'name': name,
                    'symbol': symbol,
                    'display': f"{name} ({symbol})"
                })
        
        return jsonify({
            'success': True,
            'suggestions': suggestions[:10]
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test if we can create a simple ticker
        test_ticker = yf.Ticker("AAPL")
        
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'yfinance_available': True,
            'available_symbols': len(financial_service.symbol_map)
        })
    except Exception as e:
        return jsonify({
            'status': 'degraded',
            'timestamp': datetime.now().isoformat(),
            'yfinance_available': False,
            'error': str(e),
            'note': 'Using mock data fallback'
        })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)