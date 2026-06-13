import requests
import re
import db_access as db
from telegram_bot import send_price_alert

def get_ozon_price(url):
    try:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 "
                "(Windows NT 10.0; Win64; x64)"
            )
        }

        html = requests.get(
            url,
            headers=headers,
            timeout=15
        ).text

        match = re.search(
            r'"price":"([\d\s]+)"',
            html
        )

        if match:
            return float(
                match.group(1)
                .replace(" ", "")
                .replace(",", ".")
            )

        return None

    except Exception as e:
        print("OZON ERROR:", e)
        return None

def get_wb_price(url):
    try:
        match = re.search(r'/catalog/(\d+)/', url)

        if not match:
            return None

        nm_id = match.group(1)

        api_url = (
            f"https://card.wb.ru/cards/v2/detail?"
            f"appType=1&curr=rub&dest=-1257786&nm={nm_id}"
        )

        r = requests.get(
            api_url,
            headers={
                "User-Agent": "Mozilla/5.0"
            },
            timeout=10
        )

        data = r.json()

        print(data)

        products = data.get("data", {}).get("products", [])

        if not products:
            return None

        return products[0]["salePriceU"] / 100

    except Exception as e:
        print("WB ERROR:", e)
        return None
    

def get_price(url):

    if "wildberries.ru" in url:
        return get_wb_price(url)

    if "ozon.ru" in url:
        return get_ozon_price(url)

    return None

def update_all_prices():
    products = db.get_all_products()

    for prod in products:
        try:
            new_price = get_price(prod['url'])

            if new_price is None:
                print(f"Не удалось получить цену: {prod['url']}")
                continue

            old_price = prod['last_price']

            if old_price is None or float(new_price) != float(old_price):

                print(
                    f"Обновление товара {prod['id']}: "
                    f"{old_price} -> {new_price}"
                )

                db.add_price_history(prod['id'], float(new_price))
                db.update_product_price(prod['id'], float(new_price))

                if old_price is not None and new_price < old_price:
                    chat_id = db.get_user_telegram_id(prod['user_id'])

                    if chat_id:
                        send_price_alert(
                            chat_id,
                            prod['url'],
                            new_price
                        )

        except Exception as e:
            print(
                f"Ошибка обновления товара "
                f"{prod['id']}: {e}"
            )