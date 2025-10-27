import json
import xml.etree.ElementTree as ET
import xml.dom.minidom as minidom


# ========== КЛАССЫ ИСКЛЮЧЕНИЙ ==========
class BookStoreError(Exception):
    """Базовое исключение для книжного магазина"""
    pass


class BookNotFoundError(BookStoreError):
    """Книга не найдена"""
    pass


class InsufficientFundsError(BookStoreError):
    """Недостаточно средств"""
    pass


class InsufficientStockError(BookStoreError):
    """Недостаточно книг в наличии"""
    pass


# ========== ОСНОВНЫЕ КЛАССЫ (7 КЛАССОВ) ==========
class Author:
    """Класс для представления автора книги"""

    def __init__(self, author_id, name):
        self.author_id = author_id
        self.name = name

    def to_dict(self):
        return {'author_id': self.author_id, 'name': self.name}

    @classmethod
    def from_dict(cls, data):
        return cls(data['author_id'], data['name'])


class Book:
    """Класс для представления книги"""

    def __init__(self, book_id, title, author, price):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.price = price

    def to_dict(self):
        return {
            'book_id': self.book_id,
            'title': self.title,
            'author_id': self.author.author_id,
            'price': self.price
        }

    @classmethod
    def from_dict(cls, data, authors_dict):
        author_id = data['author_id']
        if author_id not in authors_dict:
            raise BookStoreError(f"Автор с ID {author_id} не найден")
        author = authors_dict[author_id]
        return cls(data['book_id'], data['title'], author, data['price'])


class Customer:
    """Класс для представления покупателя"""

    def __init__(self, customer_id, name, balance=0.0):
        self.customer_id = customer_id
        self.name = name
        self.balance = balance

    def to_dict(self):
        return {'customer_id': self.customer_id, 'name': self.name, 'balance': self.balance}

    @classmethod
    def from_dict(cls, data):
        return cls(data['customer_id'], data['name'], data.get('balance', 0.0))


class OrderItem:
    """Класс для представления элемента заказа"""

    def __init__(self, book, quantity=1):
        self.book = book
        self.quantity = quantity
        self.total = book.price * quantity

    def to_dict(self):
        return {
            'book_id': self.book.book_id,
            'quantity': self.quantity,
            'total': self.total
        }


class Order:
    """Класс для представления заказа"""

    def __init__(self, order_id, customer):
        self.order_id = order_id
        self.customer = customer
        self.items = []
        self.total = 0

    def add_item(self, book, quantity=1):
        # Проверяем, есть ли уже такая книга в корзине
        for item in self.items:
            if item.book.book_id == book.book_id:
                item.quantity += quantity
                item.total = item.book.price * item.quantity
                self.total = sum(item.total for item in self.items)
                return

        # Если книги нет в корзине, добавляем новую позицию
        item = OrderItem(book, quantity)
        self.items.append(item)
        self.total = sum(item.total for item in self.items)

    def get_total_books_count(self):
        """Получить общее количество книг в заказе"""
        return sum(item.quantity for item in self.items)

    def to_dict(self):
        return {
            'order_id': self.order_id,
            'customer_id': self.customer.customer_id,
            'items': [item.to_dict() for item in self.items],
            'total': self.total
        }


class Inventory:
    """Класс для управления инвентарем"""

    def __init__(self):
        self.stock = {}

    def add_book(self, book, quantity):
        self.stock[book.book_id] = quantity

    def get_quantity(self, book_id):
        return self.stock.get(book_id, 0)

    def remove_book(self, book_id, quantity):
        if self.stock.get(book_id, 0) >= quantity:
            self.stock[book_id] -= quantity
            return True
        return False

    def to_dict(self):
        return self.stock

    def from_dict(self, data):
        self.stock = data


class BookStore:
    """Основной класс книжного магазина"""

    def __init__(self, name):
        self.name = name
        self.authors = {}
        self.books = {}
        self.customers = {}
        self.orders = {}
        self.inventory = Inventory()
        self.next_order_id = 1

    def add_author(self, author_id, name):
        author = Author(author_id, name)
        self.authors[author_id] = author
        return author

    def add_book(self, book_id, title, author, price, quantity=10):
        book = Book(book_id, title, author, price)
        self.books[book_id] = book
        self.inventory.add_book(book, quantity)
        return book

    def add_customer(self, customer_id, name, balance=0.0):
        customer = Customer(customer_id, name, balance)
        self.customers[customer_id] = customer
        return customer

    def create_order(self, customer):
        order = Order(self.next_order_id, customer)
        self.orders[order.order_id] = order
        self.next_order_id += 1
        return order

    def process_order(self, order):
        if order.customer.balance < order.total:
            raise InsufficientFundsError("Недостаточно денег для оформления заказа")

        for item in order.items:
            if self.inventory.get_quantity(item.book.book_id) < item.quantity:
                raise InsufficientStockError(f"Недостаточно книги: {item.book.title}")

        for item in order.items:
            self.inventory.remove_book(item.book.book_id, item.quantity)

        order.customer.balance -= order.total
        return True

    # ========== JSON МЕТОДЫ ==========
    def save_to_json(self, filename):
        """Сохранить данные в JSON файл"""
        try:
            data = {
                'name': self.name,
                'authors': [author.to_dict() for author in self.authors.values()],
                'books': [book.to_dict() for book in self.books.values()],
                'customers': [customer.to_dict() for customer in self.customers.values()],
                'orders': [order.to_dict() for order in self.orders.values()],
                'inventory': self.inventory.to_dict(),
                'next_order_id': self.next_order_id
            }

            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True

        except Exception as e:
            print(f"❌ Ошибка сохранения JSON: {e}")
            return False

    def load_from_json(self, filename):
        """Загрузить данные из JSON файла"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)

            self.name = data['name']

            # Загружаем авторов
            self.authors = {}
            for author_data in data['authors']:
                author = Author.from_dict(author_data)
                self.authors[author.author_id] = author

            # Загружаем книги
            self.books = {}
            for book_data in data['books']:
                book = Book.from_dict(book_data, self.authors)
                self.books[book.book_id] = book

            # Загружаем покупателей
            self.customers = {}
            for customer_data in data['customers']:
                customer = Customer.from_dict(customer_data)
                self.customers[customer.customer_id] = customer

            # Загружаем инвентарь
            inventory_data = data['inventory']
            # Преобразуем строковые ключи обратно в целые числа
            inventory_data_int = {int(k): v for k, v in inventory_data.items()}
            self.inventory.from_dict(inventory_data_int)

            self.next_order_id = data.get('next_order_id', 1)

            print(f"📂 Данные магазина загружены из {filename}")
            return True

        except FileNotFoundError:
            return False
        except Exception as e:
            print(f"❌ Ошибка загрузки JSON: {e}")
            return False

    # ========== XML МЕТОДЫ ==========
    def save_to_xml(self, filename):
        """Сохранить данные в XML файл"""
        try:
            root = ET.Element('bookstore')
            root.set('name', self.name)

            # Авторы
            authors_elem = ET.SubElement(root, 'authors')
            for author in self.authors.values():
                author_elem = ET.SubElement(authors_elem, 'author')
                ET.SubElement(author_elem, 'id').text = str(author.author_id)
                ET.SubElement(author_elem, 'name').text = author.name

            # Книги
            books_elem = ET.SubElement(root, 'books')
            for book in self.books.values():
                book_elem = ET.SubElement(books_elem, 'book')
                ET.SubElement(book_elem, 'id').text = str(book.book_id)
                ET.SubElement(book_elem, 'title').text = book.title
                ET.SubElement(book_elem, 'author_id').text = str(book.author.author_id)
                ET.SubElement(book_elem, 'price').text = str(book.price)

            # Покупатели
            customers_elem = ET.SubElement(root, 'customers')
            for customer in self.customers.values():
                customer_elem = ET.SubElement(customers_elem, 'customer')
                ET.SubElement(customer_elem, 'id').text = str(customer.customer_id)
                ET.SubElement(customer_elem, 'name').text = customer.name
                ET.SubElement(customer_elem, 'balance').text = str(customer.balance)

            # Инвентарь
            inventory_elem = ET.SubElement(root, 'inventory')
            for book_id, quantity in self.inventory.stock.items():
                stock_elem = ET.SubElement(inventory_elem, 'stock')
                stock_elem.set('book_id', str(book_id))
                stock_elem.text = str(quantity)

            ET.SubElement(root, 'next_order_id').text = str(self.next_order_id)

            # Преобразуем в строку и форматируем с помощью minidom
            rough_string = ET.tostring(root, encoding='utf-8')
            reparsed = minidom.parseString(rough_string)
            pretty_xml = reparsed.toprettyxml(indent="  ", encoding='utf-8')

            # Убираем лишние пустые строки
            pretty_xml = b'\n'.join([line for line in pretty_xml.splitlines() if line.strip()])

            with open(filename, 'wb') as f:
                f.write(pretty_xml)

            return True

        except Exception as e:
            print(f"❌ Ошибка сохранения XML: {e}")
            return False

    def auto_save(self):
        """Автоматическое сохранение при выходе"""
        if self.save_to_json("bookstore.json") and self.save_to_xml("bookstore.xml"):
            print("💾 Данные автоматически сохранены в JSON и XML форматах")


# ========== ГЛАВНАЯ ПРОГРАММА ==========
def main():
    # Создаем магазин
    store = BookStore("Книжный рай")

    # Пытаемся загрузить данные магазина
    if store.load_from_json("bookstore.json"):
        print("📂 Данные магазина загружены")
    else:
        # Инициализируем тестовыми данными
        initialize_sample_data(store)
        print("ℹ️  Созданы тестовые данные магазина")

    # Пользователь ВСЕГДА вводит имя и баланс при запуске
    name = input("Введите ваше имя: ").strip()
    if not name:
        name = "Читатель"

    while True:
        try:
            balance = float(input("Введите ваш баланс (руб.): "))
            if balance < 0:
                print("❌ Баланс не может быть отрицательным!")
                continue
            break
        except ValueError:
            print("❌ Введите корректное число!")

    # Создаем покупателя с введенным балансом
    customer = store.add_customer(1, name, balance)
    print(f"✅ Создан покупатель: {name}, баланс: {balance} руб.")

    current_order = None

    print("\n📚 ДОБРО ПОЖАЛОВАТЬ В КНИЖНЫЙ МАГАЗИН!")
    print("=" * 50)

    while True:
        try:
            print(f"\n💰 Баланс: {customer.balance} руб.")

            if current_order:
                total_books = current_order.get_total_books_count()
                print(f"🛒 В корзине: {total_books} книг на {current_order.total} руб.")

            print("\n" + "=" * 30)
            print("МЕНЮ:")
            print("1. 📖 Показать все книги")
            print("2. ➕ Добавить книгу в корзину")
            print("3. 🛒 Показать корзину")
            print("4. ✅ Оформить заказ")
            print("5. 🚪 Выйти")
            print("=" * 30)

            choice = input("\nВыберите действие (1-5): ").strip()

            if choice == '1':
                show_books(store)

            elif choice == '2':
                current_order = add_to_cart(store, customer, current_order)

            elif choice == '3':
                show_cart(current_order)

            elif choice == '4':
                if current_order and current_order.items:
                    current_order = process_order(store, current_order)
                else:
                    print("❌ Корзина пуста! Сначала добавьте книги в корзину.")

            elif choice == '5':
                store.auto_save()
                print("\n📚 Спасибо за посещение! Данные автоматически сохранены.")
                break

            else:
                print("❌ Неверный выбор! Введите число от 1 до 5.")

        except KeyboardInterrupt:
            print("\n\n⚠️  Программа прервана. Сохраняем данные...")
            store.auto_save()
            break
        except Exception as e:
            print(f"❌ Ошибка: {e}")


def initialize_sample_data(store):
    """Инициализация тестовыми данными"""
    authors_data = [
        (1, "Лев Толстой"), (2, "Федор Достоевский"), (3, "Александр Пушкин"),
        (4, "Антон Чехов"), (5, "Николай Гоголь"), (6, "Михаил Булгаков"),
        (7, "Иван Тургенев"), (8, "Владимир Набоков"), (9, "Михаил Лермонтов"),
        (10, "Сергей Есенин"), (11, "Александр Дюма"), (12, "Артур Конан Дойл"),
        (13, "Агата Кристи"), (14, "Джоан Роулинг"), (15, "Джон Толкин")
    ]

    books_data = [
        (1, "Война и мир", 1, 1200), (2, "Анна Каренина", 1, 900),
        (3, "Преступление и наказание", 2, 850), (4, "Идиот", 2, 800),
        (5, "Евгений Онегин", 3, 600), (6, "Вишневый сад", 4, 450),
        (7, "Мертвые души", 5, 750), (8, "Мастер и Маргарита", 6, 950),
        (9, "Отцы и дети", 7, 550), (10, "Лолита", 8, 800),
        (11, "Герой нашего времени", 9, 650), (12, "Три мушкетера", 11, 700),
        (13, "Шерлок Холмс", 12, 680), (14, "Убийство в Восточном экспрессе", 13, 720),
        (15, "Властелин колец", 15, 1100)
    ]

    for author_id, name in authors_data:
        store.add_author(author_id, name)

    for book_id, title, author_id, price in books_data:
        author = store.authors[author_id]
        store.add_book(book_id, title, author, price, 15)  # По 15 штук каждой книги


def show_books(store):
    """Показать все книги"""
    print("\n" + "=" * 60)
    print("📚 ВСЕ КНИГИ В МАГАЗИНЕ:")
    print("=" * 60)

    if not store.books:
        print("❌ В магазине нет книг!")
        return

    for book in store.books.values():
        stock = store.inventory.get_quantity(book.book_id)
        print(
            f"{book.book_id:2d}. {book.title:30} - {book.author.name:20} - {book.price:5} руб. (осталось: {stock:2d})")


def add_to_cart(store, customer, current_order):
    """Добавить книгу в корзину"""
    show_books(store)

    try:
        book_id = int(input("\nВведите ID книги: "))
        quantity = int(input("Введите количество: "))

        if book_id not in store.books:
            print("❌ Книга с таким ID не найдена!")
            return current_order

        book = store.books[book_id]

        available_stock = store.inventory.get_quantity(book_id)
        if available_stock < quantity:
            print(f"❌ Недостаточно книг '{book.title}' на складе! Доступно: {available_stock}")
            return current_order

        if not current_order:
            current_order = store.create_order(customer)

        # Проверяем достаточно ли денег
        total_with_new = current_order.total + (book.price * quantity)
        if total_with_new > customer.balance:
            print(f"❌ Недостаточно денег! Нужно: {total_with_new}, доступно: {customer.balance}")
            return current_order

        current_order.add_item(book, quantity)
        print(f"✅ Добавлено: {book.title} - {quantity} шт.")

    except ValueError:
        print("❌ Ошибка! Введите корректное число.")

    return current_order


def show_cart(current_order):
    """Показать корзину"""
    if not current_order or not current_order.items:
        print("\n🛒 Корзина пуста")
    else:
        print("\n" + "=" * 50)
        print("🛒 ВАША КОРЗИНА:")
        print("=" * 50)
        for i, item in enumerate(current_order.items, 1):
            book = item.book
            print(f"{i}. {book.title}")
            print(f"   {item.quantity} шт. x {book.price} руб. = {item.total} руб.")
            print()  # Пустая строка для разделения
        print(f"💰 ОБЩАЯ СУММА: {current_order.total} руб.")


def process_order(store, current_order):
    """Оформить заказ"""
    print("\n" + "=" * 40)
    print("✅ ОФОРМЛЕНИЕ ЗАКАЗА")
    print("=" * 40)
    print("Ваши книги:")
    for item in current_order.items:
        book = item.book
        print(f"- {book.title} - {item.quantity} шт. x {book.price} руб. = {item.total} руб.")
    print(f"\n💰 Общая сумма: {current_order.total} руб.")
    print(f"💳 Ваш баланс: {current_order.customer.balance} руб.")

    confirm = input("\nПодтвердить покупку? (да/нет): ").lower().strip()
    if confirm in ['да', 'д', 'y', 'yes']:
        try:
            if store.process_order(current_order):
                print("✅ Заказ успешно оформлен!")
                print(f"💰 Новый баланс: {current_order.customer.balance} руб.")
                return None  # Очищаем корзину
        except (InsufficientFundsError, InsufficientStockError) as e:
            print(f"❌ {e}")
    else:
        print("❌ Покупка отменена")

    return current_order


if __name__ == "__main__":
    main()