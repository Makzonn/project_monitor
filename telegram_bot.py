import requests

BOT_TOKEN = "  "
TELEGRAM_API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

def send_telegram_message(chat_id, text):
    if not chat_id:
        return
    payload = {'chat_id': chat_id, 'text': text, 'parse_mode': 'HTML'}
    try:
        requests.post(TELEGRAM_API_URL, json=payload, timeout=3)
    except:
        pass

def send_price_alert(chat_id, product_url, new_price):
    message = f"🔔 Цена упала!\n{product_url}\nНовая цена: {new_price} ₽"
    send_telegram_message(chat_id, message)