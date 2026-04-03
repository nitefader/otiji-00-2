import cerebro
import universe
import helper
import db_engine
import accountant
from accountant import PositionSide, OrderSide, OrderType, TimeInForce


def open_position_pairs_no_logic(position_entry_side=PositionSide.LONG, entry_order_type=OrderType.LIMIT):

    symbols = universe.universe_opposite

    already_opened_symbols = []

    for symbol in symbols:
        try:
            if symbol not in already_opened_symbols:
                my_pair = helper.get_my_pair(symbol)

                my_orders = helper.get_orders(symbol=symbol)
                my_pairs_orders = helper.get_orders(symbol=my_pair)
                my_position = helper.get_positions(symbol=symbol)
                my_pairs_position = helper.get_positions(symbol=my_pair)
                i_am_tradable = helper.is_tradable(symbol=symbol)
                my_pair_is_tradable = helper.is_tradable(symbol=my_pair)

                trade = (i_am_tradable and my_pair_is_tradable)
                no_position = (my_position is None and my_pairs_position is None)
                no_orders = (my_orders is None and my_pairs_orders is None)

                if trade and no_position and no_orders and db_engine.get_run():

                    accountant.create_bracket_order(symbol, limit_price=None,
                                                    position_entry_side=position_entry_side, order_type=entry_order_type)
                    accountant.create_bracket_order(my_pair, limit_price=None,
                                                    position_entry_side=position_entry_side, order_type=entry_order_type)

                    print("_\nOpened Orders for pairs {} and {} - time - [{}]".
                          format(symbol, my_pair, helper.get_current_time()))

                    already_opened_symbols.append(symbol)
                    already_opened_symbols.append(my_pair)

        except Exception as err:
            print("open_position_pairs_no_logic - has error: {} and error is {}".format(symbol, err))


def open_position_with_logic(my_universe, entry_order_type=OrderType.LIMIT, bracket=True,
                             split_orders=False, sniper_entry=False, cerebro_strategy=None):
    """
    Open positions based on the provided logic and parameters.

    Parameters:
    my_universe (list): List of symbols to trade.
    order_type (OrderType): Type of order (e.g., LIMIT, MARKET).
    bracket (bool): Whether to use bracket orders.
    split_orders (bool): Whether to split orders.
    sniper_entry (bool): Whether to use sniper entry.
    cerebro_strategy (object, optional): Trading strategy object.

    Returns:
    None
    """
    symbols = my_universe
    already_opened_symbols = []

    for symbol in symbols:
        try:
            if symbol not in already_opened_symbols:
                my_orders = helper.get_orders(symbol=symbol)
                my_position = helper.get_positions(symbol=symbol)
                i_am_tradable = helper.is_tradable(symbol=symbol)

                trade = i_am_tradable
                no_position = len(my_position) == 0
                no_orders = len(my_orders) == 0

                if trade and no_position and no_orders and db_engine.get_run():
                    result = cerebro.rsi(symbol)
                    if result['execute']:
                        helper.cancel_orders(symbol=symbol)
                        entry_price = result['entry_price'] if result['entry_price'] else None
                        position_entry_side = result['position_entry_side']
                        position_entry_order_type = entry_order_type if result['entry_order_type'] is None \
                            else result['entry_order_type']

                        if bracket and not split_orders:
                            accountant.create_bracket_order(
                                symbol,
                                limit_price=entry_price,
                                position_entry_side=position_entry_side,
                                order_type=position_entry_order_type
                            )
                            order_type_desc = "Bracket"
                            split_desc = f"No Split {position_entry_order_type}"
                        elif bracket and split_orders:
                            accountant.create_split_bracket_orders(
                                symbol,
                                entry_limit_price=entry_price,
                                position_entry_side=position_entry_side,
                                order_type=position_entry_order_type
                            )
                            order_type_desc = "Bracket"
                            split_desc = f"Yes Split {position_entry_order_type}"
                        else:
                            accountant.create_order(
                                symbol=symbol,
                                position_entry_side=position_entry_side,
                                entry_limit_price=entry_price,
                                time_in_force='gtc',
                                client_order_id=None,
                                order_type=position_entry_order_type
                            )
                            order_type_desc = "Regular"
                            split_desc = f"No Split {position_entry_order_type}"

                        print(f"Opened {order_type_desc} Orders ({split_desc}) for {position_entry_side} on {symbol} - time - [{helper.get_current_time()}]")
                        already_opened_symbols.append(symbol)

        except Exception as err:
            print(f"open_position_with_logic - has error: {symbol} and error is {err}")
