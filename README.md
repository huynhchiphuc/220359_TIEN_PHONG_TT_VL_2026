# 🎨 ComicCraft AI

**ComicCraft AI** là một hệ thống đa nền tảng (Web Application & Standalone Desktop Application) giúp tự động phân tích và tạo bố cục trang truyện tranh (Comic/Webtoon) từ một danh sách các hình ảnh riêng lẻ một cách nhanh chóng và thông minh nhờ sự hỗ trợ của Trí tuệ Nhân tạo (AI) và các thuật toán hình học động (Dynamic Geometry).

Dự án tích hợp đầy đủ hệ thống quản lý cơ sở dữ liệu MySQL từ xa, cơ chế xác thực JWT & Google OAuth 2.0, lưu trữ đám mây Cloudinary, giao diện quản trị Admin chuyên sâu, và công cụ desktop chuyên nghiệp chạy cục bộ đóng gói dạng `.exe`.

---

## 📸 Hình ảnh sản phẩm (Product Showcase)

### 🌐 Phiên bản Web (Web Application)

| Trang chủ (Landing Page) | Đăng nhập & Đăng ký (Auth System) |
| :---: | :---: |
| ![Landing Page](docs_images/home_page.png) | ![Login Page](docs_images/login_page.png) |

| Bảng điều khiển (User Dashboard) | Trình thiết lập & Tạo layout (Comic Generator) |
| :---: | :---: |
| ![Dashboard](docs_images/dashboard.png) | ![Generator](docs_images/generator.png) |

### 🖼️ Trang truyện đầu ra mẫu (Sample Generated Comic Page)

| Mẫu trang chia nghiêng động (Tilted Dynamic Grid) | Mẫu phân vùng ảnh & bù đệm dọc |
| :---: | :---: |
| ![Sample page 1](docs_images/sample_comic_page.png) | ![Sample page 2](docs_images/sample_comic_page_2.png) |

---

## ✨ Tính năng chính

### 🧠 Thuật toán Lõi xử lý Layout (Core Engine)
- **Tự động chia tỉ lệ thông minh (AR-Driven Area Allocation):** Tính toán Aspect Ratio (AR) của ảnh gốc để co giãn diện tích khung (panel) tương ứng, giữ trọn nội dung ảnh ngang và ảnh đứng.
- **Cắt chéo đa giác đệ quy (Recursive Polygon Splitting):** Chia trang truyện bằng các đường cắt nghiêng tự do (Jittered Tilted Grid) tạo cảm giác nghệ thuật sống động như họa sĩ chuyên nghiệp vẽ tay.
- **Bù lề đệm dọc động (Vertical Dynamic Padding):** Chống hiện tượng méo hay kéo giãn dọc khi số lượng panel ít trên trang lề dài (ví dụ: tỉ lệ 9:16).
- **Trí tuệ Nhân tạo tối ưu (AI Context & OCR Boost):**
  - Quét phát hiện người (Person Detection qua YOLOv8) và phát hiện khuôn mặt để tránh cắt lệch vào các chi tiết quan trọng.
  - Phân tích mật độ chữ thoại (Text Bubble / OCR Density) để tự động "nới rộng" diện tích lề cho khung truyện có nhiều hội thoại.
- **Bản lưới dự phòng (Fallback Grid Layout):** Tự động chuyển về chia lưới cổ điển nếu phát sinh lỗi hình học đa giác, đảm bảo tính ổn định tuyệt đối của hệ thống.

### 🌐 Web Application (React + FastAPI)
- **Hệ thống người dùng hoàn thiện:** Đăng nhập, đăng ký tài khoản cục bộ bảo mật mã hóa bcrypt kết hợp OAuth 2.0 (Google Login).
- **Quản lý dự án (Project Management):** Lưu trữ lịch sử tạo truyện, cho phép tải xuống file nén `.ZIP` của các trang hoặc xuất trực tiếp file `.PDF` kèm bìa trước/sau.
- **Cloud Storage:** Tải ảnh lên và lưu trữ thông qua Cloudinary.
- **Bảng quản trị (Admin Dashboard):** Giúp admin theo dõi tài khoản người dùng, xem log hệ thống, quản lý các dự án tạo truyện và lịch sử hoạt động.

### 💻 Desktop Application (Tkinter Client)
- **Giao diện Catppuccin Mocha:** Sử dụng bảng màu tối cực kỳ hiện đại và trực quan.
- **Xử lý Offline/Cục bộ:** Không bắt buộc kết nối database hay cloud, đọc và ghi file trực tiếp trên ổ cứng nội bộ tốc độ cao.
- **Hệ thống Console Log Live:** Tích hợp bộ log hiển thị quá trình xử lý luồng (thread-safe) ngay trên giao diện.
- **Biên dịch Standalone:** Đã cấu hình sẵn file build giúp đóng gói toàn bộ chương trình thành 1 file executable `.exe` chạy không cần cài đặt Python.

---

## 🛠 Công nghệ sử dụng

**Frontend:**
- **React 19 & Vite 8:** UI render siêu tốc và đóng gói bundle tối ưu.
- **React Router DOM v7:** Quản lý điều hướng routing mượt mà.
- **Axios:** Xử lý gọi API không đồng bộ.

**Backend:**
- **FastAPI (Python):** RESTful API hiệu suất cao, tự động sinh Swagger UI.
- **Pillow & OpenCV:** Xử lý và tinh chỉnh đồ họa vector/raster.
- **Shapely & NumPy:** Kiểm tra tính hợp lệ của đa giác và tính toán tọa độ lưới.
- **Ultralytics YOLOv8 & PyTorch:** Phục vụ nhận diện khuôn mặt/con người cho thuật toán Smart Crop.
- **SQLAlchemy:** Kết nối ORM quản lý 10 bảng cơ sở dữ liệu.

**Database:**
- **MySQL:** Sử dụng dịch vụ lưu trữ MySQL đám mây chuyên nghiệp từ Aiven Cloud (đã cấu hình chạy ổn định).

---

## 📂 Cấu trúc dự án

```text
220359_TIEN_PHONG_TT_VL_2026/
├── frontend/               # Giao diện người dùng Web (React + Vite)
│   ├── src/                # Source code Components, Pages (Dashboard, Generator, Settings...)
│   └── package.json        # Danh sách thư viện và script frontend
├── backend/                # Logic máy chủ và xử lý API (FastAPI)
│   └── api_base_public/    # Root thư mục backend chính
│       ├── app/            # Source code API (routers/, models/, services/ai, services/comic)
│       └── run_api.py      # Script khởi chạy server FastAPI
├── desktop/                # Ứng dụng client chạy trên máy tính (Tkinter)
│   ├── main.py             # File khởi chạy ứng dụng GUI
│   └── build_exe.py        # Script tự động đóng gói ứng dụng thành file .exe
├── database/               # Quản lý cơ sở dữ liệu
│   ├── schema_mysql.sql    # Schema cấu trúc 10 bảng của database
│   └── mysql_manager.py    # Python Manager quản lý luồng ghi dữ liệu CSDL
├── DOCS/                   # Tài liệu thiết kế dự án và hình ảnh minh họa UI
├── run_desktop.bat         # File click chạy nhanh bản Desktop
└── README.md               # File tài liệu hướng dẫn chính này
```

---

## 🚀 Hướng dẫn khởi chạy ứng dụng

### 1. Cấu hình Biến môi trường (Environment Variables)
Đảm bảo file `backend/api_base_public/.env` đã cấu hình đúng thông tin kết nối Database và Cloud Storage:
```env
DATABASE_URL="mysql://avnadmin:<YOUR_PASSWORD>@comiccraft-ai-huynhchiphuchcp-18hcp.f.aivencloud.com:12274/defaultdb?ssl-mode=REQUIRED"
CLOUDINARY_CLOUD_NAME=<YOUR_CLOUDINARY_CLOUD_NAME>
CLOUDINARY_API_KEY=<YOUR_CLOUDINARY_API_KEY>
CLOUDINARY_API_SECRET=<YOUR_CLOUDINARY_API_SECRET>
```

### 2. Khởi động Backend API Server (FastAPI)
1. Mở Terminal và di chuyển vào thư mục backend:
   ```bash
   cd backend/api_base_public
   ```
2. Kích hoạt môi trường ảo Python và chạy server:
   ```bash
   # Nếu dùng môi trường ảo .venv có sẵn ở thư mục gốc:
   ..\..\.venv\Scripts\python run_api.py
   ```
   *API Backend sẽ được khởi chạy tại: **http://localhost:60074/api/v1/***

### 3. Khởi động Frontend Web App (React)
1. Mở Terminal mới và di chuyển vào thư mục frontend:
   ```bash
   cd frontend
   ```
2. Cài đặt các modules và chạy môi trường phát triển:
   ```bash
   npm install
   npm run dev
   ```
   *Truy cập ứng dụng tại: **http://localhost:5173/***

### 4. Khởi động / Đóng gói phiên bản Desktop (GUI Client)
**Chạy ứng dụng bằng File Script:**
- Click đúp vào file `run_desktop.bat` tại thư mục gốc. Giao diện chương trình sẽ tự khởi chạy.

**Chạy bằng câu lệnh Python:**
```bash
python desktop/main.py
```

**Tự động đóng gói thành file `.exe` độc lập:**
1. Chạy file python build:
   ```bash
   python desktop/build_exe.py
   ```
2. File chạy độc lập `ComicCraft_AI.exe` sẽ được tạo ra tại thư mục: `dist/ComicCraft_AI.exe`.

---

## 📖 API Documentation
Khi Backend đã được khởi chạy, tài liệu đặc tả OpenAPI (Swagger UI) sẽ được tự động tạo tại:
👉 **[http://localhost:60074/api/v1/docs](http://localhost:60074/api/v1/docs)**

---

## 🐛 Khắc phục sự cố thường gặp (Troubleshooting)
- **Lỗi CORS:** Đảm bảo `ALLOW_ORIGINS=["*"]` được cấu hình trong `backend/.env`.
- **Trùng Port:** Nếu cổng `60074` hoặc `5173` bị chiếm, chạy lệnh sau trong PowerShell để giải phóng:
  ```powershell
  # Tìm PID
  netstat -ano | findstr :60074
  # Kill task
  taskkill /PID <PID> /F
  ```
