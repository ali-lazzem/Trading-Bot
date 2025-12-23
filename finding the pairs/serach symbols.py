import requests
from dotenv import load_dotenv
import os

load_dotenv('api.env')

API_KEY = os.getenv('API_KEY')
SECRET_KEY = os.getenv('API_SECRET')
PASSPHRASE = os.getenv('API_PASSPHRASE')
BASE_URL = 'https://api.kucoin.com'

# KuCoin API endpoint for getting all trading pairs
endpoint = 'https://api.kucoin.com/api/v1/symbols'

# Make the request
response = requests.get(endpoint)

# Check if the request was successful (status code 200)
if response.status_code == 200:
    # Parse the response JSON
    data = response.json()

    # Extract and print symbols containing 'BTC'
    desired_currency = 'BTC'
    filtered_symbols = [pair['symbol'] for pair in data['data'] if desired_currency in pair['symbol'].split('-')]

    
    print(filtered_symbols )
else:
    print(f"Error: {response.status_code} - {response.text}")
