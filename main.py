import telebot
import sqlite3
import os
from dotenv import load_dotenv

load_dotenv()
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

if not TELEGRAM_BOT_TOKEN:
    print("Ошибка: Токен Telegram бота не найден в файле .env")
    exit()

bot = telebot.TeleBot(TELEGRAM_BOT_TOKEN)
DATABASE_NAME = 'warehouse.db'


def get_db_connection():
    conn = sqlite3.connect(DATABASE_NAME)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
                   CREATE TABLE IF NOT EXISTS stock
                   (
                       item_name
                       TEXT
                       PRIMARY
                       KEY,
                       quantity
                       INTEGER
                   )
                   ''')
    conn.commit()
    conn.close()
    print("База данных инициализирована.")


def add_item_to_stock(item_name: str, quantity: int):
    conn = get_db_connection()
    cursor = conn.cursor()


    cursor.execute("SELECT quantity FROM stock WHERE item_name = ?", (item_name,))
    existing_quantity_row = cursor.fetchone()

    if existing_quantity_row:
        new_quantity = existing_quantity_row['quantity'] + quantity
        cursor.execute("UPDATE stock SET quantity = ? WHERE item_name = ?", (new_quantity, item_name))
        message = f"Количество '{item_name}' обновлено. Теперь на складе: {new_quantity}"
    else:
        cursor.execute("INSERT INTO stock (item_name, quantity) VALUES (?, ?)", (item_name, quantity))
        message = f"Добавлен новый товар: '{item_name}' в количестве: {quantity}"

    conn.commit()
    conn.close()
    return message


def take_item_from_stock(item_name: str, quantity: int):
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT quantity FROM stock WHERE item_name = ?", (item_name,))
    existing_quantity_row = cursor.fetchone()

    if not existing_quantity_row:
        conn.close()
        return f"Ошибка: Товара '{item_name}' нет на складе."

    current_quantity = existing_quantity_row['quantity']
    if current_quantity < quantity:
        conn.close()
        return f"Ошибка: На складе только {current_quantity} ед. '{item_name}', а вы пытаетесь списать {quantity}."

    new_quantity = current_quantity - quantity
    cursor.execute("UPDATE stock SET quantity = ? WHERE item_name = ?", (new_quantity, item_name))
    conn.commit()
    conn.close()
    return f"Списано {quantity} ед. '{item_name}'. Остаток: {new_quantity}"


def get_stock_status():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT item_name, quantity FROM stock ORDER BY item_name")
    items = cursor.fetchall()
    conn.close()

    if not items:
        return "Склад пуст."

    status_message = "Текущий статус склада:\n"
    for item in items:
        status_message += f"- {item['item_name']}: {item['quantity']} ед.\n"
    return status_message



@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message,
                 "Привет! Я бот для простого учета склада.\n"
                 "Доступные команды:\n"
                 "/add <название> <количество> - добавить товар или увеличить его количество (пример: /add бумага 10)\n"
                 "/take <название> <количество> - списать товар (пример: /take бумага 2)\n"
                 "/status - показать текущие остатки на складе")


@bot.message_handler(commands=['add'])
def handle_add(message):
    try:
        args = message.text.split(maxsplit=2)
        if len(args) != 3:
            raise ValueError("Неверный формат команды. Используйте: /add <название> <количество>")

        item_name = args[1].lower()
        quantity = int(args[2])

        if quantity <= 0:
            raise ValueError("Количество должно быть положительным числом.")

        response = add_item_to_stock(item_name, quantity)
        bot.reply_to(message, response)
    except ValueError as e:
        bot.reply_to(message, f"Ошибка: {e}\nПример: /add бумага 10")
    except Exception as e:
        bot.reply_to(message, f"Произошла непредвиденная ошибка при добавлении: {e}")


@bot.message_handler(commands=['take'])
def handle_take(message):
    try:
        args = message.text.split(maxsplit=2)
        if len(args) != 3:
            raise ValueError("Неверный формат команды. Используйте: /take <название> <количество>")

        item_name = args[1].lower()
        quantity = int(args[2])

        if quantity <= 0:
            raise ValueError("Количество должно быть положительным числом.")

        response = take_item_from_stock(item_name, quantity)
        bot.reply_to(message, response)
    except ValueError as e:
        bot.reply_to(message, f"Ошибка: {e}\nПример: /take бумага 2")
    except Exception as e:
        bot.reply_to(message, f"Произошла непредвиденная ошибка при списании: {e}")


@bot.message_handler(commands=['status'])
def handle_status(message):
    response = get_stock_status()
    bot.reply_to(message, response)



if __name__ == '__main__':
    init_db()
    print("Бот запущен и готов к работе...")
    bot.polling(none_stop=True)
