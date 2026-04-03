import random
import time
from helper import place_order, get_orders, place_bracket_order, current_price, cancel_orders, close_positions, replace_order, display_orders
from alpaca.trading.enums import OrderSide, TimeInForce, PositionSide, OrderType
from accountant import create_split_oco_orders, create_split_bracket_orders


def test_market_order():
    symbol = "TQQQ"
    quantity = 1  # Specify the quantity you want to trade
    side = OrderSide.BUY
    time_in_force = TimeInForce.DAY

    place_order(symbol=symbol, quantity=quantity, side=side, time_in_force=time_in_force, client_order_id="testing")


def test_bracket_order():
    symbol = "TQQQ"
    quantity = 1  # Specify the quantity you want to trade
    side = OrderSide.BUY
    current_price_value = current_price(symbol)  # Get the current market price

    if current_price_value is not None:
        take_profit_limit_price = current_price_value + 1.00  # Example take profit limit price
        stop_loss_stop_price = current_price_value - 1.00     # Example stop loss stop price
        time_in_force = TimeInForce.DAY

        place_bracket_order(
            symbol=symbol,
            quantity=quantity,
            side=side,
            take_profit=take_profit_limit_price,
            stop_loss=stop_loss_stop_price,
            time_in_force=time_in_force
        )


def test_create_split_oco_orders():
    symbol = "TQQQ"
    exit_side = OrderSide.BUY
    entry_price = current_price(symbol)  # Get the current market price
    quantity = 1  # Specify the quantity you want to trade

    if entry_price is not None:
        create_split_oco_orders(
            symbol=symbol
        )
    else:
        print(f"Unable to fetch current price for {symbol}")


def test_create_split_bracket_orders():
    symbol = "MSFT"
    entry_side = PositionSide.SHORT
    entry_price = current_price(symbol)  # Get the current market price
    if entry_price is not None:
        create_split_bracket_orders(
            symbol=symbol,
            position_entry_side=entry_side,
            entry_limit_price=None,
            time_in_force=TimeInForce.GTC
        )
    else:
        print(f"Unable to fetch current price for {symbol}")

    symbol = "SQQQ"
    entry_side = PositionSide.LONG
    entry_price = current_price(symbol)  # Get the current market price

    if entry_price is not None:
        create_split_bracket_orders(
            symbol=symbol,
            position_entry_side=entry_side,
            entry_limit_price=None,
            time_in_force=TimeInForce.GTC
        )
    else:
        print(f"Unable to fetch current price for {symbol}")


def update_order_example(symbol, order_id=None, limit_offset=50.00, stop_offset=10.00, stop_limit_offset=0.1):
    current_price_value = current_price(symbol)
    if current_price_value is not None:
        new_limit_price = current_price_value + limit_offset
        new_stop_price = current_price_value - stop_offset

        if order_id:
            # Update a specific order by ID
            replace_order(order_id=order_id, new_limit_price=None, new_stop_price=new_stop_price)
        else:
            # Update all open orders for the symbol
            replace_order(symbol=symbol, new_limit_price=new_limit_price, new_stop_price=None)
    else:
        print(f"Unable to fetch current price for {symbol}")


if __name__ == "__main__":
    # cancel_orders()
   # test_bracket_order()
    # time.sleep(2)  # Wait for the order to be processed

    test_create_split_bracket_orders()
    print("Running Test...")
    # display_orders(status='open', symbol='MSFT')

    # Example usage: Update all orders for symbol 'TQQQ' based on current price
    #(symbol="TQQQ")

    # display_orders(status='open', symbol='TQQQ')
    # display_orders(status='open', symbol='TQQQ')
    # Example usage: Update a specific order by ID based on current price (replace 'some_order_id' with a real order ID for actual testing)
    # update_order_example(symbol="TQQQ", order_id='some_order_id')

    close_positions(order_type=OrderType.LIMIT)

