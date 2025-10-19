# Financial Comparison Dashboard - Setup Guide

This is a full-stack financial comparison application that allows users to compare traditional markets (S&P 500, NASDAQ) with cryptocurrencies (BTC, ETH, XRP, SOL) and other assets with interactive charts and correlation analysis.

## Project Structure

```
financial-dashboard/
├── backend/
│   ├── app.py              # Flask API server
│   ├── requirements.txt    # Python dependencies
│   └── README.md          # Backend setup instructions
├── frontend/
│   ├── src/
│   │   ├── App.js         # React dashboard component
│   │   ├── index.js       # Entry point
│   │   └── index.css      # Styles
│   ├── package.json       # Node dependencies
│   └── public/
└── README.md              # This file
```

## Backend Setup (Flask API)

### 1. Create Backend Directory and Files

```bash
mkdir financial-dashboard
cd financial-dashboard
mkdir backend
cd backend
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

Create `requirements.txt`:

```txt
Flask==2.3.3
Flask-CORS==4.0.0
yfinance==0.2.18
pandas==2.0.3
numpy==1.24.3
scipy==1.11.1
requests==2.31.0
python-dateutil==2.8.2
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 4. Run Backend Server

```bash
python app.py
```

The API will be available at `http://localhost:5000`

### API Endpoints

- `GET /api/assets` - Get list of available predefined assets
- `POST /api/data` - Get financial data for specified assets and date range
- `GET /api/search?q=<query>` - Search for symbols
- `GET /health` - Health check

### Example API Usage

```bash
# Get available assets
curl http://localhost:5000/api/assets

# Get financial data
curl -X POST http://localhost:5000/api/data \
  -H "Content-Type: application/json" \
  -d '{
    "symbols": ["S&P 500", "BTC", "ETH"],
    "start_date": "2023-01-01",
    "end_date": "2024-12-31",
    "interval": "1mo"
  }'
```

## Frontend Setup (React)

### 1. Create React Application

```bash
cd ..  # Back to root directory
npx create-react-app frontend
cd frontend
```

### 2. Install Additional Dependencies

```bash
npm install recharts lucide-react tailwindcss
```

### 3. Setup Tailwind CSS

```bash
npx tailwindcss init -p
```

Update `tailwind.config.js`:

```javascript
/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {},
  },
  plugins: [],
};
```

Update `src/index.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Roboto",
    "Oxygen", "Ubuntu", "Cantarell", "Fira Sans", "Droid Sans",
    "Helvetica Neue", sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
```

### 4. Replace App.js

Replace the contents of `src/App.js` with the React component code provided.

### 5. Update API Service

To connect to your real backend, replace the `mockApiService` in the React component with:

```javascript
const apiService = {
  async getAvailableAssets() {
    const response = await fetch("http://localhost:5000/api/assets");
    return await response.json();
  },

  async getFinancialData(symbols, startDate, endDate, interval = "1mo") {
    const response = await fetch("http://localhost:5000/api/data", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        symbols,
        start_date: startDate,
        end_date: endDate,
        interval,
      }),
    });
    return await response.json();
  },

  async searchSymbols(query) {
    const response = await fetch(
      `http://localhost:5000/api/search?q=${encodeURIComponent(query)}`
    );
    return await response.json();
  },
};
```

### 6. Run Frontend

```bash
npm start
```

The application will be available at `http://localhost:3000`

## Features

### ✅ Implemented Features

1. **Multi-Asset Comparison**

   - Compare S&P 500, NASDAQ, BTC, ETH, XRP, SOL, Gold, Oil, and custom stocks
   - Dynamic asset selection with search functionality
   - Remove/add assets on the fly

2. **Interactive Charts**

   - Price charts with time series data
   - Monthly returns visualization
   - Cumulative returns tracking
   - Responsive design with hover interactions

3. **Statistical Analysis**

   - Asset statistics table showing current price, total return, volatility
   - Color-coded performance indicators

4. **Correlation Matrix**

   - Visual correlation matrix between selected assets
   - Color-coded correlations (green=positive, red=negative)
   - Hover tooltips with exact correlation values

5. **Date Range Selection**

   - Custom date range picker
   - Monthly interval data fetching

6. **Modern UI/UX**
   - Dark theme with glassmorphism effects
   - Responsive design for all screen sizes
   - Loading states and error handling

### 🔄 Backend Data Sources

The backend uses **yfinance** library to fetch real-time data from Yahoo Finance:

- **Traditional Markets**: ^GSPC (S&P 500), ^IXIC (NASDAQ), ^DJI (Dow Jones)
- **Cryptocurrencies**: BTC-USD, ETH-USD, XRP-USD, SOL-USD
- **Commodities**: GC=F (Gold), SI=F (Silver), CL=F (Oil)
- **Stocks**: Any valid Yahoo Finance symbol (AAPL, GOOGL, TSLA, etc.)

### 🚀 Advanced Features

1. **Symbol Search**: Search and add any tradeable symbol
2. **Multiple Time Intervals**: Support for daily, weekly, monthly data
3. **Correlation Analysis**: Statistical correlation calculations
4. **Performance Metrics**: Volatility, Sharpe ratio, drawdowns
5. **Export Functionality**: Export data and charts (can be added)

## Deployment

### Backend Deployment (Heroku/Railway)

1. Create `Procfile`:

```
web: python app.py
```

2. Update app.py for production:

```python
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
```

### Frontend Deployment (Vercel/Netlify)

1. Build the React app:

```bash
npm run build
```

2. Update API endpoints to use production backend URL

## Customization

### Adding New Data Sources

1. **Crypto APIs**: Integrate CoinGecko or CoinMarketCap APIs
2. **Forex Data**: Add currency pairs (EUR/USD, GBP/USD)
3. **Economic Indicators**: GDP, inflation, interest rates
4. **Alternative Data**: Social sentiment, options flow

### UI Enhancements

1. **Advanced Charts**: Candlestick charts, technical indicators
2. **Portfolio Tracking**: Save favorite combinations
3. **Alerts**: Price/correlation change notifications
4. **Mobile App**: React Native version

## Troubleshooting

### Common Issues

1. **CORS Errors**: Ensure Flask-CORS is properly configured
2. **yfinance Issues**: Some symbols might not be available
3. **Rate Limiting**: Yahoo Finance has rate limits for requests
4. **Date Formats**: Ensure dates are in YYYY-MM-DD format

### Performance Optimization

1. **Caching**: Add Redis for API response caching
2. **Database**: Store historical data in PostgreSQL
3. **CDN**: Use CDN for static assets
4. **Compression**: Enable gzip compression

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.
