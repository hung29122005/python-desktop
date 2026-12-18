"""Tab đơn hàng (CRUD + xem chi tiết) và tab tạo đơn hàng nhanh (giỏ hàng)."""
import time
from decimal import Decimal
from tkinter import messagebox, ttk
import tkinter as tk

from app.gui.crud_tab import CrudTab
from app.models import Order, OrderItem

ORDER_STATUSES = ("pending", "confirmed", "shipped", "delivered", "cancelled")


class OrderTab(CrudTab):
    """CRUD đơn hàng, phía dưới hiện chi tiết các dòng hàng của đơn đang chọn."""

    def __init__(self, *args, item_dao=None, **kwargs):
        self.item_dao = item_dao
        super().__init__(*args, **kwargs)
        detail_frame = ttk.LabelFrame(self, text="Chi tiết đơn hàng đang chọn", padding=6)
        detail_frame.pack(fill="both", expand=True, pady=(8, 0))
        cols = [("product_name", "Sản phẩm", 260), ("quantity", "Số lượng", 100),
                ("price", "Đơn giá", 140), ("subtotal", "Thành tiền", 160)]
        self.detail_tree = ttk.Treeview(
            detail_frame, columns=[c[0] for c in cols], show="headings", height=5)
        for attr, title, width in cols:
            self.detail_tree.heading(attr, text=title)
            self.detail_tree.column(attr, width=width)
        self.detail_tree.pack(fill="both", expand=True)
        self.total_var = tk.StringVar(value="Tổng tiền: 0")
        ttk.Label(detail_frame, textvariable=self.total_var,
                  font=("", 11, "bold")).pack(anchor="e", pady=4)

    def _on_select(self, _event=None):
        super()._on_select(_event)
        self.show_detail()

    def show_detail(self):
        self.detail_tree.delete(*self.detail_tree.get_children())
        if self.selected_id is None:
            self.total_var.set("Tổng tiền: 0")
            return
        for row in self.dao.get_order_detail(self.selected_id):
            self.detail_tree.insert("", "end", values=[
                row["product_name"], row["quantity"],
                f"{Decimal(str(row['price'])):,.0f}" if row["price"] is not None else "",
                f"{Decimal(str(row['subtotal'])):,.0f}" if row["subtotal"] is not None else "",
            ])
        total = self.item_dao.total_amount(self.selected_id)
        self.total_var.set(f"Tổng tiền: {total:,.0f} đ")


class QuickOrderTab(ttk.Frame):
    """Tạo đơn hàng theo kiểu giỏ hàng, dùng OrderDAO.create_with_items
    (tạo đơn + dòng hàng + trừ tồn kho trong 1 transaction)."""

    def __init__(self, parent, order_dao, product_dao, user_dao,
                 on_change=None, set_status=None):
        super().__init__(parent, padding=8)
        self.order_dao = order_dao
        self.product_dao = product_dao
        self.user_dao = user_dao
        self.on_change = on_change or (lambda: None)
        self.set_status = set_status or (lambda text: None)
        self.cart = {}  # product_id -> [tên, đơn giá, số lượng]

        form = ttk.LabelFrame(self, text="Thông tin đơn hàng", padding=8)
        form.pack(fill="x")
        self.user_var, self.product_var = tk.StringVar(), tk.StringVar()
        self.qty_var = tk.StringVar(value="1")
        self.code_var = tk.StringVar(value=self._new_code())
        self.status_var = tk.StringVar(value="pending")

        ttk.Label(form, text="Khách hàng:").grid(row=0, column=0, sticky="e", padx=4, pady=3)
        self.user_box = ttk.Combobox(form, textvariable=self.user_var, width=36, state="readonly")
        self.user_box.grid(row=0, column=1, sticky="w", pady=3)
        ttk.Label(form, text="Mã đơn:").grid(row=0, column=2, sticky="e", padx=4, pady=3)
        ttk.Entry(form, textvariable=self.code_var, width=22).grid(row=0, column=3, sticky="w")

        ttk.Label(form, text="Sản phẩm:").grid(row=1, column=0, sticky="e", padx=4, pady=3)
        self.product_box = ttk.Combobox(form, textvariable=self.product_var, width=36, state="readonly")
        self.product_box.grid(row=1, column=1, sticky="w", pady=3)
        ttk.Label(form, text="Số lượng:").grid(row=1, column=2, sticky="e", padx=4, pady=3)
        ttk.Spinbox(form, textvariable=self.qty_var, from_=1, to=999, width=8).grid(
            row=1, column=3, sticky="w")
        ttk.Button(form, text="➕ Thêm vào giỏ", command=self.add_to_cart).grid(
            row=2, column=1, sticky="w", pady=6)

        cart_frame = ttk.LabelFrame(self, text="Giỏ hàng", padding=6)
        cart_frame.pack(fill="both", expand=True, pady=8)
        cols = [("name", "Sản phẩm", 300), ("price", "Đơn giá", 140),
                ("quantity", "Số lượng", 100), ("subtotal", "Thành tiền", 160)]
        self.cart_tree = ttk.Treeview(
            cart_frame, columns=[c[0] for c in cols], show="headings", height=8)
        for attr, title, width in cols:
            self.cart_tree.heading(attr, text=title)
            self.cart_tree.column(attr, width=width)
        self.cart_tree.pack(fill="both", expand=True)

        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Button(bar, text="Xóa khỏi giỏ", command=self.remove_from_cart).pack(side="left", padx=3)
        self.total_var = tk.StringVar(value="Tổng tiền: 0 đ")
        ttk.Label(bar, textvariable=self.total_var, font=("", 11, "bold")).pack(side="left", padx=12)
        ttk.Label(bar, text="Trạng thái:").pack(side="left")
        ttk.Combobox(bar, textvariable=self.status_var, values=ORDER_STATUSES,
                     width=14, state="readonly").pack(side="left", padx=4)
        ttk.Button(bar, text="🧾 Tạo đơn hàng", command=self.checkout).pack(side="right", padx=3)
        self.refresh()

    @staticmethod
    def _new_code():
        return f"ORD-{int(time.time())}"

    def refresh(self):
        self.user_box["values"] = [
            f"{u.id} - {u.email}" for u in self.user_dao.find_all()]
        self.product_box["values"] = [
            f"{p.id} - {p.name} (còn {p.quantity}, {p.price:,.0f} đ)"
            if p.price is not None else f"{p.id} - {p.name} (còn {p.quantity})"
            for p in self.product_dao.find_in_stock()]

    @staticmethod
    def _selected_id(var):
        raw = var.get().strip()
        return int(raw.split(" - ")[0]) if raw else None

    def add_to_cart(self):
        try:
            product_id = self._selected_id(self.product_var)
            quantity = int(self.qty_var.get())
        except (ValueError, TypeError):
            messagebox.showwarning("Thiếu thông tin", "Hãy chọn sản phẩm và nhập số lượng.")
            return
        if product_id is None or quantity <= 0:
            messagebox.showwarning("Thiếu thông tin", "Hãy chọn sản phẩm và số lượng lớn hơn 0.")
            return
        product = self.product_dao.find_by_id(product_id)
        if product is None:
            messagebox.showerror("Lỗi", "Sản phẩm không còn tồn tại.")
            return
        current = self.cart.get(product_id, [product.name, product.price or Decimal(0), 0])
        if current[2] + quantity > product.quantity:
            messagebox.showwarning(
                "Không đủ hàng",
                f"'{product.name}' chỉ còn {product.quantity} sản phẩm.")
            return
        current[2] += quantity
        self.cart[product_id] = current
        self._render_cart()

    def remove_from_cart(self):
        selection = self.cart_tree.selection()
        if selection:
            self.cart.pop(int(selection[0]), None)
            self._render_cart()

    def _render_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        total = Decimal(0)
        for product_id, (name, price, quantity) in self.cart.items():
            subtotal = price * quantity
            total += subtotal
            self.cart_tree.insert("", "end", iid=str(product_id), values=[
                name, f"{price:,.0f}", quantity, f"{subtotal:,.0f}"])
        self.total_var.set(f"Tổng tiền: {total:,.0f} đ")

    def checkout(self):
        user_id = self._selected_id(self.user_var)
        if user_id is None:
            messagebox.showwarning("Thiếu thông tin", "Hãy chọn khách hàng.")
            return None
        if not self.cart:
            messagebox.showwarning("Giỏ trống", "Hãy thêm ít nhất một sản phẩm vào giỏ.")
            return None
        code = self.code_var.get().strip() or self._new_code()
        items = [OrderItem(quantity=qty, order_id=0, product_id=pid, price=price)
                 for pid, (_name, price, qty) in self.cart.items()]
        try:
            order = self.order_dao.create_with_items(
                Order(code=code, status=self.status_var.get(), user_id=user_id), items)
        except Exception as e:
            messagebox.showerror("Không tạo được đơn", str(e))
            return None
        self.cart.clear()
        self._render_cart()
        self.code_var.set(self._new_code())
        self.set_status(f"Đã tạo đơn {order.code} (id={order.id})")
        messagebox.showinfo("Thành công", f"Đã tạo đơn hàng {order.code}.")
        self.on_change()
        return order
