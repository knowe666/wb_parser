from time import sleep
import pandas as pd
import json
import time
import requests

from fake_useragent import UserAgent
ua = UserAgent()

BASE_URL = "https://search.wb.ru/exactmatch/ru/common/v4/search"
with open('basket_numbers.json', "r") as f:
    BASKETS = json.load(f)


def cr_headers():
    return {
        'User-Agent': ua.random,
        'Accept': 'application/json',
        'Accept-Language': 'ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7'
    }


def get_basket_number(product_id):
    vol = product_id // 100000
    basket = 1
    for index, current in enumerate(BASKETS):
        if current[0] <= vol <= current[1]:
            basket = index + 1
            break
    if basket < 10:
        basket = f"0{basket}"
    return basket


def search_products(query, max_pages=10):
    all_products = []
    for page in range(1, max_pages + 1):
        params = {
            'appType': '1',
            'curr': 'rub',
            'dest': '-1257786',
            'query': query,
            'resultset': 'catalog',
            'page': page,
            'sort': 'popular',
            'spp': '30',
        }
        while True:
            err_count = 0
            response = requests.get(BASE_URL, headers=cr_headers(), params=params)
            if response.status_code == 429:
                err_count += 1
                time.sleep(3)
            elif err_count >= 10:
                print("10 попыток с кодом ошибки 429")
                break
            else:
                break
        response.raise_for_status()
        products = response.json().get('products', [])[:10]
        if not products:
            print(f"На странице {page} товаров нет, завершаем поиск")
            break
        print(f"Обрабатывается страница {page}, найдено товаров: {len(products)}")
        for product in products:
            print('product id:', product['id'])
            product_data = parse_product(product)
            if product_data:
                all_products.append(product_data)
        time.sleep(2)
    print(f"Всего собрано товаров: {len(all_products)}")
    return all_products


def parse_product(product):
    nm_id = product.get('id')
    basket_number = get_basket_number(nm_id)
    url = f"https://basket-{basket_number}.wbbasket.ru/vol{nm_id//100000}/part{nm_id//1000}/{nm_id}/info/ru/card.json"
    product_data = requests.get(url)
    if product_data.status_code == 404:
        basket_number = 1
        while True:
            try:
                if basket_number < 10:
                    url = f"https://basket-0{basket_number}.wbbasket.ru/vol{nm_id // 100000}/part{nm_id // 1000}/{nm_id}/info/ru/card.json"
                else:
                    url = f"https://basket-{basket_number}.wbbasket.ru/vol{nm_id // 100000}/part{nm_id // 1000}/{nm_id}/info/ru/card.json"
                product_data = requests.get(url)
                if product_data.status_code == 200:
                    product_data = product_data.json()
                    break
                elif product_data.status_code == 404:
                    pass
                else:
                    sleep(2)
                    continue
            except:
                sleep(2)
            basket_number += 1
    else:
        product_data = product_data.json()
    product_info = {
        'Ссылка на товар': f"https://www.wildberries.ru/catalog/{nm_id}/detail.aspx",
        'Артикул': nm_id,
        'Название': product.get('name', ''),
        'Цена': round(product['sizes'][0]['price']['product'] / 100, 2),
        'Описание': product_data.get('description', ''),
        'Ссылки на изображения': ', '.join([f"https://basket-{basket_number}.wbbasket.ru/vol{nm_id//10000}/part{nm_id//100}/{nm_id}/images/big/{i}.webp" for i in range(1, product.get('pics', 0))]),
        'Характеристики': json.dumps(product_data.get('options', ''), ensure_ascii=False, indent=2),
        'Название селлера': product.get('supplier', 0),
        'Ссылка на селлера': f"https://www.wildberries.ru/seller/{product.get('supplierId', 0)}",
        'Размеры товара': ', '.join([size['name'] for size in product.get('sizes', 0)]),
        'Остатки по товару': product.get('totalQuantity', 0),
        'Рейтинг': product.get('reviewRating', 0),
        'Количество отзывов': product.get('feedbacks', 0)
    }

    return product_info


def get_country_from_characteristics(characteristics_str):
    if not characteristics_str:
        return ''
    try:
        characteristics = json.loads(characteristics_str)
        for char in reversed(characteristics):
            if isinstance(char, dict):
                if 'Страна производства' in char['name']:
                    return char.get('value', '')
    except:
        pass
    return ''


def filter_products(products, min_rating=4.5, max_price=10000, country='Россия'):
    filtered = []

    for product in products:
        # Проверка рейтинга
        if float(product.get('Рейтинг', 0)) < min_rating:
            continue

        # Проверка цены
        if float(product.get('Цена', 0)) > max_price:
            continue

        # Проверка страны производства
        country_value = get_country_from_characteristics(product.get('Характеристики', ''))
        if country.lower() not in country_value.lower():
            continue

        filtered.append(product)

    print(f"Отфильтровано товаров: {len(filtered)}")
    return filtered


def save_to_excel(filename, data):
    """Сохранение данных в Excel"""
    if not data:
        print(f"Нет данных для сохранения в {filename}")
        return

    df = pd.DataFrame(data)

    # Сохраняем в Excel
    df.to_excel(filename, index=False)
    print(f"Данные сохранены в {filename}")

    # Вывод статистики
    print(f"\nСтатистика по файлу {filename}:")
    print(f"Всего товаров: {len(data)}")
    if 'Цена' in df.columns:
        print(f"Средняя цена: {df['Цена'].mean():.2f} руб.")
        print(f"Мин. цена: {df['Цена'].min():.2f} руб.")
        print(f"Макс. цена: {df['Цена'].max():.2f} руб.")
    if 'Рейтинг' in df.columns:
        print(f"Средний рейтинг: {df['Рейтинг'].mean():.2f}")


def main():
    print("=" * 60)
    print("ПАРСЕР WILDBERRIES")
    print("=" * 60)

    # Поиск товаров
    search_query = "пальто из натуральной шерсти"
    print(f"\nПоиск товаров по запросу: '{search_query}'")
    print("-" * 60)

    products = search_products(search_query, max_pages=5)

    if not products:
        print("Товары не найдены!")
        return

    # Сохраняем полный каталог
    print("\n" + "=" * 60)
    print("СОХРАНЕНИЕ ПОЛНОГО КАТАЛОГА")
    print("=" * 60)
    save_to_excel('wildberries_catalog_full.xlsx', products)

    # Фильтруем товары
    print("\n" + "=" * 60)
    print("ФИЛЬТРАЦИЯ ТОВАРОВ")
    print("=" * 60)
    print("Критерии фильтрации:")
    print(f"- Рейтинг ≥ 4.5")
    print(f"- Цена ≤ 10000 руб.")
    print(f"- Страна производства: Россия")

    filtered_products = filter_products(
        products,
        min_rating=4.5,
        max_price=10000,
        country='Россия'
    )

    # Сохраняем отфильтрованный каталог
    print("\n" + "=" * 60)
    print("СОХРАНЕНИЕ ОТФИЛЬТРОВАННОГО КАТАЛОГА")
    print("=" * 60)
    save_to_excel('wildberries_catalog_filtered.xlsx', filtered_products)

    print("\n" + "=" * 60)
    print("ПАРСИНГ ЗАВЕРШЕН!")
    print("=" * 60)
    print(f"Полный каталог: {len(products)} товаров")
    print(f"Отфильтрованный каталог: {len(filtered_products)} товаров")
    print("Файлы сохранены в текущей директории:")
    print("  - wildberries_catalog_full.xlsx")
    print("  - wildberries_catalog_filtered.xlsx")


if __name__ == "__main__":
    main()