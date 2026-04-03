from keys import global_risk_reward, global_split_order, OrderType, PositionSide, OrderSide
import helper


def update_stop(symbol, orders, entry_price):
    if not (global_split_order["move_to_break_even"] or
            global_risk_reward['use_lows_and_high_trailing'] or
            global_risk_reward['use_parabolic_trailing'] or
            global_split_order['use_target_array_stop']):
        return

    order_len = len(orders)
    df = helper.get_symbol_aggregates(symbol=symbol)

    for order in orders:
        stop_order_id, stop_price, stop_limit_price, order_type = get_stop_order_details(order)
        if stop_order_id and stop_price:
            if global_risk_reward['use_lows_and_high_trailing']:
                update_trailing_stop(order, stop_price, stop_order_id, stop_limit_price, df, side=order.side)

            if global_risk_reward['use_parabolic_trailing']:
                update_parabolic_stop(order, stop_price, stop_order_id, stop_limit_price, df, side=order.side)

            if global_split_order["use_trailing_stop_on_last_order"] and order_len == 1:
                update_trailing_stop(order, stop_price, stop_order_id, stop_limit_price, df, side=order.side)

            if global_split_order['use_target_array_stop']:
                update_target_array_stop(order, stop_price, stop_order_id, stop_limit_price, df, entry_price, order_len)

            if global_split_order['move_to_break_even']:
                move_to_break_even(order, stop_price, stop_order_id, stop_limit_price, df, entry_price, order_len)


def get_stop_order_details(order):
    stop_order_id, stop_price, stop_limit_price, order_type = None, None, None, None

    if order.legs:
        for leg in order.legs:
            if leg.order_type in [OrderType.STOP_LIMIT, OrderType.STOP]:
                stop_order_id = leg.id
                stop_price = float(leg.stop_price)
                stop_limit_price = float(leg.limit_price) if leg.limit_price else None
                order_type = leg.order_type
                break
    else:
        if order.order_type in [OrderType.STOP_LIMIT, OrderType.STOP]:
            stop_order_id = order.id
            stop_price = float(order.stop_price)
            stop_limit_price = float(order.limit_price) if order.limit_price else None
            order_type = order.order_type
    return stop_order_id, stop_price, stop_limit_price, order_type


def update_trailing_stop(order, stop_price, stop_order_id, stop_limit_price, df, side):
    curr = df.iloc[-1]

    # Determine which price to use for calculating extremes based on the settings
    if global_risk_reward["use_close_prices_when_trailing"]:
        extremes = curr['close']
    elif global_risk_reward["use_lows_and_high_trailing"]:
        extremes = curr['low'] if side == 'sell' else curr['high']
    else:
        extremes = curr['close']  # Default to close if no specific trailing logic is enabled

    # Calculate the stop amount based on ATR and risk
    stop_amount = curr['ATR'] * global_risk_reward['risk']

    # Determine the new stop price based on the position side
    new_stop = round(extremes - stop_amount if side == 'sell' else extremes + stop_amount, 2)

    # Check if the stop price should be updated
    if should_update_stop(new_stop, stop_price, side):
        stop_limit_price = round(new_stop, 2)
        helper.replace_order(new_stop_price=new_stop, order_id=stop_order_id)
        print(f'Updated trailing stop for {side}!')


def update_parabolic_stop(order, stop_price, stop_order_id, stop_limit_price, df, side):
    curr = df.iloc[-1, :]
    new_stop = round(curr['SAR_Extreme'], 2)
    curr_low, curr_high = round(curr['low'], 2), round(curr['high'], 2)

    if should_update_parabolic_stop(new_stop, stop_price, curr_low, curr_high, side):
        stop_limit_price = round(new_stop, 2)
        helper.replace_order(new_stop_price=new_stop, order_id=stop_order_id)
        print(f'Updated parabolic stop for {side}!')


def update_target_array_stop(order, stop_price, stop_order_id, stop_limit_price, df, entry_price, order_len):
    break_order_number = global_split_order["break_even_order_number"]
    if order_len <= break_order_number:
        curr = df.iloc[-1, :]
        stop_arr_pos = 0 + (break_order_number - order_len)
        stop_plier = global_risk_reward['target_array'][stop_arr_pos]
        extremes = entry_price
        stop_amount = curr['ATR'] * stop_plier
        curr_close = curr['close']
        new_stop = extremes + stop_amount if order.side == 'sell' else extremes - stop_amount
        new_stop = round(new_stop, 2)

        if should_update_stop(new_stop, stop_price, order.side):
            stop_limit_price = round(new_stop, 2)
            helper.replace_order(new_stop_price=new_stop, order_id=stop_order_id)
            print(f'Updated target array stop for {order.side}!')


def move_to_break_even(order, stop_price, stop_order_id, stop_limit_price, df, entry_price, order_len):
    break_order_number = global_split_order["break_even_order_number"]
    if order_len <= break_order_number:
        if should_move_to_break_even(entry_price, stop_price, order.side):
            curr = df.iloc[-1, :]
            padding = global_split_order['pad_atr_BE_percent'] * curr['ATR']
            padded_entry_price = entry_price + padding if order.side == 'sell' else entry_price - padding
            padded_entry_price = round(padded_entry_price, 2)
            stop_limit_price = round(padded_entry_price, 2)
            helper.replace_order(new_stop_price=padded_entry_price, order_id=stop_order_id)
            print(f'Moved stop to break even for {order.side}!')


def should_update_stop(new_stop, stop_price, side):
    return (new_stop > stop_price) if side == 'sell' else (new_stop < stop_price)


def should_update_parabolic_stop(new_stop, stop_price, curr_low, curr_high, side):
    return (curr_low > new_stop > stop_price) if side == 'sell' else (curr_high < new_stop < stop_price)


def should_move_to_break_even(entry_price, stop_price, side):
    return (entry_price > stop_price) if side == 'sell' else (entry_price < stop_price)

