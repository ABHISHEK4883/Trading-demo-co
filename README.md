# AI Intraday Trading Agent v1

A mobile-friendly Streamlit dashboard for NSE cash-equity scanning and paper trading.

## Important limitations
- Paper trading only. There is no Groww integration and no real order placement.
- Yahoo Finance (`yfinance`) is an unofficial free data source. Intraday data may be delayed, incomplete, rate-limited, or unavailable.
- This prototype is for learning/testing, not a recommendation or a profitable strategy.
- Signals use the latest available candle; do not assume the candle is live or complete.

## Run on a computer
1. Install Python 3.10 or newer.
2. Unzip the project and open a terminal in this folder.
3. Create and activate a virtual environment:
   - Windows: `py -m venv .venv` then `.venv\\Scripts\\activate`
   - macOS/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt`
5. Start: `streamlit run app.py`
6. Open the URL shown in the terminal.

## Use on Android
The simplest option is to deploy this folder to a private GitHub repository and deploy it with Streamlit Community Cloud. Open the resulting HTTPS app URL in Chrome on Android and choose "Add to Home screen".
Do not put API keys, passwords, broker tokens, or personal account details in GitHub.
For a phone-only local test, use a Python environment that supports Streamlit, or run it on a computer/cloud server and open the URL from your phone on the same network.

## Strategy logic
- 5-minute candles by default.
- Long candidate: close above VWAP, EMA9 above EMA21, RSI 50–70, volume ratio >= 1.
- Short candidate is shown for analysis only; this version only creates LONG paper proposals.
- Fixed 1% stop and 2% target are placeholders, not volatility-adjusted. Review levels before every simulated trade.
- Quantity is the smaller of risk-based size and capital-based size.

## Suggested test process
1. Run the scanner during NSE market hours.
2. Record signals without taking trades for 5–10 sessions.
3. Paper trade for at least 20–30 sessions.
4. Include realistic brokerage, taxes, slippage and missed fills in your evaluation.
5. Do not enable real trading based on a few winning trades.

## Files
- `app.py`: dashboard and approval workflow
- `scanner.py`: Yahoo Finance data and indicators
- `risk.py`: position sizing and guardrails
- `paper.py`: SQLite paper-trade journal
