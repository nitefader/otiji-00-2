import helper
import helper as tools
from pytz import timezone
import guardian
import time as sleep_time
import winsound
from datetime import datetime, timedelta, time
import logging
import db_engine
from helper import market_clock, close_positions, OrderType, TimeInForce
import keys


def freeze_market_if_no_trading_window(close_positions_end_of_day=False):
    watcher_counter = 0
    duration = 2000  # milliseconds
    freq = 444  # Hz

    try:
        while we_are_in_trading_window() is False or db_engine.get_run() is False:
            if watcher_counter == 0:
                # clean up all positions and orders during every close
                if keys.global_watcher["close_all_positions_and_orders"]:
                    helper.close_positions(order_type=OrderType.LIMIT, extended_hours=True, time_in_force=TimeInForce.DAY)  # now moved to trading window function
                print("\t\t\t\tWatcher closed market")

                winsound.Beep(freq, duration)
                print("\t\t\t\tWatcher has frozen all transactions. Sleeping every 10 seconds until trading window appears...")
                watcher_counter += 1
            sleep_time.sleep(10)

        if watcher_counter > 0:
            winsound.Beep(freq, duration+500)
            print("\t\t\t\tWatcher has opened the building.")
            logging.info("\t\t\t\tWatcher has opened the market")

    except Exception as err:
        print('failed in freeze_market_if_no_trading_window - {}'.format(err))


def we_are_in_trading_window():

    nyc = timezone('America/New_York')
    market_data = market_clock()
    clock = market_data['clock']
    calendar = market_data['calendar']
    current_time = datetime.today().astimezone(nyc).time()
    current_time = current_time.replace(second=0, microsecond=0)
    market_open_min = market_data['until_market_open_min']

    close_hour = calendar.close.hour
    close_minute = calendar.close.minute
    if close_minute < 30:
        close_hour = calendar.close.hour - 1
        close_minute = 55
    else:
        close_minute = close_minute - 5

    morning_start = time(hour=calendar.open.hour, minute=calendar.open.minute + 24, second=0)
    morning_cutoff = time(hour=calendar.open.hour, minute=calendar.open.minute + 29, second=0)

    mid_day_start = time(hour=13, minute=0, second=0)
    mid_day_cut_off = time(hour=14, minute=0, second=0)

    end_day_start = time(hour=14, minute=15, second=0)
    end_day_cut_off = time(hour=close_hour, minute=close_minute, second=0)

    morning_cutoff = end_day_cut_off
    if market_open_min == 0:
        print("market has opened - Watching....")

    watcher_can_open_trading = False

    if keys.program_controls["mode"] == 'swing':
            watcher_can_open_trading = True

    elif market_open_min < 105 or clock.is_open is True:
        # The first few hours of trading is valid
        if morning_start <= current_time <= morning_cutoff:
            watcher_can_open_trading = True

        elif mid_day_start <= current_time <= mid_day_cut_off:
            watcher_can_open_trading = True

        elif end_day_start <= current_time <= end_day_cut_off:
            watcher_can_open_trading = True

        elif current_time >= end_day_cut_off:
            watcher_can_open_trading = False




    return watcher_can_open_trading


