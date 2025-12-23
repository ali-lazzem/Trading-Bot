import ccxt

def get_kucoin_price(exchange, symbol):
    try:
        ticker = exchange.fetch_ticker(symbol)
        return ticker['bid'], ticker['ask']
    except ccxt.NetworkError as e:
        print(f"Network error: {e}")
    except ccxt.ExchangeError as e:
        print(f"Exchange error: {e}")
    except Exception as e:
        print(f"An error occurred: {e}")

def triangular_arbitrage(btc_usd_bid, eth_usd_ask, eth_btc_bid, initial_usd, fee):
    # Buy ETH with USD (use ask price for buying)
    eth_buy = initial_usd / eth_usd_ask

    # Apply transaction fee for buying Ethereum
    eth_buy_after_fee = eth_buy * (1 - fee)

    # Buy BTC with ETH (use bid price for buying)
    btc_buy = eth_buy_after_fee * eth_btc_bid

    # Apply transaction fee for buying Bitcoin
    btc_buy_after_fee = btc_buy * (1 - fee)

    # Sell BTC for USD (use bid price for selling)
    btc_sell_usd = btc_buy_after_fee * btc_usd_bid

    # Apply transaction fee for selling Bitcoin
    btc_sell_usd_after_fee = btc_sell_usd * (1 - fee)

    # Calculate profit
    profit = btc_sell_usd_after_fee - initial_usd

    return profit

def reverse_triangular_arbitrage(btc_usd_bid, eth_btc_ask, eth_usd_bid, initial_usd, fee):
    # Buy BTC with USD (use bid price for buying)
    btc_buy = initial_usd / btc_usd_bid

    # Apply transaction fee for buying BTC
    btc_buy_after_fee = btc_buy * (1 - fee)

    # Sell ETH for BTC (use ask price for selling)
    eth_sell_btc = btc_buy_after_fee / eth_btc_ask

    # Apply transaction fee for selling ETH
    eth_sell_btc_after_fee = eth_sell_btc * (1 - fee)

    # Sell USD for ETH (use bid price for selling)
    usd_sell_eth = eth_sell_btc_after_fee * eth_usd_bid

    # Apply transaction fee for selling USD
    usd_sell_eth_after_fee = usd_sell_eth * (1 - fee)

    # Calculate profit
    profit = usd_sell_eth_after_fee - initial_usd

    return profit


def arb_logic():
    btc_usd_bid, btc_usd_ask = get_kucoin_price(exchange, symbol_to_check1)
    eth_btc_bid, eth_btc_ask = get_kucoin_price(exchange, symbol_to_check3)
    eth_usd_bid, eth_usd_ask = get_kucoin_price(exchange, symbol_to_check2)

    # Triangular Arbitrage
    triangle = triangular_arbitrage(btc_usd_bid, eth_usd_ask, eth_btc_bid, usd_initial, fee)
    if triangle == 0:
        print("No triangular arbitrage opportunity")
    else:
        print("Triangular Arbitrage Profit: ${:.2f}".format(triangle))

    # Reverse Triangular Arbitrage
    reverse_triangle = reverse_triangular_arbitrage(btc_usd_ask, eth_btc_ask, eth_usd_bid, usd_initial, fee)
    if reverse_triangle == 0:
        print("No reverse triangular arbitrage opportunity")
    else:
        print("Reverse Triangular Arbitrage Profit: ${:.2f}".format(reverse_triangle))

# Create the exchange object
exchange = ccxt.kucoin()

# Set the symbols
symbol_to_check1 = 'BTC/USDT'
symbol_to_check2 = 'ETH/USDT'
symbol_to_check3 = 'ETH/BTC'

usd_initial = 100  # Amount of money invested in USD
btc_initial = 0.00008  # Amount of Bitcoin invested

fee = 0.1 / 100  # Convert fee % to decimal

# Run the arbitrage logic
arb_logic()
