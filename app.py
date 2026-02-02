"""
Momentum Strategy API - Flask backend for Render deployment
Provides endpoints for momentum rankings, market filter, and rebalance recommendations.
"""

import os
import json
import traceback
from datetime import datetime, timedelta
from flask import Flask, jsonify, request
from flask_cors import CORS
import yfinance as yf
import pandas as pd
import numpy as np
import warnings

warnings.filterwarnings('ignore')

app = Flask(__name__)
CORS(app)

# ============================================================
# CONFIGURATION
# ============================================================

# Strategy parameters
NUM_POSITIONS = 25
BUY_THRESHOLD_RANK = 25
SELL_THRESHOLD_RANK = 40
CASH_BUFFER_PCT = 0.03
LOOKBACK_MONTHS = 12
SKIP_RECENT_MONTH = True
VOLATILITY_ADJUST = True
MARKET_MA_MONTHS = 10
DIVIDEND_LOOKAHEAD_DAYS = 15
TRADING_DAYS_PER_MONTH = 21
TRADING_DAYS_PER_YEAR = 252

# S&P 500 tickers (full universe)
SP500_TICKERS = [
    'AAPL', 'ABBV', 'ABT', 'ACN', 'ADBE', 'ADI', 'ADM', 'ADP', 'ADSK', 'AEE',
    'AEP', 'AES', 'AFL', 'AIG', 'AIZ', 'AJG', 'AKAM', 'ALB', 'ALGN', 'ALK',
    'ALL', 'ALLE', 'AMAT', 'AMCR', 'AMD', 'AME', 'AMGN', 'AMP', 'AMT', 'AMZN',
    'ANET', 'ANSS', 'AON', 'AOS', 'APA', 'APD', 'APH', 'APTV', 'ARE', 'ATO',
    'ATVI', 'AVB', 'AVGO', 'AVY', 'AWK', 'AXP', 'AZO', 'BA', 'BAC', 'BAX',
    'BBWI', 'BBY', 'BDX', 'BEN', 'BF.B', 'BIIB', 'BIO', 'BK', 'BKNG', 'BKR',
    'BLK', 'BMY', 'BR', 'BRK.B', 'BRO', 'BSX', 'BWA', 'BXP', 'C', 'CAG',
    'CAH', 'CARR', 'CAT', 'CB', 'CBOE', 'CBRE', 'CCI', 'CCL', 'CDAY', 'CDNS',
    'CDW', 'CE', 'CEG', 'CF', 'CFG', 'CHD', 'CHRW', 'CHTR', 'CI', 'CINF',
    'CL', 'CLX', 'CMA', 'CMCSA', 'CME', 'CMG', 'CMI', 'CMS', 'CNC', 'CNP',
    'COF', 'COO', 'COP', 'COST', 'CPB', 'CPRT', 'CPT', 'CRL', 'CRM', 'CSCO',
    'CSGP', 'CSX', 'CTAS', 'CTLT', 'CTRA', 'CTSH', 'CTVA', 'CVS', 'CVX', 'CZR',
    'D', 'DAL', 'DD', 'DE', 'DECK', 'DFS', 'DG', 'DGX', 'DHI', 'DHR',
    'DIS', 'DISH', 'DLR', 'DLTR', 'DOV', 'DOW', 'DPZ', 'DRI', 'DTE', 'DUK',
    'DVA', 'DVN', 'DXC', 'DXCM', 'EA', 'EBAY', 'ECL', 'ED', 'EFX', 'EIX',
    'EL', 'EMN', 'EMR', 'ENPH', 'EOG', 'EPAM', 'EQIX', 'EQR', 'EQT', 'ES',
    'ESS', 'ETN', 'ETR', 'ETSY', 'EVRG', 'EW', 'EXC', 'EXPD', 'EXPE', 'EXR',
    'F', 'FANG', 'FAST', 'FBHS', 'FCX', 'FDS', 'FDX', 'FE', 'FFIV', 'FIS',
    'FISV', 'FITB', 'FLT', 'FMC', 'FOX', 'FOXA', 'FRC', 'FRT', 'FTNT', 'FTV',
    'GD', 'GE', 'GILD', 'GIS', 'GL', 'GLW', 'GM', 'GNRC', 'GOOG', 'GOOGL',
    'GPC', 'GPN', 'GRMN', 'GS', 'GWW', 'HAL', 'HAS', 'HBAN', 'HCA', 'HD',
    'PEAK', 'HES', 'HIG', 'HII', 'HLT', 'HOLX', 'HON', 'HPE', 'HPQ', 'HRL',
    'HSIC', 'HST', 'HSY', 'HUM', 'HWM', 'IBM', 'ICE', 'IDXX', 'IEX', 'IFF',
    'ILMN', 'INCY', 'INTC', 'INTU', 'INVH', 'IP', 'IPG', 'IQV', 'IR', 'IRM',
    'ISRG', 'IT', 'ITW', 'IVZ', 'J', 'JBHT', 'JCI', 'JKHY', 'JNJ', 'JNPR',
    'JPM', 'K', 'KDP', 'KEY', 'KEYS', 'KHC', 'KIM', 'KLAC', 'KMB', 'KMI',
    'KMX', 'KO', 'KR', 'L', 'LDOS', 'LEN', 'LH', 'LHX', 'LIN', 'LKQ',
    'LLY', 'LMT', 'LNC', 'LNT', 'LOW', 'LRCX', 'LUMN', 'LUV', 'LVS', 'LW',
    'LYB', 'LYV', 'MA', 'MAA', 'MAR', 'MAS', 'MCD', 'MCHP', 'MCK', 'MCO',
    'MDLZ', 'MDT', 'MET', 'META', 'MGM', 'MHK', 'MKC', 'MKTX', 'MLM', 'MMC',
    'MMM', 'MNST', 'MO', 'MOH', 'MOS', 'MPC', 'MPWR', 'MRK', 'MRNA', 'MRO',
    'MS', 'MSCI', 'MSFT', 'MSI', 'MTB', 'MTCH', 'MTD', 'MU', 'NCLH', 'NDAQ',
    'NDSN', 'NEE', 'NEM', 'NFLX', 'NI', 'NKE', 'NOC', 'NOW', 'NRG', 'NSC',
    'NTAP', 'NTRS', 'NUE', 'NVDA', 'NVR', 'NWL', 'NWS', 'NWSA', 'NXPI', 'O',
    'ODFL', 'OGN', 'OKE', 'OMC', 'ON', 'ORCL', 'ORLY', 'OTIS', 'OXY', 'PARA',
    'PAYC', 'PAYX', 'PCAR', 'PCG', 'PEAK', 'PEG', 'PEP', 'PFE', 'PFG', 'PG',
    'PGR', 'PH', 'PHM', 'PKG', 'PKI', 'PLD', 'PLTR', 'PM', 'PNC', 'PNR',
    'PNW', 'POOL', 'PPG', 'PPL', 'PRU', 'PSA', 'PSX', 'PTC', 'PVH', 'PWR',
    'PXD', 'PYPL', 'QCOM', 'QRVO', 'RCL', 'RE', 'REG', 'REGN', 'RF', 'RHI',
    'RJF', 'RL', 'RMD', 'ROK', 'ROL', 'ROP', 'ROST', 'RSG', 'RTX', 'RVTY',
    'SBAC', 'SBNY', 'SBUX', 'SCHW', 'SEE', 'SHW', 'SIVB', 'SJM', 'SLB', 'SNA',
    'SNPS', 'SO', 'SPG', 'SPGI', 'SRE', 'STE', 'STT', 'STX', 'STZ', 'SWK',
    'SWKS', 'SYF', 'SYK', 'SYY', 'T', 'TAP', 'TDG', 'TDY', 'TECH', 'TEL',
    'TER', 'TFC', 'TFX', 'TGT', 'TJX', 'TMO', 'TMUS', 'TPR', 'TRGP', 'TRMB',
    'TROW', 'TRV', 'TSCO', 'TSLA', 'TSN', 'TT', 'TTWO', 'TXN', 'TXT', 'TYL',
    'UAL', 'UDR', 'UHS', 'ULTA', 'UNH', 'UNP', 'UPS', 'URI', 'USB', 'V',
    'VFC', 'VICI', 'VLO', 'VMC', 'VNO', 'VRSK', 'VRSN', 'VRTX', 'VST', 'VTR',
    'VTRS', 'VZ', 'WAB', 'WAT', 'WBA', 'WBD', 'WDC', 'WEC', 'WELL', 'WFC',
    'WHR', 'WM', 'WMB', 'WMT', 'WRB', 'WRK', 'WST', 'WTW', 'WY', 'WYNN',
    'XEL', 'XOM', 'XRAY', 'XYL', 'YUM', 'ZBH', 'ZBRA', 'ZION', 'ZTS',
    'AXON', 'APP', 'CRWD', 'PANW', 'FICO', 'UBER', 'BLDR',
]

# Remove duplicates
SP500_TICKERS = list(dict.fromkeys(SP500_TICKERS))


# ============================================================
# DATA FETCHING
# ============================================================

def fetch_price_history(tickers, months=14):
    """Fetch adjusted close prices for all tickers."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 31)
    
    data = yf.download(
        tickers,
        start=start_date,
        end=end_date,
        auto_adjust=True,
        progress=False
    )
    
    if len(tickers) == 1:
        prices = data['Close'].to_frame(name=tickers[0])
    else:
        prices = data['Close']
    
    min_days = months * 18  # Slightly relaxed minimum
    valid_tickers = prices.columns[prices.count() >= min_days]
    prices = prices[valid_tickers]
    
    return prices


def fetch_market_data(ticker="SPY", months=14):
    """Fetch market index data for time-series filter."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 31)
    
    data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True, progress=False)
    return data['Close']


def fetch_dividend_calendar(tickers, days_ahead=15):
    """Fetch upcoming ex-dividend dates."""
    dividends = []
    today = datetime.now().date()
    cutoff = today + timedelta(days=days_ahead)
    
    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            cal = stock.calendar
            if cal is not None and not cal.empty:
                if 'Ex-Dividend Date' in cal.index:
                    ex_date = cal.loc['Ex-Dividend Date']
                    if isinstance(ex_date, pd.Timestamp):
                        ex_date = ex_date.date()
                    if today <= ex_date <= cutoff:
                        div_hist = stock.dividends
                        last_div = div_hist.iloc[-1] if len(div_hist) > 0 else 0
                        dividends.append({
                            'ticker': ticker,
                            'exDate': ex_date.isoformat(),
                            'dividend': round(float(last_div), 4)
                        })
        except:
            continue
    
    return sorted(dividends, key=lambda x: x['exDate'])


def fetch_current_prices(tickers):
    """Fetch current prices for a list of tickers."""
    prices = {}
    try:
        data = yf.download(tickers, period='5d', progress=False)
        if len(tickers) == 1:
            prices[tickers[0]] = round(float(data['Close'].iloc[-1]), 2)
        else:
            for ticker in tickers:
                try:
                    val = data['Close'][ticker].dropna().iloc[-1]
                    prices[ticker] = round(float(val), 2)
                except:
                    continue
    except:
        pass
    return prices


def get_ticker_info_batch(tickers):
    """Get basic info for a batch of tickers."""
    info = {}
    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            i = stock.info
            info[ticker] = {
                'name': i.get('shortName', ticker),
                'sector': i.get('sector', 'Unknown')
            }
        except:
            info[ticker] = {'name': ticker, 'sector': 'Unknown'}
    return info


# ============================================================
# SIGNAL CALCULATION
# ============================================================

def calculate_momentum_scores(prices):
    """Calculate volatility-adjusted momentum scores."""
    lookback_days = LOOKBACK_MONTHS * TRADING_DAYS_PER_MONTH
    skip_days = TRADING_DAYS_PER_MONTH if SKIP_RECENT_MONTH else 0
    
    if SKIP_RECENT_MONTH and len(prices) > skip_days:
        end_prices = prices.iloc[-skip_days]
    else:
        end_prices = prices.iloc[-1]
    
    start_idx = -skip_days - lookback_days if SKIP_RECENT_MONTH else -lookback_days
    if abs(start_idx) > len(prices):
        start_idx = 0
    start_prices = prices.iloc[start_idx]
    
    returns = (end_prices / start_prices) - 1
    
    if VOLATILITY_ADJUST:
        if SKIP_RECENT_MONTH:
            vol_prices = prices.iloc[start_idx:-skip_days]
        else:
            vol_prices = prices.iloc[start_idx:]
        
        daily_returns = vol_prices.pct_change().dropna()
        volatility = daily_returns.std() * np.sqrt(TRADING_DAYS_PER_YEAR)
        volatility = volatility.replace(0, np.nan)
        momentum_scores = returns / volatility
    else:
        momentum_scores = returns
    
    results = pd.DataFrame({
        'ticker': momentum_scores.index,
        'momentum_score': momentum_scores.values,
        'raw_return': returns.values
    })
    
    results = results.dropna(subset=['momentum_score'])
    results['rank'] = results['momentum_score'].rank(ascending=False).astype(int)
    results = results.sort_values('rank')
    
    return results


def check_market_filter(market_prices):
    """Check if market is above its moving average."""
    ma_days = MARKET_MA_MONTHS * TRADING_DAYS_PER_MONTH
    
    if len(market_prices) < ma_days:
        return True, float(market_prices.iloc[-1]), float(market_prices.iloc[-1])
    
    current_price = float(market_prices.iloc[-1])
    moving_average = float(market_prices.iloc[-ma_days:].mean())
    
    return current_price >= moving_average, current_price, moving_average


# ============================================================
# TRADE GENERATION
# ============================================================

def generate_trades(holdings, rankings, current_prices, portfolio_value):
    """Generate buy/sell/hold recommendations."""
    sells = []
    buys = []
    holds = []
    
    rank_lookup = dict(zip(rankings['ticker'], rankings['rank']))
    score_lookup = dict(zip(rankings['ticker'], rankings['momentum_score']))
    return_lookup = dict(zip(rankings['ticker'], rankings['raw_return']))
    current_tickers = set(h['ticker'] for h in holdings)
    
    # Check existing holdings
    for h in holdings:
        ticker = h['ticker']
        shares = h['shares']
        avg_cost = h.get('avgCost', 0)
        
        if ticker not in rank_lookup:
            sells.append({
                'ticker': ticker,
                'shares': shares,
                'avgCost': avg_cost,
                'price': current_prices.get(ticker, avg_cost),
                'reason': 'Dropped from universe',
                'rank': None
            })
        elif rank_lookup[ticker] > SELL_THRESHOLD_RANK:
            sells.append({
                'ticker': ticker,
                'shares': shares,
                'avgCost': avg_cost,
                'price': current_prices.get(ticker, avg_cost),
                'reason': f'Rank dropped to {rank_lookup[ticker]}',
                'rank': int(rank_lookup[ticker])
            })
        else:
            holds.append({
                'ticker': ticker,
                'shares': shares,
                'avgCost': avg_cost,
                'price': current_prices.get(ticker, avg_cost),
                'rank': int(rank_lookup[ticker]),
                'momentum': round(float(score_lookup.get(ticker, 0)), 4),
                'return': round(float(return_lookup.get(ticker, 0)) * 100, 2)
            })
    
    # Calculate new positions
    positions_to_add = max(0, NUM_POSITIONS - len(holds))
    
    if positions_to_add > 0:
        hold_value = sum(h['shares'] * h['price'] for h in holds)
        available = (portfolio_value - hold_value) * (1 - CASH_BUFFER_PCT)
        target_per_position = available / positions_to_add if positions_to_add > 0 else 0
        
        for _, row in rankings.iterrows():
            if len(buys) >= positions_to_add:
                break
            
            ticker = row['ticker']
            rank = int(row['rank'])
            
            if ticker in current_tickers or rank > BUY_THRESHOLD_RANK:
                continue
            if ticker not in current_prices or current_prices[ticker] <= 0:
                continue
            
            price = current_prices[ticker]
            shares = int(target_per_position / price)
            
            if shares > 0:
                buys.append({
                    'ticker': ticker,
                    'shares': shares,
                    'price': price,
                    'rank': rank,
                    'targetValue': round(target_per_position, 2),
                    'momentum': round(float(row['momentum_score']), 4),
                    'return': round(float(row['raw_return']) * 100, 2)
                })
    
    return sells, buys, holds


# ============================================================
# API ENDPOINTS
# ============================================================

@app.route('/')
def health():
    return jsonify({
        'status': 'ok',
        'service': 'momentum-api',
        'timestamp': datetime.now().isoformat()
    })


@app.route('/api/rebalance', methods=['POST'])
def rebalance():
    """
    Main rebalance endpoint.
    
    Request body:
    {
        "portfolioValue": 150000,
        "holdings": [{"ticker": "NVDA", "shares": 15, "avgCost": 450}]
    }
    """
    try:
        data = request.get_json()
        portfolio_value = data.get('portfolioValue', 150000)
        holdings = data.get('holdings', [])
        
        # Step 1: Fetch price history
        prices = fetch_price_history(SP500_TICKERS)
        valid_tickers = list(prices.columns)
        
        # Step 2: Calculate momentum rankings
        rankings = calculate_momentum_scores(prices)
        
        # Step 3: Check market filter
        market_prices = fetch_market_data()
        filter_passed, spy_current, spy_ma = check_market_filter(market_prices)
        
        # Step 4: Get current prices for all relevant tickers
        all_tickers = list(set(
            valid_tickers +
            [h['ticker'] for h in holdings]
        ))
        current_prices = fetch_current_prices(all_tickers)
        
        # Step 5: Generate trades
        if filter_passed:
            sells, buys, holds = generate_trades(
                holdings, rankings, current_prices, portfolio_value
            )
        else:
            # Market filter failed - sell everything
            sells = [{
                'ticker': h['ticker'],
                'shares': h['shares'],
                'avgCost': h.get('avgCost', 0),
                'price': current_prices.get(h['ticker'], h.get('avgCost', 0)),
                'reason': 'Market filter: SELL ALL',
                'rank': None
            } for h in holdings]
            buys = []
            holds = []
        
        # Step 6: Fetch dividend calendar for relevant tickers
        relevant_tickers = list(set(
            [s['ticker'] for s in sells] +
            [b['ticker'] for b in buys] +
            [h['ticker'] for h in holds]
        ))
        dividends = fetch_dividend_calendar(relevant_tickers)
        
        # Step 7: Get ticker info for top stocks
        top_tickers = list(rankings.head(40)['ticker'])
        ticker_info = get_ticker_info_batch(top_tickers[:30])  # Limit to avoid slow requests
        
        # Build rankings response
        rankings_list = []
        for _, row in rankings.iterrows():
            ticker = row['ticker']
            info = ticker_info.get(ticker, {'name': ticker, 'sector': 'Unknown'})
            rankings_list.append({
                'ticker': ticker,
                'rank': int(row['rank']),
                'momentum': round(float(row['momentum_score']), 4),
                'return': round(float(row['raw_return']) * 100, 2),
                'price': current_prices.get(ticker, 0),
                'name': info['name'],
                'sector': info['sector']
            })
        
        # Add names/sectors to trades
        for trade_list in [sells, buys, holds]:
            for t in trade_list:
                info = ticker_info.get(t['ticker'], {'name': t['ticker'], 'sector': 'Unknown'})
                t['name'] = info['name']
                t['sector'] = info['sector']
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'marketFilter': {
                'passed': filter_passed,
                'current': round(spy_current, 2),
                'ma': round(spy_ma, 2)
            },
            'trades': {
                'sells': sells,
                'buys': buys,
                'holds': holds
            },
            'rankings': rankings_list,
            'dividends': dividends,
            'meta': {
                'tickersAnalysed': len(valid_tickers),
                'totalRanked': len(rankings),
                'portfolioValue': portfolio_value
            }
        })
    
    except Exception as e:
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'traceback': traceback.format_exc()
        }), 500


@app.route('/api/rankings', methods=['GET'])
def get_rankings():
    """Get current momentum rankings without trade generation."""
    try:
        prices = fetch_price_history(SP500_TICKERS)
        rankings = calculate_momentum_scores(prices)
        current_prices = fetch_current_prices(list(rankings.head(50)['ticker']))
        
        rankings_list = []
        for _, row in rankings.iterrows():
            ticker = row['ticker']
            rankings_list.append({
                'ticker': ticker,
                'rank': int(row['rank']),
                'momentum': round(float(row['momentum_score']), 4),
                'return': round(float(row['raw_return']) * 100, 2),
                'price': current_prices.get(ticker, 0)
            })
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'rankings': rankings_list
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/market-filter', methods=['GET'])
def get_market_filter():
    """Quick check of market filter status."""
    try:
        market_prices = fetch_market_data()
        passed, current, ma = check_market_filter(market_prices)
        
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'passed': passed,
            'current': round(current, 2),
            'ma': round(ma, 2)
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
