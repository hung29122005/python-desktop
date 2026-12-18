"""Tab CRUD dùng chung cho một bảng: bảng dữ liệu + form thêm/sửa/xóa.

Mỗi bảng chỉ cần khai báo danh sách cột và trường form, phần còn lại
(hiển thị, chọn dòng, kiểm tra dữ liệu, gọi DAO) dùng chung tại đây.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from tkinter import messagebox, ttk
import tkinter as tk


@dataclass
class Field:
    name: str
    label: str
    kind: str = "text"          # text | int | decimal | password | choice | fk
    required: bool = True
    choices: tuple = ()         # cho kind="choice"
    fk_provider: object = None  # cho kind="fk": hàm trả về [(id, "nhãn hiển thị")]
    default: str = ""


class CrudTab(ttk.Frame):
    def __init__(self, parent, dao, model, fields, columns,
                 search_attr=None, on_change=None, set_status=None):
        super().__init__(parent, padding=8)
        self.dao = dao
        self.model = model
        self.fields = fields
        self.columns = columns            # [(thuộc tính, tiêu đề, độ rộng)]
        self.search_attr = search_attr
        self.on_change = on_change or (lambda: None)
        self.set_status = set_status or (lambda text: None)
        self.selected_id = None
        self.vars = {}
        self.widgets = {}

        self._build_search_bar()
        self._build_table()
        self._build_form()
        self._build_buttons()
        self.refresh()

    # ---- dựng giao diện -------------------------------------------------
    def _build_search_bar(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x", pady=(0, 6))
        ttk.Label(bar, text="Tìm kiếm:").pack(side="left")
        self.search_var = tk.StringVar()
        entry = ttk.Entry(bar, textvariable=self.search_var, width=32)
        entry.pack(side="left", padx=6)
        entry.bind("<Return>", lambda _e: self.refresh())
        ttk.Button(bar, text="Tìm", command=self.refresh).pack(side="left")
        ttk.Button(bar, text="Hiện tất cả", command=self._show_all).pack(side="left", padx=6)

    def _build_table(self):
        frame = ttk.Frame(self)
        frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            frame, columns=[c[0] for c in self.columns],
            show="headings", selectmode="browse", height=12)
        for attr, title, width in self.columns:
            self.tree.heading(attr, text=title)
            self.tree.column(attr, width=width, anchor="w")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

    def _build_form(self):
        form = ttk.LabelFrame(self, text="Thông tin", padding=8)
        form.pack(fill="x", pady=8)
        for i, field in enumerate(self.fields):
            row, col = divmod(i, 2)
            ttk.Label(form, text=field.label + ":").grid(
                row=row, column=col * 2, sticky="e", padx=(8, 4), pady=3)
            var = tk.StringVar(value=field.default)
            self.vars[field.name] = var
            if field.kind in ("choice", "fk"):
                widget = ttk.Combobox(form, textvariable=var, width=30,
                                      state="readonly" if field.kind == "fk" else "normal")
                if field.kind == "choice":
                    widget["values"] = field.choices
            elif field.kind == "password":
                widget = ttk.Entry(form, textvariable=var, width=32, show="*")
            else:
                widget = ttk.Entry(form, textvariable=var, width=32)
            widget.grid(row=row, column=col * 2 + 1, sticky="w", pady=3)
            self.widgets[field.name] = widget
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

    def _build_buttons(self):
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Button(bar, text="➕ Thêm mới", command=self.add).pack(side="left", padx=3)
        ttk.Button(bar, text="✏️ Cập nhật", command=self.update).pack(side="left", padx=3)
        ttk.Button(bar, text="🗑️ Xóa", command=self.delete).pack(side="left", padx=3)
        ttk.Button(bar, text="Làm mới form", command=self.clear_form).pack(side="left", padx=3)
        ttk.Button(bar, text="↻ Tải lại dữ liệu", command=self.refresh).pack(side="left", padx=3)

    # ---- dữ liệu ---------------------------------------------------------
    def _show_all(self):
        self.search_var.set("")
        self.refresh()

    def _format(self, attr, value):
        if value is None:
            return ""
        if attr == "password":
            return "********"
        if isinstance(value, Decimal):
            return f"{value:,.0f}"
        return str(value)

    def refresh(self):
        self._refresh_fk_choices()
        keyword = self.search_var.get().strip().lower()
        rows = self.dao.find_all()
        if keyword and self.search_attr:
            rows = [r for r in rows
                    if keyword in str(getattr(r, self.search_attr, "")).lower()]
        self.tree.delete(*self.tree.get_children())
        for obj in rows:
            self.tree.insert("", "end", iid=str(obj.id), values=[
                self._format(attr, getattr(obj, attr, "")) for attr, _, _ in self.columns])

    def _refresh_fk_choices(self):
        for field in self.fields:
            if field.kind == "fk" and field.fk_provider:
                current = self.vars[field.name].get()
                values = [f"{obj_id} - {label}" for obj_id, label in field.fk_provider()]
                self.widgets[field.name]["values"] = values
                if current in values:
                    self.vars[field.name].set(current)

    def _on_select(self, _event=None):
        selection = self.tree.selection()
        if not selection:
            return
        self.selected_id = int(selection[0])
        obj = self.dao.find_by_id(self.selected_id)
        if obj is None:
            return
        for field in self.fields:
            value = getattr(obj, field.name, "")
            if field.kind == "fk":
                self._refresh_fk_choices()
                match = [v for v in self.widgets[field.name]["values"]
                         if v.split(" - ")[0] == str(value)]
                self.vars[field.name].set(match[0] if match else str(value or ""))
            else:
                self.vars[field.name].set("" if value is None else str(value))

    def clear_form(self):
        self.selected_id = None
        self.tree.selection_remove(self.tree.selection())
        for field in self.fields:
            self.vars[field.name].set(field.default)

    def _read_form(self) -> dict:
        """Đọc + kiểm tra form, trả về dict để tạo model. Lỗi -> ValueError."""
        data = {}
        for field in self.fields:
            raw = self.vars[field.name].get().strip()
            if not raw:
                if field.required:
                    raise ValueError(f"Vui lòng nhập '{field.label}'")
                data[field.name] = None
                continue
            if field.kind == "int":
                try:
                    value = int(raw)
                except ValueError:
                    raise ValueError(f"'{field.label}' phải là số nguyên")
                if value < 0:
                    raise ValueError(f"'{field.label}' không được âm")
                data[field.name] = value
            elif field.kind == "decimal":
                try:
                    value = Decimal(raw.replace(",", "").replace(" ", ""))
                except InvalidOperation:
                    raise ValueError(f"'{field.label}' phải là số tiền hợp lệ")
                if value < 0:
                    raise ValueError(f"'{field.label}' không được âm")
                data[field.name] = value
            elif field.kind == "fk":
                try:
                    data[field.name] = int(raw.split(" - ")[0])
                except ValueError:
                    raise ValueError(f"Vui lòng chọn '{field.label}' trong danh sách")
            else:
                data[field.name] = raw
        return data

    def _after_change(self, message):
        self.refresh()
        self.clear_form()
        self.set_status(message)
        self.on_change()

    # ---- thao tác CRUD ----------------------------------------------------
    def add(self):
        try:
            obj = self.dao.create(self.model(**self._read_form()))
        except Exception as e:
            messagebox.showerror("Không thêm được", str(e))
            return None
        self._after_change(f"Đã thêm bản ghi id={obj.id}")
        return obj

    def update(self):
        if self.selected_id is None:
            messagebox.showwarning("Chưa chọn dòng", "Hãy bấm chọn một dòng trong bảng trước.")
            return False
        try:
            obj = self.model(id=self.selected_id, **self._read_form())
            ok = self.dao.update(obj)
        except Exception as e:
            messagebox.showerror("Không cập nhật được", str(e))
            return False
        if ok:
            self._after_change(f"Đã cập nhật bản ghi id={self.selected_id}")
        return ok

    def delete(self):
        if self.selected_id is None:
            messagebox.showwarning("Chưa chọn dòng", "Hãy bấm chọn một dòng trong bảng trước.")
            return False
        if not messagebox.askyesno("Xác nhận xóa",
                                   f"Xóa bản ghi id={self.selected_id}?"):
            return False
        try:
            ok = self.dao.delete(self.selected_id)
        except Exception as e:
            messagebox.showerror(
                "Không xóa được",
                "Bản ghi này đang được dữ liệu khác tham chiếu nên không xóa được.\n"
                f"Chi tiết: {e}")
            return False
        if ok:
            self._after_change("Đã xóa bản ghi")
        return ok
