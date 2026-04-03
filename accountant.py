import helper
import math
import helper as tools
import keys
from keys import global_risk_reward, global_split_order, OrderType, OrderSide, PositionSide
from helper import place_oco_order, TimeInForce, place_bracket_order, place_order
import random


# new strategy of computing quantity to buy
def compute_quantity_to_buy_equal_risk(symbol, position_side, limit_price, risk, stop_loss_amount=None):

    try:
        # Check if there is an existing position for the symbol
        existing_position = tools.get_positions(symbol=symbol)

        # Get all positions to count long and short positions
        positions = tools.get_positions()
        long_positions = [p for p in positions if p.side == PositionSide.LONG]
        short_positions = [p for p in positions if p.side == PositionSide.SHORT]

        # Limit: Maximum 3 long and 3 short positions
        if not existing_position:
            if position_side == PositionSide.LONG and len(long_positions) >= 5:
                print("Accountant: Too many long positions open")
                return 0
            elif position_side == PositionSide.SHORT and len(short_positions) >= 5:
                print("Accountant: Too many short positions open")
                return 0
            elif len(positions) >= 6:  # Global limit on total positions (3 long + 3 short)
                print("Accountant: Too many positions open")
                return 0

        trail_price = 100 * (risk / limit_price)
        if trail_price < 0.1 and keys.global_risk_reward["use_trailing_stop"]:
            print(f"Accountant: trail_price is {trail_price}% it should be at least 0.1%")
            return 0

        # the maximum allowed loss for this position based on percentage of account cash
        global_risk = keys.global_account_risk['position_risk_percentage']/100
        min_account_balance = keys.global_account_risk["min_acct_balance"]
        max_portfolio_value = keys.global_account_risk['max_portfolio_value_to_use_for_trading']

        if stop_loss_amount:
            global_risk = stop_loss_amount

        account = tools.get_account()
        cash = float(account.buying_power)
        limit_price = float(limit_price)

        # 100,000 - 25,000 ==> 75,000
        actual_portfolio_value = float(account.equity) - min_account_balance

        # make sure we do not use more than required
        actual_portfolio_value = max_portfolio_value \
            if max_portfolio_value < actual_portfolio_value else actual_portfolio_value

        # max we can allot to this position - 75,000 * 0.01 ==> 750
        max_position_risk = global_risk * actual_portfolio_value

        qty = round(max_position_risk/risk)
        cost = (qty * limit_price)

        if cost <= cash:   # or qty >= 1:
            return qty

        # second attempt
        qty = round((cash * 0.80) / limit_price)
        if qty > 0:
            print("Accountant: reducing quantity to accomodate trade")
            return qty

        print("Accountant: not enough cash: required ${:,.2f} balance is  ${:,.2f}".format(cost, cash))
        return 0

    except Exception as err:
        print("accountant error in compute_quantity_to_buy or sell: {}".format(err))
        return 0


# Returns stop entry target qty to buy and their corresponding ATRs
def get_set(symbol, position_side, data_frame=None, entry_price=None):
    try:

        entry_price = entry_price if entry_price else tools.current_price(symbol=symbol)
        entry_price = round(entry_price, 2)
        target_atr = None

        if data_frame is None:
            data_frame = tools.get_symbol_aggregates(symbol=symbol)

        atr = round(data_frame['ATR'].iloc[-1], 2)

        atr_stop_multiplier = keys.global_risk_reward['risk']
        risk_per_share = round(atr_stop_multiplier * atr, 2)

        stop = entry_price - risk_per_share if position_side == PositionSide.LONG else entry_price + risk_per_share
        stop = round(stop, 2)

        atr_target_multiplier = keys.global_risk_reward['reward']
        reward_per_share = round(atr * atr_target_multiplier, 2)

        target = entry_price + reward_per_share if position_side == PositionSide.LONG else entry_price - reward_per_share
        target = round(target, 2)

        # Pass position_side to compute_quantity_to_buy_equal_risk to limit longs and shorts
        qty_to_buy = compute_quantity_to_buy_equal_risk(symbol=symbol, position_side=position_side,
                                                        limit_price=entry_price, risk=risk_per_share)

        position_data = {"stop_price": stop, "entry_price": entry_price, "target_price": target,
                         "stop_atr": atr, "target_atr": atr, "qty_to_buy": qty_to_buy, "atr_risk": risk_per_share}

        return position_data

    except Exception as err:
        print("GET_SET - ERROR ==> {} as {}".format(symbol, err))


def create_bracket_order(symbol, position_entry_side, limit_price=None, tp_price=None, time_in_force='gtc', client_order_id=None,
                         order_type=OrderType.LIMIT):
    stop_loss_type = global_risk_reward['stop_loss_type']
    stop_limit_offset = global_risk_reward['stop_limit_offset']
    this_order = None

    try:
        # Generate a unique client_order_id if not provided
        time_stamp = tools.get_time_stamp() + str(random.randint(1, 100000))
        if client_order_id is None:
            client_order_id = "{}_bracket_{}_{}".format(position_entry_side, symbol, time_stamp)

        # Determine the position side based on the order side
        order_side = OrderSide.BUY if position_entry_side == PositionSide.LONG else OrderSide.SELL

        # Get the set values for the order
        my_set = get_set(symbol=symbol, position_side=position_entry_side, entry_price=limit_price)
        sl_price = my_set["stop_price"]
        tp_price = tp_price if tp_price else my_set["target_price"]
        qty = my_set["qty_to_buy"]
        limit_price = my_set["entry_price"]

        # Adjust the stop limit price based on the side of the order using keys dict
        sl_limit_price = sl_price - stop_limit_offset if order_side == OrderSide.BUY else sl_price + stop_limit_offset

        if qty > 0:
            # Place the bracket order using the tools module
            this_order = tools.place_bracket_order(
                symbol=symbol,
                quantity=qty,
                side=order_side,
                entry_order_type=order_type,
                limit_price=limit_price if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) else None,
                take_profit=tp_price,
                stop_loss=sl_price,
                stop_limit_price=sl_limit_price if stop_loss_type == 'stop_limit' else None,
                time_in_force=time_in_force,
                client_order_id=client_order_id
            )
        else:
            print('[Bracket Order - Accountant] {} not enough funds to buy'.format(symbol))

        return this_order

    except Exception as err:
        print("Create Bracket Order ==> {} and err {}".format(symbol, err))
        return err


def create_oco_order(symbol, time_in_force='gtc', client_order_id=None):
    # Get positions and determine side and entry price
    positions = tools.get_positions(symbol=symbol)
    if not positions:
        print(f"No positions found for {symbol}")
        return None

    # Assuming we are only working with the first position for the given symbol
    position = positions[0]
    qty = abs(int(position.qty))  # Ensure quantity is a whole number
    entry_price = float(position.avg_entry_price)
    position_side = position.side
    exit_side = OrderSide.SELL if position_side == PositionSide.LONG else OrderSide.BUY

    try:
        # Generate a client order ID if not provided
        if client_order_id is None:
            time_stamp = tools.get_time_stamp() + str(tools.random.randint(1, 100000))
            client_order_id = f"{exit_side}_{client_order_id}_{symbol}_{time_stamp}"

        # Get necessary set values
        my_set = get_set(symbol=symbol, entry_price=entry_price, position_side=position_side)
        sl_price = my_set["stop_price"]
        target_price = my_set["target_price"]

        # Determine stop loss type and offset from global_risk_reward
        stop_loss_type = global_risk_reward.get("stop_loss_type", OrderType.STOP_LIMIT)
        stop_limit_offset = global_risk_reward.get("stop_limit_offset", 0.01)

        stop_limit_offset = -1 * stop_limit_offset if exit_side == OrderSide.SELL else stop_limit_offset

        this_order = place_oco_order(
                symbol=symbol,
                quantity=qty,
                side=exit_side,
                tp_price=target_price,
                sl_price=sl_price,
                time_in_force=time_in_force,
                stop_limit_price=round(sl_price + stop_limit_offset,
                                       2) if stop_loss_type == OrderType.STOP_LIMIT else None,
                client_order_id=f"{client_order_id}_"
            )

        return this_order

    except Exception as err:
            print("Create OCO Order ==> {} and err {}".format(symbol, err))
            return err


def create_order(symbol, position_entry_side, entry_limit_price=None, time_in_force='gtc', client_order_id=None, order_type=OrderType.LIMIT):
    this_order = None
    try:
        time_stamp = tools.get_time_stamp() + str(tools.random.randint(1, 100000))
        if client_order_id is None:
            client_order_id = "{}_acccreatorder_{}_{}".format(position_entry_side, symbol, time_stamp)

        my_set = get_set(symbol=symbol, position_side=position_entry_side, entry_price=entry_limit_price)
        sl_price = my_set["stop_price"]
        tp_price = my_set["target_price"]
        qty = my_set["qty_to_buy"]
        limit_price = my_set["entry_price"]

        limit_price = None if order_type == OrderType.MARKET else limit_price

        '''
        ask = tools.current_price(symbol=symbol, ask=True)
        bid = tools.current_price(symbol=symbol, bid=True)
        spread = tools.current_price(symbol=symbol, spread=True)
        print("Bracket_orders: Ask [{}] Bid [{}] difference [{}]".format(ask, bid, spread))
        '''

        order_side = OrderSide.BUY if position_entry_side == PositionSide.LONG else OrderSide.SELL
        if qty > 0:
            place_order(symbol=symbol, order_type=order_type, quantity=qty, side=order_side,
                        limit_price=limit_price,
                        time_in_force=time_in_force, client_order_id=client_order_id)
        else:
            print('[Simple Order - Accountant] {} not enough funds to buy'.format(symbol))

        return this_order

    except Exception as err:
        print("Accountant: create_order, Create Simple Order ==> {} and err {}".format(symbol, err))
        return err


def create_split_oco_orders(symbol, data_frame=None, time_in_force=TimeInForce.GTC, client_order_id='OCO'):
    # Get positions and determine side and entry price
    positions = tools.get_positions(symbol=symbol)
    if not positions:
        print(f"No positions found for {symbol}")
        return None

    # Assuming we are only working with the first position for the given symbol
    position = positions[0]
    qty = int(position.qty)  # Ensure quantity is a whole number
    entry_price = float(position.avg_entry_price)
    position_side = position.side
    exit_side = OrderSide.SELL if position_side == position_side.LONG else OrderSide.BUY

    this_order = None

    try:
        # Generate a client order ID if not provided
        if client_order_id is None:
            time_stamp = tools.get_time_stamp() + tools.random.randint(1, 100000)
            client_order_id = f"{exit_side}_{client_order_id}_{symbol}_{time_stamp}"

        # Get necessary set values
        my_set = get_set(symbol=symbol, entry_price=entry_price, position_side=position_side)
        sl_price = my_set["stop_price"]
        target_atr = my_set["target_atr"]
        target_base_price = entry_price

        # Retrieve ATR target multipliers from keys
        atr_multipliers = [global_split_order[f'reward_{i}'] for i in range(1, 5)]

        # Calculate reward per share and targets
        rewards_per_share = [round(target_atr * multiplier, 2) for multiplier in atr_multipliers]
        targets = [
            round(target_base_price + reward if position_side == position_side.LONG else target_base_price - reward, 2)
            for reward in rewards_per_share
        ]

        # Ensure the targets are logically correct
        if position_side == position_side.LONG:
            if any(target <= sl_price for target in targets):
                print(f"Error: Take profit prices {targets} must be greater than stop loss price {sl_price}")
                return None
        else:
            if any(target >= sl_price for target in targets):
                print(f"Error: Take profit prices {targets} must be less than stop loss price {sl_price}")
                return None

        qty = abs(qty)
        # Retrieve quantity distribution from keys
        qty_distribution = [global_split_order[f'qty_{i}'] for i in range(1, 4)]
        qty1, qty2, qty3 = [math.floor(qty * dist) for dist in qty_distribution]
        qty4 = qty - (qty1 + qty2 + qty3)  # Ensure the total quantity matches the available quantity

        qty_arr = [qty1, qty2, qty3, qty4]

        # Ensure there are no zero quantities
        qty_arr = [q for q in qty_arr if q > 0]

        # Determine stop loss type and offset from global_risk_reward
        stop_loss_type = global_risk_reward.get("stop_loss_type", OrderType.STOP_LIMIT)
        stop_limit_offset = global_risk_reward.get("stop_limit_offset", 0.01)

        if stop_loss_type == OrderType.STOP_LIMIT:
            stop_limit_offset = -1 * stop_limit_offset if exit_side == OrderSide.SELL else stop_limit_offset

        # Create OCO orders using the place_oco_order function from helper.py
        for i, qty_in in enumerate(qty_arr):
            place_oco_order(
                symbol=symbol,
                quantity=qty_in,
                side=exit_side,
                tp_price=targets[i],
                sl_price=sl_price,
                time_in_force=time_in_force,
                stop_limit_price=round(sl_price + stop_limit_offset, 2) if stop_loss_type == OrderType.STOP_LIMIT else None,
                client_order_id=f"{client_order_id}_{i+1}"
            )

        return this_order

    except Exception as err:
        print(f"create_split_oco_orders Order ==> {symbol} and err {err}")
        return err


def create_split_bracket_orders(symbol, position_entry_side, order_type, entry_limit_price=None, data_frame=None, time_in_force=TimeInForce.GTC, client_order_id='bracket'):
    this_order = None

    try:
        # Generate a client order ID if not provided
        if client_order_id is None:
            time_stamp = tools.get_time_stamp() + tools.random.randint(1, 100000)
            client_order_id = f"{position_entry_side}_{client_order_id}_{symbol}_{time_stamp}"

        # Get necessary set values
        my_set = get_set(symbol=symbol, entry_price=entry_limit_price, position_side=position_entry_side)
        sl_price = my_set["stop_price"]
        target_atr = my_set["target_atr"]
        target_base_price = my_set["entry_price"]
        qty = my_set["qty_to_buy"]

        # order_type = OrderType.MARKET if entry_limit_price is None else OrderType.LIMIT
        order_side = OrderSide.BUY if position_entry_side == PositionSide.LONG else OrderSide.SELL

        # Retrieve ATR target multipliers from keys
        atr_multipliers = [global_split_order[f'reward_{i}'] for i in range(1, 5)]

        # Calculate reward per share and targets
        rewards_per_share = [round(target_atr * multiplier, 2) for multiplier in atr_multipliers]
        targets = [
            round(target_base_price + reward if position_entry_side == PositionSide.LONG else target_base_price - reward, 2)
            for reward in rewards_per_share
        ]

        qty = abs(qty)
        # Retrieve quantity distribution from keys
        qty_distribution = [global_split_order.get(f'qty_{i}', 0) for i in range(1, 5)]
        qty1, qty2, qty3 = [math.floor(qty * dist) for dist in qty_distribution[:3]]
        qty4 = qty - (qty1 + qty2 + qty3)  # Ensure the total quantity matches the available quantity

        qty_arr = [qty1, qty2, qty3, qty4]

        # Ensure there are no zero quantities
        qty_arr = [q for q in qty_arr if q > 0]

        # Determine stop loss type and offset from global_risk_reward
        stop_loss_type = global_risk_reward.get("stop_loss_type", OrderType.STOP_LIMIT)
        stop_limit_offset = global_risk_reward.get("stop_limit_offset", 0.01)

        if stop_loss_type == OrderType.STOP_LIMIT:
            stop_limit_offset = -1 * stop_limit_offset if position_entry_side == PositionSide.LONG else stop_limit_offset

        # Create bracket orders using the place_bracket_order function from helper.py
        for i, qty_in in enumerate(qty_arr):
            place_bracket_order(
                symbol=symbol,
                quantity=qty_in,
                side=order_side,
                entry_order_type=order_type,
                take_profit=targets[i],
                stop_loss=sl_price,
                time_in_force=time_in_force,
                limit_price=entry_limit_price if order_type in (OrderType.LIMIT, OrderType.STOP_LIMIT) else None,
                stop_limit_price=round(sl_price + stop_limit_offset, 2) if stop_loss_type == OrderType.STOP_LIMIT else None,
                client_order_id=f"{client_order_id}_{i+1}"
            )

        return this_order

    except Exception as err:
        print(f"create_split_bracket_orders Order ==> {symbol} and err {err}")
        return err
