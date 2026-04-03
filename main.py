import db_engine
import guardian
import helper
import keys
import orders
import universe
import watcher
import watch_list
from datetime import datetime, timedelta
from keys import OrderType, PositionSide, global_split_order

# Determine time frame amount in minutes based on the time frame unit
entry_time_frame = keys.program_controls['signal_time_frame'].unit.value
entry_time_frame_amount = keys.program_controls['signal_time_frame'].amount

# Convert entry_time_frame_amount to minutes
if keys.program_controls['mode'] == 'swing':
    time_frequency_minutes = 30
elif entry_time_frame == keys.TimeFrameUnit.Hour:
    # time_frequency_minutes = entry_time_frame_amount * 60
    time_frequency_minutes = 1
else:
    time_frequency_minutes = entry_time_frame_amount

print(f"Time Frequency: {time_frequency_minutes} minutes")  # Debugging


def is_within_no_trade_window(current_time):
    CONTROL_TRADING_HOURS = True
    NO_TRADE_START = datetime.strptime('12:00:00', '%H:%M:%S').time()
    NO_TRADE_END = datetime.strptime('16:00:00', '%H:%M:%S').time()
    NO_MORE_POSITIONS_AFTER = datetime.strptime('15:50:00', '%H:%M:%S').time()

    no_trade = False
    if NO_TRADE_START <= current_time.time() <= NO_TRADE_END and CONTROL_TRADING_HOURS:
        no_trade = True
    elif current_time.time() >= NO_MORE_POSITIONS_AFTER:
        no_trade = True

    return no_trade


def should_execute():
    current_time = datetime.now()

    # Calculate total minutes elapsed today
    minutes_elapsed_today = current_time.hour * 60 + current_time.minute
    # Check if it's time to execute based on the frequency
    if minutes_elapsed_today % time_frequency_minutes == 0 and current_time.second < 15:
        # Ensure it is not within no-trade window
        if not is_within_no_trade_window(current_time):
            print(f"Time to execute at: {current_time}")  # Debugging
            return True
    return False


def calculate_sleep():
    current_time = helper.get_current_time(microsecond_replace=False)

    # Calculate the next run time
    next_run_minutes = (current_time.minute // time_frequency_minutes + 1) * time_frequency_minutes
    if next_run_minutes >= 60:
        next_run_minutes -= 60
        next_hour = current_time.hour + 1
    else:
        next_hour = current_time.hour

    if next_hour >= 24:
        next_hour = 0

    next_run_time = current_time.replace(hour=next_hour, minute=next_run_minutes, second=0, microsecond=10000)
    sleep_time = (next_run_time - current_time).total_seconds()

    # print(f"Next run time: {next_run_time}, Sleep for: {sleep_time} seconds")  # Debugging
    return max(sleep_time, 0)


take_risk_for_more_gains = True
open_trades = True
percent_change = 0
balance_change = 0
print_count = 0

valid_tickers = watch_list.get_watch_list()
# valid_tickers = universe.sp500_tickers

while True:
    watcher.freeze_market_if_no_trading_window()
    helper.cancel_orders_with_no_positions_older_than(time_min=time_frequency_minutes * 1)

    current_time = helper.get_current_time(microsecond_replace=False)
    if should_execute() or True:
        if not take_risk_for_more_gains:
            account = db_engine.update_account(display_data=False)
            percent_change, balance_change = account['percent_change'], account['balance_change']
            open_trades = percent_change <= 0

        if open_trades:
            split_orders = global_split_order.get('split', False)
            orders.open_position_with_logic(my_universe=valid_tickers,
                                            entry_order_type=OrderType.LIMIT, bracket=False, split_orders=split_orders,
                                            sniper_entry=False)
        else:
            position_count = len(helper.get_positions()) if helper.get_positions() else 0
            if position_count == 0 and print_count == 0:
                print(
                    f"{helper.get_current_time(microsecond_replace=False)}: Preserving profit, no more positions - current profit is ${balance_change} / {percent_change}%")
                print_count += 1
                db_engine.set_run(true_false=False)

    sleep_seconds = calculate_sleep()
    print(f"Sleeping for {sleep_seconds} seconds...")  # Debugging
    helper.time.sleep(sleep_seconds)
