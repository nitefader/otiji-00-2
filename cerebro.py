import helper
import keys
from keys import PositionSide, OrderSide, OrderType, program_controls

# Define current and previous rows to be used in conditions
row = -1


def logical_exit_condition(symbol, position_side):
    try:
        # df = helper.get_symbol_aggregates(symbol=symbol)
        df_signal = helper.get_symbol_aggregates(symbol=symbol, time_frame=program_controls.get('signal_time_frame'))
        execute = False

        if position_side == PositionSide.LONG:
            if df_signal['zscore'][row] > 1.75:
                    execute = True

        elif position_side == PositionSide.SHORT:
            if df_signal['zscore'][row] < -1.8:
                    execute = True

        return {"strategy_name": "logical_exit_condition",
                "execute": execute,
                }

    except Exception as err:
        print("Exception: logical_exit_condition ==> sma_cross ==> {}".format(err))


def rsi(symbol):
    try:
        # Retrieve data for the symbol with the desired time frame
        df = helper.get_symbol_aggregates(symbol=symbol, time_frame=program_controls.get('entry_time_frame'))
        df_signal = helper.get_symbol_aggregates(symbol=symbol, time_frame=program_controls.get('signal_time_frame'))


        # Ensure enough data is available to compare three candles
        if len(df) < 3:  # Need at least three candles for evaluation
            raise ValueError(f"Not enough data available for {symbol} to evaluate trading conditions.")

        ibs_low = 0.30
        ibs_high = 0.70
        use_bands = False
        # Get the last three candles: Candle 2, Candle 1, Candle 0 (latest)
        candle_2 = df.iloc[-3]
        candle_1 = df.iloc[-2]
        candle_0 = df.iloc[-1]

        # Calculate body size and high/low for comparison
        candle_1_body = abs(candle_1['close'] - candle_1['open'])
        candle_1_upper_30 = candle_1['high'] - (candle_1_body * 0.40)  # Upper 30% threshold
        candle_1_lower_30 = candle_1['low'] + (candle_1_body * 0.40)  # Lower 30% threshold

        is_2u = candle_0['strat_dir']
        is_2d = candle_0.eq('2d')
        is_3 = candle_0.eq('3')

        # Initialize trading decision variables
        execute = False
        entry_price = None
        position_entry_side = None
        entry_order_type = None

        row = -2
        # Get current price of the symbol
        current_price = helper.current_price(symbol=symbol)

        ### Short Entry Signal ###
        # if candle_0['IBS'] >= ibs_high and candle_0['strat_dir'] == '2u' and candle_1['strat_dir'] == '3':
        if df_signal['close'][row] < df_signal['5_EMA'][row] < df_signal['88_EMA'][row] < df_signal['200_EMA'][row]:
            if df['RSI_2'][row] > 80:
                print(f"{symbol}: Short signal detected. Entering SHORT at price {current_price}.")
                execute = True
                entry_price = current_price # round(df['low'][row], 2) - 0.01  # (current_price - (0.5 * df['ATR'][row]), 2)
                position_entry_side = PositionSide.SHORT
                entry_order_type = OrderType.LIMIT

        ### Long Entry Signal ###
        #elif candle_0['IBS'] <= ibs_low and candle_0['strat_dir'] == '2d' and candle_1['strat_dir'] == '3':
        elif df_signal['close'][row] > df_signal['5_EMA'][row] > df_signal['88_EMA'][row] > df_signal['200_EMA'][row]:
            if df['RSI_2'][row] < 20:
                print(f"{symbol}: Long signal detected. Entering LONG at price {current_price}.")
                execute = True
                entry_price = current_price # round(df['high'][row], 2) + 0.01  # (current_price - (0.5 * df['ATR'][row]), 2)
                position_entry_side = PositionSide.LONG
                entry_order_type = OrderType.LIMIT

        # Return trading strategy details
        return {
            "strategy_name": "Strat IBS",
            "execute": execute,
            "story_1": "Analyzed three-candle pattern for trading signals.",
            "story_2": "Identified potential reversal based on candlestick dynamics.",
            "entry_price": entry_price,
            "position_entry_side": position_entry_side,
            "entry_order_type": entry_order_type
        }

    except Exception as err:
        print(f"Exception in RSI function for {symbol}: {err}")
        return {
            "strategy_name": "Three-Candle Strategy",
            "execute": False,
            "error": str(err)
        }
