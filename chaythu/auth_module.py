# auth_module.py
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk
import sqlite3
import hashlib
from datetime import datetime
import re
import sys
import os

# Thêm đường dẫn để tránh lỗi import
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

DB_PATH = "nhatro.db"

# -----------------------
# KHỞI TẠO BẢNG CẦN THIẾT - ĐÃ CẬP NHẬT ĐẦY ĐỦ
# -----------------------
def _ensure_user_table():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Bảng User chính
    c.execute("""
        CREATE TABLE IF NOT EXISTS User (
            User_ID INTEGER PRIMARY KEY AUTOINCREMENT,
            Username TEXT UNIQUE,
            Password TEXT,
            VaiTro INTEGER,
            HoTen TEXT,
            NgaySinh TEXT,
            Email TEXT,
            SDT TEXT,
            CCCD TEXT
        )
    """)
    
    # Bảng thông tin bất động sản của chủ trọ 
    c.execute("""
        CREATE TABLE IF NOT EXISTS OwnerProperties (
            property_id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_username TEXT,
            area_name TEXT,
            address TEXT,
            description TEXT,
            contact_info TEXT,
            created_at TEXT,
            FOREIGN KEY (owner_username) REFERENCES User(Username)
        )
    """)
    
    # Bảng phòng trọ (schema thống nhất)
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
    
    # Bảng người thuê (schema thống nhất)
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
    
    # Bảng yêu cầu thuê
    c.execute("""
        CREATE TABLE IF NOT EXISTS RentalRequests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_username TEXT,
            owner_username TEXT,
            room_id INTEGER,
            status TEXT,
            created_at TEXT,
            FOREIGN KEY (tenant_username) REFERENCES User(Username),
            FOREIGN KEY (owner_username) REFERENCES User(Username)
        )
    """)
    
    # Bảng thông báo
    c.execute("""
        CREATE TABLE IF NOT EXISTS Notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant_username TEXT,
            message TEXT,
            is_read INTEGER DEFAULT 0,
            created_at TEXT,
            related_request_id INTEGER
        )
    """)
    
    # Bảng hợp đồng
    c.execute('''
        CREATE TABLE IF NOT EXISTS HopDong (
            ma_hop_dong TEXT PRIMARY KEY,
            ten_nguoi_thue TEXT,
            phong TEXT,
            ngay_bat_dau TEXT,
            ngay_ket_thuc TEXT,
            trang_thai TEXT,
            file_path TEXT,
            dieu_khoan TEXT,
            tenant_info TEXT,
            room_info TEXT,
            owner_info TEXT,
            created_at TEXT
        )
    ''')
    
    conn.commit()
    conn.close()

def _ensure_tenant_tables():
    """Đảm bảo các bảng liên quan đến người thuê tồn tại"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Bảng thông tin người thuê chi tiết
    c.execute("""
        CREATE TABLE IF NOT EXISTS TenantInfo (
            tenant_username TEXT PRIMARY KEY,
            full_name TEXT,
            gender TEXT,
            birth_date TEXT,
            phone TEXT,
            email TEXT,
            job TEXT,
            cccd TEXT,
            note TEXT
        )
    """)
    
    conn.commit()
    conn.close()

# ensure tables exist at import
_try1 = _ensure_user_table()
_try2 = _ensure_tenant_tables()

# -----------------------
# HÀM HỖ TRỢ VALIDATION CHUNG
# -----------------------
def _validate_fullname(name):
    return bool(re.match(r"^[A-Za-zÀ-ỹ\s]+$", name))

def _validate_email_gmail(email):
    return bool(re.match(r"^[a-zA-Z0-9._%+-]+@gmail\.com$", email))

def _validate_phone(phone):
    return bool(re.match(r"^0\d{9}$", phone))

def _validate_cccd(cccd):
    return bool(re.match(r"^\d{9}$", cccd) or re.match(r"^\d{12}$", cccd))

def _validate_birth_date(birth):
    try:
        datetime.strptime(birth, "%d/%m/%Y")
        return True
    except Exception:
        return False

def _hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def validate_password_strength(pw):
    if len(pw) < 8:
        return "Mật khẩu phải có ít nhất 8 ký tự!"
    if not re.search(r"[A-Z]", pw):
        return "Mật khẩu phải chứa ít nhất 1 chữ in hoa!"
    if not re.search(r"[a-z]", pw):
        return "Mật khẩu phải chứa ít nhất 1 chữ thường!"
    if not re.search(r"[0-9]", pw):
        return "Mật khẩu phải chứa ít nhất 1 chữ số!"
    return None

# -----------------------
# HÀM HỖ TRỢ TÌM KIẾM THEO KHU VỰC
# -----------------------
def get_all_areas():
    """Lấy danh sách tất cả khu vực từ các bất động sản hiện có"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT DISTINCT area_name FROM OwnerProperties WHERE area_name IS NOT NULL ORDER BY area_name")
    areas = [area[0] for area in c.fetchall()]
    conn.close()
    return areas

def get_owners_by_area(area_name):
    """Lấy danh sách chủ trọ theo khu vực"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT DISTINCT op.owner_username, u.HoTen, op.address, op.description, 
               op.contact_info, op.property_id
        FROM OwnerProperties op
        JOIN User u ON op.owner_username = u.Username
        WHERE op.area_name LIKE ? OR op.address LIKE ?
    """, (f'%{area_name}%', f'%{area_name}%'))
    owners = c.fetchall()
    conn.close()
    return owners

def search_owners_by_location(location_keyword):
    """Tìm chủ trọ theo từ khóa địa điểm"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT DISTINCT op.owner_username, u.HoTen, op.area_name, op.address, 
               op.description, op.contact_info, op.property_id
        FROM OwnerProperties op
        JOIN User u ON op.owner_username = u.Username
        WHERE op.area_name LIKE ? OR op.address LIKE ?
    """, (f'%{location_keyword}%', f'%{location_keyword}%'))
    owners = c.fetchall()
    conn.close()
    return owners

def get_rooms_by_owner(owner_username):
    """Lấy danh sách phòng của chủ trọ"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT r.room_id, r.room_name, r.price, r.area, r.status, r.description,
               r.amenities, op.address, op.area_name
        FROM Rooms r
        JOIN OwnerProperties op ON r.property_id = op.property_id
        WHERE op.owner_username = ?
    """, (owner_username,))
    rooms = c.fetchall()
    conn.close()
    return rooms

def get_room_details(room_id):
    """Lấy chi tiết phòng"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT r.room_name, r.price, r.area, r.status, r.description, r.amenities,
               op.address, op.area_name, u.HoTen, op.contact_info
        FROM Rooms r
        JOIN OwnerProperties op ON r.property_id = op.property_id
        JOIN User u ON op.owner_username = u.Username
        WHERE r.room_id = ?
    """, (room_id,))
    room = c.fetchone()
    conn.close()
    return room

# -----------------------
# REGISTER: giữ giao diện gốc
# -----------------------
def register_user(parent, vaitro, title):
    """
    vaitro: 1 = chủ trọ, 2 = người thuê
    title: string hiển thị trên cửa sổ
    """
    _ensure_user_table()
    reg_window = tk.Toplevel(parent)
    reg_window.title(title)
    reg_window.geometry("420x560")
    reg_window.config(bg="#f9f9f9")

    tk.Label(reg_window, text=title, font=("Arial", 14, "bold"), bg="#f9f9f9").pack(pady=12)

    fields = {}
    labels = [
        ("Họ và tên:", "HoTen"),
        ("Ngày sinh (dd/mm/yyyy):", "NgaySinh"),
        ("Email (Gmail):", "Email"),
        ("Số điện thoại:", "SDT"),
        ("CCCD/CMND:", "CCCD"),
        ("Tên đăng nhập:", "Username"),
        ("Mật khẩu:", "Password"),
        ("Nhập lại mật khẩu:", "Confirm")
    ]

    for label, key in labels:
        tk.Label(reg_window, text=label, bg="#f9f9f9").pack(anchor='w', padx=20)
        entry = tk.Entry(reg_window, width=40, show="*" if "Mật khẩu" in label else "")
        entry.pack(pady=4, padx=20)
        fields[key] = entry

    def do_register():
        data = {k: v.get().strip() for k, v in fields.items()}

        # required basic check
        if not all([data["HoTen"], data["Username"], data["Password"], data["Confirm"], data["SDT"], data["Email"]]):
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đủ các trường bắt buộc.")
            return

        # password match
        if data["Password"] != data["Confirm"]:
            messagebox.showerror("Lỗi", "Mật khẩu nhập lại không khớp.")
            return

        # fullname
        if not _validate_fullname(data["HoTen"]):
            messagebox.showerror("Lỗi", "Họ tên chỉ được chứa chữ cái và khoảng trắng.")
            return

        # birth if present
        if data["NgaySinh"]:
            if not _validate_birth_date(data["NgaySinh"]):
                messagebox.showerror("Lỗi", "Ngày sinh không hợp lệ! Định dạng dd/mm/yyyy.")
                return

        # email gmail
        if not _validate_email_gmail(data["Email"]):
            messagebox.showerror("Lỗi", "Email không hợp lệ! Vui lòng nhập Gmail.")
            return

        # phone
        if not _validate_phone(data["SDT"]):
            messagebox.showerror("Lỗi", "Số điện thoại không hợp lệ! Phải gồm 10 chữ số và bắt đầu bằng 0.")
            return

        # cccd
        if data["CCCD"]:
            if not _validate_cccd(data["CCCD"]):
                messagebox.showerror("Lỗi", "CCCD/CMND phải gồm 9 hoặc 12 chữ số.")
                return

        # username
        if len(data["Username"]) < 4 or " " in data["Username"]:
            messagebox.showerror("Lỗi", "Tên đăng nhập phải có ít nhất 4 ký tự và không chứa khoảng trắng.")
            return

        # password strength
        pw_err = validate_password_strength(data["Password"])
        if pw_err:
            messagebox.showerror("Lỗi", pw_err)
            return

        # save to DB
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        try:
            hashed_pw = _hash_password(data["Password"])
            c.execute("""
                INSERT INTO User (Username, Password, VaiTro, HoTen, NgaySinh, Email, SDT, CCCD)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (data["Username"], hashed_pw, vaitro, data["HoTen"], data["NgaySinh"], data["Email"], data["SDT"], data["CCCD"]))
            conn.commit()
            role_text = "Chủ trọ" if vaitro == 1 else "Người thuê"
            messagebox.showinfo("Thành công", f"Đăng ký {role_text} thành công!")
            reg_window.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Lỗi", "Tên đăng nhập đã tồn tại.")
        finally:
            conn.close()

    tk.Button(reg_window, text="Đăng ký", bg="#4CAF50", fg="white",
              font=("Arial", 11, "bold"), width=18, command=do_register).pack(pady=16)

# -----------------------
# FORGOT PASSWORD
# -----------------------
def _forgot_password_flow(parent, role):
    """
    role: 1 for owner, 2 for tenant
    """
    top = tk.Toplevel(parent)
    top.title("Quên mật khẩu")
    top.geometry("360x220")
    top.config(bg="#f9f9f9")

    tk.Label(top, text="Đặt lại mật khẩu", font=("Arial", 12, "bold"), bg="#f9f9f9").pack(pady=8)
    tk.Label(top, text="Tên đăng nhập:", bg="#f9f9f9").pack()
    username_entry = tk.Entry(top, width=32); username_entry.pack(pady=5)
    tk.Label(top, text="Email đã đăng ký (Gmail):", bg="#f9f9f9").pack()
    email_entry = tk.Entry(top, width=32); email_entry.pack(pady=5)

    def verify_and_reset():
        u = username_entry.get().strip()
        e = email_entry.get().strip()
        if not u or not e:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đủ thông tin.")
            return
        if not _validate_email_gmail(e):
            messagebox.showerror("Lỗi", "Email không hợp lệ. Vui lòng nhập Gmail.")
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT * FROM User WHERE Username=? AND Email=? AND VaiTro=?", (u, e, role))
        user = c.fetchone()
        conn.close()
        if not user:
            messagebox.showerror("Lỗi", "Không tìm thấy tài khoản với thông tin vừa nhập.")
            return
        # mở form reset
        reset_win = tk.Toplevel(top)
        reset_win.title("Đặt mật khẩu mới")
        reset_win.geometry("340x200")
        reset_win.config(bg="#f9f9f9")
        tk.Label(reset_win, text="Mật khẩu mới:", bg="#f9f9f9").pack(pady=6)
        pw1 = tk.Entry(reset_win, show="*", width=30); pw1.pack(pady=4)
        tk.Label(reset_win, text="Xác nhận mật khẩu:", bg="#f9f9f9").pack(pady=6)
        pw2 = tk.Entry(reset_win, show="*", width=30); pw2.pack(pady=4)

        def do_reset():
            p1 = pw1.get().strip(); p2 = pw2.get().strip()
            if not p1 or not p2:
                messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập mật khẩu mới và xác nhận.")
                return
            if p1 != p2:
                messagebox.showerror("Lỗi", "Mật khẩu xác nhận không khớp."); return
            pw_err = validate_password_strength(p1)
            if pw_err:
                messagebox.showerror("Lỗi", pw_err); return
            hashed = _hash_password(p1)
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE User SET Password=? WHERE Username=?", (hashed, u))
            conn.commit(); conn.close()
            messagebox.showinfo("Thành công", "Đặt lại mật khẩu thành công! Vui lòng đăng nhập lại.")
            reset_win.destroy(); top.destroy()

        tk.Button(reset_win, text="Xác nhận", bg="#4CAF50", fg="white", width=16, command=do_reset).pack(pady=12)

    tk.Button(top, text="Xác minh", bg="#4CAF50", fg="white", width=16, command=verify_and_reset).pack(pady=12)

# -----------------------
# ĐĂNG NHẬP CHỦ TRỌ
# -----------------------
def open_owner_login(parent):
    login_window = tk.Toplevel(parent)
    login_window.title("Đăng nhập - Chủ trọ")
    login_window.geometry("360x360")
    login_window.config(bg="#f9f9f9")

    tk.Label(login_window, text="Đăng nhập dành cho Chủ trọ", font=("Arial", 14, "bold"), bg="#f9f9f9").pack(pady=18)

    tk.Label(login_window, text="Tên đăng nhập:", bg="#f9f9f9").pack()
    username_entry = tk.Entry(login_window, width=30); username_entry.pack(pady=5)

    tk.Label(login_window, text="Mật khẩu:", bg="#f9f9f9").pack()
    password_entry = tk.Entry(login_window, width=30, show="*"); password_entry.pack(pady=5)

    show_password_var = tk.BooleanVar()
    tk.Checkbutton(login_window, text="Hiện mật khẩu", variable=show_password_var,
                   bg="#f9f9f9", command=lambda: password_entry.config(show="" if show_password_var.get() else "*")).pack()

    def login():
        username = username_entry.get().strip()
        password = password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return
        hashed_pw = _hash_password(password)
        conn = sqlite3.connect(DB_PATH); c = conn.cursor()
        c.execute("SELECT * FROM User WHERE Username=? AND Password=? AND VaiTro=1", (username, hashed_pw))
        user = c.fetchone(); conn.close()
        if user:
            messagebox.showinfo("Đăng nhập thành công", f"Chào mừng, Chủ trọ {user[4]}!")
            login_window.destroy()
            # Import trễ để tránh circular import
            def open_dashboard():
                from dashboard import open_owner_dashboard
                open_owner_dashboard(parent, user[0], user[4])
            open_dashboard()
        else:
            messagebox.showerror("Lỗi", "Tên đăng nhập hoặc mật khẩu sai!")

    tk.Button(login_window, text="Đăng nhập", bg="#4CAF50", fg="white", font=("Arial", 11, "bold"),
              width=18, command=login).pack(pady=10)

    # Quên mật khẩu
    q_label = tk.Label(login_window, text="Quên mật khẩu?", fg="blue", bg="#f9f9f9", cursor="hand2")
    q_label.pack()
    q_label.bind("<Button-1>", lambda e: _forgot_password_flow(login_window, 1))

    # Nút đăng ký
    tk.Button(login_window, text="Chưa có tài khoản? Đăng ký ngay", font=("Arial", 10, "underline"),
              bg="#f9f9f9", fg="blue", bd=0, cursor="hand2",
              command=lambda: register_user(login_window, 1, "Đăng ký Chủ trọ")).pack(pady=6)

# -----------------------
# ĐĂNG NHẬP NGƯỜI THUÊ
# -----------------------
def open_tenant_page(parent):
    login_window = tk.Toplevel(parent)
    login_window.title("Đăng nhập - Người thuê")
    login_window.geometry("360x360")
    login_window.config(bg="#f9f9f9")

    tk.Label(login_window, text="Đăng nhập dành cho Người thuê", font=("Arial", 14, "bold"), bg="#f9f9f9").pack(pady=18)

    tk.Label(login_window, text="Tên đăng nhập:", bg="#f9f9f9").pack()
    username_entry = tk.Entry(login_window, width=30); username_entry.pack(pady=5)

    tk.Label(login_window, text="Mật khẩu:", bg="#f9f9f9").pack()
    password_entry = tk.Entry(login_window, width=30, show="*"); password_entry.pack(pady=5)

    show_password_var = tk.BooleanVar()
    tk.Checkbutton(login_window, text="Hiện mật khẩu", variable=show_password_var,
                   bg="#f9f9f9", command=lambda: password_entry.config(show="" if show_password_var.get() else "*")).pack()

    def login():
        username = username_entry.get().strip()
        password = password_entry.get().strip()
        if not username or not password:
            messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return
        hashed_pw = _hash_password(password)
        conn = sqlite3.connect(DB_PATH); c = conn.cursor()
        c.execute("SELECT * FROM User WHERE Username=? AND Password=? AND VaiTro=2", (username, hashed_pw))
        user = c.fetchone(); conn.close()
        if user:
            messagebox.showinfo("Đăng nhập thành công", f"Chào mừng, {user[4]}!")
            login_window.destroy()
            # mở giao diện tìm kiếm theo khu vực
            _open_area_search_window(parent, username, user[4])
        else:
            messagebox.showerror("Lỗi", "Tên đăng nhập hoặc mật khẩu sai!")

    tk.Button(login_window, text="Đăng nhập", bg="#2196F3", fg="white", font=("Arial", 11, "bold"),
              width=18, command=login).pack(pady=10)

    # Quên mật khẩu
    q_label = tk.Label(login_window, text="Quên mật khẩu?", fg="blue", bg="#f9f9f9", cursor="hand2")
    q_label.pack()
    q_label.bind("<Button-1>", lambda e: _forgot_password_flow(login_window, 2))

    # đăng ký link
    tk.Button(login_window, text="Chưa có tài khoản? Đăng ký ngay", font=("Arial", 10, "underline"),
              bg="#f9f9f9", fg="blue", bd=0, cursor="hand2",
              command=lambda: register_user(login_window, 2, "Đăng ký Người thuê")).pack(pady=6)

# -----------------------
# GIAO DIỆN TÌM KIẾM THEO KHU VỰC
# -----------------------
def _open_area_search_window(parent, tenant_username, tenant_display_name):
    """Mở giao diện tìm kiếm nhà trọ theo khu vực"""
    win = tk.Toplevel(parent)
    win.title("🔍 Tìm kiếm nhà trọ theo khu vực")
    win.geometry("900x600")
    win.config(bg="#f9f9f9")

    # Header với thông báo
    header_frame = tk.Frame(win, bg="#f9f9f9")
    header_frame.pack(fill='x', padx=12, pady=8)
    
    def show_notifications():
        _open_notifications_window(win, tenant_username)
    
    unread_count = _get_unread_notifications_count(tenant_username)
    badge_text = f"🔔 Thông báo ({unread_count})" if unread_count > 0 else "🔔 Thông báo"
    
    notification_btn = tk.Button(
        header_frame, 
        text=badge_text,
        command=show_notifications,
        bg="#FFA500" if unread_count > 0 else "#E0E0E0",
        fg="white" if unread_count > 0 else "black",
        font=("Arial", 10, "bold"),
        width=20
    )
    notification_btn.pack(side='right', padx=5)

    tk.Label(header_frame, text=f"Xin chào, {tenant_display_name}!", 
             font=("Arial", 12, "bold"), bg="#f9f9f9").pack(side='left')

    # Frame tìm kiếm
    search_frame = tk.LabelFrame(win, text="📍 Tìm kiếm nhà trọ", font=("Arial", 12, "bold"),
                              bg="#ffffff", padx=15, pady=10)
    search_frame.pack(fill='x', padx=20, pady=10)

    tk.Label(search_frame, text="Nhập khu vực/địa điểm:", font=("Arial", 11), bg="white").pack(side='left', padx=5)
    
    search_var = tk.StringVar()
    search_entry = tk.Entry(search_frame, textvariable=search_var, width=40, font=("Arial", 11))
    search_entry.pack(side='left', padx=10)
    
    def search_owners():
        location_keyword = search_var.get().strip()
        if not location_keyword:
            messagebox.showwarning("Cảnh báo", "Vui lòng nhập khu vực hoặc địa điểm!")
            return
        
        owners = search_owners_by_location(location_keyword)
        display_owners(owners, location_keyword)

    search_btn = tk.Button(search_frame, text="🔍 Tìm kiếm", command=search_owners,
                          bg="#4CAF50", fg="white", font=("Arial", 11, "bold"))
    search_btn.pack(side='left', padx=10)

    # Gợi ý khu vực phổ biến
    popular_areas_frame = tk.Frame(win, bg="#f9f9f9")
    popular_areas_frame.pack(fill='x', padx=20, pady=5)
    
    tk.Label(popular_areas_frame, text="Khu vực phổ biến:", 
             font=("Arial", 10), bg="#f9f9f9", fg="gray").pack(side='left')
    
    # Lấy các khu vực có sẵn từ database
    existing_areas = get_all_areas()
    if existing_areas:
        for area in existing_areas[:6]:  # Hiển thị tối đa 6 khu vực
            area_btn = tk.Button(popular_areas_frame, text=area, 
                               command=lambda a=area: search_var.set(a),
                               font=("Arial", 9), bg="#E3F2FD", relief="flat")
            area_btn.pack(side='left', padx=5)

    # Frame hiển thị kết quả
    result_frame = tk.Frame(win, bg="#f9f9f9")
    result_frame.pack(fill='both', expand=True, padx=20, pady=10)

    def display_owners(owners, search_keyword):
        # Xóa kết quả cũ
        for widget in result_frame.winfo_children():
            widget.destroy()

        if not owners:
            tk.Label(result_frame, text=f"Không tìm thấy nhà trọ nào tại '{search_keyword}'",
                    font=("Arial", 12), bg="#f9f9f9", fg="gray").pack(pady=50)
            return

        tk.Label(result_frame, text=f"📋 Tìm thấy {len(owners)} nhà trọ tại '{search_keyword}'",
                font=("Arial", 14, "bold"), bg="#f9f9f9").pack(pady=10)

        # Tạo canvas với scrollbar
        canvas = tk.Canvas(result_frame, bg="#f9f9f9")
        scrollbar = tk.Scrollbar(result_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f9f9f9")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Hiển thị từng chủ trọ
        for i, (username, name, area_name, address, description, contact_info, property_id) in enumerate(owners):
            owner_frame = tk.Frame(scrollable_frame, bg="white", relief="raised", bd=1)
            owner_frame.pack(fill='x', padx=10, pady=8, ipadx=10, ipady=10)

            # Thông tin chủ trọ
            info_text = f"👤 Chủ trọ: {name}\n"
            if area_name:
                info_text += f"📍 Khu vực: {area_name}\n"
            info_text += f"🏠 Địa chỉ: {address}\n"
            if description:
                info_text += f"📝 Mô tả: {description}\n"
            if contact_info:
                info_text += f"📞 Liên hệ: {contact_info}"

            tk.Label(owner_frame, text=info_text, font=("Arial", 11), 
                    bg="white", justify='left', anchor='w').pack(side='left', fill='x', expand=True)

            # Nút xem phòng
            view_btn = tk.Button(owner_frame, text="🏠 Xem phòng", 
                               command=lambda u=username: view_owner_rooms(u),
                               bg="#2196F3", fg="white", font=("Arial", 10, "bold"))
            view_btn.pack(side='right', padx=10)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def view_owner_rooms(owner_username):
        """Xem danh sách phòng của chủ trọ"""
        rooms = get_rooms_by_owner(owner_username)
        
        room_win = tk.Toplevel(win)
        room_win.title(f"🏠 Danh sách phòng trọ")
        room_win.geometry("700x500")
        room_win.config(bg="#f9f9f9")

        tk.Label(room_win, text="🏠 Danh sách phòng trọ", 
                font=("Arial", 14, "bold"), bg="#f9f9f9").pack(pady=10)

        if not rooms:
            tk.Label(room_win, text="Chủ trọ này chưa có phòng nào để cho thuê",
                    font=("Arial", 12), bg="#f9f9f9", fg="gray").pack(pady=50)
            return

        # Tạo canvas với scrollbar
        canvas = tk.Canvas(room_win, bg="#f9f9f9")
        scrollbar = tk.Scrollbar(room_win, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f9f9f9")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Hiển thị từng phòng
        for room_id, room_name, price, area, status, description, amenities, address, area_name in rooms:
            room_frame = tk.Frame(scrollable_frame, bg="white", relief="groove", bd=1)
            room_frame.pack(fill='x', padx=15, pady=8, ipadx=10, ipady=10)

            # Thông tin phòng
            info_text = f"🏠 {room_name}\n"
            info_text += f"💰 Giá: {price:,.0f} VNĐ/tháng\n"
            info_text += f"📐 Diện tích: {area} m²\n"
            info_text += f"📍 Địa chỉ: {address}, {area_name}\n"
            info_text += f"📊 Trạng thái: {status}"
            if description:
                info_text += f"\n📝 Mô tả: {description}"
            if amenities:
                info_text += f"\n🎯 Tiện nghi: {amenities}"

            tk.Label(room_frame, text=info_text, font=("Arial", 11), 
                    bg="white", justify='left', anchor='w').pack(side='left', fill='x', expand=True)

            # Nút xem chi tiết và gửi yêu cầu
            btn_frame = tk.Frame(room_frame, bg="white")
            btn_frame.pack(side='right', padx=10)

            if status == "Trống":
                request_btn = tk.Button(btn_frame, text="📩 Gửi yêu cầu", 
                                      command=lambda rid=room_id: send_rental_request(rid, owner_username, tenant_username),
                                      bg="#4CAF50", fg="white", font=("Arial", 10, "bold"))
                request_btn.pack(pady=2)
            else:
                status_label = tk.Label(btn_frame, text="Đã thuê", 
                                      fg="red", font=("Arial", 10, "bold"), bg="white")
                status_label.pack(pady=2)

            detail_btn = tk.Button(btn_frame, text="👁️ Chi tiết", 
                                 command=lambda rid=room_id: show_room_details(rid),
                                 bg="#2196F3", fg="white", font=("Arial", 10, "bold"))
            detail_btn.pack(pady=2)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    def show_room_details(room_id):
        """Hiển thị chi tiết phòng"""
        room = get_room_details(room_id)
        if not room:
            messagebox.showerror("Lỗi", "Không tìm thấy thông tin phòng!")
            return
        
        room_name, price, area, status, description, amenities, address, area_name, owner_name, contact_info = room
        
        detail_win = tk.Toplevel(win)
        detail_win.title(f"Chi tiết phòng {room_name}")
        detail_win.geometry("500x400")
        detail_win.config(bg="#f9f9f9")

        tk.Label(detail_win, text=f"🏠 {room_name}", 
                font=("Arial", 16, "bold"), bg="#f9f9f9").pack(pady=10)

        info_frame = tk.Frame(detail_win, bg="white", relief="raised", bd=1)
        info_frame.pack(fill='both', expand=True, padx=20, pady=10, ipadx=10, ipady=10)

        info_text = f"💰 Giá thuê: {price:,.0f} VNĐ/tháng\n"
        info_text += f"📐 Diện tích: {area} m²\n"
        info_text += f"📍 Khu vực: {area_name}\n"
        info_text += f"🏠 Địa chỉ: {address}\n"
        info_text += f"👤 Chủ trọ: {owner_name}\n"
        info_text += f"📞 Liên hệ: {contact_info}\n"
        info_text += f"📊 Trạng thái: {status}\n"
        if description:
            info_text += f"📝 Mô tả: {description}\n"
        if amenities:
            info_text += f"🎯 Tiện nghi: {amenities}"

        tk.Label(info_frame, text=info_text, font=("Arial", 11), 
                bg="white", justify='left', anchor='w').pack(fill='both', expand=True)

        tk.Button(detail_win, text="Đóng", command=detail_win.destroy,
                 bg="#2196F3", fg="white", font=("Arial", 11, "bold")).pack(pady=10)

# -----------------------
# HÀM THÔNG BÁO (BỔ SUNG)
# -----------------------
def _get_unread_notifications_count(tenant_username):
    """Đếm số thông báo chưa đọc"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM Notifications WHERE tenant_username=? AND is_read=0", (tenant_username,))
    count = c.fetchone()[0]
    conn.close()
    return count

def _get_notifications(tenant_username):
    """Lấy tất cả thông báo của người thuê"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT id, message, is_read, created_at 
        FROM Notifications 
        WHERE tenant_username=? 
        ORDER BY created_at DESC
    """, (tenant_username,))
    notifications = c.fetchall()
    conn.close()
    return notifications

def _open_notifications_window(parent, tenant_username):
    """Mở cửa sổ hiển thị thông báo"""
    win = tk.Toplevel(parent)
    win.title("Thông báo của bạn")
    win.geometry("500x400")
    win.config(bg="#f9f9f9")

    # Header
    header_frame = tk.Frame(win, bg="#f9f9f9")
    header_frame.pack(fill='x', padx=12, pady=8)
    
    tk.Button(header_frame, text="⬅️ Quay lại", command=win.destroy).pack(side='left')
    tk.Label(header_frame, text="📨 Thông báo", font=("Arial", 14, "bold"), bg="#f9f9f9").pack(side='left', padx=10)

    # Danh sách thông báo
    list_frame = tk.Frame(win, bg="#f9f9f9")
    list_frame.pack(fill='both', expand=True, padx=12, pady=8)

    # Lấy thông báo từ database
    notifications = _get_notifications(tenant_username)
    
    if not notifications:
        tk.Label(list_frame, text="Chưa có thông báo nào.", fg="gray", bg="#f9f9f9").pack(pady=20)
    else:
        canvas = tk.Canvas(list_frame, bg="#f9f9f9")
        scrollbar = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="#f9f9f9")

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # Hiển thị từng thông báo
        for notif_id, message, is_read, created_at in notifications:
            # Định dạng thời gian
            try:
                dt = datetime.fromisoformat(created_at)
                time_str = dt.strftime("%d/%m/%Y %H:%M")
            except:
                time_str = created_at

            # Màu nền: màu nhạt cho chưa đọc, trắng cho đã đọc
            bg_color = "#E3F2FD" if not is_read else "white"
            
            notif_frame = tk.Frame(
                scrollable_frame, 
                bg=bg_color, 
                relief="solid", 
                bd=1,
                padx=10,
                pady=8
            )
            notif_frame.pack(fill='x', pady=4, padx=4)

            # Nội dung thông báo
            tk.Label(
                notif_frame, 
                text=message, 
                bg=bg_color, 
                wraplength=400, 
                justify="left",
                font=("Arial", 10, "bold" if not is_read else "normal")
            ).pack(anchor='w')

            # Thời gian
            tk.Label(
                notif_frame, 
                text=time_str, 
                bg=bg_color, 
                fg="gray",
                font=("Arial", 8)
            ).pack(anchor='w', pady=(2, 0))

            # Nút đánh dấu đã đọc (nếu chưa đọc)
            if not is_read:
                def mark_as_read(nid=notif_id):
                    conn = sqlite3.connect(DB_PATH)
                    c = conn.cursor()
                    c.execute("UPDATE Notifications SET is_read=1 WHERE id=?", (nid,))
                    conn.commit()
                    conn.close()
                    win.destroy()
                    _open_notifications_window(parent, tenant_username)  # Reload
                
                tk.Button(
                    notif_frame,
                    text="✓ Đánh dấu đã đọc",
                    command=mark_as_read,
                    bg="#4CAF50",
                    fg="white",
                    font=("Arial", 8)
                ).pack(anchor='e', pady=(5, 0))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

    # Nút đánh dấu tất cả đã đọc
    if any(not notif[2] for notif in notifications):  # Nếu có thông báo chưa đọc
        def mark_all_read():
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE Notifications SET is_read=1 WHERE tenant_username=?", (tenant_username,))
            conn.commit()
            conn.close()
            win.destroy()
            _open_notifications_window(parent, tenant_username)  # Reload
        
        tk.Button(
            win, 
            text="✓ Đánh dấu tất cả đã đọc", 
            command=mark_all_read,
            bg="#2196F3",
            fg="white"
        ).pack(pady=10)

# -----------------------
# HÀM GỬI YÊU CẦU THUÊ TRỌ (BỔ SUNG)
# -----------------------
def send_rental_request(room_id, owner_username, tenant_username):
    """Gửi yêu cầu thuê trọ"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Kiểm tra xem đã gửi yêu cầu chưa
    c.execute("SELECT id FROM RentalRequests WHERE tenant_username=? AND owner_username=? AND room_id=? AND status='Chờ duyệt'", 
              (tenant_username, owner_username, room_id))
    exist = c.fetchone()
    
    if exist:
        messagebox.showinfo("Thông báo", "Bạn đã gửi yêu cầu thuê phòng này và đang chờ duyệt.")
        conn.close()
        return
    
    # Thêm yêu cầu mới
    now = datetime.now().isoformat()
    c.execute("INSERT INTO RentalRequests (tenant_username, owner_username, room_id, status, created_at) VALUES (?, ?, ?, ?, ?)",
              (tenant_username, owner_username, room_id, "Chờ duyệt", now))
    
    conn.commit()
    conn.close()
    messagebox.showinfo("Thành công", "Yêu cầu thuê trọ đã được gửi thành công!")