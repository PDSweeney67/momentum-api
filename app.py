"""
Momentum Strategy API - Flask backend for Render deployment
Memory-optimised for Render free tier (512MB RAM).
Batches Yahoo Finance downloads and skips expensive ticker info calls.
"""

import os
import gc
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

SP500_TICKERS = [
    'AAPL','ABBV','ABT','ACN','ADBE','ADI','ADM','ADP','ADSK','AEE',
    'AEP','AES','AFL','AIG','AIZ','AJG','AKAM','ALB','ALGN','ALK',
    'ALL','ALLE','AMAT','AMCR','AMD','AME','AMGN','AMP','AMT','AMZN',
    'ANET','ANSS','AON','AOS','APA','APD','APH','APTV','ARE','ATO',
    'AVB','AVGO','AVY','AWK','AXP','AZO','BA','BAC','BAX',
    'BBY','BDX','BEN','BF-B','BIIB','BIO','BK','BKNG','BKR',
    'BLK','BMY','BR','BRK-B','BRO','BSX','BWA','BXP','C','CAG',
    'CAH','CARR','CAT','CB','CBOE','CBRE','CCI','CCL','CDNS',
    'CDW','CE','CEG','CF','CFG','CHD','CHRW','CHTR','CI','CINF',
    'CL','CLX','CMA','CMCSA','CME','CMG','CMI','CMS','CNC','CNP',
    'COF','COP','COST','CPB','CPRT','CPT','CRL','CRM','CSCO',
    'CSGP','CSX','CTAS','CTRA','CTSH','CTVA','CVS','CVX','CZR',
    'D','DAL','DD','DE','DECK','DFS','DG','DGX','DHI','DHR',
    'DIS','DLR','DLTR','DOV','DOW','DPZ','DRI','DTE','DUK',
    'DVA','DVN','DXCM','EA','EBAY','ECL','ED','EFX','EIX',
    'EL','EMN','EMR','ENPH','EOG','EPAM','EQIX','EQR','EQT','ES',
    'ESS','ETN','ETR','EVRG','EW','EXC','EXPD','EXPE','EXR',
    'F','FANG','FAST','FBHS','FCX','FDS','FDX','FE','FFIV','FIS',
    'FISV','FITB','FMC','FOX','FOXA','FRT','FTNT','FTV',
    'GD','GE','GILD','GIS','GL','GLW','GM','GNRC','GOOG','GOOGL',
    'GPC','GPN','GRMN','GS','GWW','HAL','HAS','HBAN','HCA','HD',
    'HES','HIG','HII','HLT','HOLX','HON','HPE','HPQ','HRL',
    'HSIC','HST','HSY','HUM','HWM','IBM','ICE','IDXX','IEX','IFF',
    'ILMN','INCY','INTC','INTU','INVH','IP','IPG','IQV','IR','IRM',
    'ISRG','IT','ITW','IVZ','J','JBHT','JCI','JKHY','JNJ','JNPR',
    'JPM','K','KDP','KEY','KEYS','KHC','KIM','KLAC','KMB','KMI',
    'KMX','KO','KR','L','LDOS','LEN','LH','LHX','LIN','LKQ',
    'LLY','LMT','LNT','LOW','LRCX','LUV','LVS','LW',
    'LYB','LYV','MA','MAA','MAR','MAS','MCD','MCHP','MCK','MCO',
    'MDLZ','MDT','MET','META','MGM','MHK','MKC','MKTX','MLM','MMC',
    'MMM','MNST','MO','MOH','MOS','MPC','MPWR','MRK','MRNA','MRO',
    'MS','MSCI','MSFT','MSI','MTB','MTCH','MTD','MU','NCLH','NDAQ',
    'NDSN','NEE','NEM','NFLX','NI','NKE','NOC','NOW','NRG','NSC',
    'NTAP','NTRS','NUE','NVDA','NVR','NWL','NWS','NWSA','NXPI','O',
    'ODFL','OGN','OKE','OMC','ON','ORCL','ORLY','OTIS','OXY','PARA',
    'PAYC','PAYX','PCAR','PCG','PEG','PEP','PFE','PFG','PG',
    'PGR','PH','PHM','PKG','PLD','PLTR','PM','PNC','PNR',
    'PNW','POOL','PPG','PPL','PRU','PSA','PSX','PTC','PVH','PWR',
    'PYPL','QCOM','QRVO','RCL','RE','REG','REGN','RF','RHI',
    'RJF','RL','RMD','ROK','ROL','ROP','ROST','RSG','RTX','RVTY',
    'SBAC','SBUX','SCHW','SEE','SHW','SJM','SLB','SNA',
    'SNPS','SO','SPG','SPGI','SRE','STE','STT','STX','STZ','SWK',
    'SWKS','SYF','SYK','SYY','T','TAP','TDG','TDY','TECH','TEL',
    'TER','TFC','TFX','TGT','TJX','TMO','TMUS','TPR','TRGP','TRMB',
    'TROW','TRV','TSCO','TSLA','TSN','TT','TTWO','TXN','TXT','TYL',
    'UAL','UDR','UHS','ULTA','UNH','UNP','UPS','URI','USB','V',
    'VFC','VICI','VLO','VMC','VNO','VRSK','VRSN','VRTX','VST','VTR',
    'VTRS','VZ','WAB','WAT','WBA','WBD','WDC','WEC','WELL','WFC',
    'WHR','WM','WMB','WMT','WRB','WRK','WST','WTW','WY','WYNN',
    'XEL','XOM','XRAY','XYL','YUM','ZBH','ZBRA','ZION','ZTS',
    'AXON','APP','CRWD','PANW','FICO','UBER','BLDR',
]
SP500_TICKERS = list(dict.fromkeys(SP500_TICKERS))

BATCH_SIZE = 50


# ============================================================
# DATA FETCHING - BATCHED FOR LOW MEMORY
# ============================================================

def fetch_price_history_batched(tickers, months=14):
    """Fetch adjusted close prices in small batches to stay within 512MB."""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 31)
    all_prices = []

    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i:i + BATCH_SIZE]
        batch_num = i // BATCH_SIZE + 1
        total_batches = (len(tickers) + BATCH_SIZE - 1) // BATCH_SIZE
        print(f"  Batch {batch_num}/{total_batches}: {len(batch)} tickers")

        try:
            data = yf.download(
                batch, start=start_date, end=end_date,
                auto_adjust=True, progress=False, threads=True
            )
            if data.empty:
                continue

            if len(batch) == 1:
                prices = data['Close'].to_frame(name=batch[0])
            else:
                prices = data['Close']

            all_prices.append(prices)
        except Exception as e:
            print(f"  Batch error: {e}")
            continue

        del data
        gc.collect()

    if not all_prices:
        return pd.DataFrame()

    combined = pd.concat(all_prices, axis=1)
    del all_prices
    gc.collect()

    min_days = months * 18
    valid_cols = combined.columns[combined.count() >= min_days]
    combined = combined[valid_cols]
    print(f"  Valid data for {len(valid_cols)} tickers")
    return combined


def fetch_market_data(ticker="SPY", months=14):
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 31)
    data = yf.download(ticker, start=start_date, end=end_date, auto_adjust=True, progress=False)
    return data['Close']


def fetch_current_prices_batched(tickers):
    """Fetch current prices in batches."""
    prices = {}
    for i in range(0, len(tickers), BATCH_SIZE):
        batch = tickers[i:i + BATCH_SIZE]
        try:
            data = yf.download(batch, period='5d', progress=False, threads=True)
            if data.empty:
                continue
            if len(batch) == 1:
                prices[batch[0]] = round(float(data['Close'].dropna().iloc[-1]), 2)
            else:
                for t in batch:
                    try:
                        prices[t] = round(float(data['Close'][t].dropna().iloc[-1]), 2)
                    except:
                        continue
            del data
            gc.collect()
        except:
            continue
    return prices


def fetch_dividend_calendar(tickers, days_ahead=15):
    """Fetch upcoming ex-dividend dates for trade-relevant tickers only."""
    dividends = []
    today = datetime.now().date()
    cutoff = today + timedelta(days=days_ahead)

    for ticker in tickers:
        try:
            stock = yf.Ticker(ticker)
            cal = stock.calendar
            if cal is None:
                continue

            ex_date = None
            if isinstance(cal, dict):
                ex_date = cal.get('Ex-Dividend Date')
            elif isinstance(cal, pd.DataFrame) and 'Ex-Dividend Date' in cal.index:
                ex_date = cal.loc['Ex-Dividend Date']
                if isinstance(ex_date, pd.Series):
                    ex_date = ex_date.iloc[0]

            if ex_date is None:
                continue
            if isinstance(ex_date, pd.Timestamp):
                ex_date = ex_date.date()

            if today <= ex_date <= cutoff:
                div_hist = stock.dividends
                last_div = float(div_hist.iloc[-1]) if len(div_hist) > 0 else 0
                dividends.append({
                    'ticker': ticker,
                    'exDate': ex_date.isoformat(),
                    'dividend': round(last_div, 4)
                })
        except:
            continue

    return sorted(dividends, key=lambda x: x['exDate'])


# ============================================================
# SIGNAL CALCULATION
# ============================================================

def calculate_momentum_scores(prices):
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
        vol_prices = prices.iloc[start_idx:-skip_days] if (SKIP_RECENT_MONTH and skip_days > 0) else prices.iloc[start_idx:]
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
    sells, buys, holds = [], [], []
    rank_lookup = dict(zip(rankings['ticker'], rankings['rank']))
    score_lookup = dict(zip(rankings['ticker'], rankings['momentum_score']))
    return_lookup = dict(zip(rankings['ticker'], rankings['raw_return']))
    current_tickers = set(h['ticker'] for h in holdings)

    for h in holdings:
        ticker, shares = h['ticker'], h['shares']
        avg_cost = h.get('avgCost', 0)
        price = current_prices.get(ticker, avg_cost)

        if ticker not in rank_lookup:
            sells.append({'ticker': ticker, 'shares': shares, 'avgCost': avg_cost,
                          'price': price, 'reason': 'Dropped from universe', 'rank': None})
        elif rank_lookup[ticker] > SELL_THRESHOLD_RANK:
            rank = int(rank_lookup[ticker])
            sells.append({'ticker': ticker, 'shares': shares, 'avgCost': avg_cost,
                          'price': price, 'reason': f'Rank dropped to {rank}', 'rank': rank})
        else:
            holds.append({'ticker': ticker, 'shares': shares, 'avgCost': avg_cost,
                          'price': price, 'rank': int(rank_lookup[ticker]),
                          'momentum': round(float(score_lookup.get(ticker, 0)), 4),
                          'return': round(float(return_lookup.get(ticker, 0)) * 100, 2)})

    positions_to_add = max(0, NUM_POSITIONS - len(holds))
    if positions_to_add > 0:
        hold_value = sum(h['shares'] * h['price'] for h in holds)
        available = (portfolio_value - hold_value) * (1 - CASH_BUFFER_PCT)
        target = available / positions_to_add if positions_to_add > 0 else 0

        for _, row in rankings.iterrows():
            if len(buys) >= positions_to_add:
                break
            ticker, rank = row['ticker'], int(row['rank'])
            if ticker in current_tickers or rank > BUY_THRESHOLD_RANK:
                continue
            if ticker not in current_prices or current_prices[ticker] <= 0:
                continue
            price = current_prices[ticker]
            shares = int(target / price)
            if shares > 0:
                buys.append({'ticker': ticker, 'shares': shares, 'price': price,
                             'rank': rank, 'targetValue': round(target, 2),
                             'momentum': round(float(row['momentum_score']), 4),
                             'return': round(float(row['raw_return']) * 100, 2)})

    return sells, buys, holds


# ============================================================
# API ENDPOINTS
# ============================================================

@app.route('/')
def health():
    return jsonify({'status': 'ok', 'service': 'momentum-api', 'timestamp': datetime.now().isoformat()})


@app.route('/api/rebalance', methods=['POST'])
def rebalance():
    try:
        data = request.get_json()
        portfolio_value = data.get('portfolioValue', 150000)
        holdings = data.get('holdings', [])
        print(f"\n{'='*60}")
        print(f"REBALANCE: £{portfolio_value:,.0f}, {len(holdings)} holdings")
        print(f"{'='*60}")

        print("Step 1/6: Fetching price history...")
        prices = fetch_price_history_batched(SP500_TICKERS)
        valid_tickers = list(prices.columns)

        print("Step 2/6: Calculating momentum scores...")
        rankings = calculate_momentum_scores(prices)
        del prices
        gc.collect()

        print("Step 3/6: Checking market filter...")
        market_prices = fetch_market_data()
        filter_passed, spy_current, spy_ma = check_market_filter(market_prices)
        del market_prices
        gc.collect()

        print("Step 4/6: Fetching current prices...")
        top_tickers = list(rankings.head(50)['ticker'])
        holding_tickers = [h['ticker'] for h in holdings]
        current_prices = fetch_current_prices_batched(list(set(top_tickers + holding_tickers)))

        print("Step 5/6: Generating trades...")
        if filter_passed:
            sells, buys, holds = generate_trades(holdings, rankings, current_prices, portfolio_value)
        else:
            sells = [{'ticker': h['ticker'], 'shares': h['shares'], 'avgCost': h.get('avgCost', 0),
                       'price': current_prices.get(h['ticker'], h.get('avgCost', 0)),
                       'reason': 'Market filter: SELL ALL', 'rank': None} for h in holdings]
            buys, holds = [], []

        print("Step 6/6: Checking dividends...")
        relevant = list(set([s['ticker'] for s in sells] + [b['ticker'] for b in buys] + [h['ticker'] for h in holds]))
        dividends = fetch_dividend_calendar(relevant)

        rankings_list = [{'ticker': r['ticker'], 'rank': int(r['rank']),
                          'momentum': round(float(r['momentum_score']), 4),
                          'return': round(float(r['raw_return']) * 100, 2),
                          'price': current_prices.get(r['ticker'], 0),
                          'name': r['ticker'], 'sector': ''}
                         for _, r in rankings.iterrows()]

        print(f"DONE: {len(sells)} sells, {len(buys)} buys, {len(holds)} holds")
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'marketFilter': {'passed': filter_passed, 'current': round(spy_current, 2), 'ma': round(spy_ma, 2)},
            'trades': {'sells': sells, 'buys': buys, 'holds': holds},
            'rankings': rankings_list,
            'dividends': dividends,
            'meta': {'tickersAnalysed': len(valid_tickers), 'totalRanked': len(rankings), 'portfolioValue': portfolio_value}
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e), 'traceback': traceback.format_exc()}), 500


@app.route('/api/market-filter', methods=['GET'])
def get_market_filter():
    try:
        market_prices = fetch_market_data()
        passed, current, ma = check_market_filter(market_prices)
        return jsonify({'timestamp': datetime.now().isoformat(), 'passed': passed, 'current': round(current, 2), 'ma': round(ma, 2)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
