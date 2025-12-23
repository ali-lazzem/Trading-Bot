import json

def find_related_coins(coin_data, output_file):
    with open(coin_data, 'r') as file:
        data = json.load(file)

    with open(output_file, 'w') as output:
        for first_coin_key, first_coin_value in data.items():
            first_part_first_coin = first_coin_value["first_part"]
            second_part_first_coin = first_coin_value["second_part"]

            # Additional condition: "second_part" of the first coin should be "USDT"
            if second_part_first_coin != "USDT":
                continue

            for second_coin_key, second_coin_value in data.items():
                if first_part_first_coin == second_coin_value["second_part"]:
                    for third_coin_key, third_coin_value in data.items():
                        if (second_coin_value["first_part"] == third_coin_value["first_part"]
                                and third_coin_value["second_part"] == "USDT"
                                and first_coin_key != second_coin_key != third_coin_key):
                            # Construct the result line without quotes around coin names
                            result_line = "{}->{}->{}".format(first_coin_key.replace("'",""), second_coin_key.replace("'",""), third_coin_key.replace("'", ""))
                            print(result_line)
                            output.write(result_line + '\n')

if __name__ == "__main__":
    coin_data_file = "coin_data.json"
    output_file = "pairing options.txt"

    find_related_coins(coin_data_file, output_file)
