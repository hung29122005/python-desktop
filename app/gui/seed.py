"""Dữ liệu mẫu, chỉ tạo khi database còn trống (để mở app lên là thấy dữ liệu)."""
from decimal import Decimal

from app.dao import CategoryDAO, OrderDAO, ProductDAO, UserDAO
from app.models import Category, Order, OrderItem, Product, User


def seed_if_empty(db) -> bool:
    categories, products = CategoryDAO(db), ProductDAO(db)
    users, orders = UserDAO(db), OrderDAO(db)
    if categories.count() > 0 or products.count() > 0:
        return False

    phone_cat = categories.create(Category(name="Điện thoại", thumbnail="phone.png"))
    laptop_cat = categories.create(Category(name="Laptop", thumbnail="laptop.png"))
    accessory_cat = categories.create(Category(name="Phụ kiện", thumbnail="accessory.png"))

    iphone = products.create(Product(
        name="iPhone 15", description="Bản 128GB", price=Decimal("19990000"),
        quantity=10, view=0, category_id=phone_cat.id))
    products.create(Product(
        name="Samsung Galaxy S24", description="Bản 256GB", price=Decimal("17990000"),
        quantity=8, view=0, category_id=phone_cat.id))
    products.create(Product(
        name="MacBook Air M3", description="13 inch, RAM 16GB", price=Decimal("27990000"),
        quantity=5, view=0, category_id=laptop_cat.id))
    case = products.create(Product(
        name="Ốp lưng iPhone 15", description="Chống sốc", price=Decimal("199000"),
        quantity=50, view=0, category_id=accessory_cat.id))

    admin = users.create(User(email="admin@eshop.local", password="123456", role="admin"))
    customer = users.create(User(email="khach@example.com", password="123456", role="user"))

    orders.create_with_items(
        Order(code="ORD-DEMO-001", status="pending", user_id=customer.id),
        [OrderItem(quantity=1, order_id=0, product_id=iphone.id),
         OrderItem(quantity=2, order_id=0, product_id=case.id)])
    return True
