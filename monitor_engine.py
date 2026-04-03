import time
import cerebro
import accountant
import db_engine
import helper
import keys
import watcher
from keys import global_risk_reward, OrderType, PositionSide, OrderSide, TimeInForce, program_controls
from update_stop_helper import update_stop

#
# helper.close_positions(order_type=OrderType.LIMIT)
# db_engine.set_run(true_false=False)


def create_exit_orders(symbol, position_side, entry_price, qty, order_type=OrderType.LIMIT):
    exit_side = OrderSide.SELL if position_side == PositionSide.LONG else OrderSide.BUY
    qty = abs(qty)

    sets = accountant.get_set(symbol=symbol, position_side=position_side, entry_price=entry_price)

    sl_limit_price = None
    stop_limit_offset = global_risk_reward['stop_limit_offset']
    if global_risk_reward['stop_loss_type'] == OrderType.STOP_LIMIT:
        sl_limit_price = sets['stop_price'] - stop_limit_offset if exit_side == OrderSide.SELL else sets['stop_price'] + stop_limit_offset
        sl_limit_price = round(sl_limit_price, 2)

    if global_risk_reward["use_trailing_stop"]:
        helper.place_trailing_stop_order(symbol=symbol, trail_value=sets['atr_risk'], trail_percent=False,
                                         quantity=qty, side=exit_side, time_in_force=TimeInForce.GTC)
    else:
        if keys.global_split_order["split"]:
            accountant.create_split_oco_orders(symbol=symbol, time_in_force=TimeInForce.GTC)
        else:
            accountant.create_oco_order(symbol=symbol, time_in_force=TimeInForce.GTC)


def cancel_partially_filled_orders(symbol):
    open_orders = helper.get_orders(symbol=symbol)
    for order in open_orders:
        if 0 < float(order.filled_qty) < float(order.qty):
            print(f"Cancelling partially filled order (symbol: {symbol}, ID: {order.id}, Side: {order.side}, Qty: {order.qty}, Filled: {order.filled_qty})")
            helper.cancel_orders(symbol=symbol)


def position_update():
    positions = helper.get_positions()
    my_account = helper.get_account()
    cash = float(my_account.equity)

    if positions:
        for position in positions:
            try:
                symbol = position.symbol
                if program_controls.get("cancel_partially_filled_orders", False):
                    cancel_partially_filled_orders(symbol)
                qty = float(position.qty)
                entry_price = round(float(position.avg_entry_price), 2)
                position_side = position.side
                unrealized_pl = float(position.unrealized_pl)
                actual_risk = cash * keys.global_account_risk['position_risk_percentage'] / 100
                max_loss = actual_risk * -1.1
                max_profit = actual_risk * 60
                exited = False
                orders = helper.get_orders(symbol=symbol)

                if unrealized_pl <= max_loss or unrealized_pl >= max_profit:
                    helper.close_positions(symbol=symbol, order_type=OrderType.MARKET)
                    exited = True

                if global_risk_reward['exit_with_logic'] and not exited:
                    result = cerebro.logical_exit_condition(symbol, position_side=position_side)
                    if result and result['execute']:
                        print("I came into logical exit!!")
                        helper.close_positions(symbol=symbol, order_type=OrderType.LIMIT)
                        exited = True

                if global_risk_reward['create_exit_orders'] and not exited:
                    if not orders:
                        create_exit_orders(symbol=symbol, position_side=position_side, entry_price=entry_price, qty=qty)
                    if orders:
                        update_stop(symbol=symbol, entry_price=entry_price, orders=orders)

            except Exception as err:
                print(f"position_update - has error: {err}")
        time.sleep(1)


def monitor_engine():
    prev_percent_change = None
    while True:
        try:
            position_update()
            account = db_engine.update_account()
            current_percent_change = round(account['percent_change'], 2)
            if current_percent_change != prev_percent_change:
                print(f"Today's portfolio balance change: ${account['balance_change']} and percent change is %{current_percent_change}")
                prev_percent_change = current_percent_change

            percent_change = account['percent_change']
            max_percent_change_today = account['max_percent_today']
            day_percent_threshhold = 1000 * keys.global_account_risk["position_risk_percentage"]
            threshhold_percent_to_keep = 65
            minimim_allowed_today = 1000000000000
            threshold_reached_shutdown = False

            if max_percent_change_today >= day_percent_threshhold:
                minimim_allowed_today = round(max_percent_change_today * (threshhold_percent_to_keep / 100), 2)
                if percent_change <= minimim_allowed_today:
                    threshold_reached_shutdown = True
                print(f"threshhold reached - Max_today: {max_percent_change_today}% Minimum: {minimim_allowed_today}% Current: {percent_change}")

            date = account['date']
            run = db_engine.get_run()
            min_perc_change = keys.global_account_risk["position_risk_percentage"] * -300.5
            max_perc_change = keys.global_account_risk["position_risk_percentage"] * 10000.25

            if percent_change <= min_perc_change or percent_change >= max_perc_change or threshold_reached_shutdown:
                db_engine.set_run(true_false=False)
                helper.close_positions(order_type='limit')
                print(f"Monitor Engine - program stop: at {helper.get_current_time()}, percent change for is %{percent_change}")
                time.sleep(1)

            account = db_engine.update_account()
            watcher.freeze_market_if_no_trading_window()
            time.sleep(10)

        except Exception as err:
            print(f"Monitor Engine Failed. Sleeping 3 seconds then retry {err}")
            time.sleep(3)


monitor_engine()
