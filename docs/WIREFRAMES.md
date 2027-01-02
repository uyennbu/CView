# THIẾT KẾ GIAO DIỆN (WIREFRAME)

---

> **Ghi chú cập nhật:** Tài liệu này đã được chỉnh sửa bám theo giao diện triển khai thực tế trong frontend.
> Các số liệu hiển thị trong ứng dụng được lấy từ CSDL/API và có thể thay đổi; không sử dụng các con số mẫu cố định.

## 1. UI Nhà tuyển dụng

### Điều hướng
**[CView Logo]** | Trang chủ | **Tổng quan** | Đăng tuyển | [Chuông thông báo] | [Thông tin tài khoản] | [Đăng xuất]

Route:
- `/recruiter/dashboard`: Tổng quan nhà tuyển dụng
- `/recruiter/post-job`: Đăng tin tuyển dụng
- `/recruiter/account`: Tài khoản nhà tuyển dụng

### Trang Tổng quan tuyển dụng

**Tiêu đề:** Tổng quan tuyển dụng  
**Bên phải:** Tháng hiện tại

#### Chỉ số tổng quan
| Tổng tin đã đăng | Tin đang chờ duyệt | Lượt xem trung bình |
| :--- | :--- | :--- |
| Số tất cả tin của nhà tuyển dụng | Số tin trạng thái `PENDING` | Trung bình lượt xem trên mỗi tin |

#### Biểu đồ lượt tiếp cận
- Hiển thị biểu đồ lượt tiếp cận tin tuyển dụng.
- Dữ liệu được tải từ API thống kê nhà tuyển dụng.

#### Tin tuyển dụng của bạn
| Tên công việc | Ngày đăng | Trạng thái | Hành động |
| :--- | :--- | :--- | :--- |
| Tên vị trí, lĩnh vực và khu vực | Ngày tạo tin | Chờ duyệt / Đã duyệt / Từ chối | Xem chi tiết |

**Bộ lọc:** Tất cả trạng thái | Chờ duyệt | Đã duyệt | Từ chối  
**Phân trang:** Điều hướng lùi/trang/tiến  
**Modal chi tiết:** Hiển thị thông tin và trạng thái của tin tuyển dụng đã chọn.

---

## 2. Admin Portal

### Menu điều hướng trái
- Tổng quan
- Kiểm duyệt tin
- Ứng viên
- Nhà tuyển dụng
- An ninh & Hệ thống

Admin sử dụng sidebar cố định trên màn hình desktop và thanh điều hướng cuộn ngang trên màn hình nhỏ.

### 2.1. Trang Tổng quan

**Route:** `/admin/dashboard`

**Header:** Quản trị CView / Tổng quan | Tải dữ liệu lúc ... (UTC+7) | Toàn hệ thống | Tên quản trị viên

**Nội dung chính:**
- Chào mừng và tiêu đề `Tổng quan`
- Các chỉ số tổng quan được lấy từ API thống kê admin
- Phần tăng trưởng tài khoản
- Thống kê CV đã phân tích
- Tình trạng hệ thống
- Khu vực kiểm duyệt tin và hoạt động gần đây
- Khoảng trống, sai khác hoặc lỗi dữ liệu được thông báo rõ trên giao diện

### 2.2. Trang Kiểm duyệt tin

**Route:** `/admin/moderation`

**Các khu vực chính:**
- Bộ lọc khoảng thời gian: 7 ngày, 30 ngày, 90 ngày, Toàn thời gian
- Nút Làm mới dữ liệu
- Nút Xuất danh sách CSV

**Thống kê:**
| Tin chờ duyệt | Quá SLA 24 giờ | Đã duyệt trong kỳ | Từ chối trong kỳ |
| :--- | :--- | :--- | :--- |
| Số tin `PENDING` | Số tin quá thời hạn SLA | Số tin đã duyệt | Số tin bị từ chối |

**Bổ sung:**
- Biểu đồ quyết định kiểm duyệt
- Top lý do từ chối
- Hàng đợi kiểm duyệt tuyển dụng

**Bộ lọc hàng đợi:** Tìm vị trí/công ty | SLA | Lĩnh vực | Chờ lâu nhất/Mới gửi gần đây

| Vị trí / Mã tin | Công ty / MST | Mức lương | Thời gian gửi duyệt | Thao tác |
| :--- | :--- | :--- | :--- | :--- |
| Vị trí và mã tin | Tên công ty và trạng thái xác thực MST | Mức lương hoặc Thỏa thuận | Ngày gửi và trạng thái SLA | Xem nhanh JD / Duyệt / Từ chối |

### 2.3. Trang Quản lý ứng viên

**Route:** `/admin/candidates`

**Thống kê:**
- Tổng ứng viên
- Đang hoạt động
- Tổng lượt phân tích CV
- Tài khoản bị khóa

**Bảng ứng viên:**
| Ứng viên | Vị trí mục tiêu | Hoạt động CView | Hoạt động cuối | Trạng thái | Thao tác |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Tên, email, mã ứng viên | Vị trí/lương hoặc chưa cập nhật | Số CV đã phân tích, việc đã lưu | Hoạt động gần nhất, ngày tham gia | ACTIVE / LOCKED | Xem hồ sơ / Khóa hoặc Mở khóa |

**Bộ lọc:** Tìm kiếm | Trạng thái tài khoản | Tình trạng CV | Sắp xếp

### 2.4. Trang Quản lý nhà tuyển dụng & doanh nghiệp

**Route:** `/admin/recruiters`

**Thống kê:**
- Tổng nhà tuyển dụng
- Đã xác thực MST
- Chờ xác thực MST
- Tài khoản bị khóa

**Bảng nhà tuyển dụng:**
| Doanh nghiệp & Người đại diện | MST | Tin tuyển dụng | Trạng thái TK | Thao tác |
| :--- | :--- | :--- | :--- | :--- |
| Tên công ty, người liên hệ, email | Mã MST và trạng thái xác thực | Tin đang hiển thị, chờ duyệt, từ chối | ACTIVE / LOCKED | Xem chi tiết / Duyệt MST / Khóa hoặc Mở khóa |

**Bộ lọc:** Tìm kiếm | Trạng thái MST | Trạng thái tài khoản | Sắp xếp

### 2.5. Trang An ninh & Hệ thống

**Route:** `/admin/security`

**Các khu vực chính:**
- Phiên đang hoạt động
- Tỷ lệ đăng nhập thành công
- Độ trễ API trung bình
- Số lỗi nghiêm trọng
- Phiên hoạt động và đăng nhập
- Thời gian phản hồi API
- Đăng nhập bất thường
- Độ trễ theo đường dẫn API
- Mức độ lỗi theo phân hệ
- Nhật ký sự cố mới nhất

Giao diện hỗ trợ làm mới dữ liệu và xuất báo cáo.