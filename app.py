import os
import pandas as pd
import yfinance as yf
from flask import Flask
from dhanhq import dhanhq

app = Flask(__name__)

# Ensure Client ID is string
client_id = str(os.environ.get("dhan_client_id", ""))
access_token = os.environ.get("dhan_access_token", "")

dhan = dhanhq(client_id, access_token)

@app.route('/')
def home():
    return "Bot is running", 200


def fetch_data(symbol):
    # Fetch last 1 year data (enough for SMA200)
    df = yf.download(symbol, period="1y", interval="1d")

    if df.empty:
        return None

    # Standardize column names
    df = df.rename(columns={
        "Open": "open",
        "High": "high",
        "Low": "low",
        "Close": "close",
        "Volume": "volume"
    })

    return df


@app.route('/run-trade')
def run_trade():
    try:
        # Fetch live data from yfinance
        df = fetch_data("RELIANCE.NS")

        if df is None or len(df) < 200:
            return "Error: Not enough data fetched", 400

        # Calculate indicators
        df["SMA50"] = df["close"].rolling(50).mean()
        df["SMA200"] = df["close"].rolling(200).mean()

        latest = df.iloc[-1]

        # Check NaN
        if pd.isna(latest["SMA50"]) or pd.isna(latest["SMA200"]):
            return "Indicators not ready yet", 200

        if latest["SMA50"] > latest["SMA200"]:
            
            dhan.place_order(
                transaction_type="BUY",
                exchange_segment="NSE_EQ",
                product_type="INTRADAY",
                order_type="MARKET",
                quantity=1,
                security_id="2885"
            )

            return f"BUY signal executed at price {latest['close']}", 200
        
        return f"No trade: SMA50 < SMA200 (Price: {latest['close']})", 200

    except Exception as e:
        return f"Error: {str(e)}", 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)