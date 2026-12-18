"""Test giao diện Tkinter (cần màn hình hoặc xvfb):
    xvfb-run python -m unittest discover -s tests -v
Không có màn hình thì test tự bỏ qua.
"""
import os
import tempfile
import unittest
from unittest import mock

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DB_ENGINE"] = "sqlite"
os.environ["DB_PATH"] = _tmp.name

try:
    import tkinter as tk
    _root = tk.Tk()
    _root.destroy()
    HAS_DISPLAY = True
except Exception:
    HAS_DISPLAY = False


@unittest.skipUnless(HAS_DISPLAY, "Không có màn hình để test Tkinter")
class TestGui(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.gui import crud_tab, order_tab
        for module in (crud_tab, order_tab):
            module.messagebox.showinfo = lambda *a, **k: None
            module.messagebox.showerror = lambda *a, **k: None
            module.messagebox.showwarning = lambda *a, **k: None
            module.messagebox.askyesno = lambda *a, **k: True
        from app.gui.main_window import EshopApp
        cls.app = EshopApp()
        cls.app.update_idletasks()

    @classmethod
    def tearDownClass(cls):
        cls.app.destroy()

    def test_seed_data_and_tabs(self):
        self.assertEqual(
            set(self.app.tabs),
            {"products", "categories", "users", "orders", "order_items", "quick_order"})
        self.assertGreater(self.app.products.count(), 0)
        self.assertGreater(len(self.app.tabs["products"].tree.get_children()), 0)

    def test_category_crud_via_form(self):
        tab = self.app.tabs["categories"]
        before = self.app.categories.count()
        tab.vars["name"].set("Tai nghe")
        tab.vars["thumbnail"].set("headphone.png")
        created = tab.add()
        self.assertIsNotNone(created)
        self.assertEqual(self.app.categories.count(), before + 1)

        tab.tree.selection_set(str(created.id))
        tab._on_select()
        tab.vars["name"].set("Tai nghe Bluetooth")
        self.assertTrue(tab.update())
        self.assertEqual(self.app.categories.find_by_id(created.id).name,
                         "Tai nghe Bluetooth")

        tab.selected_id = created.id
        self.assertTrue(tab.delete())
        self.assertIsNone(self.app.categories.find_by_id(created.id))

    def test_quick_order_checkout_decreases_stock(self):
        tab = self.app.tabs["quick_order"]
        tab.refresh()
        product = self.app.products.find_in_stock()[0]
        stock_before = product.quantity
        tab.user_var.set(tab.user_box["values"][0])
        tab.product_var.set(
            [v for v in tab.product_box["values"]
             if v.split(" - ")[0] == str(product.id)][0])
        tab.qty_var.set("1")
        tab.add_to_cart()
        self.assertIn(product.id, tab.cart)
        order = tab.checkout()
        self.assertIsNotNone(order)
        self.assertEqual(self.app.products.find_by_id(product.id).quantity,
                         stock_before - 1)


if __name__ == "__main__":
    unittest.main()
