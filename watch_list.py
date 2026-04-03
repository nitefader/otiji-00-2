import helper
from datetime import datetime, timedelta
import pytz
import time


def is_watchlist_older_than(watchlist, hours):
    """Check if the watchlist is older than the specified number of hours in New York time."""
    ny_tz = pytz.timezone('America/New_York')
    now = datetime.now(ny_tz)  # Get current time in New York timezone

    # Convert the updated_at time of the watchlist to New York time
    updated_at_ny = watchlist.updated_at.astimezone(ny_tz)

    # Check if the time difference is greater than the specified hours
    return (now - updated_at_ny).total_seconds() > hours * 3600


def create_or_update_watchlist_with_age_check(name, hours=8, return_array=False):
    """Create or update a watchlist only if it is older than the specified number of hours."""
    watchlist = get_watchlist_by_name(name)
    if watchlist:
        # Check if the watchlist is older than the specified number of hours
        if is_watchlist_older_than(watchlist, hours):
            print(f"Watchlist '{name}' is older than {hours} hours. Updating...")
            tickers = helper.filter_tickers()  # Run filter_tickers() only if needed
            return create_or_update_watchlist(name, tickers, return_array)
        else:
            print(f"Watchlist '{name}' is not older than {hours} hours. No update needed.")
            return watchlist if not return_array else [asset.symbol for asset in watchlist.assets]
    else:
        # If watchlist does not exist, create it
        tickers = helper.filter_tickers()  # Run filter_tickers() when creating the watchlist for the first time
        return create_or_update_watchlist(name, tickers, return_array)


def get_watchlist_by_name(name, return_array=False):
    """Retrieve a watchlist by its name."""
    watchlists = helper.trading_client.get_watchlists()

    for watchlist in watchlists:
        if watchlist.name == name:
            watchlist = helper.trading_client.get_watchlist_by_id(watchlist.id)

            if return_array:
                return [asset.symbol for asset in watchlist.assets]

            return watchlist
    print(f"Watchlist '{name}' not found.")
    return None


def create_or_update_watchlist(name, tickers, return_array=False):
    """Create a new watchlist or update an existing one with new tickers."""
    watchlist = get_watchlist_by_name(name)
    if watchlist:
        update_data = helper.UpdateWatchlistRequest(symbols=tickers)
        updated_watchlist = helper.trading_client.update_watchlist_by_id(watchlist.id, update_data)
        print(f"Watchlist '{name}' updated.")

        if return_array:
            return [asset.symbol for asset in updated_watchlist.assets]
        return updated_watchlist

    else:
        watchlist_data = helper.CreateWatchlistRequest(name=name, symbols=tickers)
        new_watchlist = helper.trading_client.create_watchlist(watchlist_data)
        print(f"Watchlist '{name}' created.")

        if return_array:
            return [asset.symbol for asset in new_watchlist.assets]

        return new_watchlist


def add_remove_assets_in_watchlist(name, add_tickers=None, remove_tickers=None, return_array=False):
    """Add or remove assets from a watchlist by name."""
    watchlist = get_watchlist_by_name(name)
    if watchlist:
        current_symbols = {asset.symbol for asset in watchlist.assets} if watchlist.assets else set()

        if add_tickers:
            for ticker in add_tickers:
                if ticker not in current_symbols:
                    helper.trading_client.add_asset_to_watchlist_by_id(watchlist.id, ticker)
                    current_symbols.add(ticker)
                else:
                    print(f"Ticker '{ticker}' already exists in the watchlist.")

        if remove_tickers:
            for ticker in remove_tickers:
                if ticker in current_symbols:
                    helper.trading_client.remove_asset_from_watchlist_by_id(watchlist.id, ticker)
                    current_symbols.discard(ticker)
                else:
                    print(f"Ticker '{ticker}' not found in the watchlist.")

        print(f"Assets updated in watchlist '{name}'.")

        if return_array:
            return [asset.symbol for asset in get_watchlist_by_name(name).assets]

        return get_watchlist_by_name(name)  # Return the updated watchlist
    else:
        print(f"Watchlist '{name}' not found.")
        return None


def delete_watchlist_by_name(name=None):
    """Delete a specific watchlist by name, or all watchlists if no name is provided."""
    watchlists = helper.trading_client.get_watchlists()

    if name:
        # Delete the specified watchlist
        watchlist = next((wl for wl in watchlists if wl.name == name), None)
        if watchlist:
            helper.trading_client.delete_watchlist_by_id(watchlist.id)
            print(f"Watchlist '{name}' deleted.")
        else:
            print(f"Watchlist '{name}' not found.")
    else:
        # Delete all watchlists
        for watchlist in watchlists:
            helper.trading_client.delete_watchlist_by_id(watchlist.id)
            print(f"Watchlist '{watchlist.name}' deleted.")


def watchlist_update_loop(name, hours=8):
    """Run the watchlist update process once, then sleep for 12 hours."""
    while True:
        create_or_update_watchlist_with_age_check(name, hours)
        print(f"Sleeping for 12 hours before the next update check...")
        time.sleep(12 * 3600)  # Sleep for 12 hours


def get_watch_list():
    create_or_update_watchlist_with_age_check(watchlist_name_all, hours=8)

    my_watchlist = get_watchlist_by_name(watchlist_name_all, return_array=True)

    print("Watchlist created or updated:", my_watchlist)
    return my_watchlist


# Start the update loop for the watchlist

watchlist_name_all = "day_trading_watchlist"
# initial_tickers = helper.filter_tickers(sp500_only=False)

# watchlist_update_loop(watchlist_name_all)


# initial_tickers = helper.filter_tickers()
# initial_tickers = ['ABNB', 'AVGO', 'CEG', 'CRWD', 'INTC', 'MU', 'NEM', 'NCLH', 'VST']

# # Create or update the watchlist
# my_watchlist = create_or_update_watchlist(watchlist_name_all, initial_tickers, return_array=True)
# print("Watchlist created or updated:", my_watchlist)
# Example usage