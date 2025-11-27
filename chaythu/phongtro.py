import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
from datetime import datetime

DB_PATH = "nhatro.db"

# =============================
# 1️⃣ Lớp Phòng trọ - ĐÃ CẬP NHẬT SQLite
# =============================
class PhongTro:
    def __init__(self, room_id, room_name, price, area, status="Trống", description="", amenities=""):
        self.room_id = room_id
        self.room_name = room_name
        self.price = price
        self.area = area
        self.status = status
        self.description = description
        self.amenities = amenities

    def xem_thong_tin(self):
        return (
            f"Mã phòng: {self.room_id}\n"
            f"Tên phòng: {self.room_name}\n"
            f"Giá thuê: {self.price:,.0f} VNĐ\n"
            f"Diện tích: {self.area} m²\n"
            f"Trạng thái: {self.status}\n"
            f"Mô tả: {self.description}\n"
            f"Tiện nghi: {self.amenities}"
        )

    def cap_nhat_thong_tin(self, room_name=None, price=None, area=None, status=None, description=None, amenities=None):
        if room_name:
            self.room_name = room_name
        if price:
            self.price = price
        if area:
            self.area = area
        if status:
            self.status = status
        if description is not None:
            self.description = description
        if amenities is not None:
            self.amenities = amenities


# =============================
# 2️⃣ Lớp Quản lý phòng trọ - ĐÃ CẬP NHẬT SQLite
# =============================
class QuanLyPhongTro:
    def __init__(self):
        self.ds_phong = []
        self._ensure_table()
        self.doc_database()

    def _ensure_table(self):
        """Đảm bảo bảng Rooms tồn tại"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS Rooms (
                room_id INTEGER PRIMARY KEY AUTOINCREMENT,
                property_id INTEGER,
                room_name TEXT,
                price DECIMAL(10,2),
                area DECIMAL(6,2),
                status TEXT DEFAULT 'Trống',
                description TEXT,
                amenities TEXT,
                created_at TEXT,
                FOREIGN KEY (property_id) REFERENCES OwnerProperties(property_id)
            )
        """)
        conn.commit()
        conn.close()

    def ghi_database(self):
        """Ghi dữ liệu vào SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        # Xóa tất cả và chèn lại
        c.execute("DELETE FROM Rooms")
        
        for p in self.ds_phong:
            c.execute("""
                INSERT INTO Rooms (room_id, room_name, price, area, status, description, amenities, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (p.room_id, p.room_name, p.price, p.area, p.status, p.description, p.amenities, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()

    def doc_database(self):
        """Đọc dữ liệu từ SQLite"""
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT room_id, room_name, price, area, status, description, amenities FROM Rooms")
            rows = c.fetchall()
            conn.close()
            
            self.ds_phong = []
            for row in rows:
                phong = PhongTro(
                    room_id=row[0],
                    room_name=row[1],
                    price=row[2],
                    area=row[2],
                    status=row[4],
                    description=row[5],
                    amenities=row[6]
                )
                self.ds_phong.append(phong)
        except Exception as e:
            print("⚠️ Lỗi đọc database:", e)

    def them_phong(self, phong):
        """Thêm phòng mới"""
        for p in self.ds_phong:
            if p.room_id == phong.room_id:
                return False
        self.ds_phong.append(phong)
        self.ghi_database()
        return True

    def tim_phong(self, room_id):
        """Tìm phòng theo ID"""
        for p in self.ds_phong:
            if p.room_id == room_id:
                return p
        return None

    def xoa_phong(self, room_id):
        """Xóa phòng"""
        phong = self.tim_phong(room_id)
        if phong:
            self.ds_phong.remove(phong)
            self.ghi_database()
            return True
        return False

    def cap_nhat_phong(self, room_id, room_name=None, price=None, area=None, status=None, description=None, amenities=None):
        """Cập nhật thông tin phòng"""
        phong = self.tim_phong(room_id)
        if phong:
            phong.cap_nhat_thong_tin(room_name, price, area, status, description, amenities)
            self.ghi_database()
            return True
        return False

    def lay_ds_phong(self):
        """Lấy danh sách phòng"""
        return self.ds_phong


# =============================
# 3️⃣ Giao diện Tkinter - ĐÃ CẬP NHẬT
# =============================
class QuanLyPhongTroUI:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self.root.title("🏠 Quản Lý Phòng Trọ")
        self.root.geometry("1700x800")
        self.root.configure(bg="#f3f3f3")

        self.ql = QuanLyPhongTro()
        self.build_ui()

    def build_ui(self):
        # === Menu 3 gạch ===
        try:
            from option import Menu3Gach
            self.menu = Menu3Gach(self, self.controller, active_menu="Quản lý phòng trọ")
        except ImportError:
            self.menu = None

        # === FORM NHẬP THÔNG TIN ===
        frame_input = tk.LabelFrame(self.root, text="📋 Thông tin phòng", font=("Segoe UI", 12, "bold"),
                                    bg="#ffffff", padx=15, pady=10, labelanchor="n", fg="#444")
        frame_input.pack(fill="x", padx=30, pady=15)

        tk.Label(frame_input, text="Mã phòng:", font=("Segoe UI", 11), bg="white").grid(row=0, column=0, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Tên phòng:", font=("Segoe UI", 11), bg="white").grid(row=0, column=2, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Giá thuê (VNĐ):", font=("Segoe UI", 11), bg="white").grid(row=1, column=0, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Diện tích (m²):", font=("Segoe UI", 11), bg="white").grid(row=1, column=2, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Trạng thái:", font=("Segoe UI", 11), bg="white").grid(row=2, column=0, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Mô tả:", font=("Segoe UI", 11), bg="white").grid(row=2, column=2, padx=10, pady=5, sticky="e")
        tk.Label(frame_input, text="Tiện nghi:", font=("Segoe UI", 11), bg="white").grid(row=3, column=0, padx=10, pady=5, sticky="e")

        # Các biến
        self.room_id_var = tk.StringVar()
        self.room_name_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.area_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Trống")
        self.description_var = tk.StringVar()
        self.amenities_var = tk.StringVar()

        # Các ô nhập liệu
        entry_opts = {"font": ("Segoe UI", 11), "width": 20}
        tk.Entry(frame_input, textvariable=self.room_id_var, **entry_opts).grid(row=0, column=1, padx=10)
        tk.Entry(frame_input, textvariable=self.room_name_var, **entry_opts).grid(row=0, column=3, padx=10)
        tk.Entry(frame_input, textvariable=self.price_var, **entry_opts).grid(row=1, column=1, padx=10)
        tk.Entry(frame_input, textvariable=self.area_var, **entry_opts).grid(row=1, column=3, padx=10)
        ttk.Combobox(frame_input, textvariable=self.status_var,
                     values=["Trống", "Đang thuê", "Bảo trì"],
                     font=("Segoe UI", 11), width=18, state="readonly").grid(row=2, column=1, padx=10)
        tk.Entry(frame_input, textvariable=self.description_var, **entry_opts).grid(row=2, column=3, padx=10)
        tk.Entry(frame_input, textvariable=self.amenities_var, **entry_opts).grid(row=3, column=1, padx=10)

        # === NÚT CHỨC NĂNG ===
        frame_btn = tk.Frame(self.root, bg="#f3f3f3")
        frame_btn.pack(pady=10)
        style = {"font": ("Segoe UI", 11, "bold"), "bg": "#1565C0", "fg": "white", "width": 15, "height": 1}
        tk.Button(frame_btn, text="➕ Thêm phòng", command=self.them_phong, **style).grid(row=0, column=0, padx=10)
        tk.Button(frame_btn, text="🔍 Tìm phòng", command=self.tim_phong, **style).grid(row=0, column=1, padx=10)
        tk.Button(frame_btn, text="📝 Cập nhật", command=self.cap_nhat_phong, **style).grid(row=0, column=2, padx=10)
        tk.Button(frame_btn, text="🗑️ Xóa phòng", command=self.xoa_phong, **style).grid(row=0, column=3, padx=10)
        tk.Button(frame_btn, text="📜 Làm mới", command=self.hien_thi_ds_phong, **style).grid(row=0, column=4, padx=10)

        # === DANH SÁCH PHÒNG ===
        frame_list = tk.LabelFrame(self.root, text="📄 Danh sách phòng trọ", font=("Segoe UI", 12, "bold"),
                                   bg="#ffffff", padx=10, pady=10, labelanchor="n", fg="#444")
        frame_list.pack(fill="both", expand=True, padx=30, pady=10)

        columns = ("Mã phòng", "Tên phòng", "Giá thuê", "Diện tích", "Trạng thái", "Mô tả", "Tiện nghi")
        self.tree = ttk.Treeview(frame_list, columns=columns, show="headings", height=10)

        # ✅ Tất cả cột cùng độ rộng 150, căn giữa
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, anchor="center", width=200, stretch=False)

        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Button-1>", self.disable_column_resize)
        self.hien_thi_ds_phong()

    # ============================
    # 🚀 Các hàm chức năng
    # ============================
    def chon_menu(self, ten_menu):
        if ten_menu == "Trang chủ":
            self.root.destroy()
        elif ten_menu == "Quản lý phòng trọ":
            print("Chuyển sang quản lý phòng trọ")
        elif ten_menu == "Quản lý người thuê":
            print("Đang ở quản lý người thuê")
        elif ten_menu == "Quản lý hợp đồng":
            print("Chuyển sang quản lý hợp đồng")

    def them_phong(self):
        room_id = self.room_id_var.get().strip()
        room_name = self.room_name_var.get().strip()
        price = self.price_var.get().strip()
        area = self.area_var.get().strip()
        status = self.status_var.get().strip()
        description = self.description_var.get().strip()
        amenities = self.amenities_var.get().strip()

        if not room_id or not room_name or not price or not area:
            messagebox.showerror("Lỗi", "Vui lòng nhập đầy đủ thông tin!")
            return
        
        try:
            room_id = int(room_id)
            price = float(price)
            area = float(area)
        except ValueError:
            messagebox.showerror("Lỗi", "Mã phòng phải là số nguyên, Giá thuê và Diện tích phải là số!")
            return

        phong = PhongTro(room_id, room_name, price, area, status, description, amenities)
        if self.ql.them_phong(phong):
            messagebox.showinfo("Thành công", f"Đã thêm phòng {room_name}")
            self.hien_thi_ds_phong()
        else:
            messagebox.showwarning("Trùng mã", "Mã phòng đã tồn tại!")

    def tim_phong(self):
        room_id = self.room_id_var.get().strip()
        if not room_id:
            messagebox.showwarning("Lỗi", "Vui lòng nhập mã phòng để tìm!")
            return
        
        try:
            room_id = int(room_id)
            phong = self.ql.tim_phong(room_id)
            if phong:
                messagebox.showinfo("Thông tin phòng", phong.xem_thong_tin())
            else:
                messagebox.showerror("Không tìm thấy", "Không tồn tại phòng này!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã phòng phải là số!")

    def cap_nhat_phong(self):
        room_id = self.room_id_var.get().strip()
        room_name = self.room_name_var.get().strip()
        price = self.price_var.get().strip()
        area = self.area_var.get().strip()
        status = self.status_var.get().strip()
        description = self.description_var.get().strip()
        amenities = self.amenities_var.get().strip()

        if not room_id:
            messagebox.showerror("Lỗi", "Vui lòng nhập mã phòng cần cập nhật!")
            return
        
        try:
            room_id = int(room_id)
            price = float(price) if price else None
            area = float(area) if area else None
            
            if self.ql.cap_nhat_phong(room_id, room_name or None, price, area, status or None, description or None, amenities or None):
                messagebox.showinfo("Thành công", "Đã cập nhật thông tin phòng.")
                self.hien_thi_ds_phong()
            else:
                messagebox.showerror("Lỗi", "Không tìm thấy phòng cần cập nhật!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã phòng phải là số, Giá thuê và Diện tích phải là số!")

    def xoa_phong(self):
        room_id = self.room_id_var.get().strip()
        if not room_id:
            messagebox.showwarning("Lỗi", "Vui lòng nhập mã phòng cần xóa!")
            return
        
        try:
            room_id = int(room_id)
            if self.ql.xoa_phong(room_id):
                messagebox.showinfo("Đã xóa", f"Đã xóa phòng {room_id}")
                self.hien_thi_ds_phong()
            else:
                messagebox.showerror("Lỗi", "Không tìm thấy phòng cần xóa!")
        except ValueError:
            messagebox.showerror("Lỗi", "Mã phòng phải là số!")

    def hien_thi_ds_phong(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        for p in self.ql.lay_ds_phong():
            self.tree.insert("", "end", values=(
                p.room_id, p.room_name, f"{p.price:,.0f} VNĐ", f"{p.area} m²", 
                p.status, p.description, p.amenities))

    def disable_column_resize(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region == "separator":
            return "break"

# =============================
# 🔰 Chạy chương trình
# =============================
if __name__ == "__main__":
    root = tk.Tk()
    app = QuanLyPhongTroUI(root, None)
    root.mainloop()