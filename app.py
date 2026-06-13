
from flask import Flask, render_template, request, redirect, url_for, session
import db_access as db

from price_updater import get_wb_price, update_all_prices
from telegram_bot import send_telegram_message

from apscheduler.schedulers.background import BackgroundScheduler

import numpy as np
from sklearn.linear_model import LinearRegression


app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret-key-change'

# Инициализация БД

db.init_db()

# Обновление цен каждые 30 минут

scheduler = BackgroundScheduler()

scheduler.add_job(
    func=update_all_prices,
    trigger="interval",
    minutes=30
)

scheduler.start()


# Главная

@app.route('/')
def index():

    if 'user_id' in session:
        return redirect(url_for('profile'))

    return render_template('index.html')


# ЛОГИН

@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        user = db.get_user_by_credentials(username, password)

        if user:

            session['user_id'] = user['id']

            return redirect(url_for('profile'))

        else:
            return "Неверный логин или пароль", 400

    return render_template('login.html')


# РЕГИСТРАЦИЯ

@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        if db.user_exists(username):
            return "Логин уже занят", 400

        user_id = db.create_user(username, password)

        session['user_id'] = user_id

        return redirect(url_for('profile'))

    return render_template('register.html')


# ПРОФИЛЬ

@app.route('/profile', methods=['GET', 'POST'])
def profile():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    user = db.get_user_by_id(session['user_id'])

    if not user:
        session.clear()
        return redirect(url_for('login'))

    # POST

    if request.method == 'POST':

        # Telegram ID
        telegram_id = request.form.get('telegram_id')

        if telegram_id:

            db.update_telegram_id(user['id'], telegram_id)

            try:
                send_telegram_message(
                    telegram_id,
                    "✅ Telegram успешно подключен"
                )
            except:
                pass

        # Добавление товара
        product_url = request.form.get('product_url')

        if product_url:

            try:
                price = get_wb_price(product_url)
            except:
                price = None

            # если цена нашлась
            if price is not None:

                product_id = db.add_product(
                    user['id'],
                    product_url,
                    'wildberries',
                    price
                )

                db.add_price_history(product_id, price)

            else:

                db.add_product(
                    user['id'],
                    product_url,
                    'wildberries',
                    None
                )

        return redirect(url_for('profile'))

    # GET

    products = db.get_products_by_user(user['id'])

    return render_template(
        'profile.html',
        user=user,
        products=products
    )


# СТРАНИЦА ТОВАРА

@app.route('/product/<int:product_id>')
def product_page(product_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    product = db.get_product(product_id)

    if not product:
        return "Товар не найден", 404

    if product['user_id'] != session['user_id']:
        return "Нет доступа", 403

    history = db.get_price_history(product_id)

    dates = []
    prices = []

    for h in history:

        if h['timestamp']:

            dates.append(
                h['timestamp'].strftime('%Y-%m-%d')
            )

            prices.append(h['price'])

    # ML прогноз цены

    forecast_price = None

    if len(prices) >= 3:

        X = np.array(range(len(prices))).reshape(-1, 1)

        y = np.array(prices)

        model = LinearRegression()

        model.fit(X, y)

        next_day = len(prices)

        forecast_price = round(
            model.predict([[next_day]])[0],
            2
        )

    return render_template(
        'product.html',
        product=product,
        dates=dates,
        prices=prices,
        forecast=forecast_price
    )


# УДАЛЕНИЕ ТОВАРА

@app.route('/delete_product/<int:product_id>')
def delete_product(product_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    db.delete_product(
        product_id,
        session['user_id']
    )

    return redirect(url_for('profile'))


# ВЫХОД

@app.route('/logout')
def logout():

    session.clear()

    return redirect(url_for('index'))

# START

if __name__ == '__main__':

    app.run(debug=True)

