# Momentum API - Render Backend

Flask API that calculates momentum rankings using the full S&P 500 universe with Yahoo Finance data.

## Deployment to Render

### 1. Push to GitHub
```bash
cd backend
git init
git add .
git commit -m "Momentum API"
git remote add origin https://github.com/YOUR_USERNAME/momentum-api.git
git push -u origin main
```

### 2. Create Render Web Service
1. Go to [render.com](https://render.com) → New → Web Service
2. Connect your GitHub repo
3. Settings:
   - **Name**: momentum-api
   - **Runtime**: Python
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 300 --workers 1`
   - **Plan**: Free (spins down after inactivity - fine for monthly use)
4. Deploy

### 3. Note Your URL
After deploy, your API will be at: `https://momentum-api-xxxx.onrender.com`

Update this URL in the frontend config.

## API Endpoints

### `POST /api/rebalance`
Main endpoint. Sends holdings, gets back complete rebalance recommendations.

**Request:**
```json
{
  "portfolioValue": 150000,
  "holdings": [
    {"ticker": "NVDA", "shares": 15, "avgCost": 450},
    {"ticker": "META", "shares": 20, "avgCost": 350}
  ]
}
```

**Response:**
```json
{
  "timestamp": "2026-01-31T10:00:00",
  "marketFilter": {"passed": true, "current": 5842.50, "ma": 5617.00},
  "trades": {
    "sells": [...],
    "buys": [...],
    "holds": [...]
  },
  "rankings": [...],
  "dividends": [...],
  "meta": {"tickersAnalysed": 490, "totalRanked": 485}
}
```

### `GET /api/rankings`
Quick momentum rankings (no trade generation).

### `GET /api/market-filter`
Quick market filter check.

## Important Notes

- **Timeout**: The full rebalance takes 60-120 seconds (fetching 500+ tickers). Render free tier has a 30-second timeout by default. The gunicorn config sets `--timeout 300` to handle this.
- **Cold start**: Free tier spins down after 15 minutes of inactivity. First request after idle takes ~30 seconds to boot.
- **Rate limits**: Yahoo Finance may throttle if hit too frequently. This is designed for monthly use.
