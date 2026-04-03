import json
import websocket
from threading import Thread
from datetime import datetime, timedelta
import pandas as pd
import talib
import time
import keys  # Your keys module
from connection import trading_client, data_client, data_stream  # Your existing imports
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.enums import OrderType, OrderSide, OrderClass, TimeInForce as OrderTimeInForce, PositionSide
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest, StockLatestQuoteRequest
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, StopOrderRequest, StopLimitOrderRequest, \
    TrailingStopOrderRequest, TakeProfitRequest, StopLossRequest, QueryOrderStatus, GetOrdersRequest, ReplaceOrderRequest
import calendar
import random
import universe as uni
import all_enums

# Initialize the data dictionary to store real-time data
real_time_data = {'bars': {}}

def on_message(ws, message):
    global real_time_data
    msg = json.loads(message)
    if msg[0]['T'] == 'b':
        symbol = msg[0]['S']
        if symbol not in real_time_data['bars']:
            real_time_data['bars'][symbol] = []
        real_time_data['bars'][symbol].append({
            'timestamp': msg[0]['t'],
            'open': msg[0]['o'],
            'high': msg[0]['h'],
            'low': msg[0]['l'],
            'close': msg[0]['c'],
            'volume': msg[0]['v']
        })

def on_error(ws, error):
    print(f"WebSocket Error: {error}")

def on_close(ws, close_status_code, close_msg):
    print(f"WebSocket closed: {close_status_code}, {close_msg}")

def on_open(ws):
    auth_data = {
        "action": "auth",
        "key": keys.alpaca_api_key,  # Use your API key
        "secret": keys.alpaca_secret_key  # Use your secret key
    }
    ws.send(json.dumps(auth_data))

    subscription_message = {
        "action": "subscribe",
        "bars": ["AAPL", "TSLA"]  # Add symbols you are interested in
    }
    ws.send(json.dumps(subscription_message))

def start_websocket():
    websocket_url = "wss://stream.data.alpaca.markets/v2/sip"
    ws = websocket.WebSocketApp(websocket_url,
                                on_open=on_open,
                                on_message=on_message,
                                on_error=on_error,
                                on_close=on_close)
    ws.run_forever()

def is_non_trending(df, period=14):
    # Calculate indicators
    df['ATR'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=period)
    df['MACD'], df['MACD_signal'], _ = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    upper, middle, lower = talib.BBANDS(df['close'], timeperiod=period, nbdevup=2, nbdevdn=2, matype=0)
    df['Bollinger_width'] = upper - lower
    df['ADX'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=period)
    df['RSI'] = talib.RSI(df['close'], timeperiod=period)

    # Define thresholds for non-trending conditions
    atr_threshold = df['ATR'].mean() * 0.5  # Adjust as necessary
    adx_threshold = 25
    bollinger_threshold = df['Bollinger_width'].mean() * 0.5
    rsi_lower_threshold = 40
    rsi_upper_threshold = 60

    # Check conditions
    non_trending_atr = df['ATR'] < atr_threshold
    non_trending_macd = (df['MACD'] - df['MACD_signal']).abs() < 0.1  # Adjust as necessary
    non_trending_bollinger = df['Bollinger_width'] < bollinger_threshold
    non_trending_adx = df['ADX'] < adx_threshold
    non_trending_rsi = (df['RSI'] > rsi_lower_threshold) & (df['RSI'] < rsi_upper_threshold)

    # Combine conditions
    df['Non_Trending'] = non_trending_atr & non_trending_macd & non_trending_bollinger & non_trending_adx & non_trending_rsi

    return df['Non_Trending']

def process_real_time_data():
    global real_time_data

    while True:
        for symbol, bars in real_time_data['bars'].items():
            if len(bars) >= 20:  # Ensure at least 20 bars for the calculation
                df = pd.DataFrame(bars)
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df = df.set_index('timestamp')
                df['Non_Trending'] = is_non_trending(df)
                print(f"{symbol} Non-Trending: {df['Non_Trending'].iloc[-1]}")
        time.sleep(60)  # Adjust the sleep time based on your needs

# Start WebSocket in a separate thread
ws_thread = Thread(target=start_websocket)
ws_thread.start()

# Start processing real-time data in a separate thread
data_processing_thread = Thread(target=process_real_time_data)
data_processing_thread.start()
