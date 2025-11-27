import tkinter as tk
from tkinter import simpledialog, messagebox
from tkinter import ttk
import sqlite3
import json
from datetime import datetime
from billing import BillingApp
from report_notify import show_report_menu

DB_PATH = "nhatro.db"

def _get_owner_username_by_id(owner_id):
    """Lấy username của chủ trọ dựa trên owner_id"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT Username FROM User WHERE User_ID=?", (owner_id,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else None

def _count_pending_requests_for_owner(owner_username):
    """Đếm số yêu cầu đang chờ duyệt của chủ trọ"""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM RentalRequests WHERE owner_username=? AND status='Chờ duyệt'", (owner_username,))
    row = c.fetchone()
    conn.close()
    return row[0] if row else 0

def _open_requests_window(parent, owner_username, bell_text_var):
    """Mở cửa sổ quản lý yêu cầu thuê"""
    win = tk.Toplevel(parent)
    win.title("Quản lý yêu cầu thuê")
    win.geometry("800x600")  # Làm to hơn
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT rr.id, rr.tenant_username, rr.room_id, rr.created_at, 
               r.room_name, u.HoTen 
        FROM RentalRequests rr
        JOIN Rooms r ON rr.room_id = r.room_id
        JOIN User u ON rr.tenant_username = u.Username
        WHERE rr.owner_username = ? AND rr.status = 'Chờ duyệt'
    """, (owner_username,))
    requests = c.fetchall()
    conn.close()
    
    if not requests:
        tk.Label(win, text="Không có yêu cầu thuê nào đang chờ duyệt", 
                font=("Arial", 16), fg="gray").pack(pady=50)  # Font lớn hơn
        return
    
    tk.Label(win, text=f"Có {len(requests)} yêu cầu thuê đang chờ duyệt", 
            font=("Arial", 18, "bold")).pack(pady=15)  # Font lớn hơn
    
    # Tạo frame với scrollbar
    frame = tk.Frame(win)
    frame.pack(fill='both', expand=True, padx=15, pady=15)  # Padding lớn hơn
    
    canvas = tk.Canvas(frame)
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
    scrollable_frame = ttk.Frame(canvas)
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
    )
    
    canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    canvas.configure(yscrollcommand=scrollbar.set)
    
    for req_id, tenant_username, room_id, created_at, room_name, tenant_name in requests:
        req_frame = tk.Frame(scrollable_frame, relief="groove", bd=2, padx=15, pady=12)  # Padding lớn hơn
        req_frame.pack(fill='x', pady=8)  # Khoảng cách lớn hơn
        
        info_text = f"Người thuê: {tenant_name} ({tenant_username})\n"
        info_text += f"Phòng: {room_name}\n"
        info_text += f"Thời gian: {created_at[:16]}"
        
        tk.Label(req_frame, text=info_text, font=("Arial", 12),  # Font lớn hơn
                justify='left').pack(side='left', anchor='w')
        
        btn_frame = tk.Frame(req_frame)
        btn_frame.pack(side='right')
        
        def approve_request(req_id=req_id, tenant=tenant_username, room=room_id):
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            # Cập nhật trạng thái yêu cầu
            c.execute("UPDATE RentalRequests SET status='Đã duyệt' WHERE id=?", (req_id,))
            # Cập nhật trạng thái phòng thành "Đã thuê"
            c.execute("UPDATE Rooms SET status='Đã thuê' WHERE room_id=?", (room,))
            conn.commit()
            conn.close()
            
            # Cập nhật badge
            new_count = _count_pending_requests_for_owner(owner_username)
            bell_text_var.set(f"🔔 {new_count}" if new_count > 0 else "🔔")
            
            messagebox.showinfo("Thành công", f"Đã duyệt yêu cầu thuê phòng của {tenant}")
            win.destroy()
            _open_requests_window(parent, owner_username, bell_text_var)
        
        def reject_request(req_id=req_id):
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("UPDATE RentalRequests SET status='Từ chối' WHERE id=?", (req_id,))
            conn.commit()
            conn.close()
            
            # Cập nhật badge
            new_count = _count_pending_requests_for_owner(owner_username)
            bell_text_var.set(f"🔔 {new_count}" if new_count > 0 else "🔔")
            
            messagebox.showinfo("Thành công", "Đã từ chối yêu cầu thuê phòng")
            win.destroy()
            _open_requests_window(parent, owner_username, bell_text_var)
        
        tk.Button(btn_frame, text="✅ Duyệt", bg="#4CAF50", fg="white", font=("Arial", 11),  # Font lớn hơn
                 command=approve_request, width=8, height=1).pack(side='left', padx=4)  # Nút to hơn
        tk.Button(btn_frame, text="❌ Từ chối", bg="#f44336", fg="white", font=("Arial", 11),  # Font lớn hơn
                 command=reject_request, width=8, height=1).pack(side='left', padx=4)  # Nút to hơn
    
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")

def _open_property_management(parent, owner_username, owner_name):
    """Mở quản thông tin với 3 chức năng con"""
    win = tk.Toplevel(parent)
    win.title(f"Quản lý Thông tin - {owner_name}")
    win.geometry("1000x700")  # Làm to hơn
    win.configure(bg="#f4f4f4")
    
    # Header
    header_frame = tk.Frame(win, bg="#f4f4f4")
    header_frame.pack(fill='x', pady=20, padx=25)  # Padding lớn hơn
    
    tk.Label(header_frame, text="🏠 QUẢN LÝ THÔNG TIN", 
             font=("Arial", 20, "bold"), bg="#f4f4f4", fg="#2C3E50").pack()  # Font lớn hơn
    
    tk.Label(header_frame, text="Quản lý toàn diện các bất động sản của bạn", 
             font=("Arial", 14), bg="#f4f4f4", fg="#7F8C8D").pack(pady=8)  # Font lớn hơn
    
    # Main content frame
    content_frame = tk.Frame(win, bg="#f4f4f4")
    content_frame.pack(fill='both', expand=True, padx=25, pady=15)  # Padding lớn hơn
    
    # ===== PHẦN 1: THỐNG KÊ NHANH =====
    stats_frame = tk.LabelFrame(content_frame, text="📊 Thống kê nhanh", 
                               font=("Arial", 14, "bold"), bg="white", padx=20, pady=15)  # Font và padding lớn hơn
    stats_frame.pack(fill='x', pady=15)  # Khoảng cách lớn hơn
    
    # Lấy dữ liệu thống kê từ database
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    
    # Tổng số phòng
    c.execute("SELECT COUNT(*) FROM Rooms WHERE property_id IN (SELECT property_id FROM OwnerProperties WHERE owner_username=?)", (owner_username,))
    total_rooms = c.fetchone()[0]
    
    # Phòng trống
    c.execute("SELECT COUNT(*) FROM Rooms WHERE status='Trống' AND property_id IN (SELECT property_id FROM OwnerProperties WHERE owner_username=?)", (owner_username,))
    empty_rooms = c.fetchone()[0]
    
    # Tổng số người thuê
    c.execute("SELECT COUNT(*) FROM Tenants WHERE status='Đã thuê'")
    total_tenants = c.fetchone()[0]
    
    # Hợp đồng đang hoạt động
    c.execute("SELECT COUNT(*) FROM HopDong WHERE trang_thai='Đã hợp đồng'")
    active_contracts = c.fetchone()[0]
    
    conn.close()
    
    # Hiển thị thống kê
    stats_grid = tk.Frame(stats_frame, bg="white")
    stats_grid.pack(fill='x')
    
    stats_data = [
        ("🏢 Tổng phòng", total_rooms, "#3498DB"),
        ("🟢 Phòng trống", empty_rooms, "#2ECC71"), 
        ("👥 Người thuê", total_tenants, "#9B59B6"),
        ("📑 Hợp đồng", active_contracts, "#E74C3C")
    ]
    
    for i, (label, value, color) in enumerate(stats_data):
        stat_frame = tk.Frame(stats_grid, bg=color, relief="raised", bd=2, padx=15, pady=10)  # Padding lớn hơn
        stat_frame.grid(row=0, column=i, padx=12, pady=8, sticky="nsew")  # Khoảng cách lớn hơn
        
        tk.Label(stat_frame, text=str(value), font=("Arial", 24, "bold"),  # Font lớn hơn
                bg=color, fg="white").pack(pady=(12, 5))  # Padding lớn hơn
        tk.Label(stat_frame, text=label, font=("Arial", 12),  # Font lớn hơn
                bg=color, fg="white").pack(pady=(0, 12))  # Padding lớn hơn
        
        stats_grid.columnconfigure(i, weight=1)
    
    # ===== PHẦN 2: 3 CHỨC NĂNG CHÍNH =====
    functions_frame = tk.LabelFrame(content_frame, text="🛠️ Chức năng quản lý", 
                                   font=("Arial", 14, "bold"), bg="white", padx=20, pady=20)  # Font và padding lớn hơn
    functions_frame.pack(fill='both', expand=True, pady=15)  # Khoảng cách lớn hơn
    
    # Tạo 3 cột cho các chức năng
    functions_grid = tk.Frame(functions_frame, bg="white")
    functions_grid.pack(fill='both', expand=True)
    
    # Chức năng 1: Quản lý Phòng trọ
    room_frame = tk.Frame(functions_grid, bg="#E8F4FD", relief="groove", bd=2, padx=20, pady=20)  # Padding lớn hơn
    room_frame.grid(row=0, column=0, padx=20, pady=15, sticky="nsew")  # Khoảng cách lớn hơn
    
    tk.Label(room_frame, text="🏢", font=("Arial", 28), bg="#E8F4FD").pack(pady=8)  # Icon lớn hơn
    tk.Label(room_frame, text="QUẢN LÝ PHÒNG TRỌ", font=("Arial", 14, "bold"), bg="#E8F4FD").pack()  # Font lớn hơn
    tk.Label(room_frame, text="Thêm, sửa, xóa phòng\nQuản lý trạng thái\nCập nhật thông tin phòng", 
             font=("Arial", 11), bg="#E8F4FD", justify='center').pack(pady=8)  # Font lớn hơn
    
    tk.Button(room_frame, text="Mở Quản lý", bg="#3498DB", fg="white", font=("Arial", 12, "bold"),  # Font lớn hơn
              command=lambda: open_room_management(win, owner_username),
              width=16, height=1).pack(pady=12)  # Nút to hơn
    
    # Chức năng 2: Quản lý Người thuê
    tenant_frame = tk.Frame(functions_grid, bg="#E8F6F3", relief="groove", bd=2, padx=20, pady=20)  # Padding lớn hơn
    tenant_frame.grid(row=0, column=1, padx=20, pady=15, sticky="nsew")  # Khoảng cách lớn hơn
    
    tk.Label(tenant_frame, text="👥", font=("Arial", 28), bg="#E8F6F3").pack(pady=8)  # Icon lớn hơn
    tk.Label(tenant_frame, text="QUẢN LÝ NGƯỜI THUÊ", font=("Arial", 14, "bold"), bg="#E8F6F3").pack()  # Font lớn hơn
    tk.Label(tenant_frame, text="Quản lý thông tin\nTheo dõi hợp đồng\nXem lịch sử thanh toán", 
             font=("Arial", 11), bg="#E8F6F3", justify='center').pack(pady=8)  # Font lớn hơn
    
    tk.Button(tenant_frame, text="Mở Quản lý", bg="#2ECC71", fg="white", font=("Arial", 12, "bold"),  # Font lớn hơn
              command=lambda: open_tenant_management(win, owner_username),
              width=16, height=1).pack(pady=12)  # Nút to hơn
    
    # Chức năng 3: Quản lý Hợp đồng
    contract_frame = tk.Frame(functions_grid, bg="#F9EBEA", relief="groove", bd=2, padx=20, pady=20)  # Padding lớn hơn
    contract_frame.grid(row=0, column=2, padx=20, pady=15, sticky="nsew")  # Khoảng cách lớn hơn
    
    tk.Label(contract_frame, text="📑", font=("Arial", 28), bg="#F9EBEA").pack(pady=8)  # Icon lớn hơn
    tk.Label(contract_frame, text="QUẢN LÝ HỢP ĐỒNG", font=("Arial", 14, "bold"), bg="#F9EBEA").pack()  # Font lớn hơn
    tk.Label(contract_frame, text="Tạo hợp đồng mới\nQuản lý hợp đồng hiện có\nTheo dõi thời hạn", 
             font=("Arial", 11), bg="#F9EBEA", justify='center').pack(pady=8)  # Font lớn hơn
    
    tk.Button(contract_frame, text="Mở Quản lý", bg="#E74C3C", fg="white", font=("Arial", 12, "bold"),  # Font lớn hơn
              command=lambda: open_contract_management(win, owner_username),
              width=16, height=1).pack(pady=12)  # Nút to hơn
    
    # Cấu hình grid để các cột mở rộng đều
    functions_grid.columnconfigure(0, weight=1)
    functions_grid.columnconfigure(1, weight=1)
    functions_grid.columnconfigure(2, weight=1)
    
    # ===== PHẦN 3: DANH SÁCH BẤT ĐỘNG SẢN =====
    properties_frame = tk.LabelFrame(content_frame, text="🏘️ Danh sách bất động sản", 
                                    font=("Arial", 14, "bold"), bg="white", padx=20, pady=15)  # Font và padding lớn hơn
    properties_frame.pack(fill='x', pady=15)  # Khoảng cách lớn hơn
    
    # Load danh sách bất động sản
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT property_id, area_name, address, description FROM OwnerProperties WHERE owner_username=?", (owner_username,))
    properties = c.fetchall()
    conn.close()
    
    if properties:
        for prop_id, area_name, address, description in properties:
            prop_frame = tk.Frame(properties_frame, bg="#F8F9FA", relief="solid", bd=1, padx=15, pady=12)  # Padding lớn hơn
            prop_frame.pack(fill='x', pady=8, padx=8)  # Khoảng cách lớn hơn
            
            prop_text = f"📍 {area_name}\n"
            prop_text += f"🏠 {address}"
            if description:
                prop_text += f"\n📝 {description}"
            
            tk.Label(prop_frame, text=prop_text, font=("Arial", 12),  # Font lớn hơn
                    bg="#F8F9FA", justify='left').pack(side='left', anchor='w')
            
            # Nút thêm phòng mới
            tk.Button(prop_frame, text="➕ Thêm phòng", 
                     command=lambda pid=prop_id: add_new_room(pid, owner_username),
                     bg="#2980B9", fg="white", font=("Arial", 10)).pack(side='right', padx=8)  # Font lớn hơn
    
    else:
        tk.Label(properties_frame, text="Bạn chưa có bất động sản nào. Hãy thêm bất động sản mới!", 
                font=("Arial", 13), fg="gray", bg="white").pack(pady=25)  # Font lớn hơn
        
        # Nút thêm bất động sản mới
        def add_new_property():
            add_win = tk.Toplevel(win)
            add_win.title("Thêm bất động sản mới")
            add_win.geometry("500x400")  # Làm to hơn
            
            tk.Label(add_win, text="Tên khu vực:", font=("Arial", 12)).pack(pady=8)  # Font lớn hơn
            area_entry = tk.Entry(add_win, width=50, font=("Arial", 12))  # Font và width lớn hơn
            area_entry.pack(pady=8)
            
            tk.Label(add_win, text="Địa chỉ:", font=("Arial", 12)).pack(pady=8)  # Font lớn hơn
            address_entry = tk.Entry(add_win, width=50, font=("Arial", 12))  # Font và width lớn hơn
            address_entry.pack(pady=8)
            
            tk.Label(add_win, text="Mô tả:", font=("Arial", 12)).pack(pady=8)  # Font lớn hơn
            desc_entry = tk.Text(add_win, width=50, height=6, font=("Arial", 12))  # Font, width và height lớn hơn
            desc_entry.pack(pady=8)
            
            def save_property():
                area = area_entry.get().strip()
                address = address_entry.get().strip()
                description = desc_entry.get("1.0", tk.END).strip()
                
                if not area or not address:
                    messagebox.showwarning("Thiếu thông tin", "Vui lòng nhập tên khu vực và địa chỉ")
                    return
                
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute("""
                    INSERT INTO OwnerProperties (owner_username, area_name, address, description, contact_info, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (owner_username, area, address, description, "", datetime.now().isoformat()))
                conn.commit()
                conn.close()
                
                messagebox.showinfo("Thành công", "Đã thêm bất động sản mới")
                add_win.destroy()
                win.destroy()
                _open_property_management(parent, owner_username, owner_name)
            
            tk.Button(add_win, text="Lưu", bg="#4CAF50", fg="white", font=("Arial", 12),  # Font lớn hơn
                     command=save_property, width=10).pack(pady=15)  # Nút to hơn
        
        tk.Button(properties_frame, text="➕ Thêm bất động sản mới", 
                 bg="#27AE60", fg="white", font=("Arial", 12), command=add_new_property).pack(pady=15)  # Font lớn hơn

def add_new_room(property_id, owner_username):
    """Thêm phòng mới vào bất động sản"""
    messagebox.showinfo("Thông báo", f"Chức năng thêm phòng mới cho property {property_id}")

def open_contract_management(parent, owner_username):
    """Mở quản lý hợp đồng"""
    try:
        from hopdong import QuanLyHopDongUI
        win = tk.Toplevel(parent)
        win.title("Quản lý Hợp đồng")
        win.geometry("1000x700")  # Làm to hơn
        QuanLyHopDongUI(win, None)
    except ImportError as e:
        messagebox.showerror("Lỗi", f"Không thể mở module hợp đồng: {e}")

def open_tenant_management(parent, owner_username):
    """Mở quản lý người thuê"""
    try:
        from nguoithue import QuanLyNguoiThueUI
        win = tk.Toplevel(parent)
        win.title("Quản lý Người thuê")
        win.geometry("1000x700")  # Làm to hơn
        QuanLyNguoiThueUI(win, None)
    except ImportError as e:
        messagebox.showerror("Lỗi", f"Không thể mở module người thuê: {e}")

def open_room_management(parent, owner_username):
    """Mở quản lý phòng trọ"""
    try:
        from phongtro import QuanLyPhongTroUI
        win = tk.Toplevel(parent)
        win.title("Quản lý Phòng trọ")
        win.geometry("1000x700")  # Làm to hơn
        QuanLyPhongTroUI(win, None)
    except ImportError as e:
        messagebox.showerror("Lỗi", f"Không thể mở module phòng trọ: {e}")

def open_owner_dashboard(parent, owner_id, owner_name):
    dashboard = tk.Toplevel(parent)
    dashboard.title(f"Bảng điều khiển - Chủ trọ {owner_name}")
    dashboard.geometry("600x700")  # Làm to hơn
    dashboard.config(bg="#f4f4f4")

    # Top frame: greeting (left) and bell (right)
    top_frame = tk.Frame(dashboard, bg="#f4f4f4")
    top_frame.pack(fill='x', pady=(15, 8), padx=12)  # Padding lớn hơn

    lbl = tk.Label(top_frame, text=f"Xin chào, Chủ trọ {owner_name}", 
                   font=("Arial", 16, "bold"), bg="#f4f4f4")  # Font lớn hơn
    lbl.pack(side='left', padx=(12, 0))

    # Get owner username to count notifications
    owner_username = _get_owner_username_by_id(owner_id)
    pending_count = _count_pending_requests_for_owner(owner_username) if owner_username else 0

    # Bell (on the right)
    bell_text = tk.StringVar(value=f"🔔 {pending_count}" if pending_count > 0 else "🔔")
    def on_bell_click():
        _open_requests_window(dashboard, owner_username, bell_text)
    
    bell_color = "#ff5555" if pending_count > 0 else "#dddddd"
    bell_btn = tk.Button(
        top_frame,
        text="🔔",
        textvariable=bell_text,
        font=("Arial", 16, "bold"),  # Font lớn hơn
        bg=bell_color,
        fg="white",
        activebackground="#ff3333",
        activeforeground="white",
        bd=0,
        relief="flat",
        cursor="hand2",
        command=on_bell_click,
        width=4,  # Nút to hơn
        height=1
    )
    bell_btn.pack(side='right', padx=(0, 12))

    # Main buttons - ĐÃ CẬP NHẬT: Chỉ giữ lại 4 nút chính
    btn_frame = tk.Frame(dashboard, bg="#f4f4f4")
    btn_frame.pack(pady=25)  # Khoảng cách lớn hơn

    # Chỉ 4 nút chức năng chính
    buttons = [
        ("🏠 Quản lý thông tin", "#4CAF50", lambda: _open_property_management(dashboard, owner_username, owner_name)),
        ("💰 Quản lý tài chính (Hóa đơn)", "#2196F3", lambda: BillingApp(dashboard, readonly=False)),
        ("📊 Báo cáo & Thông báo", "#FF9800", lambda: show_report_menu(dashboard)),
        ("⚙️ Cài đặt & Hỗ trợ", "#607D8B", lambda: messagebox.showinfo("Thông báo", "Tính năng đang phát triển"))
    ]

    for text, color, command in buttons:
        tk.Button(btn_frame, text=text, width=32, height=2, bg=color, fg="white",  # Nút to hơn
                 font=("Arial", 13, "bold"), command=command).pack(pady=12)  # Font lớn hơn, khoảng cách lớn hơn

    tk.Button(dashboard, text="Đăng xuất", width=18, bg="red", fg="white",  # Nút to hơn
              font=("Arial", 13, "bold"), command=dashboard.destroy).pack(pady=25)  # Font lớn hơn, khoảng cách lớn hơn