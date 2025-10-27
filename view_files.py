import json
import xml.etree.ElementTree as ET
from datetime import datetime


def view_json_file():
    """Красиво показывает содержимое JSON файла"""
    print("📖 СОДЕРЖИМОЕ BOOKSTORE.JSON")
    print("=" * 60)

    try:
        with open('bookstore.json', 'r', encoding='utf-8') as f:
            data = json.load(f)

        print(f"🏪 Магазин: {data['name']}")
        print(f"📊 Всего книг: {len(data['books'])}")
        print(f"👥 Всего авторов: {len(data['authors'])}")
        print(f"👤 Покупателей: {len(data['customers'])}")
        print(f"📦 Заказов: {len(data['orders'])}")

        print("\n👥 ПОКУПАТЕЛИ:")
        for customer in data['customers']:
            print(f"  • {customer['name']} (ID: {customer['customer_id']}) - Баланс: {customer['balance']} руб.")

        print("\n📚 КНИГИ В НАЛИЧИИ:")
        for book in data['books']:
            book_id = book['book_id']
            stock = data['inventory'].get(str(book_id), 0)
            author_name = next((a['name'] for a in data['authors'] if a['author_id'] == book['author_id']),
                               "Неизвестен")
            print(f"  • {book['title']:30} - {author_name:20} - {book['price']:4} руб. (осталось: {stock:2d})")

        print("\n📦 АКТИВНЫЕ ЗАКАЗЫ:")
        for order in data['orders']:
            customer_name = next((c['name'] for c in data['customers'] if c['customer_id'] == order['customer_id']),
                                 "Неизвестен")
            print(f"  • Заказ #{order['order_id']} - {customer_name} - {order['total']} руб.")
            for item in order['items']:
                book_title = next((b['title'] for b in data['books'] if b['book_id'] == item['book_id']), "Неизвестна")
                print(f"    📗 {book_title} - {item['quantity']} шт. = {item['total']} руб.")

    except Exception as e:
        print(f"❌ Ошибка чтения JSON: {e}")


def view_xml_file():
    """Красиво показывает содержимое XML файла"""
    print("\n📖 СОДЕРЖИМОЕ BOOKSTORE.XML")
    print("=" * 60)

    try:
        tree = ET.parse('bookstore.xml')
        root = tree.getroot()

        print(f"🏪 Магазин: {root.get('name')}")

        authors = root.find('authors')
        books = root.find('books')
        customers = root.find('customers')
        inventory = root.find('inventory')
        orders = []  # В XML пока нет заказов

        print(f"👥 Всего авторов: {len(authors.findall('author'))}")
        print(f"📊 Всего книг: {len(books.findall('book'))}")
        print(f"👤 Покупателей: {len(customers.findall('customer'))}")

        print("\n👥 ПОКУПАТЕЛИ:")
        for customer in customers.findall('customer'):
            name = customer.find('name').text
            cust_id = customer.find('id').text
            balance = customer.find('balance').text
            print(f"  • {name} (ID: {cust_id}) - Баланс: {balance} руб.")

        print("\n📚 КНИГИ В НАЛИЧИИ:")
        for book in books.findall('book'):
            book_id = book.find('id').text
            title = book.find('title').text
            author_id = book.find('author_id').text
            price = book.find('price').text

            # Находим имя автора
            author_name = "Неизвестен"
            for author in authors.findall('author'):
                if author.find('id').text == author_id:
                    author_name = author.find('name').text
                    break

            # Находим количество на складе
            stock = 0
            for stock_elem in inventory.findall('stock'):
                if stock_elem.get('book_id') == book_id:
                    stock = stock_elem.text
                    break

            print(f"  • {title:30} - {author_name:20} - {price:4} руб. (осталось: {stock:2s})")

    except Exception as e:
        print(f"❌ Ошибка чтения XML: {e}")


if __name__ == "__main__":
    view_json_file()
    view_xml_file()
    print("\n" + "=" * 60)
    print("✅ Просмотр завершен!")