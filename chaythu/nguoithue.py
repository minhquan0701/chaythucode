import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import re
from datetime import datetime

DB_PATH = "nhatro.db"

# =============================
# 1️⃣ Lớp Người Thuê - ĐÃ CẬP NHẬT SQLite
# =============================
class NguoiThue:
    def __init__(self, tenant_id, username, full_name, phone, cccd, email, room_id=None, status="Chưa thuê", debt=0, contract_status="Chưa hợp đồng"):
        self.tenant_id = tenant_id
        self.username = username
        self.full_name = full_name
        self.phone = phone
        self.cccd = cccd
        self.email = email
        self.room_id = room_id
        self.status = status
        self.debt = debt
        self.contract_status = contract_status

    def xem_thong_tin(self):
        return (f"Mã người thuê: {self.tenant_id}\n"
                f"Họ tên: {self.full_name}\n"
                f"SĐT: {self.phone}\n"
                f"Email: {self.email}\n"
                f"CCCD: {self.cccd}\n"
                f"Trạng thái: {self.status}\n"
                f"Số tiền nợ: {self.debt} VNĐ\n"
                f"Hợp đồng: {self.contract_status}")

    def cap_nhat_thong_tin(self, **kwargs):
        for k, v in kwargs.items():
            if v is not None and hasattr(self, k):
                setattr(self, k, v)


# =============================
# 2️⃣ Quản lý danh sách người thuê - ĐÃ CẬP NHẬT SQLite
# =============================
class QuanLyNguoiThue:
    def __init__(self):
        self.ds_nguoi_thue = []
        self._ensure_table()
        self.doc_database()

    def _ensure_table(self):
        """Đảm bảo bảng Tenants tồn tại"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS Tenants (
                tenant_id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT,
                full_name TEXT,
                phone TEXT,
                cccd TEXT,
                email TEXT,
                room_id INTEGER,
                status TEXT DEFAULT 'Chưa thuê',
                debt DECIMAL(10,2) DEFAULT 0,
                contract_status TEXT DEFAULT 'Chưa hợp đồng',
                created_at TEXT,
                FOREIGN KEY (username) REFERENCES User(Username),
                FOREIGN KEY (room_id) REFERENCES Rooms(room_id)
            )
        """)
        conn.commit()
        conn.close()

    def ghi_database(self):
        """Ghi dữ liệu vào SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Xóa tất cả và chèn lại
        c.execute("DELETE FROM Tenants")
        
        for n in self.ds_nguoi_thue:
            c.execute("""
                INSERT INTO Tenants (tenant_id, username, full_name, phone, cccd, email, room_id, status, debt, contract_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (n.tenant_id, n.username, n.full_name, n.phone, n.cccd, n.email, n.room_id, n.status, n.debt, n.contract_status, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()

    def doc_database(self):
        """Đọc dữ liệu từ SQLite"""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("""
                SELECT tenant_id, username, full_name, phone, cccd, email, room_id, status, debt, contract_status 
                FROM Tenants
            """)
            rows = c.fetchall()
            conn.close()
            
            self.ds_nguoi_thue = []
            for row in rows:
                nguoi = NguoiThue(
                    tenant_id=row[0],
                    username=row[1],
                    full_name=row[2],
                    phone=row[3],
                    cccd=row[4],
                    email=row[5],
                    room_id=row[6],
                    status=row[7],
                    debt=row[8],
                    contract_status=row[9]
                )
                self.ds_nguoi_thue.append(nguoi)
        except Exception as e:
            print("⚠️ Lỗi đọc database:", e)

    def them_nguoi_thue(self, nguoi):
        """Thêm người thuê mới"""
        for n in self.ds_nguoi_thue:
            if n.tenant_id == nguoi.tenant_id:
                return False
        
        self.ds_nguoi_thue.append(nguoi)
        self.ghi_database()
        return True

    def tim_nguoi_thue(self, tenant_id):
        """Tìm người thuê theo ID"""
        for n in self.ds_nguoi_thue:
            if n.tenant_id == tenant_id:
                return n
        return None

    def xoa_nguoi_thue(self, tenant_id):
        """Xóa người thuê"""
        n = self.tim_nguoi_thue(tenant_id)
        if n:
            self.ds_nguoi_thue.remove(n)
            self.ghi_database()
            return True
        return False

    def cap_nhat_nguoi_thue(self, tenant_id, **kwargs):
        """Cập nhật thông tin người thuê"""
        n = self.tim_nguoi_thue(tenant_id)
        if n:
            n.cap_nhat_thong_tin(**kwargs)
            self.ghi_database()
            return True
        return False

    def lay_ds_nguoi_thue(self):
        """Lấy danh sách người thuê"""
        return self.ds_nguoi_thue

    def lay_ds_phong_trong(self):
        """Lấy danh sách phòng trống từ database"""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT room_id, room_name FROM Rooms WHERE status = 'Trống'")
            rooms = c.fetchall()
            conn.close()
            return [f"{room[0]} - {room[1]}" for room in rooms]
        except:
            return []


# =============================
# 3️⃣ Giao diện người thuê - ĐÃ CẬP NHẬT
# =============================
class QuanLyNguoiThueUI:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self.root.title("👥 Quản Lý Người Thuê")
        self.root.geometry("1000x700")
        self.root.configure(bg="#f3f3f3")

        self.ql = QuanLyNguoiThue()

        # === Menu 3 gạch ===
        try:
            from option import Menu3Gach
            self.menu = Menu3Gach(self, self.controller, active_menu="Quản lý người thuê")
        except ImportError:
            self.menu = None

        # === Form nhập liệu ===
        self.build_form()
        # === Danh sách ===
        self.build_tree()
        self.hien_thi_ds()

    def build_form(self):
        frame_input = tk.LabelFrame(self.root, text="📋 Thông tin người thuê", font=("Segoe UI", 12, "bold"),
                                    padx=10, pady=10, bg="white")
        frame_input.pack(fill="x", padx=20, pady=10)

        labels = ["Mã người thuê", "Tên đăng nhập", "Họ tên", "SĐT", "CCCD", "Email", "Phòng", "Trạng thái", "Tiền nợ", "Hợp đồng"]
        self.vars = {l: tk.StringVar() for l in labels}

        row = 0
        for i, l in enumerate(labels):
            tk.Label(frame_input, text=f"{l}:", font=("Segoe UI", 11), bg="white").grid(
                row=row, column=(i % 4) * 2, padx=5, pady=5, sticky="e")

            if l == "Phòng":
                # Lấy danh sách phòng trống từ database
                rooms = self.ql.lay_ds_phong_trong()
                ttk.Combobox(frame_input, textvariable=self.vars[l],
                             values=rooms,
                             font=("Segoe UI", 11), width=18,
                             state="readonly").grid(row=row, column=(i % 4) * 2 + 1, padx=5, pady=5)

            elif l == "Trạng thái":
                ttk.Combobox(frame_input, textvariable=self.vars[l],
                             values=["Chưa thuê", "Đã thuê"],
                             font=("Segoe UI", 11), width=18,
                             state="readonly").grid(row=row, column=(i % 4) * 2 + 1, padx=5, pady=5)

            elif l == "Hợp đồng":
                ttk.Combobox(
                    frame_input,
                    textvariable=self.vars[l],
                    values=["Đã hợp đồng", "Chưa hợp đồng", "Sắp hết hạn", "Hết hạn"],
                    font=("Segoe UI", 11),
                    width=18,
                    state="readonly"
                ).grid(row=row, column=(i % 4) * 2 + 1, padx=5, pady=5)

            else:
                tk.Entry(frame_input, textvariable=self.vars[l], font=("Segoe UI", 11),
                         width=20).grid(row=row, column=(i % 4) * 2 + 1, padx=5, pady=5)

            if i % 4 == 3:
                row += 1

        # Nút chức năng
        frame_btn = tk.Frame(self.root, bg="#f3f3f3")
        frame_btn.pack(pady=5)
        style = {"font": ("Segoe UI", 11, "bold"), "bg": "#1565C0", "fg": "white", "width": 15, "height": 1}
        tk.Button(frame_btn, text="➕ Thêm", command=self.them, **style).grid(row=0, column=0, padx=5)
        tk.Button(frame_btn, text="🔍 Tìm kiếm", command=self.tim, **style).grid(row=0, column=1, padx=5)
        tk.Button(frame_btn, text="📝 Cập nhật", command=self.cap_nhat, **style).grid(row=0, column=2, padx=5)
        tk.Button(frame_btn, text="🗑️ Xóa", command=self.xoa, **style).grid(row=0, column=3, padx=5)
        tk.Button(frame_btn, text="📜 Làm mới", command=self.hien_thi_ds, **style).grid(row=0, column=4, padx=5)

    def build_tree(self):
        frame_list = tk.LabelFrame(self.root, text="📄 Danh sách người thuê", font=("Segoe UI", 12, "bold"),
                                   padx=10, pady=10, bg="white")
        frame_list.pack(fill="both", expand=True, padx=20, pady=10)

        labels = ["Mã người thuê", "Tên đăng nhập", "Họ tên", "SĐT", "CCCD", "Email", "Phòng", "Trạng thái", "Tiền nợ", "Hợp đồng"]
        self.tree = ttk.Treeview(frame_list, columns=labels, show="headings", height=10)
        for col in labels:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=100)
        self.tree.pack(fill="both", expand=True)

    # =============================
    # 🎛️ Callback menu
    # =============================
    def chon_menu(self, ten_menu):
        if ten_menu == "Trang chủ":
            self.root.destroy()
        elif ten_menu == "Quản lý phòng trọ":
            print("Chuyển sang quản lý phòng trọ")
        elif ten_menu == "Quản lý người thuê":
            print("Đang ở quản lý người thuê")
        elif ten_menu == "Quản lý hợp đồng":
            print("Chuyển sang quản lý hợp đồng")

    # =============================
    # CRUD - ĐÃ CẬP NHẬT
    # =============================
    def them(self):
        # Các trường bắt buộc
        required = ["Mã người thuê", "Tên đăng nhập", "Họ tên", "SĐT", "CCCD", "Email"]

        # Kiểm tra trống
        missing = [f for f in required if not self.vars[f].get().strip()]
        if missing:
            messagebox.showerror("Lỗi", f"Vui lòng nhập đầy đủ các trường: {', '.join(missing)}")
            return

        sdt = self.vars["SĐT"].get().strip()
        email = self.vars["Email"].get().strip()
        cccd = self.vars["CCCD"].get().strip()

        # Kiểm tra số điện thoại VN
        sdt_regex = r'^(03|05|07|08|09)\d{8}$'
        if not re.match(sdt_regex, sdt):
            messagebox.showerror("Lỗi", "Số điện thoại phải gồm 10 số và bắt đầu bằng 03,05,07,08,09.")
            return

        # Email
        email_regex = r'^[\w\.-]+@[\w\.-]+\.\w+$'
        if not re.match(email_regex, email):
            messagebox.showerror("Lỗi", "Email không đúng định dạng.")
            return

        # CCCD
        if not (cccd.isdigit() and len(cccd) == 12):
            messagebox.showerror("Lỗi", "CCCD phải gồm đúng 12 chữ số.")
            return

        # Tiền nợ
        try:
            tien_no_val = float(self.vars["Tiền nợ"].get().strip() or 0)
        except ValueError:
            messagebox.showerror("Lỗi", "Tiền nợ phải là số.")
            return

        try:
            n = NguoiThue(
                tenant_id=int(self.vars["Mã người thuê"].get().strip()),
                username=self.vars["Tên đăng nhập"].get().strip(),
                full_name=self.vars["Họ tên"].get().strip(),
                phone=sdt,
                cccd=cccd,
                email=email,
                room_id=None,  # Có thể thêm logic để lấy room_id từ combobox
                status=self.vars["Trạng thái"].get().strip() or "Chưa thuê",
                debt=tien_no_val,
                contract_status=self.vars["Hợp đồng"].get().strip() or "Chưa hợp đồng"
            )
            if self.ql.them_nguoi_thue(n):
                messagebox.showinfo("✅ Thành công", "Đã thêm người thuê")
                self.hien_thi_ds()
            else:
                messagebox.showwarning("⚠️", "Mã người thuê đã tồn tại!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Dữ liệu không hợp lệ: {e}")

    def tim(self):
        tenant_id = self.vars["Mã người thuê"].get().strip()
        if not tenant_id:
            messagebox.showwarning("Lỗi", "Nhập mã người thuê để tìm!")
            return
        try:
            n = self.ql.tim_nguoi_thue(int(tenant_id))
            if n:
                messagebox.showinfo("Thông tin", n.xem_thong_tin())
            else:
                messagebox.showerror("Không tìm thấy", "Không có người thuê này!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã người thuê phải là số!")

    def cap_nhat(self):
        tenant_id = self.vars["Mã người thuê"].get().strip()
        if not tenant_id:
            messagebox.showerror("Lỗi", "Vui lòng nhập mã người thuê cần cập nhật!")
            return
        
        try:
            kwargs = {
                'username': self.vars["Tên đăng nhập"].get().strip() or None,
                'full_name': self.vars["Họ tên"].get().strip() or None,
                'phone': self.vars["SĐT"].get().strip() or None,
                'cccd': self.vars["CCCD"].get().strip() or None,
                'email': self.vars["Email"].get().strip() or None,
                'status': self.vars["Trạng thái"].get().strip() or None,
                'debt': float(self.vars["Tiền nợ"].get().strip()) if self.vars["Tiền nợ"].get().strip() else None,
                'contract_status': self.vars["Hợp đồng"].get().strip() or None
            }
            
            if self.ql.cap_nhat_nguoi_thue(int(tenant_id), **kwargs):
                messagebox.showinfo("Thành công", "Đã cập nhật thông tin")
                self.hien_thi_ds()
            else:
                messagebox.showerror("Lỗi", "Không tìm thấy người thuê cần cập nhật!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã người thuê phải là số!")
        except Exception as e:
            messagebox.showerror("Lỗi", f"Dữ liệu không hợp lệ: {e}")

    def xoa(self):
        tenant_id = self.vars["Mã người thuê"].get().strip()
        if not tenant_id:
            messagebox.showerror("Lỗi", "Vui lòng nhập mã người thuê cần xóa!")
            return
        
        try:
            if self.ql.xoa_nguoi_thue(int(tenant_id)):
                messagebox.showinfo("Đã xóa", f"Người thuê {tenant_id} đã được xóa")
                self.hien_thi_ds()
            else:
                messagebox.showerror("Lỗi", "Không tìm thấy người thuê!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã người thuê phải là số!")

    def hien_thi_ds(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for n in self.ql.lay_ds_nguoi_thue():
            self.tree.insert("", "end", values=(
                n.tenant_id, n.username, n.full_name, n.phone, n.cccd, n.email,
                n.room_id if n.room_id else "", n.status, n.debt, n.contract_status))

# =============================
# 🔰 Chạy chương trình
# =============================
if __name__ == "__main__":
    root = tk.Tk()
    app = QuanLyNguoiThueUI(root, None)
    root.mainloop()