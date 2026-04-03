from connection import trading_client, data_client, data_stream
from alpaca.data.timeframe import TimeFrame, TimeFrameUnit
from alpaca.trading.enums import OrderType, OrderSide, OrderClass, TimeInForce as OrderTimeInForce, PositionSide  # Importing the relevant enums from Alpaca
from alpaca.data.requests import StockBarsRequest, StockLatestTradeRequest, StockLatestQuoteRequest
from alpaca.trading.enums import OrderType, OrderSide, OrderClass, TimeInForce, PositionSide, AssetClass, AssetStatus, AssetExchange
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest, StopOrderRequest, StopLimitOrderRequest, \
    TrailingStopOrderRequest, TakeProfitRequest, StopLossRequest, QueryOrderStatus, GetOrdersRequest, ReplaceOrderRequest,\
    GetCalendarRequest, GetAssetsRequest, CreateWatchlistRequest, UpdateWatchlistRequest


import pandas as pd
from datetime import datetime, timedelta
from pytz import timezone
import keys
import talib
import calendar
import time
import random
import universe as uni
import all_enums
import numpy as np


def current_price(symbol, ask=False, bid=False, average=False, spread=False):
    try:
        if ask or bid or average or spread:
            request = StockLatestQuoteRequest(symbol_or_symbols=symbol)
            quote = data_client.get_stock_latest_quote(request).get(symbol)
            ask_price = quote.ask_price
            bid_price = quote.bid_price
            if spread:
                return round(ask_price - bid_price, 3)
            if ask:
                return round(ask_price, 2)
            if bid:
                return round(bid_price, 2)
            if average:
                return round((ask_price + bid_price) / 2, 2)

        request = StockLatestTradeRequest(symbol_or_symbols=symbol)
        trade = data_client.get_stock_latest_trade(request).get(symbol)
        return round(trade.price, 2)
    except Exception as e:
        print(f"Error in current_price: {e}")
        return None


def get_symbol_aggregates(symbol='TSLA', time_frame=None, end_time=None, start_time=None, fractal_number=2, ATR_only=False):
    try:
        time_frame = time_frame if time_frame else keys.program_controls['stop_loss_time_frame']
        end_time = end_time or pd.to_datetime("today", utc=True) + timedelta(days=1)

        if not start_time:
            if time_frame.unit == TimeFrameUnit.Minute:
                start_time = end_time - timedelta(days=10)
            elif time_frame.unit == TimeFrameUnit.Hour:
                start_time = end_time - timedelta(days=25)
            elif time_frame.unit == TimeFrameUnit.Day:
                start_time = end_time - timedelta(days=365)
            elif time_frame.unit == TimeFrameUnit.Week:
                start_time = end_time - timedelta(days=900)

        request_params = StockBarsRequest(
            symbol_or_symbols=symbol,
            start=start_time,
            end=end_time,
            timeframe=time_frame
        )

        bars = data_client.get_stock_bars(request_params)
        bar_data = bars.df

        if not bar_data.empty:

            bar_data = bar_data.reset_index()
            bar_data['timestamp'] = pd.to_datetime(bar_data['timestamp'])
            bar_data = bar_data.set_index('timestamp')
            bar_data.index = bar_data.index.tz_convert('America/New_York')

            if ATR_only:
                bar_data = get_atr(data_frame=bar_data)
                return bar_data

            bar_data = get_atr(data_frame=bar_data)
            bar_data = get_fractal(dataframe=bar_data, dist=fractal_number)
            bar_data = get_sma(bar_data)
            bar_data = calculate_zscore(bar_data)
            bar_data = add_ibs(bar_data)
            bar_data = add_strat(bar_data)

        return bar_data

    except Exception as err:
        print(f"get_symbol_aggregate error ==> {err}")
        return pd.DataFrame()


def get_sma(data_frame):
    df = data_frame.copy()
    sma_arr = [5, 8, 13, 21, 50, 88, 200]

    for a in sma_arr:
        # df[f"{a}_SMA"] = talib.SMA(df['close'], timeperiod=a)
        # df[f"{a}_SMA_LOW"] = talib.SMA(df['low'], timeperiod=a)
        # df[f"{a}_SMA_HIGH"] = talib.SMA(df['high'], timeperiod=a)
        df[f"{a}_EMA"] = talib.EMA(df['close'], timeperiod=a)
        df[f"{a}_EMA_LOW"] = talib.EMA(df['low'], timeperiod=a)
        df[f"{a}_EMA_HIGH"] = talib.EMA(df['high'], timeperiod=a)

    # df["RSI"] = talib.RSI(df['close'], timeperiod=14)
    df["RSI_2"] = talib.RSI(df['close'], timeperiod=2)
    # df["RSI_5"] = talib.RSI(df['close'], timeperiod=5)
    df["RSI"] = talib.RSI(df['close'], timeperiod=14)
    # df["RSI_10"] = talib.RSI(df['close'], timeperiod=10)

    # df["CCI_15"] = talib.CCI(df['high'], df['low'], df['close'], timeperiod=15)
    # df["CCI_20"] = talib.CCI(df['high'], df['low'], df['close'], timeperiod=20)

    df['SAR'] = talib.SAR(df['high'], df['low'], acceleration=0.02, maximum=0.2)
    df['SAR_Extreme'] = talib.SAR(df['high'], df['low'], acceleration=0.08, maximum=0.2)
    df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(df['close'], timeperiod=20, nbdevup=2, nbdevdn=2,
                                                                      matype=0)

    # upperband, middleband, lowerband = talib.BBANDS(df['close'], timeperiod=20, nbdevup=3, nbdevdn=3, matype=0)
    # df['upperband'], df['middleband'], df['lowerband'] = upperband, middleband, lowerband

    df['MACD'], df['MACD_Signal'], df['MACD_Hist'] = talib.MACD(df['close'], fastperiod=12, slowperiod=26, signalperiod=9)
    #df['MACD'], df['MACD_Signal'], df['MACD_Hist'] = macd, macdsignal, macdhist

    df['ADX'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=14)
    #
    # # Add Z-score calculation
    # df['zscore'] = (df['close'] - df['close'].rolling(window=20).mean()) / df['close'].rolling(window=20).std()
    #
    # # Add Heiken Ashi calculation
    # df['HA_Close'] = (df['open'] + df['high'] + df['low'] + df['close']) / 4
    # df['HA_Open'] = (df['open'].shift(1) + df['close'].shift(1)) / 2
    # df['HA_High'] = df[['high', 'HA_Open', 'HA_Close']].max(axis=1)
    # df['HA_Low'] = df[['low', 'HA_Open', 'HA_Close']].min(axis=1)
    #
    # # Initializing first row of HA_Open to be same as Open to avoid NaN
    # df['HA_Open'].iat[0] = df['open'].iat[0]

    return df


def calculate_zscore(df, window=20):
    """
    Calculate the Z-score for the closing price in the dataframe.

    :param df: DataFrame with 'close' column.
    :param window: The rolling window size to calculate the mean and standard deviation.
    :return: Series with calculated Z-score values.
    """
    df['mean'] = df['close'].rolling(window=window).mean()
    df['std'] = df['close'].rolling(window=window).std()
    df['zscore'] = (df['close'] - df['mean']) / df['std']
    return df


def get_atr(data_frame):
    if keys.global_risk_reward["use_percentage_for_atr"]:
        data_frame['ATR'] = data_frame['close'] * 0.01
    else:
        data_frame['ATR'] = talib.ATR(data_frame['high'], data_frame['low'], data_frame['close'], timeperiod=keys.global_atr_timeperiod_to_use)
    return data_frame


def get_fractal(dataframe, dist=2):
    roll = (dist * 2) + 1
    center = dist
    dataframe["up_fractal"] = dataframe['high'].rolling(roll, center=True).apply(lambda x: x[dist] == max(x), raw=True)
    dataframe["down_fractal"] = dataframe['low'].rolling(roll, center=True).apply(lambda x: x[dist] == min(x), raw=True)
    return dataframe


def is_non_trending(df, period=14):
    # Calculate indicators
    df['ATR'] = talib.ATR(df['High'], df['Low'], df['Close'], timeperiod=period)
    df['MACD'], df['MACD_signal'], _ = talib.MACD(df['Close'], fastperiod=12, slowperiod=26, signalperiod=9)
    upper, middle, lower = talib.BBANDS(df['Close'], timeperiod=period, nbdevup=2, nbdevdn=2, matype=0)
    df['Bollinger_width'] = upper - lower
    df['ADX'] = talib.ADX(df['High'], df['Low'], df['Close'], timeperiod=period)
    df['RSI'] = talib.RSI(df['Close'], timeperiod=period)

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


def add_ibs(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds Internal Bar Strength (IBS) = (close - low) / (high - low)
    Handles zero-range bars safely.
    """
    h, l, c = df['high'], df['low'], df['close']
    rng = (h - l).replace(0, np.nan)
    df['IBS'] = ((c - l) / rng).clip(lower=0, upper=1)
    df['IBS'] = df['IBS'].fillna(method='ffill').fillna(0.5)  # sensible fallback
    return df


def add_strat(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adds The STRAT classification per bar (Python 3.7 safe).
      - insidebar (1), outsidebar (3), twoup (2 up), twodown (2 down)
      - strat_num: {1,2,3}
      - strat_dir: {'1','2u','2d','3'}
      - prev_two_up / prev_two_down for sequence logic
    """
    h, l = df['high'], df['low']

    insidebar = ((h < h.shift(1)) & (l > l.shift(1))) \
              | ((h.eq(h.shift(1))) & (l >  l.shift(1))) \
              | ((h <  h.shift(1)) & (l.eq(l.shift(1)))) \
              | ((h.eq(h.shift(1))) & (l.eq(l.shift(1))))

    outsidebar = (h > h.shift(1)) & (l < l.shift(1))
    twoup      = (h > h.shift(1)) & (l >= l.shift(1))
    twodown    = (h <= h.shift(1)) & (l <  l.shift(1))

    # number + dir labels (no walrus operator)
    strat_num = np.where(
        insidebar, 1,
        np.where(
            outsidebar, 3,
            np.where(twoup | twodown, 2, np.nan)
        )
    )

    strat_dir = np.where(
        insidebar, '1',
        np.where(
            outsidebar, '3',
            np.where(twoup, '2u', np.where(twodown, '2d', ''))
        )
    )

    df['insidebar']  = insidebar.astype(bool)
    df['outsidebar'] = outsidebar.astype(bool)
    df['twoup']      = twoup.astype(bool)
    df['twodown']    = twodown.astype(bool)
    df['strat_num']  = strat_num
    df['strat_dir']  = strat_dir

    # previous bar helpers for sequences (2-2 reversals, etc.)
    df['prev_two_up']   = df['twoup'].shift(1).fillna(False).astype(bool)
    df['prev_two_down'] = df['twodown'].shift(1).fillna(False).astype(bool)

    return df


def get_current_time(microsecond_replace=False):
    nyc = timezone('America/New_York')
    current_time = datetime.now().astimezone(nyc)
    if microsecond_replace:
        current_time = current_time.replace(microsecond=0)
    return current_time


def get_date_time():
    nyc = timezone('America/New_York')
    return datetime.now().astimezone(nyc)


def get_time_stamp():
    return datetime.now().strftime("%Y%m%d%H%M%S%f")


def get_string_date(days_from_today=0):
    nyc = timezone('America/New_York')
    return (datetime.now().astimezone(nyc) + timedelta(days=days_from_today)).strftime('%Y-%m-%d')


def get_my_pair(symbol):
    try:
        return uni.pairs_dict[symbol]
    except Exception as err:
        print(f"get_my_pair Error {err}")
        return None


def is_shortable(symbol):
    """
    Check if a given asset is shortable.
    """
    try:
        asset = trading_client.get_asset(symbol)
        return asset.tradable and asset.shortable and asset.easy_to_borrow and asset.marginable
    except Exception as err:
        print(f"Error in is_shortable for {symbol}: {err}")
        return False


def is_tradable(symbol):
    """
    Check if a given asset is tradable.
    """
    try:
        asset = trading_client.get_asset(symbol)
        return asset.tradable and asset.marginable
    except Exception as err:
        # print(f"Error in is_tradable for {symbol}: {err}")
        return False


# Function to create a new watchlist
def create_watchlist(watchlist_name, tickers):
    watchlist_data = CreateWatchlistRequest(name=watchlist_name, symbols=tickers)
    watchlist = trading_client.create_watchlist(watchlist_data)
    return watchlist


def get_spy_tickers():
    # URL of the Wikipedia page with the list of S&P 500 companies
    url = 'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies'

    # Read the table from the webpage into a pandas DataFrame
    tables = pd.read_html(url)
    sp500_table = tables[0]  # The first table on the page contains the data we need

    # Extract the 'Symbol' column to get the list of ticker symbols
    sp500_tickers = sp500_table['Symbol'].tolist()

    # Display the full list of S&P 500 ticker symbols
    # print(sp500_tickers)
    return sp500_tickers


def get_filtered_universe(sp500_only=True):
    """
    Retrieve and filter assets based on custom criteria.

    Parameters:
    sp500_only (bool): If True, only return S&P 500 symbols that match the criteria. Defaults to True.

    Returns:
    list: A list of filtered asset symbols based on the criteria.
    """

    # Get the list of S&P 500 tickers
    sp500_tickers = uni.sp500_tickers

    # Define filter criteria using GetAssetsRequest
    asset_filter = GetAssetsRequest(
        status=AssetStatus.ACTIVE,  # Only active assets
        asset_class=AssetClass.US_EQUITY
        # ,  # Only US equities
        # exchange=AssetExchange.NYSE  # Only assets trading on NYSE (optional)
    )

    # Retrieve filtered assets from the trading client
    filtered_assets = trading_client.get_all_assets(filter=asset_filter)

    # Filter the assets based on the criteria and return only symbols
    final_universe = [
        asset.symbol for asset in filtered_assets
        if asset.tradable and asset.shortable and asset.marginable and asset.easy_to_borrow
           and (not sp500_only or asset.symbol in sp500_tickers)
    ]

    return final_universe


def filter_tickers(sp500_only=False):
    """
    Filters tickers based on various criteria including price, volume, volatility, and trending behavior.

    Returns:
    list: A list of tickers that meet the filtering criteria.
    """
    # Define filter criteria
    min_share_price = 5.0
    max_share_price = 1000
    min_last_dv = 100_000_000  # Minimum dollar volume
    min_avg_volume = 10_000_000  # Minimum average volume over the past 5 days
    min_last_volume = 10_000_000

    min_today_change_percent = 0.5  # Minimum absolute value of percentage change
    min_atr_percent = 3.0
    max_atr_percent = 100

    # Trending criteria
    min_trend_days = 5  # Minimum number of days stock should be trending
    min_trend_percent = 5.0  # Minimum percentage change over the trend period
    min_consecutive_days = 3  # Minimum number of consecutive days in the same direction for a trend

    filter_time_frame = TimeFrame(1, TimeFrameUnit.Day)
    print('Getting current ticker data...')
    valid_tickers = []

    # Get the filtered universe (all assets, not just S&P 500)
    my_universe = get_filtered_universe(sp500_only)

    # Retrieve stock bars data for all symbols in the filtered universe
    try:
        end_date = datetime.now() - timedelta(days=1)   # skip today
        start_date = datetime.now() - timedelta(days=30)

        bars = data_client.get_stock_bars(
            StockBarsRequest(
                symbol_or_symbols=my_universe,
                timeframe=filter_time_frame,
                start=start_date,
                end=end_date
            )
        )
    except Exception as e:
        print(f"Error retrieving bar data: {e}")
        return []

    # Loop through each symbol in the filtered universe
    for symbol in my_universe:
        try:
            # Check if bar data exists for the symbol
            if symbol not in bars.data or len(bars[symbol]) < min_trend_days:
                continue

            # Get the last 30 days of close prices and volumes
            recent_bars = bars[symbol][-30:]
            recent_closes = [bar.close for bar in recent_bars]
            recent_volumes = [bar.volume for bar in recent_bars]

            # Calculate average volume over the last 5 days
            avg_volume = sum(recent_volumes[-5:]) / len(recent_volumes[-5:])
            recent_close = recent_closes[-1]
            prev_close = recent_closes[-2]
            volume = recent_volumes[-1]

            # Get today's percentage change
            todays_change_perc = ((recent_close - prev_close) / prev_close) * 100

            # Calculate trend percentage change over min_trend_days
            trend_start_close = recent_closes[-min_trend_days]
            trend_percent = ((recent_close - trend_start_close) / trend_start_close) * 100

            # Calculate the number of consecutive days in the same direction (up or down)
            consecutive_days_up = sum(
                1 for i in range(1, min_trend_days) if recent_closes[-i] > recent_closes[-i-1]
            )
            consecutive_days_down = sum(
                1 for i in range(1, min_trend_days) if recent_closes[-i] < recent_closes[-i-1]
            )

            # Check if the stock is trending and meets volume, price criteria
            if (min_share_price <= recent_close <= max_share_price and
                    (volume * recent_close) >= min_last_dv and
                    avg_volume >= min_avg_volume and volume >= min_last_volume and
                    abs(todays_change_perc) >= min_today_change_percent and
                    abs(trend_percent) >= min_trend_percent and
                    (consecutive_days_up >= min_consecutive_days or
                     consecutive_days_down >= min_consecutive_days)):

                # Calculate ATR and filter by volatility
                aggregate = get_symbol_aggregates(symbol=symbol, time_frame=filter_time_frame, ATR_only=True)
                atr = aggregate['ATR'][-2]
                atr_percent = round((atr / recent_close) * 100, 2)

                if min_atr_percent <= atr_percent <= max_atr_percent:
                    valid_tickers.append(symbol)

        except Exception as e:
            print(f"Error processing {symbol}: {e}")

    print(f'Filtered {len(valid_tickers)} tickers successfully.')
    print(valid_tickers)
    return valid_tickers



def filter_tickers_V0(sp500_only=False):
    """
    Filters tickers based on various criteria including price, volume, and volatility.

    Returns:
    list: A list of tickers that meet the filtering criteria.
    """
    # Define filter criteria
    min_share_price = 1.50
    max_share_price = 1000
    min_last_dv = 1_00_000_000  # Minimum dollar volume
    min_avg_volume = 10_000_000  # Minimum average volume over the past 5 days
    min_last_volume = 10_000_000

    min_today_change_percent = 1.5  # Minimum absolute value of percentage change
    min_atr_percent = 3.0
    max_atr_percent = 100

    filter_time_frame = TimeFrame(1, TimeFrameUnit.Day)
    print('Getting current ticker data...')
    valid_tickers = []

    # Get the filtered universe (all assets, not just S&P 500)
    my_universe = get_filtered_universe(sp500_only)

    # Retrieve stock bars data for all symbols in the filtered universe
    try:
        end_date = datetime.now() - timedelta(days=1)   # skip today
        start_date = datetime.now() - timedelta(days=22)

        bars = data_client.get_stock_bars(
            StockBarsRequest(
                symbol_or_symbols=my_universe,
                timeframe=filter_time_frame,
                start=start_date,
                end=end_date
            )
        )
    except Exception as e:
        print(f"Error retrieving bar data: {e}")
        return []

    # Loop through each symbol in the filtered universe
    for symbol in my_universe:
        try:
            # Check if bar data exists for the symbol
            if symbol not in bars.data or len(bars[symbol]) < 5:
                continue

            # Get current and previous bar data
            recent_close = bars[symbol][-1].close
            prev_close = bars[symbol][-2].close
            volume = bars[symbol][-1].volume

            # Calculate average volume over the last 5 days
            avg_volume = sum(bar.volume for bar in bars[symbol][-5:]) / len(bars[symbol][-5:])

            # Get today's percentage change
            todays_change_perc = ((recent_close - prev_close) / prev_close) * 100

            # Apply filters for long and short opportunities
            if (min_share_price <= recent_close <= max_share_price and
                    (volume * recent_close) >= min_last_dv and
                    avg_volume >= min_avg_volume and volume >= min_last_volume and
                    abs(todays_change_perc) >= min_today_change_percent):

                aggregate = get_symbol_aggregates(symbol=symbol, time_frame=filter_time_frame, ATR_only=True)
                atr = aggregate['ATR'][-2]
                atr_percent = round((atr / recent_close) * 100, 2)

                if min_atr_percent <= atr_percent <= max_atr_percent:
                    valid_tickers.append(symbol)

        except Exception as e:
            print(f"Error processing {symbol}: {e}")

    print(f'Filtered {len(valid_tickers)} tickers successfully.')
    print(valid_tickers)
    return valid_tickers


def filter_tickers_v2():
    # Define filter criteria
    min_share_price = 5
    max_share_price = 20000
    min_last_dv = 1000000
    min_last_volume = 10000000
    min_today_change_percent = 1.5
    min_atr_percent = 3.5 # 2.5
    max_atr_percent = 25

    filter_time_frame = TimeFrame(1, TimeFrameUnit.Day)
    print('Getting current ticker data...')
    valid_tickers = []

    # Loop through each ticker in the S&P 500
    for symbol in uni.sp500_tickers:
        try:
            # Check if the stock is tradable, shortable, and meets volume criteria
            asset = trading_client.get_asset(symbol)
            if asset.tradable and asset.shortable and asset.easy_to_borrow and asset.marginable:
                bars = data_client.get_stock_bars(
                    StockBarsRequest(
                        symbol_or_symbols=symbol,
                        timeframe=filter_time_frame,
                        start=datetime.now() - timedelta(days=30),
                        end=datetime.now() - timedelta(days=1)
                    )
                )

                if bars:
                    # Get current price and volume
                    recent_close = bars[symbol][-1].close
                    prev_close = bars[symbol][-2].close
                    volume = bars[symbol][-1].volume

                    # Get today's percentage change
                    todays_change_perc = ((recent_close - prev_close) / prev_close) * 100

                    # Apply filters
                    if (min_share_price <= recent_close <= max_share_price and
                            (volume * recent_close) >= min_last_dv and
                            volume >= min_last_volume and
                            todays_change_perc >= min_today_change_percent):

                        aggregate = get_symbol_aggregates(symbol=symbol, time_frame=filter_time_frame, ATR_only=True)
                        atr = aggregate['ATR'][-1]
                        atr_percent = round((atr / recent_close) * 100, 2)

                        if min_atr_percent <= atr_percent <= max_atr_percent:
                            valid_tickers.append(symbol)
        except Exception as e:
            print(f"Error processing {symbol}: {e}")

    print(f'Filtered {len(valid_tickers)} tickers successfully.')
    print(valid_tickers)
    return valid_tickers


def get_orders(status=QueryOrderStatus.OPEN, symbol=None, side=None, type=None, nested=True, order_id=None):
    try:
        # Fetch the specific order by ID if provided
        if order_id:
            order = trading_client.get_order_by_id(order_id)
            return [order] if order else []

        # Set up the request parameters
        request_params = GetOrdersRequest(
            status=status,
            nested=nested,
            limit=500,
            side=side,
            symbols=[symbol] if symbol else None
        )

        # Fetch the orders
        orders = trading_client.get_orders(filter=request_params)
        # print(f"{orders}")

        return orders if orders else []
    except Exception as e:
        print(f"Error in get_orders: {e}")
        return []


# def get_orders(status=QueryOrderStatus.OPEN, symbol=None, side=None, type=None, nested=True, order_id=None):
#     try:
#         # Fetch the specific order by ID if provided
#         if order_id:
#             order = trading_client.get_order_by_id(order_id)
#             return [order] if order else []
#
#         # Set up the request parameters
#         request_params = GetOrdersRequest(
#             status=status,
#             nested=nested,
#             limit=500,
#             side=side,
#             symbols=[symbol] if symbol else None
#         )
#
#         # Fetch the orders
#         orders = trading_client.get_orders(filter=request_params)
#
#         # Fetch each order by ID to ensure complete details
#         full_orders = []
#         for order in orders:
#             full_order = trading_client.get_order_by_id(order.id)
#             full_orders.append(full_order)
#
#         # Filter orders by type if specified
#         if type:
#             full_orders = [order for order in full_orders if order.order_type == type]
#
#         return full_orders if full_orders else []
#     except Exception as e:
#         print(f"Error in get_orders: {e}")
#         return []


def get_account():
    try:
        account = trading_client.get_account()
        return account
    except Exception as e:
        print(f"Error in get_account: {e}")
        return None


def display_orders(status='open', symbol=None):
    try:
        status_enum = QueryOrderStatus.ALL
        if status.lower() == 'open':
            status_enum = QueryOrderStatus.OPEN
        elif status.lower() == 'closed':
            status_enum = QueryOrderStatus.CLOSED
    except ValueError as e:
        print(e)
        return

    open_orders = get_orders(status=status_enum, symbol=symbol)

    def print_order_details(order, indent=0):
        indent_str = ' ' * indent
        print(f"{indent_str}Order ID: {order.id}")
        print(f"{indent_str}Symbol: {order.symbol}")
        print(f"{indent_str}Quantity: {order.qty}")
        print(f"{indent_str}Side: {order.side}")
        print(f"{indent_str}Status: {order.status}")
        print(f"{indent_str}Type: {order.order_type}")
        print(f"{indent_str}Class: {order.order_class}")
        print(f"{indent_str}Limit Price: {order.limit_price if hasattr(order, 'limit_price') else 'N/A'}")
        print(f"{indent_str}Stop Price: {order.stop_price if hasattr(order, 'stop_price') else 'N/A'}")
        if hasattr(order, 'legs') and order.legs:
            print(f"{indent_str}Legs:")
            for leg in order.legs:
                print_order_details(leg, indent + 4)
        print()

    if open_orders:
        print("Open Orders:")
        for order in open_orders:
            print_order_details(order)
    else:
        print("No open orders.")


def cancel_orders(order_id=None, symbol=None, type=None, side=None):
    try:
        # If an order_id is provided, cancel that specific order
        if order_id is not None:
            try:
                trading_client.cancel_order_by_id(order_id)
                return 1
            except Exception as err:
                print(f"Error canceling order by ID {order_id}: {err}")
                return 0

        # If no order_id is provided, proceed to cancel orders based on symbol, type, and side
        orders = get_orders(status=QueryOrderStatus.OPEN, symbol=symbol, side=side, type=type)
        number_orders_canceled = 0
        for order in orders:
            if (symbol is None or order.symbol == symbol) and (type is None or order.order_type == type) and (
                    side is None or order.side == side):
                try:
                    trading_client.cancel_order_by_id(order.id)
                    number_orders_canceled += 1
                except Exception as err:
                    print(f"Error canceling order {order.id}: {err}")
        return number_orders_canceled
    except Exception as e:
        print(f"Error in cancel_orders: {e}")
        return 0


def place_order(symbol, quantity, side, order_type, limit_price=None, time_in_force=TimeInForce.GTC, extended_hours=False, client_order_id="default_"):
    """
    Place an order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    order_type (OrderType): The type of the order (MARKET, LIMIT, STOP_LIMIT).
    limit_price (float, optional): The limit price for limit and stop-limit orders. Defaults to None.
    time_in_force (TimeInForce): The time in force for the order.
    extended_hours (bool, optional): Whether to allow trading during extended hours. Defaults to False.
    client_order_id (str, optional): The client order ID. Defaults to "default_".

    Returns:
    None
    """
    try:
        if extended_hours:
            time_in_force = TimeInForce.DAY

        # Ensure a unique client_order_id
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))
        stop_limit_offset = keys.global_risk_reward.get('stop_limit_offset', 0.01)

        if order_type == OrderType.MARKET:
            order_data = MarketOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                time_in_force=time_in_force,
                extended_hours=extended_hours,
                client_order_id=client_order_id
            )
        elif order_type == OrderType.LIMIT:
            limit_price = round(limit_price, 2)
            order_data = LimitOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                limit_price=limit_price,
                time_in_force=time_in_force,
                extended_hours=extended_hours,
                client_order_id=client_order_id
            )
        elif order_type == OrderType.STOP_LIMIT:
            limit_price = round(limit_price, 2)
            stop_price = limit_price - stop_limit_offset if side == OrderSide.BUY else limit_price + stop_limit_offset
            stop_price = round(stop_price, 2)
            order_data = StopLimitOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                stop_price=stop_price,
                limit_price=limit_price,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )
        else:
            raise ValueError("Unsupported order type. Use 'market', 'limit', or 'stop_limit'.")

        trading_client.submit_order(order_data)
        print(f"Successfully placed order for {symbol} with client_order_id {client_order_id}")
    except Exception as e:
        print(f"Error in place_order: {e}")


def place_stop_order(symbol, quantity, side, stop_price, time_in_force=TimeInForce.GTC, client_order_id="default_"):
    """
    Place a stop or stop-limit order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    stop_price (float): The stop price for the stop order.
    time_in_force (TimeInForce): The time in force for the order.
    client_order_id (str, optional): The client order ID. Defaults to "default_".

    Returns:
    None
    """
    try:
        stop_loss_type = keys.global_risk_reward.get('stop_loss_type', OrderType.STOP)
        stop_limit_offset = keys.global_risk_reward.get('stop_limit_offset', 0.01)

        # Ensure a unique client_order_id
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))

        # Round prices to two decimal places to avoid sub-penny increment issues
        stop_price = round(stop_price, 2)

        if stop_loss_type == OrderType.STOP_LIMIT:
            stop_limit_price = stop_price - stop_limit_offset if side == OrderSide.BUY else stop_price + stop_limit_offset
            stop_limit_price = round(stop_limit_price, 2)
            order_data = StopLimitOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                stop_price=stop_price,
                limit_price=stop_limit_price,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )
        else:
            order_data = StopOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                stop_price=stop_price,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )

        trading_client.submit_order(order_data)
        print(f"Successfully placed stop order for {symbol} with client_order_id {client_order_id}")
    except Exception as e:
        print(f"Error in place_stop_order: {e}")


def place_trailing_stop_order(symbol, quantity, side, trail_value, time_in_force=TimeInForce.GTC,
                              client_order_id="default_", trail_percent=False):
    """
    Place a trailing stop order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    trail_value (float): The trailing value (price or percent).
    time_in_force (TimeInForce): The time in force for the order.
    client_order_id (str, optional): The client order ID. Defaults to "default_".
    trail_percent (bool, optional): Whether the trail_value is a percent. Defaults to False.

    Returns:
    None
    """
    try:
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))

        # Round the trail_value if it's a price to avoid sub-penny increment issues
        if not trail_percent:
            trail_value = round(trail_value, 2)

        if trail_percent:
            order_data = TrailingStopOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                trail_percent=trail_value,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )
        else:
            order_data = TrailingStopOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                trail_price=trail_value,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )

        trading_client.submit_order(order_data)
        print(f"Successfully placed trailing stop order for {symbol} with client_order_id {client_order_id}")
    except Exception as e:
        print(f"Error in place_trailing_stop_order: {e}")


def place_oto_order(symbol, quantity, side, limit_price, stop_price, time_in_force=TimeInForce.GTC, stop_limit_price=None, client_order_id="default_"):
    """
    Place an OTO (One-Triggers-the-Other) order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    limit_price (float): The limit price for the initial order.
    stop_price (float): The stop price for the stop loss order.
    time_in_force (TimeInForce): The time in force for the order.
    stop_limit_price (float, optional): The stop limit price. Defaults to None.
    client_order_id (str, optional): The client order ID. Defaults to "default_".

    Returns:
    None
    """
    try:
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))

        # Round prices to two decimal places to avoid sub-penny increment issues
        limit_price = round(limit_price, 2)
        stop_price = round(stop_price, 2)
        if stop_limit_price is not None:
            stop_limit_price = round(stop_limit_price, 2)

        order_data = LimitOrderRequest(
            symbol=symbol,
            qty=quantity,
            side=side,
            limit_price=limit_price,
            time_in_force=time_in_force,
            order_class=OrderClass.OTO,
            stop_loss=StopLossRequest(stop_price=stop_price, limit_price=stop_limit_price),
            client_order_id=client_order_id
        )
        trading_client.submit_order(order_data)
    except Exception as e:
        print(f"Error in place_oto_order: {e}")


def place_oco_order(symbol, quantity, side, tp_price, sl_price, time_in_force=TimeInForce.GTC, stop_limit_price=None, client_order_id="default_"):
    """
    Place an OCO (One-Cancels-the-Other) order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    tp_price (float): The take profit price.
    sl_price (float): The stop loss price.
    time_in_force (TimeInForce): The time in force for the order.
    stop_limit_price (float, optional): The stop limit price. Defaults to None.
    client_order_id (str, optional): The client order ID. Defaults to "default_".

    Returns:
    None
    """
    try:
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))

        # Round prices to two decimal places to avoid sub-penny increment issues
        if tp_price is not None:
            tp_price = round(tp_price, 2)
        if sl_price is not None:
            sl_price = round(sl_price, 2)
        if stop_limit_price is not None:
            stop_limit_price = round(stop_limit_price, 2)

        order_data = LimitOrderRequest(
            symbol=symbol,
            qty=quantity,
            side=side,
            limit_price=tp_price,
            time_in_force=time_in_force,
            order_class=OrderClass.OCO,
            take_profit=TakeProfitRequest(limit_price=tp_price),
            stop_loss=StopLossRequest(stop_price=sl_price, limit_price=stop_limit_price),
            client_order_id=client_order_id
        )

        trading_client.submit_order(order_data)
    except Exception as e:
        print(f"Error in place_oco_order: Symbol {symbol} - {e}")


def place_bracket_order(symbol, quantity, side, take_profit, stop_loss, time_in_force=TimeInForce.GTC, limit_price=None, stop_limit_price=None, entry_order_type=OrderType.MARKET, client_order_id="default_"):
    """
    Place a bracket order with the specified parameters.

    Parameters:
    symbol (str): The symbol of the asset.
    quantity (float): The quantity to trade.
    side (OrderSide): The side of the order (BUY or SELL).
    take_profit (float): The take profit price.
    stop_loss (float): The stop loss price.
    time_in_force (TimeInForce): The time in force for the order.
    limit_price (float, optional): The limit price for limit and stop-limit entry orders. Defaults to None.
    stop_limit_price (float, optional): The stop limit price for stop-loss. Defaults to None.
    entry_order_type (OrderType, optional): The type of entry order (MARKET, LIMIT, STOP_LIMIT). Defaults to OrderType.MARKET.
    client_order_id (str, optional): The client order ID. Defaults to "default_".

    Returns:
    None
    """
    try:
        client_order_id += "_" + get_time_stamp() + "_" + str(random.randint(1, 100000))

        # Round prices to two decimal places to avoid sub-penny increment issues
        if limit_price is not None:
            limit_price = round(limit_price, 2)
        if stop_limit_price is not None:
            stop_limit_price = round(stop_limit_price, 2)
        take_profit = round(take_profit, 2)
        stop_loss = round(stop_loss, 2)

        if entry_order_type == OrderType.MARKET:
            order_data = MarketOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                time_in_force=time_in_force,
                order_class=OrderClass.BRACKET,
                take_profit=TakeProfitRequest(limit_price=take_profit),
                stop_loss=StopLossRequest(stop_price=stop_loss, limit_price=stop_limit_price),
                client_order_id=client_order_id
            )
        elif entry_order_type == OrderType.LIMIT:
            order_data = LimitOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                limit_price=limit_price,
                time_in_force=time_in_force,
                order_class=OrderClass.BRACKET,
                take_profit=TakeProfitRequest(limit_price=take_profit),
                stop_loss=StopLossRequest(stop_price=stop_loss, limit_price=stop_limit_price),
                client_order_id=client_order_id
            )
        elif entry_order_type == OrderType.STOP_LIMIT:
            stop_limit_offset = keys.global_risk_reward.get('stop_limit_offset')
            entry_stop_price = round(limit_price - stop_limit_offset if side == OrderSide.BUY else limit_price + stop_limit_offset, 2)
            order_data = StopLimitOrderRequest(
                symbol=symbol,
                qty=quantity,
                side=side,
                stop_price=entry_stop_price,
                limit_price=limit_price,
                time_in_force=time_in_force,
                order_class=OrderClass.BRACKET,
                take_profit=TakeProfitRequest(limit_price=take_profit),
                stop_loss=StopLossRequest(stop_price=stop_loss, limit_price=stop_limit_price),
                client_order_id=client_order_id
            )
        else:
            raise ValueError("Unsupported order type. Use 'market', 'limit', or 'stop_limit'.")

        trading_client.submit_order(order_data)
        # print(f"Successfully placed {entry_order_type} bracket order for {symbol} with client_order_id {client_order_id}")
    except Exception as e:
        print(f"Error in place_bracket_order: {e}")


def replace_order(order_id=None, symbol=None, new_limit_price=None, new_stop_price=None):
    try:
        # If no specific order_id is provided, fetch all open orders for the symbol
        if not order_id and symbol:
            orders = get_orders(status=QueryOrderStatus.OPEN, symbol=symbol)
        else:
            orders = get_orders(order_id=order_id)

        global_stop_loss_type = keys.global_risk_reward.get('stop_loss_type')
        global_stop_limit_offset = keys.global_risk_reward.get('stop_limit_offset')

        # Determine the type of replacement based on the new prices provided
        replacing_type = None
        if new_stop_price and global_stop_loss_type == OrderType.STOP_LIMIT:
            # We are replacing stop-limit orders
            replacing_type = OrderType.STOP_LIMIT
        elif new_stop_price:
            # We are replacing stop orders
            new_stop_price = round(new_stop_price, 2)
            replacing_type = OrderType.STOP
        elif new_limit_price:
            # We are replacing limit orders
            new_limit_price = round(new_limit_price, 2)
            replacing_type = OrderType.LIMIT

        # Loop through each order to replace
        for order in orders:
            if isinstance(order, str):  # If order is an ID, fetch the order details
                order = trading_client.get_order_by_id(order)

            # Prepare the order data for replacement
            order_data = ReplaceOrderRequest()

            # Check if the order has legs (nested orders)
            if hasattr(order, 'legs') and order.legs:
                # Handle nested orders
                for leg in order.legs:
                    if isinstance(leg.order_type, OrderType) and leg.order_type == replacing_type:
                        if replacing_type in (OrderType.STOP_LIMIT, OrderType.STOP):
                            new_limit_price = (float(new_stop_price) - float(global_stop_limit_offset)
                                               if leg.side == OrderSide.SELL
                                               else float(new_stop_price) + float(global_stop_limit_offset))
                            new_limit_price = round(new_limit_price, 2) if replacing_type != OrderType.STOP else None

                        leg_data = ReplaceOrderRequest(
                            qty=float(leg.qty),
                            limit_price=float(new_limit_price) if new_limit_price else float(
                                leg.limit_price) if leg.limit_price else None,
                            stop_price=float(new_stop_price) if new_stop_price else float(
                                leg.stop_price) if leg.stop_price else None,
                            time_in_force=leg.time_in_force,
                        )
                        updated_order = trading_client.replace_order_by_id(leg.id, leg_data)
                        print(f"Replaced nested order {leg.symbol} with new parameters: {leg_data}")
            else:
                # Handle single orders
                if isinstance(order.order_type, OrderType) and order.order_type == replacing_type:
                    if replacing_type in (OrderType.STOP_LIMIT, OrderType.STOP):
                        new_limit_price = (float(new_stop_price) - float(global_stop_limit_offset)
                                           if order.side == OrderSide.SELL
                                           else float(new_stop_price) + float(global_stop_limit_offset))
                        new_limit_price = round(new_limit_price, 2) if replacing_type != OrderType.STOP else None

                    order_data = ReplaceOrderRequest(
                        qty=float(order.qty),
                        limit_price=float(new_limit_price) if new_limit_price else float(
                            order.limit_price) if order.limit_price else None,
                        stop_price=float(new_stop_price) if new_stop_price else float(
                            order.stop_price) if order.stop_price else None,
                        time_in_force=order.time_in_force,
                    )
                    updated_order = trading_client.replace_order_by_id(order.id, order_data)
                    print(f"Replaced order {order.symbol} with new parameters: {order_data}")

    except Exception as e:
        print(f"Error in replace_order: {e}")


def replace_order_delete_this(order_id=None, symbol=None, new_limit_price=None, new_stop_price=None):
    try:
        # If no specific order_id is provided, fetch all open orders for the symbol
        if not order_id and symbol:
            orders = get_orders(status=QueryOrderStatus.OPEN, symbol=symbol)
        else:
            orders = get_orders(order_id=order_id)

        global_stop_loss_type = keys.global_risk_reward.get('stop_loss_type')
        global_stop_limit_offset = keys.global_risk_reward.get('stop_limit_offset')

        # Determine the type of replacement based on the new prices provided
        replacing_type = None
        if new_stop_price and global_stop_loss_type == OrderType.STOP_LIMIT:
            # We are replacing stop-limit orders
            replacing_type = OrderType.STOP_LIMIT
        elif new_stop_price:
            # We are replacing stop orders
            new_stop_price = round(new_stop_price, 2)
            replacing_type = OrderType.STOP
        elif new_limit_price:
            # We are replacing limit orders
            new_limit_price = round(new_limit_price, 2)
            replacing_type = OrderType.LIMIT

        # Loop through each order to replace
        for order in orders:
            if isinstance(order, str):  # If order is an ID, fetch the order details
                order = trading_client.get_order_by_id(order)

            # Prepare the order data for replacement
            order_data = ReplaceOrderRequest()

            if order.legs:
                # Handle nested orders
                for leg in order.legs:
                    if leg.order_type == replacing_type:
                        if replacing_type in (OrderType.STOP_LIMIT, OrderType.STOP):
                            new_limit_price = new_stop_price - global_stop_limit_offset if leg.side == OrderSide.SELL else new_stop_price + global_stop_limit_offset
                            new_limit_price = round(new_limit_price, 2) if replacing_type is not OrderType.STOP else None
                        leg_data = ReplaceOrderRequest(
                            qty=leg.qty,
                            limit_price=new_limit_price if new_limit_price else leg.limit_price,
                            stop_price=new_stop_price if new_stop_price else leg.stop_price,
                            time_in_force=leg.time_in_force,
                        )
                        updated_order = trading_client.replace_order_by_id(leg.id, leg_data)
                        print(f"Replaced nested order {leg.symbol} with new parameters: {leg_data}")
            else:
                # Handle single orders
                if order.order_type == replacing_type:
                    if replacing_type in (OrderType.STOP_LIMIT, OrderType.STOP):
                        new_limit_price = new_stop_price - global_stop_limit_offset if order.side == OrderSide.SELL else new_stop_price + global_stop_limit_offset
                        new_limit_price = round(new_limit_price, 2) if replacing_type is not OrderType.STOP else None
                    order_data = ReplaceOrderRequest(
                        qty=order.qty,
                        limit_price=new_limit_price if new_limit_price else order.limit_price,
                        stop_price=new_stop_price if new_stop_price else order.stop_price,
                        time_in_force=order.time_in_force,
                    )
                    updated_order = trading_client.replace_order_by_id(order.id, order_data)
                    print(f"Replaced order {order.symbol} with new parameters: {order_data}")

    except Exception as e:
        print(f"Error in replace_order: {e}")


def get_positions(symbol=None):
    try:
        positions = trading_client.get_all_positions()
        if symbol:
            positions = [position for position in positions if position.symbol == symbol]
        return positions
    except Exception as e:
        print(f"Error in get_positions: {e}")
        return []


def close_positions(symbol=None, order_type=OrderType.LIMIT, time_in_force=TimeInForce.DAY, client_order_id="CloPos", extended_hours=False):
    try:
        if extended_hours:
            time_in_force = TimeInForce.DAY

        if symbol is None:
            cancel_orders()
            time.sleep(2)
            if order_type == OrderType.MARKET:
                # Use Alpaca's built-in method to close all positions and cancel all orders
                trading_client.close_all_positions(cancel_orders=True)

        while True:
            positions = get_positions(symbol)
            if not positions:
                break

            for each in positions:
                each_symbol = each.symbol
                cancel_orders(symbol=each_symbol)
                time.sleep(1)
                qty = float(each.qty)  # Handle fractional shares

                abs_qty = abs(qty)
                my_current_price = current_price(each_symbol, average=False) if order_type == OrderType.LIMIT else None

                order_side = OrderSide.SELL if each.side == PositionSide.LONG.value else OrderSide.BUY

                place_order(symbol=each_symbol, order_type=order_type, quantity=abs_qty, side=order_side,
                                          limit_price=my_current_price,
                                          time_in_force=time_in_force, extended_hours=extended_hours, client_order_id=client_order_id)

            time.sleep(33)

    except Exception as err:
        print(f"close_positions: {err}")


def close_old_positions(older_than_minutes, client_order_id='CloOlPos'):
    try:
        positions = get_positions()

        for position in positions:
            symbol = position.symbol
            target_date = datetime.fromisoformat(position.entry_time).replace(tzinfo=None)
            now_date_time = get_date_time().replace(tzinfo=None)
            time_difference_minutes = round(((now_date_time - target_date).total_seconds() / 60))

            if time_difference_minutes > older_than_minutes:
                unrealized_pl = float(position.unrealized_pl)
                my_current_price = current_price(symbol, average=True)
                if unrealized_pl < 0 or True:  # This condition always evaluates to True; likely needs review
                    cancel_orders(symbol=symbol)
                    time.sleep(1)
                    qty = float(position.qty)

                    order_side = OrderSide.SELL if qty > 0 else OrderSide.BUY
                    abs_qty = abs(qty)

                    print(f"Closing Old Position {symbol} ---- {time_difference_minutes} minutes old")
                    place_order(
                        symbol=symbol,
                        order_type=OrderType.LIMIT,
                        quantity=abs_qty,
                        side=order_side,
                        limit_price=my_current_price,
                        time_in_force=TimeInForce.DAY,
                        client_order_id=client_order_id
                    )

    except Exception as err:
        print(f"close_old_positions: {err}")


def cancel_orders_with_no_positions_older_than(time_min, symbol=None, my_type=None, side=None):
    try:
        if get_positions(symbol=symbol):
            return False
        orders = get_orders(status=QueryOrderStatus.OPEN)
        nyc = timezone('America/New_York')
        now_nyc = datetime.now().astimezone(nyc)
        orders_to_cancel = []

        for order in orders:
            if (order.symbol == symbol or symbol is None) and (order.type == my_type or my_type is None) and (order.side == side or side is None):
                order_create_date = order.created_at.astimezone(nyc)
                difference_min = int((now_nyc - order_create_date).total_seconds() / 60)
                if difference_min >= time_min:
                    orders_to_cancel.append(order.id)

        for order_id in orders_to_cancel:
            cancel_orders(order_id)
            print(f"Cancelled order {order_id}")

        return len(orders_to_cancel)
    except Exception as e:
        print(f"Error in cancel_orders_with_no_positions_older_than: {e}")
        return 0


def market_clock():
    """
    Check the market clock and return time until market open/close and since market open.
    """
    try:
        # Check if the market is open now
        clock = trading_client.get_clock()

        # Get today's date in NYC timezone
        nyc = timezone('America/New_York')
        today = datetime.today().astimezone(nyc)
        today_str = today.strftime('%Y-%m-%d')

        # Prepare the calendar request
        calendar_request = GetCalendarRequest(start=today_str, end=today_str)
        market_calendar = trading_client.get_calendar(calendar_request)[0]

        # Define market open and close times
        market_open = today.replace(
            hour=market_calendar.open.hour,
            minute=market_calendar.open.minute,
            second=0
        ).astimezone(nyc)

        market_close = today.replace(
            hour=market_calendar.close.hour,
            minute=market_calendar.close.minute,
            second=0
        ).astimezone(nyc)

        # Current datetime
        current_dt = datetime.today().astimezone(nyc)

        # Calculate time differences
        since_market_open = current_dt - market_open
        until_market_close = market_close - current_dt
        until_market_open = market_open - current_dt

        return {
            "until_market_close_min": round(until_market_close.seconds / 60),
            "until_market_close_sec": until_market_close.seconds,
            "since_market_open_min": round(since_market_open.seconds / 60),
            "since_market_open_sec": since_market_open.seconds,
            "until_market_open_min": round(until_market_open.seconds / 60),
            "until_market_open_sec": until_market_open.seconds,
            "clock": clock,
            "calendar": market_calendar
        }
    except Exception as err:
        print(f"Error in market_clock: {err}")
        return None
