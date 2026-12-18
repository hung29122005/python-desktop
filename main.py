"""Chạy ứng dụng eShop Desktop:  python main.py

Giao diện Tkinter (có sẵn trong Python) chạy trên tầng DAO tự viết.
Mặc định dùng SQLite + dữ liệu mẫu nên mở lên là dùng được ngay.
"""
from app.gui.main_window import main

if __name__ == "__main__":
    main()
