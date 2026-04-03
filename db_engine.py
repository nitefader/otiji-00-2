import tinydb
import tinydb.operations as tdoperation
from tinydb import where
import helper

finder = tinydb.Query()
db = tinydb.TinyDB("trading_database.json")

Document = tinydb.database.Document

account_table = tinydb.TinyDB('account_table')
open_positions_table = tinydb.TinyDB('open_positions_table')
position_history_table = tinydb.TinyDB('position_history_table')
init_table = tinydb.TinyDB('init_table')

init_table.upsert(Document({"stop": True}, doc_id=1))


def set_run(true_false=True):
    date = helper.get_string_date()
    '''sets the value of the stop command for the algo'''
    init_table.upsert({"run": true_false}, finder.date == date)


def get_run():
    date = helper.get_string_date()

    result = init_table.search(tinydb.where("date") == date)
    if len(result) < 1:
        init_table.insert({"date": date, "run": True})

    value = init_table.get(where('date') == date)
    value = value['run']
    return value


def upsert_open_positions(symbol, stop, entry, target, side, atr):
    date = helper.get_date_time().strftime("%m/%d/%Y, %H:%M:%S")
    open_positions_table.upsert({"symbol": symbol, "side": side, "stop": stop,
                                 "entry": entry, "target": target, "atr": atr,
                                 "date": date}, finder.symbol == symbol)

    # Sample code
    # upsert_open_positions(symbol="TSLA", side="sell", stop=657.90,
    #                  entry=690.34, target=724.34, atr=7.5)


def symbol_in_open_position_table(symbol):
    return open_positions_table.contains(finder.symbol == symbol)


def account_table_init():
    date = helper.get_string_date()
    dt = helper.get_date_time().strftime("%m/%d/%Y, %H:%M:%S")

    result = account_table.search(tinydb.where("date") == date)
    if len(result) < 1:
        account_table.insert({"date": date, "last_equity": 0,
                                     "equity": 0, "balance_change": 0,
                                     "percent_change": 0.0, "max_equity_today": -10000000,
                                     "max_equity_dt": "", "min_equity_today": 999999999999,
                                     "min_equity_dt": "", "do_not_trade": True})


def update_account(display_data=True):
    account_table_init()
    date = helper.get_string_date()
    dt = helper.get_date_time().strftime("%m/%d/%Y, %H:%M:%S")

    account = helper.get_account()
    # Check our current balance vs. our balance at the last market close
    balance_change = float(account.equity) - float(account.last_equity)
    percent_change = round(balance_change/float(account.last_equity) * 100, 3)
    # if display_data is True:
    #     print('Today\'s portfolio balance change: ${} and percent change is %{}'.
    #           format(balance_change, percent_change))

    result = account_table.search(finder.date == date)
    max_eq = float(result[0]['max_equity_today'])
    min_eq = float(result[0]['min_equity_today'])
    max_dt = result[0]['max_equity_dt']
    min_dt = result[0]['min_equity_dt']

    if max_eq < float(account.equity):
        max_eq = account.equity
        max_dt = dt
    if min_eq > float(account.equity):
        min_eq = account.equity
        min_dt = dt

    value = account_table.upsert(
                                    {"date": date, "last_equity": account.last_equity,
                                        "equity": account.equity, "balance_change": balance_change,
                                        "percent_change": percent_change,
                                        "max_equity_today": max_eq, "max_equity_dt": max_dt,
                                        "min_equity_today": min_eq, "min_equity_dt": min_dt
                                     },
                                    finder.date == date
                                )

    max_percent_today = round((float(max_eq)-float(account.last_equity)) / float(account.last_equity) * 100, 3)

    return {"date": date, "last_equity": account.last_equity,
            "equity": account.equity, "balance_change": balance_change,
            "percent_change": percent_change,
            "max_percent_today": max_percent_today,
            "max_equity_today": max_eq, "max_equity_dt": max_dt,
            "min_equity_today": min_eq, "min_equity_dt": min_dt
          }


'''
    https://tinydb.readthedocs.io/en/latest/usage.html#handling-data

    db.upsert({'name': 'John', 'logged-in': True}, User.name == 'John')

    db.update({'foo': 'bar'})

    db.insert(Document({'name': 'John', 'age': 22}, doc_id=12))
    db.upsert(Document({'name': 'John', 'logged-in': True}, doc_id=12))
    db.update({'value': 2}, doc_ids=[1, 2])
    db.contains(doc_id=1)
    db.remove(doc_ids=[1, 2])
    db.get(doc_id=3)

    db.insert_multiple([
        {'name': 'John', 'age': 22},
        {'name': 'John', 'age': 37}])

    db.insert_multiple({'int': 1, 'value': i} for i in range(2))

    db.contains(User.name == 'John')
    db.count(User.name == 'John')


    table = db.table('table_name')
    table.insert({'value': True})
    table.all()
    for row in table:
        print(row)

'''
