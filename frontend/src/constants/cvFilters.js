export const DEFAULT_CV_FILTERS = {
  industry: '',
  location: '',
  workplaceType: '',
  employmentType: '',
  experienceLevel: '',
  timeRange: 'ACTIVE',
}

export const TIME_RANGE_OPTIONS = [
  { value: 'ACTIVE', label: 'Còn hạn' },
  { value: 'WITHIN_3_MONTHS', label: 'Trong vòng 3 tháng' },
  { value: 'WITHIN_6_MONTHS', label: 'Trong vòng 6 tháng' },
  { value: 'WITHIN_1_YEAR', label: 'Trong vòng 1 năm' },
]

export const INDUSTRY_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'IT', label: 'CNTT / Phần mềm & AI' },
  { value: 'MARKETING', label: 'Marketing / Truyền thông' },
  { value: 'SALES', label: 'Kinh doanh / Bán hàng' },
  { value: 'FINANCE', label: 'Tài chính / Kế toán' },
  { value: 'HR', label: 'Nhân sự / Hành chính' },
  { value: 'DESIGN', label: 'Thiết kế / Sáng tạo' },
  { value: 'CUSTOMER_SERVICE', label: 'Dịch vụ khách hàng' },
  { value: 'EDUCATION', label: 'Giáo dục / Đào tạo' },
  { value: 'OTHER', label: 'Khác' },
]

export const CITY_OPTIONS = [
  'Hà Nội',
  'TP. Hồ Chí Minh',
  'Đà Nẵng',
  'Hải Phòng',
  'Cần Thơ',
  'Bình Dương',
  'Đồng Nai',
  'Bắc Ninh',
]

export const WORKPLACE_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'ON_SITE', label: 'Tại văn phòng' },
  { value: 'REMOTE', label: 'Từ xa' },
  { value: 'HYBRID', label: 'Linh hoạt' },
]

export const EMPLOYMENT_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'FULL_TIME', label: 'Toàn thời gian' },
  { value: 'PART_TIME', label: 'Bán thời gian' },
  { value: 'INTERNSHIP', label: 'Thực tập' },
  { value: 'CONTRACT', label: 'Hợp đồng' },
  { value: 'FREELANCE', label: 'Tự do' },
]

export const EXPERIENCE_OPTIONS = [
  { value: '', label: 'Tất cả' },
  { value: 'NO_EXPERIENCE', label: 'Chưa có kinh nghiệm' },
  { value: 'UNDER_1', label: 'Dưới 1 năm' },
  { value: '1_TO_2', label: '1 – 2 năm' },
  { value: '2_TO_5', label: '2 – 5 năm' },
  { value: 'OVER_5', label: 'Trên 5 năm' },
]
