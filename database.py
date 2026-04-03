import sqlite3
import helper as tools

from sqlite3 import Error


def create_connection(db_file='simple.db'):
    """ create a database connection to the SQLite database
        specified by the db_file
    :param db_file: database file
    :return: Connection object or None
    """
    try:
        conn = sqlite3.connect(db_file)
        # print("Opened database successfully {}".format(db_file))

        return conn
    except Error as e:
        print(e)
        return None


def initialize_tables():
    conn = create_connection()

    create_analysis_table(conn)
    create_orders_table(conn)
    create_account_table(conn)
    create_watch_list_table(conn)
    create_positions_table(conn)
    create_position_insight_table(conn)
    create_strategy_insight_table(conn)
    conn.commit()
    conn.close()


def create_analysis_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "ANALYSIS" (
                            "ANALYSIS_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                            "SYMBOL"	TEXT NOT NULL,
                            "STRATEGY_USED"	TEXT NOT NULL,
                            "FRACTAL_NUMBER" INTEGER,
                            "TIME_FRAME" TEXT,
                            "SMA_50" REAL,
                            "SMA_150" REAL,
                            "SMA_200" REAL,
                            "RSI" REAL,
                            "stock_fastk" REAL,
                            "stock_fastd" REAL,
                            "SAR" REAL,
                            "ATR" REAL,
                            "FRACTAL" TEXT,
                            "prev_day_candle" TEXT,
                            "SHORT_TARGET"	REAL,
                            "LONG_TARGET"	REAL,
                            "SHORT_ATR"	REAL,
                            "LONG_ATR"	REAL,
                            "STEPS_TO_LONG"	REAL,
                            "STEPS_TO_SHORT"	REAL,
                            "PROFIT_PERCENT_LONG" REAL,
                            "PROFIT_PERCENT_SHORT" REAL,
                            "DAILY_VOLUME"	TEXT,
                            "ANALYSIS_DATE"	TEXT,
                            "EXECUTED"	TEXT DEFAULT 'NONE',
                            "EXECUTED_DATETIME"	TEXT
                        );''')
        print("Analysis Table created successfully")

        str_today = tools.get_string_date(0)

        conn.cursor().execute("delete from analysis where analysis_date < '{}';".format(str_today))

        print("Deleted all analysis older than {}".format(str_today))

    except Error as e:
        print(e)


def create_orders_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "Orders" (
                        "ORDER_ID"	TEXT NOT NULL UNIQUE,
                        CLIENT_ORDER_ID TEXT UNIQUE,
                        "SYMBOL"	TEXT,
                        "QTY"	TEXT,
                        "FILLED_QTY"	TEXT,
                        "SIDE"	TEXT,
                        "TYPE"	TEXT,
                        "TIME_IN_FORCE"	TEXT,
                        "LIMIT_PRICE"	TEXT,
                        "STOP_PRICE"	TEXT,
                        "FILLED_AVG_PRICE"	TEXT,
                        "SUBMITTED_AT"	TEXT,
                        "FILLED_AT"	TEXT,
                        "CANCELED_AT"	TEXT,
                        "CREATED_AT"	TEXT,
                        "UPDATED_AT"	TEXT,
                        "EXPIRED_AT"	TEXT,
                        "ASSET_ID"	TEXT,
                        "ASSET_CLASS"	TEXT,
                        "FAILED_AT"	TEXT,
                        "STATUS"	TEXT,
                        PRIMARY KEY("ORDER_ID")
                    );''')

        print("Orders Table created successfully")
    except Error as e:
        print(e)


def create_account_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "Account" (
                        "ACCOUNT_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                        "status" TEXT,
                        "currency" TEXT,
                        "buying_power"  TEXT,
                        "cash" TEXT,
                        "portfolio_value" TEXT,
                        "max_portfolio_value_today"	TEXT DEFAULT -1,
                        "min_portfolio_value_today"	TEXT DEFAULT 100000000,
                        "pattern_day_trader" TEXT,
                        "trade_suspended_by_user" TEXT,
                        "trading_blocked" TEXT,
                        "transfers_blocked" TEXT,
                        "account_blocked" TEXT,
                        "created_at" TEXT,
                        "shorting_enabled" TEXT,
                        "multiplier" TEXT,
                        "long_market_value" TEXT,
                        "short_market_value" TEXT,
                        "equity" TEXT,
                        "last_equity" TEXT,
                        "initial_margin" TEXT,
                        "maintenance_margin" TEXT,
                        "daytrade_count" TEXT,
                        "sma" TEXT,
                        "updated_date" TEXT UNIQUE,
                        "last_updated_date_time" TEXT,
                        "max_value_updated_time"	TEXT,
                        "min_value_updated_time"	TEXT
                        ); ''')

        print("Account Table created successfully")
    except Error as e:
        print(e)


def create_watch_list_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "Watch_List" (
                        "ACCOUNT_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                        "symbols" TEXT,
                        "updated_date" TEXT UNIQUE,
                        "last_updated_date_time" TEXT
                        ); ''')

        print("create_watch_list_table Table created successfully")
    except Error as e:
        print(e)


def create_positions_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "POSITIONS" (
                        "POSITION_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                        "SYMBOL"	TEXT UNIQUE,
                        "STOP_ATR"	NUMERIC,
                        "TARGET_ATR"	NUMERIC,
                        "SIDE"	TEXT,
                        "STOP"	NUMERIC,
                        "ENTRY"	REAL,
                        "TARGET"	NUMERIC,
                        "TARGET_DATE"	TEXT
                    );''')

        print("Positions Table created successfully")
    except Error as e:
        print(e)


def create_position_insight_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "POSITION_INSIGHT" (
                        "POSITION_INSIGHT_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                        "SYMBOL"	TEXT,
                        "SIDE"	TEXT,
                        "TIME_FRAME"	TEXT,
                        "STOP_ATR"	NUMERIC,
                        "TARGET_ATR"	NUMERIC,
                        "STOP"	REAL,
                        "ENTRY"	REAL,
                        "TARGET"	NUMERIC,
                        "STOP_ATR_MULTIPLIER"	NUMERIC,
                        "TARGET_ATR_MULTIPLIER"	NUMERIC,
                        "MAX_ATR_MULTIPLIER_REACHED"	NUMERIC,
                        "MIN_ATR_MULTIPLIER_REACHED"	NUMERIC,
                        "CURRENT_STOP_MULTIPLIER" 	NUMERIC,
                        "CURRENT_MULTIPLIER_REACHED"	NUMERIC,
                        "STATUS"	TEXT,
                        "NOTES" TEXT,
                        "LAST_UPDATED_TIME" TEXT,
                        "CREATED_DATE"	TEXT,
                        "CREATED_TIME"	TEXT
                    );''')

        print("POSITION_INSIGHT Table created successfully")
    except Error as e:
        print(e)


def create_strategy_insight_table(conn):
    try:
        conn.execute('''CREATE TABLE IF NOT EXISTS "STRATEGY_INSIGHT" (
                        "STRATEGY_INSIGHT_ID"	INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT UNIQUE,
                        "POSITION_INSIGHT_ID"	INTEGER,
                        "STRATEGY_NAME" TEXT,
                        "ORDER_TYPE" TEXT,
                        "SYMBOL"	TEXT,
                        "SIDE"	TEXT,
                        "STOP"	NUMERIC,
                        "ENTRY"	NUMERIC,
                        "TARGET"	NUMERIC,
                        "STATUS"	TEXT,
                        "NOTES" TEXT,
                        "LAST_UPDATED_TIME" TEXT,
                        "CREATED_DATE"	TEXT,
                        "CREATED_TIME"	TEXT
                    );''')

        print("STRATEGY_INSIGHT Table created successfully")
    except Error as e:
        print(e)


def update_positions(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    try:
        sql = ''' INSERT INTO POSITIONS (SYMBOL, STOP_ATR, TARGET_ATR, SIDE, STOP, ENTRY, TARGET, TARGET_DATE)
                  VALUES(?,?,?,?,?,?,?,?) '''
        conn = create_connection()
        cur = conn.cursor()
        cur.execute(sql, target_list)
        conn.commit()
        # conn.close()
        return cur.lastrowid
    except Exception as err:
        print("Update Positions error: {}".format(err))


def create_position_insight(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    try:
        sql_update_old_status = ' UPDATE POSITION_INSIGHT SET STATUS = "{}" WHERE SYMBOL = "{}" '.format('closed',
                                                                                           target_list[0])

        sql = ''' INSERT INTO POSITION_INSIGHT (SYMBOL, SIDE, STOP_ATR, TARGET_ATR, TIME_FRAME, STOP, ENTRY, TARGET, STOP_ATR_MULTIPLIER, 
                TARGET_ATR_MULTIPLIER, MAX_ATR_MULTIPLIER_REACHED, MIN_ATR_MULTIPLIER_REACHED, STATUS,
                 LAST_UPDATED_TIME, CREATED_DATE, CREATED_TIME)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) '''
        conn = create_connection()
        cur = conn.cursor()
        cur.execute(sql_update_old_status)
        conn.commit()

        cur.execute(sql, target_list)
        conn.commit()
        # conn.close()
        return cur.lastrowid
    except Exception as err:
        print("create_position_insight error: {}".format(err))


def update_strategy_insight_to_filled(symbol):

    position_insight_id = get_position_insight_data(symbol, "position_insight_id")

    sql = ''' UPDATE STRATEGY_INSIGHT SET STATUS = "{}", POSITION_INSIGHT_ID = {}
     WHERE SYMBOL = "{}" AND STATUS <> "{}"  '''\
        .format("filled", position_insight_id,  symbol, "closed")

    conn = create_connection()
    cur = conn.cursor()
    cur.execute(sql)
    conn.commit()


def create_strategy_insight(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    try:

        sql_update_old_status = ' UPDATE STRATEGY_INSIGHT SET STATUS = "{}" WHERE SYMBOL = "{}" '.format('closed',
                                                                                           target_list[0])

        # symbol, side, strategy_name, order_type, entry_price, target_price, stop_price, notes, status, current_time, date, datetime
        sql = ''' INSERT INTO STRATEGY_INSIGHT (SYMBOL, SIDE, STRATEGY_NAME, ORDER_TYPE, ENTRY, TARGET, STOP, NOTES, STATUS,
                 CREATED_TIME, CREATED_DATE, LAST_UPDATED_TIME )
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?) '''

        conn = create_connection()
        cur = conn.cursor()
        cur.execute(sql_update_old_status)
        cur.execute(sql, target_list)
        conn.commit()
        # conn.close()
        return cur.lastrowid
    except Exception as err:
        print("create_strategy_insight error: {}".format(err))


def update_analysis(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    sql = ''' INSERT INTO ANALYSIS(SYMBOL, STRATEGY_USED, FRACTAL_NUMBER, time_frame, SMA_50, SMA_150, SMA_200, RSI, 
                        stock_fastk, stock_fastd, SAR, ATR, fractal,prev_day_candle, SHORT_TARGET, LONG_TARGET,SHORT_ATR,
                        LONG_ATR, STEPS_TO_LONG, STEPS_TO_SHORT, PROFIT_PERCENT_LONG, PROFIT_PERCENT_SHORT, DAILY_VOLUME, ANALYSIS_DATE)
              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) '''
    conn = create_connection()
    cur = conn.cursor()
    cur.execute(sql, target_list)
    conn.commit()
    # conn.close()
    return cur.lastrowid


def update_orders(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """

    sql = ''' REPLACE INTO ORDERS(order_id , client_order_id, created_at  , updated_at   , submitted_at   , filled_at , expired_at, 
                    canceled_at  , failed_at  , asset_id  , symbol  , asset_class  , qty  , filled_qty  , type  , side , 
                    time_in_force , limit_price , stop_price  , filled_avg_price  , status)
                  VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) '''
    conn = create_connection()
    cur = conn.cursor()
    cur.executemany(sql, target_list)
    conn.commit()
    # conn.close()
    return cur.lastrowid


def update_account(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    try:
        sql = ''' INSERT INTO Account(status, currency, buying_power, cash, portfolio_value, pattern_day_trader, 
                          trade_suspended_by_user, trading_blocked, transfers_blocked, account_blocked, created_at,
                          shorting_enabled, multiplier, long_market_value, short_market_value, equity, last_equity, 
                          initial_margin, maintenance_margin, daytrade_count, sma, updated_date, last_updated_date_time)
                      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) '''
        conn = create_connection()
        cur = conn.cursor()
        cur.executemany(sql, target_list)
        conn.commit()
        # conn.close()
        return cur.lastrowid
    except Exception as err:
        print("update_account - Account table already contains information for this date: {}".format(err))


def update_watch_list(target_list):
    """
    Create a new project into the projects table
    :param conn:
    :param target_list:
    :return: list id
    """
    try:
        sql = ''' INSERT INTO Watch_List(symbols, updated_date, last_updated_date_time)
                      VALUES(?,?,?) '''
        conn = create_connection()
        cur = conn.cursor()
        cur.executemany(sql, target_list)
        conn.commit()
        # conn.close()
        return cur.lastrowid
    except Exception as err:
        print("update_watch_list - Watch List table already contains information for this date: {}".format(err))


def analyzed_already(symbol, fractal_number, date=tools.get_string_date(0)):

    sql = ' SELECT * from ANALYSIS where SYMBOL = "{}" and ANALYSIS_DATE = "{}" and FRACTAL_NUMBER = {} '.format(symbol, date, fractal_number)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchone()


def get_position(symbol):
    conn = create_connection()
    sql = ' SELECT stop_atr, target_atr, stop, entry, target, side from POSITIONS where SYMBOL = "{}" '.format(symbol)
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchone()


def get_max_account_value(date):

    sql = ' SELECT max_portfolio_value_today from ACCOUNT where updated_date = "{}" '.format(date)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchone()


def get_account_value(date, column):

    sql = ' SELECT {} from ACCOUNT where updated_date = "{}" '.format(column, date)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchone()


def get_symbols(date, column):

    sql = ' SELECT {} from watch_list where updated_date = "{}" '.format(column, date)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchone()


def get_positions():

    sql = ' SELECT symbol, target_date from positions '.format()
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    return cur.fetchall()


def get_position_insight_data(symbol, column):

    sql = ' SELECT {} from position_insight where symbol = "{}" and status = "{}" '.format(column, symbol,  "open")
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    final_result = cur.fetchone()
    final_result = final_result if final_result is None else final_result[0]
    return final_result


def get_strategy_insight_data(symbol, column):

    sql = ' SELECT {} from strategy_insight where symbol = "{}" and status = "{}" '.format(column, symbol,  "initiated")
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    # conn.close()
    final_result = cur.fetchone()
    final_result = final_result if final_result is None else final_result[0]
    return final_result


def update_account_value(column, date, last_updated_dt, new_value):
    time_column = "last_updated_date_time"
    date_time_value = last_updated_dt
    current_time = str(tools.get_current_time())

    if column == "max_portfolio_value_today":
        time_column = "max_value_updated_time"
        date_time_value = current_time
    elif column == "min_portfolio_value_today":
        time_column = "min_value_updated_time"
        date_time_value = current_time

    sql = ' UPDATE Account SET {} = "{}", {} = "{}" ' \
          'where updated_date = "{}" '.format(column, new_value, time_column, date_time_value, date)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    conn.commit()
    # conn.close()
    return cur.fetchone()


def update_stop(symbol, new_stop):

    sql = ' UPDATE POSITIONS SET STOP = "{}" where SYMBOL = "{}" '.format(new_stop, symbol)
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    conn.commit()
    # conn.close()
    return cur.fetchone()


def update_position_insight(symbol, atr_dist_to_target, new_stop_distance):
    max_atr_multi = get_position_insight_data(symbol, 'MAX_ATR_MULTIPLIER_REACHED')
    min_atr_multi = get_position_insight_data(symbol, 'MIN_ATR_MULTIPLIER_REACHED')

    new_max = max(atr_dist_to_target, max_atr_multi)
    new_min = min(atr_dist_to_target, min_atr_multi)
    current_time = str(tools.get_current_time())

    sql = ' UPDATE POSITION_INSIGHT SET MAX_ATR_MULTIPLIER_REACHED = {}, ' \
          'MIN_ATR_MULTIPLIER_REACHED = {}, CURRENT_STOP_MULTIPLIER = {},' \
          ' CURRENT_MULTIPLIER_REACHED = {}, LAST_UPDATED_TIME = "{}" ' \
          'where SYMBOL = "{}" and STATUS = "{}"'.format(new_max, new_min, new_stop_distance,
                                                              atr_dist_to_target, current_time, symbol, "open")
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    conn.commit()
    # conn.close()
    return cur.fetchone()


def update_position_insight_notes(symbol, notes):
    old_notes = get_position_insight_data(symbol, 'notes')

    new_note = "{} ; {}".format(old_notes, notes) if old_notes else notes

    current_time = str(tools.get_current_time())

    sql = ' UPDATE POSITION_INSIGHT SET NOTES = "{}", LAST_UPDATED_TIME = "{}" ' \
          ' where SYMBOL = "{}" and STATUS = "{}"'.format(new_note, current_time, symbol, "open")
    conn = create_connection()
    cur = conn.cursor()
    result = cur.execute(sql)
    conn.commit()
    # conn.close()
    return cur.fetchone()


def delete_position(symbol=None):

    if symbol:
        sql = ''' DELETE FROM POSITIONS WHERE SYMBOL = "{}"'''.format(symbol)
        sql_2 = ''' UPDATE POSITION_INSIGHT SET STATUS = "{}" WHERE SYMBOL = "{}"'''.format("closed", symbol)
        sql_3 = ''' UPDATE STRATEGY_INSIGHT SET STATUS = "{}" WHERE SYMBOL = "{}" AND STATUS = "{}" '''.format("closed", symbol, "filled")
        #  probable should use where position_insight_id is not null
    else:
        sql = ''' DELETE FROM POSITIONS'''
        sql_2 = ''' UPDATE POSITION_INSIGHT SET STATUS = "{}" '''.format("closed")
        sql_3 = ''' UPDATE STRATEGY_INSIGHT SET STATUS = "{}" WHERE STATUS = "{}" '''.format("closed", "filled")

    conn = create_connection()
    cur = conn.cursor()
    cur.execute(sql)
    cur.execute(sql_2)
    cur.execute(sql_3)
    conn.commit()
    # conn.close()
    return cur.lastrowid


def delete_watch_list(updated_date=None):

    if updated_date:
        sql = ''' DELETE FROM WATCH_LIST WHERE updated_date = "{}"'''.format(updated_date)
    else:
        sql = ''' DELETE FROM WATCH_LIST'''.format(updated_date)
    conn = create_connection()
    cur = conn.cursor()
    cur.execute(sql)
    conn.commit()
    # conn.close()
    return cur.lastrowid