# Báo cáo so sánh hiệu năng truy vấn SQL (`benchmark_best_before_2.json` vs `benchmark_final2_after.json`)

> **Công thức tính % cải thiện:** `((Trước - Sau) / Trước) * 100%`
> * Giá trị **dương (`+`)** nghĩa là bản sau **nhanh hơn**.
> * Giá trị **âm (`-`)** nghĩa là bản sau **chậm hơn**.

## 1. Tổng quan nhanh

* **Tổng số khóa truy vấn:** **56 khóa** (trong đó có **43 khóa khớp cặp** hợp lệ để tính `% cải thiện`).
* **Tổng thời gian 43 truy vấn khớp cặp:** **885.806 ms → 780.043 ms** (giảm **105.763 ms**, tương đương **+11.94%**), chủ yếu nhờ `usr_1.2_candidates_lateral` giảm từ **781.446 ms** xuống **684.124 ms**.
* **Biến động số lượng:** **23** truy vấn nhanh hơn, **20** truy vấn chậm hơn (phần lớn ở ngưỡng `< 1 ms`, mang tính dao động đo lường trên máy local).
* **Khóa không khớp tên / lỗi:**
  * Chỉ có ở bản *before*: `job_8.1_pending_jobs_window`, `job_9.1_search_jobs_window`, `rec_3.2_activity_stats_190d_mv`, `ov_2.4_matching_quality_30d_mv`.
  * Mới/tách tên ở bản *after*: `job_8.1_pending_jobs_count`, `job_8.2_pending_jobs_list`, `job_9.2_search_jobs_count`, `job_9.3_search_jobs_list`, `job_9.4_candidate_by_acc`, `rec_2.2_phone_other_account`, `rec_3.2_activity_stats_cte`.
  * Lỗi SQL ở bản *after*: `notif_3.1_job_notifs_window` (`column reference "created_at" is ambiguous`).

## 2. Bảng so sánh chi tiết

| Truy vấn | Trước (ms) | Sau (ms) | % Cải thiện | Scan plan (Trước → Sau) |
|---|---:|---:|---:|---|
| `auth_1.1_roles_by_name` | 0.069 | 0.021 | **+69.6%** | `Seq Scan(roles)` → `Seq Scan(roles)` |
| `auth_2.1_account_roles_join` | 0.056 | 0.041 | **+26.8%** | Giữ nguyên `Index Only Scan` + `Seq Scan(roles)` |
| `auth_3.1_union_username_email` | 0.062 | 0.101 | -62.9% | Giữ nguyên `Index Scan` (`username` + `email`) |
| `auth_3.2_accounts_phone` | 0.054 | 0.058 | -7.4% | Giữ nguyên `Index Scan(uq_accounts_phone_not_null)` |
| `auth_4.3_union_company_name_tax` | 0.058 | 0.116 | -100.0% | Giữ nguyên `Index Scan` (`name` + `tax_code`) |
| `auth_4.4_recruiter_work_email` | 0.054 | 0.116 | -114.8% | Giữ nguyên `Index Scan(recruiter_profiles_work_email_key)` |
| `auth_5.1_login_union_all` | 0.091 | 0.180 | -97.8% | Giữ nguyên `Index Scan` (`username` + `email`) |
| `auth_5.2_auth_logs_failed_ip` | 0.112 | 0.146 | -30.4% | Giữ nguyên `Index Scan(idx_auth_logs_failed_ip_time)` |
| `auth_5.3_auth_logs_failed_acc` | 0.034 | 0.109 | -220.6% | Giữ nguyên `Index Scan(idx_auth_logs_failed_acc_time)` |
| `auth_8.1_view_account_context` | 0.145 | 0.580 | -300.0% | Giữ nguyên `Subquery Scan` + `Index Scan` |
| `cand_1.1_profile_left_join` | 0.118 | 0.221 | -87.3% | Giữ nguyên `Index Scan` 3 bảng |
| `cand_2.1_phone_other_account` | 0.053 | 0.108 | -103.8% | Giữ nguyên `Index Scan(uq_accounts_phone_not_null)` |
| `cand_3.1_candidate_id_by_acc` | 0.037 | 0.091 | -145.9% | Giữ nguyên `Index Scan(uq_candidate_profiles_account_id)` |
| `cand_3.2_saved_jobs_window` | 0.206 | 0.264 | -28.2% | Giữ nguyên `Index Scan` 4 bảng |
| `job_1.1_recruiter_by_acc` | 0.042 | 0.041 | **+2.4%** | Giữ nguyên `Index Scan(uq_recruiter_profiles_account_id)` |
| `job_2.2_recruiter_jobs_window` | 0.108 | 0.141 | -30.6% | Giữ nguyên `Bitmap Heap/Index Scan(job_posts)` |
| `job_3.1_job_detail_join` | 0.087 | 0.064 | **+26.4%** | Giữ nguyên `Index Scan` 3 bảng |
| `job_6.1_skills_catalog` | 0.316 | 0.219 | **+30.7%** | Giữ nguyên `Seq Scan(skills)` |
| `job_6.2_certificates_catalog` | 0.072 | 0.126 | -75.0% | Giữ nguyên `Seq Scan(certificates)` |
| `job_6.3_domains_catalog` | 0.060 | 0.033 | **+45.0%** | Giữ nguyên `Seq Scan(domains)` |
| `job_8.1_pending_jobs_window` | 3.952 | — | N/A | Chỉ có ở bản *before* (`Bitmap Heap Scan(job_posts)`) |
| `job_8.1_pending_jobs_count` | — | 0.747 | N/A | Mới tách ở bản *after* (`Bitmap Heap Scan(job_posts)`) |
| `job_8.2_pending_jobs_list` | — | 0.051 | N/A | Mới tách ở bản *after* (`Index Scan(idx_job_posts_pending_created)`) |
| `job_9.1_search_jobs_window` | 24.569 | — | N/A | Chỉ có ở bản *before* (`Seq Scan` 3 bảng) |
| `job_9.2_search_jobs_count` | — | 6.873 | N/A | Mới tách ở bản *after* (`Seq Scan(job_posts)`) |
| `job_9.3_search_jobs_list` | — | 0.073 | N/A | Mới tách ở bản *after* (`Index Scan(idx_job_posts_approved_created)`) |
| `job_9.4_candidate_by_acc` | — | 0.040 | N/A | Mới ở bản *after* (`Index Scan(uq_candidate_profiles_account_id)`) |
| `notif_3.1_job_notifs_window` | 0.059 | null | ERROR | Bản *after* lỗi ambiguous `created_at` |
| `notif_3.2_other_notifs_window` | 0.045 | 0.049 | -8.9% | Giữ nguyên `Index Scan(idx_other_notif_account_created)` |
| `notif_4.1_total_unread` | 0.093 | 0.105 | -12.9% | Giữ nguyên `Index Scan` 3 index |
| `rec_1.1_profile_join` | 0.124 | 0.089 | **+28.2%** | Giữ nguyên `Index Scan` 4 bảng |
| `rec_2.1_work_email_other` | 0.045 | 0.078 | -73.3% | Giữ nguyên `Index Scan(recruiter_profiles_work_email_key)` |
| `rec_2.2_phone_other_account` | — | 0.066 | N/A | Mới ở bản *after* (`Index Scan(uq_accounts_phone_not_null)`) |
| `rec_2.3_company_name_tax_other` | 0.080 | 0.123 | -53.8% | Giữ nguyên `Bitmap Heap/Index Scan(companies)` |
| `rec_3.1_recruiter_id_by_account` | 0.039 | 0.046 | -17.9% | Giữ nguyên `Index Scan(uq_recruiter_profiles_account_id)` |
| `rec_3.2_activity_stats_190d_mv` | 0.059 | — | N/A | MV ở bản *before* (`Bitmap Heap Scan(mv_daily_recruiter_activity)`) |
| `rec_3.2_activity_stats_cte` | — | 23.180 | N/A | CTE ở bản *after* (`Index Only Scan` + `Bitmap Heap Scan`) |
| `ov_1.1_pending_sla_kpi` | 0.539 | 0.338 | **+37.3%** | Giữ nguyên `Index Only Scan(idx_job_posts_pending_created)` |
| `ov_1.2_approved_rejected_30d` | 2.857 | 1.855 | **+35.1%** | Giữ nguyên `Bitmap Heap/Index Scan(job_posts)` |
| `ov_1.3_top_rejection_reasons` | 0.477 | 0.362 | **+24.1%** | Giữ nguyên `Bitmap Heap/Index Scan(job_posts)` |
| `ov_2.2_active_users_kpi` | 40.794 | 36.035 | **+11.7%** | Giữ nguyên `Seq Scan` 3 bảng |
| `ov_2.3_cv_analyses_30d` | 6.432 | 6.355 | **+1.2%** | Giữ nguyên `Seq Scan(cv_analyses)` |
| `ov_2.4_matching_quality_30d_mv` | 0.058 | — | N/A | MV ở bản *before* (`Seq Scan(mv_daily_matching_quality)`) |
| `ov_2.4_matching_quality_30d` | — | 205.703 | N/A | Bảng gốc ở bản *after* (`Seq Scan(matched_results)`) |
| `ov_2.5_cv_avg_latency_24h` | 0.047 | 0.044 | **+6.4%** | Giữ nguyên `Index Scan(idx_cv_analyses_created_exec)` |
| `ov_2.6_sys_errors_summary_24h` | 0.057 | 0.042 | **+26.3%** | Giữ nguyên `Bitmap Heap/Index Scan(system_error_logs)` |
| `ov_2.7_top5_sys_errors_24h` | 0.068 | 0.060 | **+11.8%** | Giữ nguyên `Bitmap Heap/Index Scan(system_error_logs)` |
| `ov_2.8_priority_queue` | 0.325 | 0.174 | **+46.5%** | Giữ nguyên `Index Scan` + `companies_pkey` |
| `ov_2.9_account_growth_daily` | 0.133 | 0.083 | **+37.6%** | Giữ nguyên `Index Only Scan` + `roles_pkey` |
| `ov_2.10_resumes_uploaded_30d` | 0.725 | 0.636 | **+12.3%** | Giữ nguyên `Index Only Scan(idx_resumes_cand_created)` |
| `ov_2.11_new_job_posts_30d` | 2.171 | 1.879 | **+13.5%** | Giữ nguyên `Index Only Scan(idx_job_posts_recruiter_status_created)` |
| `ov_2.12_mv_skill_gaps` | 0.372 | 0.246 | **+33.9%** | Giữ nguyên `Seq Scan(mv_daily_skill_gaps)` |
| `ov_2.13_suspicious_ips_5_24h` | 0.139 | 0.086 | **+38.1%** | Giữ nguyên `Index Only Scan(idx_auth_logs_failed_ip_time)` |
| `ov_3.8_weekly_production_cte` | 10.072 | 5.217 | **+48.2%** | Thêm `Subquery Scan` nhưng vẫn dùng `Index Only Scan` |
| `usr_1.1_candidates_kpi` | 36.892 | 39.241 | -6.4% | Giữ nguyên `Seq Scan` 4 bảng |
| `usr_1.2_candidates_lateral` | 781.446 | 684.124 | **+12.5%** | Giữ nguyên `Seq Scan` (`activity_logs`, `sessions`) |

## 3. Giải thích thuật ngữ "Giữ nguyên"

**"Giữ nguyên"** ở cột *Scan plan (Trước → Sau)* nghĩa là **kế hoạch thực thi của PostgreSQL không đổi** giữa 2 lần đo — vẫn dùng cùng loại scan và cùng index (ví dụ đều là `Index Scan(uq_accounts_phone_not_null)`), không bị rơi xuống `Seq Scan` hay đổi sang index khác.

* **Vì sao "giữ nguyên" mà `% cải thiện` vẫn âm?** Các câu dưới `1 ms` rất nhạy với nhiễu (cache, CPU máy local, thứ tự chạy `EXPLAIN ANALYZE`), nên lệch vài chục micro giây (ví dụ `0.054 ms` → `0.116 ms`) cũng ra `-114.8%` dù plan không đổi.
* **Khi nào không cần bận tâm:** Plan giữ nguyên dạng `Index Scan` / `Index Only Scan` và độ trễ vẫn ở mức vài ms trở xuống.
* **Khi nào là cảnh báo:** Plan giữ nguyên **`Seq Scan` trên bảng lớn** (như `ov_2.2_active_users_kpi`, `usr_1.1_candidates_kpi`, `usr_1.2_candidates_lateral`) — lúc này "giữ nguyên" nghĩa là **nút thắt cổ chai vẫn còn**, cần bổ sung index hoặc dùng Materialized View.

## 4. Kết luận thực dụng

* **Nên giữ từ bản *before*:** `rec_3.2` dùng MV (`0.059 ms` vs `23.180 ms`) và `ov_2.4` dùng MV (`0.058 ms` vs `205.703 ms`) chênh hàng trăm lần so với đọc bảng/CTE trực tiếp.
* **Nên sửa trước khi chốt *after*:** Gắn alias `jn.` cho `notif_3.1_job_notifs_window` để hết lỗi ambiguous `created_at`.