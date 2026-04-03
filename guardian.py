import time
import helper as tools
import keys


def monitor(run_only_during_market=True):
    """
    Monitor and manage open positions.
    """
    try:
        positions = tools.get_positions()
        for position in positions:
            symbol = position.symbol
            # accountant.stop_loss_oco(symbol, aggregate, position)
            # accountant.set_multi_target_oco(symbol, aggregate, position, data_frame=None)
            # Assuming aggregate and position are required parameters for the commented functions
            print(f"Monitoring position for symbol: {symbol}")
            # Implement your logic here if needed
    except Exception as err:
        print(f"Guardian Monitor Error: {err}")


def close_all_positions_and_orders(order_type='limit'):
    """
    Close all positions and orders.
    """
    try:
        print('\t\t\t\t[WARNING: Closing all positions and orders...]')
        tools.close_positions(order_type=order_type)
        print('\t\t\t\t[Done]')
    except Exception as err:
        print(f"Error in closing all positions and orders: {err}")


def shutdown_and_close_all_positions_and_orders(order_type='limit'):
    """
    Shutdown and close all positions and orders.
    """
    try:
        print('\t\t\t\t[WARNING: Shutdown in effect. Closing all positions and orders...]')
        tools.close_positions(order_type=order_type)
        black_hole()
    except Exception as err:
        print(f"Error in shutdown and closing all positions and orders: {err}")


def black_hole():
    """
    Enter a 'black hole' state with periodic sleep to simulate downtime or inactivity.
    """
    black_hole_sleep_time = keys.BLACK_HOLE_SLEEP_TIME if hasattr(keys, 'BLACK_HOLE_SLEEP_TIME') else 600
    user_message = f"Going into black hole at {tools.get_current_time()} (sleeping for {black_hole_sleep_time / 60} minutes)"

    print(user_message)
    while True:
        time.sleep(black_hole_sleep_time)
