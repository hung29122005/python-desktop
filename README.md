# python-desktop — eShop Desktop (Tkinter + DAO tự viết)

Ứng dụng Desktop quản lý bán hàng (eShop) viết bằng **Tkinter** (thư viện giao
diện có sẵn trong Python, không cần cài thêm), chạy trên **tầng DAO tự viết
bằng SQL thuần, không ORM** lấy từ repo
[hung29122005/python-dao](https://github.com/hung29122005/python-dao).

Mô hình dữ liệu 5 bảng: `users` · `categories` · `products` · `orders` · `order_items`.

## Chạy ứng dụng

```bash
python main.py
```

Mặc định dùng SQLite (`demo.db`) và tự tạo dữ liệu mẫu khi database còn trống,
nên mở lên là xem/thêm/sửa/xóa được ngay, không cần cài gì thêm.

## Tính năng giao diện

- **📦 Sản phẩm / 🗂️ Danh mục / 👤 Người dùng / 🧾 Đơn hàng / 📋 Chi tiết đơn**:
  mỗi tab có bảng dữ liệu, ô tìm kiếm, form nhập liệu và nút
  **Thêm mới / Cập nhật / Xóa**. Bấm vào một dòng để nạp dữ liệu lên form.
  Các trường khóa ngoại (danh mục, khách hàng, sản phẩm...) chọn từ danh sách
  thả xuống thay vì gõ id.
- **🧾 Đơn hàng**: chọn một đơn để xem chi tiết các dòng hàng và tổng tiền
  ngay phía dưới.
- **🛍️ Tạo đơn hàng**: chọn khách, thêm sản phẩm vào giỏ, bấm tạo đơn —
  đơn + dòng hàng + trừ tồn kho chạy trong cùng 1 transaction
  (`OrderDAO.create_with_items`), thiếu hàng là báo lỗi và không tạo đơn dở dang.
- Kiểm tra dữ liệu nhập (bắt buộc, số nguyên, số tiền) và báo lỗi bằng hộp thoại.

## Cấu trúc

```
python-desktop/
├── main.py                  # chạy giao diện: python main.py
├── demo_dao.py              # demo DAO ở console (từ repo python-dao)
├── schema_mysql.sql         # tạo bảng MySQL
├── schema_sqlite.sql        # tạo bảng SQLite
├── requirements.txt         # chỉ cần khi chạy MySQL (driver, không phải ORM)
├── .env.example
├── app/
│   ├── db.py                # kết nối DB + transaction (từ python-dao)
│   ├── models.py            # dataclass: User, Category, Product, Order, OrderItem
│   ├── dao/                 # tầng DAO tự viết (từ python-dao)
│   │   ├── base_dao.py
│   │   ├── user_dao.py / category_dao.py / product_dao.py
│   │   └── order_dao.py / order_item_dao.py
│   └── gui/                 # giao diện Tkinter
│       ├── main_window.py   # cửa sổ chính + các tab
│       ├── crud_tab.py      # tab CRUD dùng chung cho một bảng
│       ├── order_tab.py     # tab đơn hàng + tạo đơn nhanh (giỏ hàng)
│       └── seed.py          # dữ liệu mẫu khi DB trống
└── tests/
    ├── test_dao.py          # test tầng DAO
    └── test_gui.py          # test giao diện (cần màn hình/xvfb)
```

Giao diện chỉ gọi các class DAO để đọc/ghi, không chứa câu SQL nào.

## Chạy với MySQL

1. Import `schema_mysql.sql` vào MySQL.
2. `pip install -r requirements.txt`
3. Copy `.env.example` thành `.env`, sửa `DB_USER` / `DB_PASSWORD` / `DB_NAME`
   (đặt `DB_ENGINE=mysql`).
4. `python main.py`

## Test

```bash
python -m unittest discover -s tests -v          # máy có màn hình
xvfb-run python -m unittest discover -s tests -v # Linux không màn hình
```
