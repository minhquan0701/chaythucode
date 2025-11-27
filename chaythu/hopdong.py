# hopdong.py - FORM ĐIỀN HỢP ĐỒNG TRỰC TIẾP + SQLite
import os
import json
import re
import datetime
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import sqlite3
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# =============================
# CẤU HÌNH
# =============================
CONTRACTS_DIR = "contracts"
DB_PATH = "nhatro.db"
os.makedirs(CONTRACTS_DIR, exist_ok=True)

# =============================
# DATABASE MANAGER - SQLite
# =============================
class HopDongDB:
    def __init__(self):
        self.create_table()
    
    def create_table(self):
        """Tạo bảng HopDong trong SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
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
    
    def them_hop_dong(self, hop_dong_data):
        """Thêm hợp đồng mới vào SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        try:
            c.execute('''
                INSERT INTO HopDong 
                (ma_hop_dong, ten_nguoi_thue, phong, ngay_bat_dau, ngay_ket_thuc, 
                 trang_thai, file_path, dieu_khoan, tenant_info, room_info, owner_info, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                hop_dong_data['ma_hop_dong'],
                hop_dong_data['ten_nguoi_thue'],
                hop_dong_data['phong'],
                hop_dong_data['ngay_bat_dau'],
                hop_dong_data['ngay_ket_thuc'],
                hop_dong_data['trang_thai'],
                hop_dong_data['file_path'],
                hop_dong_data['dieu_khoan'],
                json.dumps(hop_dong_data['tenant_info'], ensure_ascii=False),
                json.dumps(hop_dong_data['room_info'], ensure_ascii=False),
                json.dumps(hop_dong_data['owner_info'], ensure_ascii=False),
                datetime.datetime.now().isoformat()
            ))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()
    
    def lay_tat_ca_hop_dong(self):
        """Lấy tất cả hợp đồng từ SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            SELECT ma_hop_dong, ten_nguoi_thue, phong, ngay_bat_dau, ngay_ket_thuc, 
                   trang_thai, file_path, dieu_khoan, tenant_info, room_info, owner_info
            FROM HopDong 
            ORDER BY created_at DESC
        ''')
        rows = c.fetchall()
        conn.close()
        
        hop_dong_list = []
        for row in rows:
            hop_dong_list.append({
                'ma_hop_dong': row[0],
                'ten_nguoi_thue': row[1],
                'phong': row[2],
                'ngay_bat_dau': row[3],
                'ngay_ket_thuc': row[4],
                'trang_thai': row[5],
                'file_path': row[6],
                'dieu_khoan': row[7],
                'tenant_info': json.loads(row[8]) if row[8] else {},
                'room_info': json.loads(row[9]) if row[9] else {},
                'owner_info': json.loads(row[10]) if row[10] else {}
            })
        return hop_dong_list
    
    def xoa_hop_dong(self, ma_hop_dong):
        """Xóa hợp đồng từ SQLite"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('DELETE FROM HopDong WHERE ma_hop_dong = ?', (ma_hop_dong,))
        conn.commit()
        conn.close()
        return True
    
    def cap_nhat_trang_thai(self, ma_hop_dong, trang_thai):
        """Cập nhật trạng thái hợp đồng"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('UPDATE HopDong SET trang_thai = ? WHERE ma_hop_dong = ?', 
                 (trang_thai, ma_hop_dong))
        conn.commit()
        conn.close()
        return True

# =============================
# DATABASE HELPER - ĐÃ CẬP NHẬT
# =============================
def get_owner_info():
    """Lấy thông tin chủ trọ từ database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT HoTen, SDT, Email FROM User WHERE VaiTro=1 LIMIT 1")
        row = c.fetchone()
        conn.close()
        
        if row:
            return {
                "name": row[0] or "CHỦ TRỌ",
                "phone": row[1] or "Đang cập nhật",
                "email": row[2] or "Đang cập nhật",
                "address": "Đang cập nhật"
            }
        return {"name": "CHỦ TRỌ", "phone": "Đang cập nhật", "email": "Đang cập nhật", "address": "Đang cập nhật"}
    except:
        return {"name": "CHỦ TRỌ", "phone": "Đang cập nhật", "email": "Đang cập nhật", "address": "Đang cập nhật"}

def get_tenant_list():
    """Lấy danh sách người thuê từ SQLite"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT username, full_name, phone, cccd, email FROM Tenants")
        rows = c.fetchall()
        conn.close()
        
        tenants = []
        for row in rows:
            tenants.append({
                'id': row[0],
                'name': row[1],
                'phone': row[2],
                'cccd': row[3],
                'email': row[4]
            })
        return tenants
    except:
        return []

def get_room_list():
    """Lấy danh sách phòng từ SQLite"""
    try:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT room_name, price, area FROM Rooms WHERE status = 'Trống'")
        rows = c.fetchall()
        conn.close()
        
        rooms = []
        for row in rows:
            rooms.append({
                'name': row[0],
                'price': row[1],
                'area': row[2]
            })
        return rooms
    except Exception as e:
        print(f"Lỗi lấy danh sách phòng: {e}")
        return []

# =============================
# FORM ĐIỀN HỢP ĐỒNG TRỰC TIẾP
# =============================
class FormHopDongWindow:
    def __init__(self, parent_ui):
        self.parent_ui = parent_ui
        self.db = HopDongDB()
        self.win = tk.Toplevel(parent_ui.root)
        self.win.title("Tạo Hợp Đồng Mới - Điền Thông Tin Trực Tiếp")
        self.win.geometry("800x700")
        self.win.configure(bg="#f5f5f5")
        self.win.grab_set()
        
        self.build_form()
    
    def build_form(self):
        # Main frame với scrollbar
        main_frame = tk.Frame(self.win, bg="#f5f5f5")
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Canvas và scrollbar
        canvas = tk.Canvas(main_frame, bg="#f5f5f5")
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # ===== PHẦN 1: THÔNG TIN CHỦ TRỌ =====
        owner_frame = tk.LabelFrame(scrollable_frame, text="🏠 THÔNG TIN CHỦ TRỌ", 
                                  font=("Arial", 12, "bold"), bg="white", padx=15, pady=10)
        owner_frame.pack(fill="x", pady=10)
        
        # Tự động điền thông tin chủ trọ
        owner_info = get_owner_info()
        
        tk.Label(owner_frame, text="Họ tên:", font=("Arial", 11), bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.owner_name = tk.StringVar(value=owner_info['name'])
        tk.Entry(owner_frame, textvariable=self.owner_name, font=("Arial", 11), width=30).grid(row=0, column=1, pady=5, padx=10)
        
        tk.Label(owner_frame, text="SĐT:", font=("Arial", 11), bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.owner_phone = tk.StringVar(value=owner_info['phone'])
        tk.Entry(owner_frame, textvariable=self.owner_phone, font=("Arial", 11), width=30).grid(row=1, column=1, pady=5, padx=10)
        
        tk.Label(owner_frame, text="Email:", font=("Arial", 11), bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.owner_email = tk.StringVar(value=owner_info['email'])
        tk.Entry(owner_frame, textvariable=self.owner_email, font=("Arial", 11), width=30).grid(row=2, column=1, pady=5, padx=10)
        
        tk.Label(owner_frame, text="Địa chỉ:", font=("Arial", 11), bg="white").grid(row=3, column=0, sticky="w", pady=5)
        self.owner_address = tk.StringVar(value=owner_info.get('address', ''))
        tk.Entry(owner_frame, textvariable=self.owner_address, font=("Arial", 11), width=30).grid(row=3, column=1, pady=5, padx=10)
        
        # ===== PHẦN 2: THÔNG TIN NGƯỜI THUÊ =====
        tenant_frame = tk.LabelFrame(scrollable_frame, text="👤 THÔNG TIN NGƯỜI THUÊ", 
                                   font=("Arial", 12, "bold"), bg="white", padx=15, pady=10)
        tenant_frame.pack(fill="x", pady=10)
        
        # Option: Chọn từ danh sách hoặc nhập mới
        self.tenant_option = tk.StringVar(value="existing")
        
        tk.Radiobutton(tenant_frame, text="Chọn từ danh sách", variable=self.tenant_option, 
                      value="existing", command=self.toggle_tenant_input, 
                      font=("Arial", 11), bg="white").grid(row=0, column=0, sticky="w", pady=5)
        
        tk.Radiobutton(tenant_frame, text="Nhập thông tin mới", variable=self.tenant_option, 
                      value="new", command=self.toggle_tenant_input,
                      font=("Arial", 11), bg="white").grid(row=0, column=1, sticky="w", pady=5)
        
        # Combobox chọn người thuê
        self.tenant_combo_frame = tk.Frame(tenant_frame, bg="white")
        self.tenant_combo_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        
        tk.Label(self.tenant_combo_frame, text="Chọn người thuê:", font=("Arial", 11), bg="white").pack(side="left")
        self.tenant_combo = ttk.Combobox(self.tenant_combo_frame, font=("Arial", 11), width=30, state="readonly")
        self.tenant_combo.pack(side="left", padx=10)
        self.tenant_combo.bind('<<ComboboxSelected>>', self.on_tenant_selected)
        
        # Form nhập thông tin mới
        self.new_tenant_frame = tk.Frame(tenant_frame, bg="white")
        
        tk.Label(self.new_tenant_frame, text="Họ tên:", font=("Arial", 11), bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.new_tenant_name = tk.StringVar()
        tk.Entry(self.new_tenant_frame, textvariable=self.new_tenant_name, font=("Arial", 11), width=25).grid(row=0, column=1, pady=5, padx=5)
        
        tk.Label(self.new_tenant_frame, text="SĐT:", font=("Arial", 11), bg="white").grid(row=0, column=2, sticky="w", pady=5)
        self.new_tenant_phone = tk.StringVar()
        tk.Entry(self.new_tenant_frame, textvariable=self.new_tenant_phone, font=("Arial", 11), width=25).grid(row=0, column=3, pady=5, padx=5)
        
        tk.Label(self.new_tenant_frame, text="CCCD:", font=("Arial", 11), bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.new_tenant_cccd = tk.StringVar()
        tk.Entry(self.new_tenant_frame, textvariable=self.new_tenant_cccd, font=("Arial", 11), width=25).grid(row=1, column=1, pady=5, padx=5)
        
        tk.Label(self.new_tenant_frame, text="Email:", font=("Arial", 11), bg="white").grid(row=1, column=2, sticky="w", pady=5)
        self.new_tenant_email = tk.StringVar()
        tk.Entry(self.new_tenant_frame, textvariable=self.new_tenant_email, font=("Arial", 11), width=25).grid(row=1, column=3, pady=5, padx=5)
        
        # ===== PHẦN 3: THÔNG TIN PHÒNG =====
        room_frame = tk.LabelFrame(scrollable_frame, text="🏢 THÔNG TIN PHÒNG", 
                                 font=("Arial", 12, "bold"), bg="white", padx=15, pady=10)
        room_frame.pack(fill="x", pady=10)
        
        tk.Label(room_frame, text="Chọn phòng:", font=("Arial", 11), bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.room_combo = ttk.Combobox(room_frame, font=("Arial", 11), width=30, state="readonly")
        self.room_combo.grid(row=0, column=1, pady=5, padx=10)
        self.room_combo.bind('<<ComboboxSelected>>', self.on_room_selected)
        
        # Thông tin phòng auto
        self.room_info_frame = tk.Frame(room_frame, bg="white")
        self.room_info_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
        
        self.room_price_label = tk.Label(self.room_info_frame, text="Giá thuê: ", font=("Arial", 11), bg="white")
        self.room_price_label.pack(side="left", padx=10)
        
        self.room_area_label = tk.Label(self.room_info_frame, text="Diện tích: ", font=("Arial", 11), bg="white")
        self.room_area_label.pack(side="left", padx=10)
        
        # ===== PHẦN 4: ĐIỀU KHOẢN HỢP ĐỒNG =====
        terms_frame = tk.LabelFrame(scrollable_frame, text="📝 ĐIỀU KHOẢN HỢP ĐỒNG", 
                                  font=("Arial", 12, "bold"), bg="white", padx=15, pady=10)
        terms_frame.pack(fill="x", pady=10)
        
        # Ngày hợp đồng
        date_frame = tk.Frame(terms_frame, bg="white")
        date_frame.pack(fill="x", pady=10)
        
        tk.Label(date_frame, text="Từ ngày:", font=("Arial", 11), bg="white").grid(row=0, column=0, sticky="w")
        self.start_date = tk.StringVar()
        tk.Entry(date_frame, textvariable=self.start_date, font=("Arial", 11), width=15).grid(row=0, column=1, padx=5)
        
        tk.Label(date_frame, text="Đến ngày:", font=("Arial", 11), bg="white").grid(row=0, column=2, sticky="w", padx=(20,0))
        self.end_date = tk.StringVar()
        tk.Entry(date_frame, textvariable=self.end_date, font=("Arial", 11), width=15).grid(row=0, column=3, padx=5)
        
        # Điều khoản chi tiết
        tk.Label(terms_frame, text="Nội dung hợp đồng chi tiết:", font=("Arial", 11, "bold"), bg="white").pack(anchor="w", pady=(10,5))
        
        self.terms_text = scrolledtext.ScrolledText(terms_frame, width=80, height=12, font=("Arial", 11))
        self.terms_text.pack(fill="both", expand=True, pady=5)
        
        # Điền nội dung mẫu
        self.insert_sample_terms()
        
        # ===== PHẦN 5: NÚT HÀNH ĐỘNG =====
        btn_frame = tk.Frame(scrollable_frame, bg="#f5f5f5")
        btn_frame.pack(fill="x", pady=20)
        
        tk.Button(btn_frame, text="📄 Xem Trước Hợp Đồng", font=("Arial", 12, "bold"),
                 bg="#3498DB", fg="white", width=20, command=self.xem_truoc).pack(side="left", padx=10)
        
        tk.Button(btn_frame, text="🖨️ Tạo PDF & Lưu", font=("Arial", 12, "bold"),
                 bg="#27AE60", fg="white", width=15, command=self.tao_pdf).pack(side="left", padx=10)
        
        tk.Button(btn_frame, text="❌ Hủy", font=("Arial", 12),
                 bg="#E74C3C", fg="white", width=10, command=self.win.destroy).pack(side="left", padx=10)
        
        # Pack canvas và scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Tải dữ liệu ban đầu
        self.load_initial_data()
        self.toggle_tenant_input()
    
    def insert_sample_terms(self):
        """Chèn nội dung hợp đồng mẫu"""
        sample_terms = """ĐIỀU 1: THÔNG TIN CÁC BÊN
- Bên A (Bên cho thuê): [Thông tin chủ trọ]
- Bên B (Bên thuê): [Thông tin người thuê]

ĐIỀU 2: THÔNG TIN PHÒNG CHO THUÊ
- Địa chỉ: [Địa chỉ phòng]
- Diện tích: [Diện tích] m²
- Giá thuê: [Giá thuê] VNĐ/tháng

ĐIỀU 3: THỜI HẠN HỢP ĐỒNG
- Hợp đồng có hiệu lực từ [Ngày bắt đầu] đến [Ngày kết thúc]

ĐIỀU 4: QUYỀN VÀ NGHĨA VỤ CÁC BÊN
4.1. Bên A có trách nhiệm:
- Bảo trì, sửa chữa cơ sở vật chất
- Đảm bảo an ninh, an toàn cho Bên B

4.2. Bên B có trách nhiệm:
- Thanh toán tiền thuê đúng hạn
- Giữ gìn vệ sinh và bảo quản tài sản
- Không tự ý sửa chữa, cải tạo phòng

ĐIỀU 5: ĐIỀU KHOẢN CHUNG
- Hai bên cam kết thực hiện đúng các điều khoản trong hợp đồng
- Mọi tranh chấp sẽ được giải quyết trên tinh thần thương lượng"""
        
        self.terms_text.insert("1.0", sample_terms)
    
    def load_initial_data(self):
        """Tải dữ liệu người thuê và phòng"""
        # Tải người thuê
        tenants = get_tenant_list()
        tenant_display = [f"{t['id']} - {t['name']} - {t['phone']}" for t in tenants]
        self.tenant_combo['values'] = tenant_display
        
        # Tải phòng trọ
        rooms = get_room_list()
        room_display = [f"{r['name']}" for r in rooms]
        self.room_combo['values'] = room_display
    
    def toggle_tenant_input(self):
        """Chuyển đổi giữa chọn người thuê và nhập mới"""
        if self.tenant_option.get() == "existing":
            self.tenant_combo_frame.pack(fill="x", pady=5)
            self.new_tenant_frame.pack_forget()
        else:
            self.tenant_combo_frame.pack_forget()
            self.new_tenant_frame.grid(row=1, column=0, columnspan=2, sticky="ew", pady=5)
    
    def on_tenant_selected(self, event):
        """Khi chọn người thuê từ combobox"""
        # Tự động điền thông tin người thuê
        pass
    
    def on_room_selected(self, event):
        """Khi chọn phòng từ combobox"""
        room_name = self.room_combo.get()
        rooms = get_room_list()
        for room in rooms:
            if room['name'] == room_name:
                self.room_price_label.config(text=f"Giá thuê: {room['price']:,.0f} VNĐ")
                self.room_area_label.config(text=f"Diện tích: {room['area']} m²")
                break
    
    def validate_input(self):
        """Kiểm tra dữ liệu nhập - ĐÃ BỔ SUNG"""
        # Kiểm tra thông tin chủ trọ
        if not self.owner_name.get().strip():
            messagebox.showerror("Lỗi", "Vui lòng nhập tên chủ trọ")
            return False
        
        # Kiểm tra thông tin người thuê
        if self.tenant_option.get() == "existing" and not self.tenant_combo.get():
            messagebox.showerror("Lỗi", "Vui lòng chọn người thuê từ danh sách")
            return False
        elif self.tenant_option.get() == "new":
            if not self.new_tenant_name.get().strip():
                messagebox.showerror("Lỗi", "Vui lòng nhập tên người thuê")
                return False
        
        # Kiểm tra phòng
        if not self.room_combo.get():
            messagebox.showerror("Lỗi", "Vui lòng chọn phòng")
            return False
        
        # Kiểm tra ngày
        if not self.start_date.get().strip():
            messagebox.showerror("Lỗi", "Vui lòng nhập ngày bắt đầu")
            return False
        if not self.end_date.get().strip():
            messagebox.showerror("Lỗi", "Vui lòng nhập ngày kết thúc")
            return False
        
        # Kiểm tra nội dung hợp đồng
        if not self.terms_text.get("1.0", "end-1c").strip():
            messagebox.showerror("Lỗi", "Vui lòng nhập nội dung hợp đồng")
            return False
        
        return True
    
    def xem_truoc(self):
        """Xem trước hợp đồng"""
        messagebox.showinfo("Xem Trước", "Tính năng xem trước đang được phát triển...")
    
    def tao_pdf(self):
        """Tạo file PDF và lưu vào database"""
        if not self.validate_input():
            return
        
        try:
            # Tạo mã hợp đồng
            all_contracts = self.db.lay_tat_ca_hop_dong()
            existing_ids = [c['ma_hop_dong'] for c in all_contracts]
            next_number = 1
            for contract_id in existing_ids:
                match = re.search(r"HD(\d+)", contract_id)
                if match:
                    next_number = max(next_number, int(match.group(1)) + 1)
            ma_hop_dong = f"HD{next_number:03d}"
            
            # Thu thập dữ liệu hợp đồng
            contract_data = {
                'ma_hop_dong': ma_hop_dong,
                'ten_nguoi_thue': self.get_tenant_name(),
                'phong': self.room_combo.get(),
                'ngay_bat_dau': self.start_date.get(),
                'ngay_ket_thuc': self.end_date.get(),
                'trang_thai': "Đã hợp đồng",
                'file_path': "",
                'dieu_khoan': self.terms_text.get("1.0", "end-1c"),
                'tenant_info': self.get_tenant_info(),
                'room_info': self.get_room_info(),
                'owner_info': {
                    'name': self.owner_name.get(),
                    'phone': self.owner_phone.get(),
                    'email': self.owner_email.get(),
                    'address': self.owner_address.get()
                }
            }
            
            # Tạo file PDF
            pdf_filename = f"{ma_hop_dong}_{contract_data['phong']}.pdf"
            pdf_path = os.path.join(CONTRACTS_DIR, pdf_filename)
            contract_data['file_path'] = pdf_path
            
            if self.generate_pdf(contract_data, pdf_path):
                # Lưu vào database
                if self.db.them_hop_dong(contract_data):
                    messagebox.showinfo("Thành công", 
                                      f"Đã tạo hợp đồng {ma_hop_dong} thành công!\nFile: {pdf_filename}")
                    self.parent_ui.hien_thi_ds()
                    self.win.destroy()
                else:
                    messagebox.showerror("Lỗi", "Không thể lưu hợp đồng vào database")
            else:
                messagebox.showerror("Lỗi", "Không thể tạo file PDF")
                
        except Exception as e:
            messagebox.showerror("Lỗi", f"Lỗi khi tạo hợp đồng: {str(e)}")
    
    def get_tenant_name(self):
        """Lấy tên người thuê"""
        if self.tenant_option.get() == "existing":
            selected = self.tenant_combo.get()
            return selected.split(" - ")[1] if " - " in selected else selected
        else:
            return self.new_tenant_name.get()
    
    def get_tenant_info(self):
        """Lấy thông tin người thuê"""
        if self.tenant_option.get() == "existing":
            selected = self.tenant_combo.get()
            # Lấy thông tin từ database dựa trên selection
            return {"name": self.get_tenant_name(), "phone": "", "cccd": "", "email": ""}
        else:
            return {
                "name": self.new_tenant_name.get(),
                "phone": self.new_tenant_phone.get(),
                "cccd": self.new_tenant_cccd.get(),
                "email": self.new_tenant_email.get()
            }
    
    def get_room_info(self):
        """Lấy thông tin phòng"""
        room_name = self.room_combo.get()
        rooms = get_room_list()
        for room in rooms:
            if room['name'] == room_name:
                return room
        return {"name": room_name, "price": 0, "area": "0"}
    
    def generate_pdf(self, contract_data, output_path):
        """Tạo file PDF từ dữ liệu hợp đồng - ĐÃ SỬA LỖI FONT"""
        try:
            # Tạo document
            doc = SimpleDocTemplate(output_path, pagesize=A4, 
                                  rightMargin=40, leftMargin=40, 
                                  topMargin=40, bottomMargin=40)
            story = []
            
            # Đăng ký font hỗ trợ tiếng Việt
            try:
                # Thử sử dụng font mặc định có hỗ trợ Unicode
                # Trên Windows, thường có font Arial
                pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
                font_name = 'Arial'
            except:
                try:
                    # Fallback: Sử dụng font DejaVu Sans (nếu có)
                    pdfmetrics.registerFont(TTFont('DejaVuSans', 'DejaVuSans.ttf'))
                    font_name = 'DejaVuSans'
                except:
                    # Cuối cùng dùng font mặc định
                    font_name = 'Helvetica'
            
            # Tạo styles với font hỗ trợ tiếng Việt
            styles = getSampleStyleSheet()
            
            # Style cho tiêu đề
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontName=font_name,
                fontSize=16,
                spaceAfter=30,
                alignment=1,  # Căn giữa
                textColor=colors.HexColor('#2E4053'),
                leading=20  # Khoảng cách dòng
            )
            
            # Style cho nội dung
            content_style = ParagraphStyle(
                'CustomContent',
                parent=styles['Normal'],
                fontName=font_name,
                fontSize=11,
                spaceAfter=12,
                leading=15  # Khoảng cách dòng
            )
            
            # Tiêu đề
            story.append(Paragraph("HỢP ĐỒNG CHO THUÊ PHÒNG TRỌ", title_style))
            story.append(Spacer(1, 20))
            
            # Xử lý nội dung hợp đồng - thay thế placeholder
            terms_content = contract_data['dieu_khoan']
            
            # Thay thế các placeholder bằng dữ liệu thực tế
            terms_content = terms_content.replace(
                "[Thông tin chủ trọ]", 
                f"{contract_data['owner_info']['name']} - {contract_data['owner_info']['phone']}"
            )
            terms_content = terms_content.replace(
                "[Thông tin người thuê]",
                f"{contract_data['tenant_info']['name']} - {contract_data['tenant_info']['phone']}"
            )
            terms_content = terms_content.replace(
                "[Địa chỉ phòng]",
                contract_data['owner_info'].get('address', 'Đang cập nhật')
            )
            terms_content = terms_content.replace(
                "[Diện tích]",
                str(contract_data['room_info'].get('area', '0'))
            )
            terms_content = terms_content.replace(
                "[Giá thuê]",
                f"{contract_data['room_info'].get('price', 0):,}"
            )
            terms_content = terms_content.replace(
                "[Ngày bắt đầu]",
                contract_data['ngay_bat_dau']
            )
            terms_content = terms_content.replace(
                "[Ngày kết thúc]",
                contract_data['ngay_ket_thuc']
            )
            
            # Chia nội dung thành các đoạn
            paragraphs = terms_content.split('\n\n')
            for para in paragraphs:
                if para.strip():
                    # Xử lý từng dòng trong đoạn
                    lines = para.split('\n')
                    for line in lines:
                        if line.strip():
                            story.append(Paragraph(line.strip(), content_style))
                    story.append(Spacer(1, 10))
            
            # Chỗ ký
            story.append(Spacer(1, 30))
            
            # Bảng chữ ký
            sign_table_data = [
                ['<b>BÊN A (BÊN CHO THUÊ)</b>', '<b>BÊN B (BÊN THUÊ)</b>'],
                ['', ''],
                [f"({contract_data['owner_info']['name']})", f"({contract_data['tenant_info']['name']})"]
            ]
            
            sign_table = Table(sign_table_data, colWidths=[250, 250])
            sign_table_style = TableStyle([
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('FONTNAME', (0, 0), (-1, 0), font_name),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('FONTNAME', (0, 2), (-1, 2), font_name),
                ('FONTSIZE', (0, 2), (-1, 2), 10),
                ('LINEABOVE', (0, 1), (0, 1), 1, colors.black),
                ('LINEABOVE', (1, 1), (1, 1), 1, colors.black),
                ('TOPPADDING', (0, 0), (-1, -1), 10),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
            ])
            sign_table.setStyle(sign_table_style)
            
            story.append(sign_table)
            
            # Tạo PDF
            doc.build(story)
            print(f"✅ Đã tạo PDF thành công: {output_path}")
            return True
            
        except Exception as e:
            print(f"❌ Lỗi tạo PDF: {str(e)}")
            import traceback
            traceback.print_exc()
            return False

# =============================
# UI QUẢN LÝ HỢP ĐỒNG CHÍNH - ĐÃ SỬA LỖI IMPORT
# =============================
class QuanLyHopDongUI:
    def __init__(self, root, controller):
        self.root = root
        self.controller = controller
        self.root.title("📑 Quản Lý Hợp Đồng")
        self.root.geometry("1200x700")
        self.root.configure(bg="#eef2f7")

        self.db = HopDongDB()
        self.build_ui()

    def build_ui(self):
        # Menu - SỬA LỖI IMPORT
        try:
            from option import Menu3Gach
            self.menu = Menu3Gach(self, self.controller, active_menu="Quản lý hợp đồng")
        except ImportError:
            # Fallback nếu không import được
            self.menu = None

        # Frame chính
        main_frame = tk.Frame(self.root, bg="#eef2f7", padx=20, pady=20)
        main_frame.pack(fill="both", expand=True)

        # Tiêu đề và nút
        header_frame = tk.Frame(main_frame, bg="#eef2f7")
        header_frame.pack(fill="x", pady=(0, 20))

        tk.Label(header_frame, text="QUẢN LÝ HỢP ĐỒNG", 
                font=("Arial", 18, "bold"), bg="#eef2f7", fg="#2C3E50").pack(side="left")

        tk.Button(header_frame, text="📝 Tạo Hợp Đồng Mới", 
                 font=("Arial", 12, "bold"), bg="#27AE60", fg="white",
                 command=self.mo_form_hop_dong, width=20).pack(side="right", padx=10)

        # Danh sách hợp đồng
        list_frame = tk.LabelFrame(main_frame, text="Danh sách hợp đồng", 
                                 font=("Arial", 12, "bold"), bg="white", padx=10, pady=10)
        list_frame.pack(fill="both", expand=True)

        columns = ["Mã hợp đồng", "Người thuê", "Phòng", "Ngày bắt đầu", "Ngày kết thúc", "Trạng thái", "File"]
        self.tree = ttk.Treeview(list_frame, columns=columns, show="headings", height=15)

        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="center")

        # Scrollbar
        v_scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.tree.yview)
        h_scrollbar = ttk.Scrollbar(list_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scrollbar.grid(row=0, column=1, sticky="ns")
        h_scrollbar.grid(row=1, column=0, sticky="ew")

        list_frame.grid_rowconfigure(0, weight=1)
        list_frame.grid_columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_tree_double_click)

        self.hien_thi_ds()

    def mo_form_hop_dong(self):
        """Mở form điền hợp đồng trực tiếp"""
        FormHopDongWindow(self)

    def on_tree_double_click(self, event):
        """Khi double click vào hợp đồng"""
        selected = self.tree.selection()
        if not selected:
            return

        item = self.tree.item(selected[0])
        contract_id = item['values'][0]
        
        contracts = self.db.lay_tat_ca_hop_dong()
        for contract in contracts:
            if contract['ma_hop_dong'] == contract_id and os.path.exists(contract['file_path']):
                try:
                    os.startfile(contract['file_path'])
                except:
                    messagebox.showinfo("Thông tin", f"File: {contract['file_path']}")
                break

    def hien_thi_ds(self):
        """Hiển thị danh sách hợp đồng từ SQLite"""
        for i in self.tree.get_children():
            self.tree.delete(i)
        
        contracts = self.db.lay_tat_ca_hop_dong()
        for contract in contracts:
            self.tree.insert("", "end", values=(
                contract['ma_hop_dong'],
                contract['ten_nguoi_thue'],
                contract['phong'],
                contract['ngay_bat_dau'],
                contract['ngay_ket_thuc'],
                contract['trang_thai'],
                os.path.basename(contract['file_path']) if contract['file_path'] else ""
            ))

    def chon_menu(self, ten_menu):
        """Callback cho menu"""
        if ten_menu == "Trang chủ":
            self.root.destroy()
        elif ten_menu == "Quản lý phòng trọ":
            print("Chuyển sang quản lý phòng trọ")
        elif ten_menu == "Quản lý người thuê":
            print("Chuyển sang quản lý người thuê")
        elif ten_menu == "Quản lý hợp đồng":
            print("Đang ở quản lý hợp đồng")

# =============================
# RUN
# =============================
if __name__ == "__main__":
    root = tk.Tk()
    app = QuanLyHopDongUI(root, None)
    root.mainloop()