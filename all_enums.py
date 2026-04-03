from connection import trading_client, data_client, data_stream
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.enums import OrderType, OrderSide, OrderClass, TimeInForce, PositionSide  # Importing the relevant enums from Alpaca
from alpaca.data.requests import StockBarsRequest
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest


TimeFrame = TimeFrame
TimeFrameUnit = TimeFrameUnit
trading_client = trading_client
data_client = data_client
data_stream = data_stream

OrderType = OrderType
OrderSide = OrderSide
OrderClass = OrderClass
OrderTimeInForce = TimeInForce
PositionSide = PositionSide

MarketOrderRequest = MarketOrderRequest
LimitOrderRequest = LimitOrderRequest
