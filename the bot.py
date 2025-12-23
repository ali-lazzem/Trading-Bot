import os
from dotenv import load_dotenv
import ccxt
import time
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('arbitrage_bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

load_dotenv('api.env')

apiKey = os.getenv('API_KEY')
apiSecret = os.getenv('API_SECRET')
apiPassphrase = os.getenv('API_PASSPHRASE')

# Initialize KuCoin exchange
exchange = ccxt.kucoin({
    'enableRateLimit': True,
    'apiKey': apiKey,
    'secret': apiSecret,
    'password': apiPassphrase,
    'timeout': 30000,
    'rateLimit': 1000,
})

def wait_for_order_completion(exchange, order_id, max_wait=60):
    """Wait for order to complete with timeout"""
    start_time = time.time()
    while time.time() - start_time < max_wait:
        try:
            order = exchange.fetch_order(order_id)
            status = order['status']
            
            if status == 'closed':
                logger.info(f"Order {order_id} has been completed.")
                return True, order
            elif status == 'canceled':
                logger.warning(f"Order {order_id} has been canceled.")
                return False, order
            elif status == 'failed':
                logger.error(f"Order {order_id} has failed.")
                return False, order
            
            time.sleep(1)
        except Exception as e:
            logger.error(f"Error checking order status: {e}")
            time.sleep(2)
    
    logger.warning(f"Order {order_id} timed out after {max_wait} seconds")
    return False, None

def get_market_price(exchange, symbol):
    """Get bid and ask prices for a symbol"""
    try:
        ticker = exchange.fetch_ticker(symbol)
        if ticker and 'bid' in ticker and 'ask' in ticker and ticker['bid'] and ticker['ask']:
            return ticker['bid'], ticker['ask']
        else:
            logger.warning(f"Invalid ticker data for symbol: {symbol}")
    except ccxt.NetworkError as e:
        logger.error(f"Network error for {symbol}: {e}")
    except ccxt.ExchangeError as e:
        logger.error(f"Exchange error for {symbol}: {e}")
    except Exception as e:
        logger.error(f"Error getting price for {symbol}: {e}")
    
    return None, None

def get_balance(coin):
    """Get available balance for a coin"""
    try:
        trading_balance = exchange.fetch_balance(params={'type': 'trade'})
        
        if coin in trading_balance:
            balance = trading_balance[coin]['free']
            logger.info(f"Available {coin} balance: {balance}")
            return balance
        else:
            logger.warning(f"No {coin} balance information found")
            return 0
    except Exception as e:
        logger.error(f"Error fetching balance for {coin}: {e}")
        return 0

def calculate_triangular_profit(prices, initial_amount, fee_rate, direction='normal'):
    """
    Calculate profit for triangular arbitrage
    
    Args:
        prices: tuple of (coin1_bid, coin1_ask, coin2_bid, coin2_ask, coin3_bid, coin3_ask)
        initial_amount: Starting amount in USDT
        fee_rate: Transaction fee rate
        direction: 'normal' or 'reverse'
    
    Returns: profit amount in USDT
    """
    coin1_bid, coin1_ask, coin2_bid, coin2_ask, coin3_bid, coin3_ask = prices
    
    if direction == 'normal':
        # Normal: USDT -> Coin1 -> Coin2 -> Coin3 -> USDT
        # Step 1: Buy Coin1 with USDT
        amount1 = (initial_amount / coin1_ask) * (1 - fee_rate)
        
        # Step 2: Buy Coin2 with Coin1
        amount2 = (amount1 / coin2_ask) * (1 - fee_rate)
        
        # Step 3: Buy Coin3 with Coin2
        amount3 = (amount2 / coin3_ask) * (1 - fee_rate)
        
        # Step 4: Sell Coin3 for USDT
        final_amount = amount3 * coin3_bid * (1 - fee_rate)
        
    else:  # reverse direction
        # Reverse: USDT -> Coin3 -> Coin2 -> Coin1 -> USDT
        # Step 1: Buy Coin3 with USDT
        amount3 = (initial_amount / coin3_ask) * (1 - fee_rate)
        
        # Step 2: Buy Coin2 with Coin3
        amount2 = (amount3 / coin2_ask) * (1 - fee_rate)
        
        # Step 3: Buy Coin1 with Coin2
        amount1 = (amount2 / coin1_ask) * (1 - fee_rate)
        
        # Step 4: Sell Coin1 for USDT
        final_amount = amount1 * coin1_bid * (1 - fee_rate)
    
    profit = final_amount - initial_amount
    profit_percentage = (profit / initial_amount) * 100 if initial_amount > 0 else 0
    
    return profit, profit_percentage, final_amount

def execute_triangular_arbitrage(prices, symbols, initial_amount, fee_rate, direction='normal'):
    """
    Execute triangular arbitrage with limit orders
    
    Args:
        prices: tuple of buy/sell prices for each step
        symbols: tuple of symbols for each step
        initial_amount: Starting amount in USDT
        fee_rate: Transaction fee rate
        direction: 'normal' or 'reverse'
    """
    if direction == 'normal':
        # Normal direction: USDT -> Coin1 -> Coin2 -> Coin3 -> USDT
        symbol1, symbol2, symbol3 = symbols
        buy_price1, buy_price2, buy_price3 = prices
        
        # Calculate order amounts after fees
        amount1 = (initial_amount / buy_price1) * (1 - fee_rate)
        amount2 = (amount1 / buy_price2) * (1 - fee_rate)
        amount3 = (amount2 / buy_price3) * (1 - fee_rate)
        
        logger.info(f"Executing normal arbitrage:")
        logger.info(f"Step 1: Buy {amount1:.6f} {symbol1} at {buy_price1}")
        logger.info(f"Step 2: Sell {amount1:.6f} {symbol1} -> Buy {amount2:.6f} {symbol2} at {buy_price2}")
        logger.info(f"Step 3: Sell {amount2:.6f} {symbol2} -> Buy {amount3:.6f} {symbol3} at {buy_price3}")
        
        # In practice, you would place actual orders here
        # For safety, we'll just log the execution plan
        return {
            'direction': 'normal',
            'steps': [
                {'action': 'buy', 'symbol': symbol1, 'amount': amount1, 'price': buy_price1},
                {'action': 'sell', 'symbol': symbol1, 'amount': amount1, 'price': buy_price2},
                {'action': 'sell', 'symbol': symbol2, 'amount': amount2, 'price': buy_price3}
            ]
        }
    
    else:
        # Reverse direction: USDT -> Coin3 -> Coin2 -> Coin1 -> USDT
        symbol1, symbol2, symbol3 = symbols
        buy_price3, buy_price2, buy_price1 = prices
        
        amount3 = (initial_amount / buy_price3) * (1 - fee_rate)
        amount2 = (amount3 / buy_price2) * (1 - fee_rate)
        amount1 = (amount2 / buy_price1) * (1 - fee_rate)
        
        logger.info(f"Executing reverse arbitrage:")
        logger.info(f"Step 1: Buy {amount3:.6f} {symbol3} at {buy_price3}")
        logger.info(f"Step 2: Sell {amount3:.6f} {symbol3} -> Buy {amount2:.6f} {symbol2} at {buy_price2}")
        logger.info(f"Step 3: Sell {amount2:.6f} {symbol2} -> Buy {amount1:.6f} {symbol1} at {buy_price1}")
        
        return {
            'direction': 'reverse',
            'steps': [
                {'action': 'buy', 'symbol': symbol3, 'amount': amount3, 'price': buy_price3},
                {'action': 'sell', 'symbol': symbol3, 'amount': amount3, 'price': buy_price2},
                {'action': 'sell', 'symbol': symbol2, 'amount': amount2, 'price': buy_price1}
            ]
        }

def parse_combination(combination_str):
    """Parse combination string into list of symbols"""
    symbols = combination_str.split(' -> ')
    if len(symbols) != 3:
        logger.error(f"Invalid combination format: {combination_str}")
        return None
    
    # Ensure all symbols are properly formatted (e.g., BTC/USDT)
    parsed_symbols = []
    for symbol in symbols:
        if '/' not in symbol:
            logger.warning(f"Symbol {symbol} missing '/', attempting to format")
            # Try to infer format - this is a simple guess
            if symbol.endswith('USDT'):
                parsed_symbols.append(f"{symbol[:-4]}/USDT")
            else:
                parsed_symbols.append(f"{symbol}/USDT")
        else:
            parsed_symbols.append(symbol)
    
    return parsed_symbols

def analyze_arbitrage_opportunities(combinations, available_usdt, fee_rate, min_profit_percentage=0.1):
    """Analyze all combinations for arbitrage opportunities"""
    opportunities = []
    
    for combination in combinations:
        symbols = parse_combination(combination)
        if not symbols:
            continue
        
        symbol1, symbol2, symbol3 = symbols
        
        # Get current market prices
        coin1_bid, coin1_ask = get_market_price(exchange, symbol1)
        coin2_bid, coin2_ask = get_market_price(exchange, symbol2)
        coin3_bid, coin3_ask = get_market_price(exchange, symbol3)
        
        # Check if all prices are available
        if None in [coin1_bid, coin1_ask, coin2_bid, coin2_ask, coin3_bid, coin3_ask]:
            logger.warning(f"Skipping {combination} due to missing prices")
            continue
        
        prices = (coin1_bid, coin1_ask, coin2_bid, coin2_ask, coin3_bid, coin3_ask)
        
        # Calculate profit for normal direction
        normal_profit, normal_percentage, normal_final = calculate_triangular_profit(
            prices, available_usdt, fee_rate, 'normal'
        )
        
        # Calculate profit for reverse direction
        reverse_profit, reverse_percentage, reverse_final = calculate_triangular_profit(
            prices, available_usdt, fee_rate, 'reverse'
        )
        
        # Check if either direction is profitable
        if normal_profit > 0 and normal_percentage >= min_profit_percentage:
            opportunities.append({
                'combination': combination,
                'direction': 'normal',
                'profit': normal_profit,
                'profit_percentage': normal_percentage,
                'final_amount': normal_final,
                'symbols': symbols,
                'prices': {
                    symbol1: {'bid': coin1_bid, 'ask': coin1_ask},
                    symbol2: {'bid': coin2_bid, 'ask': coin2_ask},
                    symbol3: {'bid': coin3_bid, 'ask': coin3_ask}
                }
            })
        
        if reverse_profit > 0 and reverse_percentage >= min_profit_percentage:
            opportunities.append({
                'combination': combination,
                'direction': 'reverse',
                'profit': reverse_profit,
                'profit_percentage': reverse_percentage,
                'final_amount': reverse_final,
                'symbols': symbols,
                'prices': {
                    symbol1: {'bid': coin1_bid, 'ask': coin1_ask},
                    symbol2: {'bid': coin2_bid, 'ask': coin2_ask},
                    symbol3: {'bid': coin3_bid, 'ask': coin3_ask}
                }
            })
    
    # Sort opportunities by profit percentage (highest first)
    opportunities.sort(key=lambda x: x['profit_percentage'], reverse=True)
    
    return opportunities

def main():
    """Main execution function"""
    logger.info("Starting Triangular Arbitrage Bot")
    
    # Load combinations from file
    try:
        with open('arbitrage_combinations.txt', 'r') as f:
            combinations = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        logger.info(f"Loaded {len(combinations)} combinations")
    except FileNotFoundError:
        logger.error("Combinations file not found. Creating sample file.")
        # Create sample combinations file
        sample_combinations = [
            "BTC/USDT -> ETH/BTC -> ETH/USDT",
            "ETH/USDT -> LTC/ETH -> LTC/USDT",
            "BTC/USDT -> XRP/BTC -> XRP/USDT"
        ]
        with open('arbitrage_combinations.txt', 'w') as f:
            for combo in sample_combinations:
                f.write(combo + '\n')
        combinations = sample_combinations
        logger.info("Created sample combinations file")
    
    # Get available balance
    available_usdt = get_balance('USDT')
    if available_usdt <= 0:
        logger.error("No USDT balance available")
        return
    
    # Set parameters
    fee_rate = 0.001  # 0.1% trading fee
    min_profit_percentage = 0.1  # Minimum 0.1% profit
    test_amount = min(available_usdt, 10)  # Test with small amount
    
    logger.info(f"Available USDT: ${available_usdt:.2f}")
    logger.info(f"Test amount: ${test_amount:.2f}")
    logger.info(f"Fee rate: {fee_rate*100:.1f}%")
    logger.info(f"Min profit percentage: {min_profit_percentage}%")
    
    # Analyze opportunities
    opportunities = analyze_arbitrage_opportunities(
        combinations, test_amount, fee_rate, min_profit_percentage
    )
    
    # Log results
    if opportunities:
        logger.info(f"Found {len(opportunities)} profitable opportunities:")
        
        with open('profitable_combinations.txt', 'a') as f:
            f.write(f"\n\n=== Analysis at {datetime.now().isoformat()} ===\n")
            
            for i, opp in enumerate(opportunities, 1):
                log_msg = (f"{i}. {opp['combination']} ({opp['direction']}) - "
                          f"Profit: ${opp['profit']:.4f} ({opp['profit_percentage']:.2f}%)")
                logger.info(log_msg)
                f.write(log_msg + '\n')
                
                # Execute the best opportunity (if any meet criteria)
                if i == 1 and opp['profit_percentage'] >= 0.5:  # Only execute if > 0.5%
                    logger.info(f"Executing best opportunity: {opp['combination']}")
                    
                    if opp['direction'] == 'normal':
                        execute_triangular_arbitrage(
                            (opp['prices'][opp['symbols'][0]]['ask'],
                             opp['prices'][opp['symbols'][1]]['ask'],
                             opp['prices'][opp['symbols'][2]]['ask']),
                            opp['symbols'],
                            test_amount,
                            fee_rate,
                            'normal'
                        )
                    else:
                        execute_triangular_arbitrage(
                            (opp['prices'][opp['symbols'][2]]['ask'],
                             opp['prices'][opp['symbols'][1]]['ask'],
                             opp['prices'][opp['symbols'][0]]['ask']),
                            opp['symbols'],
                            test_amount,
                            fee_rate,
                            'reverse'
                        )
    else:
        logger.info("No profitable opportunities found")
    
    logger.info("Arbitrage analysis complete")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)