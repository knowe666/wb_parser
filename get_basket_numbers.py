import json
from time import sleep
import requests

with open('basket_numbers.json', "r") as f:
    BASKETS = json.load(f)


def check_url(number, id_art):
    url = f"https://basket-{number}.wbbasket.ru/vol{id_art}/part{id_art*100}/{id_art*100000}/info/ru/card.json"
    while True:
        try:
            data = requests.get(url)
            print(data.status_code, data.url)
            break
        except:
            sleep(2)
    return data.status_code


def worker():
    id_art = BASKETS[-1][1]
    number = len(BASKETS) +1
    step = 32
    status_code = check_url(number, id_art) # test req
    if status_code == 200:
        print("test OK")
    else:
        print('BAD test')
        return
    add_id = step
    old_id_art = id_art
    check_200 = False
    count_404 = 0
    while True:
        id_art += add_id
        status_code = check_url(number, id_art)
        if status_code == 200:
            check_200 = True
        elif status_code == 404:
            count_404 += 1
            if count_404 >= 30: # завершение парсинга из-за отсутствия карточек
                return
            if check_200:
                count_404 = 0
                while True:
                    add_id = add_id//2
                    if status_code == 404:
                        id_art -= add_id
                    elif status_code == 200:
                        id_art += add_id
                    else:
                        raise
                    status_code = check_url(number, id_art)
                    if add_id == 1:
                        if status_code == 200:
                            last_id = id_art
                        elif status_code == 404:
                            last_id = id_art -1
                        BASKETS.append([old_id_art+1, last_id])
                        print(f'added: basket №{number} (id {old_id_art+1} - {last_id}')
                        add_id = step
                        old_id_art = last_id
                        number += 1
                        check_200 = False
                        break


def main():
    worker()
    with open('basket_numbers.json', "w") as f:
        json.dump(BASKETS, f)


main()