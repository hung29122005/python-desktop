"""Cửa sổ chính của ứng dụng eShop Desktop (Tkinter).

Giao diện chỉ gọi các class DAO (UserDAO, ProductDAO, ...) để đọc/ghi dữ
liệu, không chứa câu SQL nào. Đổi SQLite <-> MySQL qua file .env như bản DAO.
"""
from tkinter import ttk
import tkinter as tk

from app.dao import (CategoryDAO, OrderDAO, OrderItemDAO, ProductDAO, UserDAO)
from app.db import Database
from app.gui.crud_tab import CrudTab, Field
from app.gui.order_tab import ORDER_STATUSES, OrderTab, QuickOrderTab
from app.gui.seed import seed_if_empty
from app.models import Category, Order, OrderItem, Product, User


class EshopApp(tk.Tk):
    def __init__(self, db: Database | None = None):
        super().__init__()
        self.db = db or Database()
        if self.db.engine == "sqlite":
            self.db.init_schema()
            seed_if_empty(self.db)

        self.users = UserDAO(self.db)
        self.categories = CategoryDAO(self.db)
        self.products = ProductDAO(self.db)
        self.orders = OrderDAO(self.db)
        self.items = OrderItemDAO(self.db)

        self.title("eShop Desktop — Python DAO + Tkinter")
        self.geometry("1120x720")
        self.minsize(900, 600)

        header = ttk.Frame(self, padding=(10, 8))
        header.pack(fill="x")
        ttk.Label(header, text="🛒 eShop Desktop",
                  font=("", 16, "bold")).pack(side="left")
        ttk.Label(header, text=f"Database: {self.db.engine}  •  DAO tự viết, không ORM"
                  ).pack(side="right")

        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=4)

        self.status_var = tk.StringVar(value="Sẵn sàng")
        ttk.Label(self, textvariable=self.status_var, relief="sunken",
                  anchor="w", padding=(8, 4)).pack(fill="x", side="bottom")

        self.tabs = {}
        self._build_tabs()
        self.notebook.bind("<<NotebookTabChanged>>", lambda _e: self.refresh_all())

    # ---- tiện ích ---------------------------------------------------------
    def set_status(self, text):
        self.status_var.set(text)

    def refresh_all(self):
        for tab in self.tabs.values():
            tab.refresh()

    def _add_tab(self, key, title, tab):
        self.tabs[key] = tab
        self.notebook.add(tab, text=title)

    # ---- các tab ------------------------------------------------------------
    def _build_tabs(self):
        common = dict(on_change=self.refresh_all, set_status=self.set_status)

        self._add_tab("products", "📦 Sản phẩm", CrudTab(
            self.notebook, self.products, Product,
            fields=[
                Field("name", "Tên sản phẩm"),
                Field("category_id", "Danh mục", kind="fk",
                      fk_provider=lambda: [(c.id, c.name) for c in self.categories.find_all()]),
                Field("price", "Giá bán (đ)", kind="decimal", required=False),
                Field("quantity", "Số lượng tồn", kind="int", default="0"),
                Field("view", "Lượt xem", kind="int", default="0"),
                Field("description", "Mô tả", required=False),
            ],
            columns=[("id", "ID", 50), ("name", "Tên sản phẩm", 240),
                     ("price", "Giá bán", 130), ("quantity", "Tồn kho", 90),
                     ("view", "Lượt xem", 90), ("category_id", "Danh mục", 90),
                     ("description", "Mô tả", 220), ("created_at", "Ngày tạo", 150)],
            search_attr="name", **common))

        self._add_tab("categories", "🗂️ Danh mục", CrudTab(
            self.notebook, self.categories, Category,
            fields=[Field("name", "Tên danh mục"),
                    Field("thumbnail", "Ảnh đại diện (thumbnail)")],
            columns=[("id", "ID", 60), ("name", "Tên danh mục", 280),
                     ("thumbnail", "Thumbnail", 320)],
            search_attr="name", **common))

        self._add_tab("users", "👤 Người dùng", CrudTab(
            self.notebook, self.users, User,
            fields=[Field("email", "Email"),
                    Field("password", "Mật khẩu", kind="password"),
                    Field("role", "Vai trò", kind="choice",
                          choices=("admin", "staff", "user"), default="user")],
            columns=[("id", "ID", 60), ("email", "Email", 300),
                     ("password", "Mật khẩu", 160), ("role", "Vai trò", 140)],
            search_attr="email", **common))

        self._add_tab("orders", "🧾 Đơn hàng", OrderTab(
            self.notebook, self.orders, Order,
            fields=[Field("code", "Mã đơn"),
                    Field("status", "Trạng thái", kind="choice",
                          choices=ORDER_STATUSES, default="pending"),
                    Field("user_id", "Khách hàng", kind="fk",
                          fk_provider=lambda: [(u.id, u.email) for u in self.users.find_all()])],
            columns=[("id", "ID", 50), ("code", "Mã đơn", 200),
                     ("status", "Trạng thái", 140), ("user_id", "Khách hàng", 110),
                     ("created_at", "Ngày tạo", 170)],
            search_attr="code", item_dao=self.items, **common))

        self._add_tab("order_items", "📋 Chi tiết đơn", CrudTab(
            self.notebook, self.items, OrderItem,
            fields=[Field("order_id", "Đơn hàng", kind="fk",
                          fk_provider=lambda: [(o.id, o.code) for o in self.orders.find_all()]),
                    Field("product_id", "Sản phẩm", kind="fk",
                          fk_provider=lambda: [(p.id, p.name) for p in self.products.find_all()]),
                    Field("quantity", "Số lượng", kind="int", default="1"),
                    Field("price", "Đơn giá (đ)", kind="decimal", required=False)],
            columns=[("id", "ID", 60), ("order_id", "Đơn hàng", 110),
                     ("product_id", "Sản phẩm", 110), ("quantity", "Số lượng", 110),
                     ("price", "Đơn giá", 150)],
            **common))

        self._add_tab("quick_order", "🛍️ Tạo đơn hàng", QuickOrderTab(
            self.notebook, self.orders, self.products, self.users, **common))


def main():
    app = EshopApp()
    app.mainloop()


if __name__ == "__main__":
    main()
