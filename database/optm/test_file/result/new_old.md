# Báo cáo so sánh hiệu năng truy vấn SQL (`sql_old.json` vs `sql_new.json`)

> **Công thức tính % cải thiện:** `((Cũ - Mới) / Cũ) * 100%`  
> * Giá trị **dương (`+`)** nghĩa là bản mới **nhanh hơn**.  
> * Giá trị **âm (`-`)** nghĩa là bản mới **chậm hơn**.

---

## 1. Bảng so sánh các truy vấn tương ứng

| Truy vấn (`sql_new.json`) | Đối chiếu (`sql_old.json`) | Cũ (ms) | Mới (ms) | Cải thiện (%) | Nhận xét / Scan plan |
|---|---|---:|---:|---:|---|
| `auth_1.1_roles_by_name` | `auth_1.1_roles_by_name` | 0.033 | 0.034 | -3.0% | Ngang nhau (`Seq Scan(roles)`) |
| `auth_2.1_account_roles_join` | `auth_2.1_account_roles_join` | 0.050 | 0.057 | -14.0% | Ngang nhau (dưới 0.1 ms) |
| `auth_3.1_union_username_email` | `auth_3.1_accounts_user_or_email` | 0.114 | 0.065 | **+43.0%** | Chuyển `Bitmap Heap Scan` → 2 `Index Scan` nhờ `UNION ALL` |
| `auth_3.2_accounts_phone` | `auth_3.2_accounts_phone` | 0.070 | 0.045 | **+35.7%** | `Index Scan(uq_accounts_phone_not_null)` |
| `auth_4.3_union_company_name_tax` | `auth_4.3_companies_name_or_tax` | 0.115 | 0.070 | **+39.1%** | Chuyển `Bitmap Heap Scan` → 2 `Index Scan` nhờ `UNION ALL` |
| `auth_4.4_recruiter_work_email` | `auth_4.4_recruiter_work_email` | 0.078 | 0.034 | **+56.4%** | `Index Scan(recruiter_profiles_work_email_key)` |
| `auth_5.1_login_union_all` | `auth_3.1_REFACTOR_union_all` | 0.080 | 0.065 | **+18.8%** | 2 `Index Scan` ổn định |
| `auth_5.2_auth_logs_failed_ip` | `auth_5.2_auth_logs_failed_ip` | 0.049 | 0.061 | -24.5% | Ngang nhau (dưới 0.1 ms) |
| `auth_5.3_auth_logs_failed_acc` | `auth_5.3_auth_logs_failed_acc` | 0.111 | 0.031 | **+72.1%** | `Index Scan(idx_auth_logs_failed_acc_time)` |
| `auth_8.1_view_account_context` | `auth_8.x_REFACTOR_view_context` | 0.324 | 0.257 | **+20.7%** | View `v_account_auth_context` |
| `cand_1.1_profile_left_join` | `cand_1.x_REFACTOR_profile_join` | 0.087 | 0.089 | -2.3% | Ngang nhau (3 `Index Scan`) |
| `cand_2.1_phone_other_account` | `cand_2.4_phone_other_account` | 0.057 | 0.051 | **+10.5%** | `Index Scan(uq_accounts_phone_not_null)` |
| `cand_3.1_candidate_id_by_acc` | `auth_8.3_candidate_by_account` | 0.111 | 0.038 | **+65.8%** | `Index Scan(uq_candidate_profiles_account_id)` |
| `cand_3.2_saved_jobs_window` | `cand_3.3_saved_jobs_list` | 2.763 | 0.210 | **+92.4%** | `COUNT(*) OVER()` gộp phân trang & đếm |
| `job_1.1_recruiter_by_acc` | `auth_8.4_recruiter_by_account` | 0.055 | 0.054 | **+1.8%** | Ngang nhau (`Index Scan`) |
| `job_2.2_recruiter_jobs_window` | `job_3.3_recruiter_jobs_list` | 0.084 | 0.262 | -211.9% | Thêm `COUNT(*) OVER()`, vẫn dưới 0.3 ms |
| `job_3.1_job_detail_join` | `job_2.13_job_post_by_id` | 0.054 | 0.092 | -70.4% | Mới JOIN thêm `companies` + `addresses` (thay 3 query rời) |
| `job_6.1_skills_catalog` | `job_7.1_skills_catalog` | 0.382 | 0.209 | **+45.3%** | `Seq Scan(skills)` |
| `job_6.2_certificates_catalog` | `job_8.1_certificates_catalog` | 0.577 | 0.205 | **+64.5%** | `Seq Scan(certificates)` |
| `job_6.3_domains_catalog` | `job_9.1_domains_catalog` | 0.126 | 0.091 | **+27.8%** | `Seq Scan(domains)` |
| `job_8.1_pending_jobs_window` | `job_11.2_pending_jobs_list` | 0.080 | 4.062 | -4977.5% | `COUNT(*) OVER()` phải quét toàn bộ tin `PENDING` (chuyển sang `Bitmap Heap Scan`) |
| `job_9.1_search_jobs_window` | `job_12.3_REFACTOR_search_window` | 0.349 | 24.714 | -6981.4% | `COUNT(*) OVER()` làm planner chuyển từ `Index Scan` sang `Seq Scan` toàn bảng |
| `notif_3.1_job_notifs_window` | `notif_4.1_job_list` | 0.032 | ERROR | N/A | Lỗi `ambiguous column "created_at"` (cần sửa thành `jn.created_at`) |
| `notif_3.2_other_notifs_window` | `notif_3.1_other_list` | 0.035 | 0.078 | -122.9% | Ngang nhau (dưới 0.1 ms) |
| `notif_4.1_total_unread` | `notif_6.x_REFACTOR_total_unread` | 0.093 | 0.073 | **+21.5%** | Gộp 3 query đếm thành 1 |
| `rec_1.1_profile_join` | `rec_1.x_REFACTOR_profile_join` | 0.060 | 0.071 | -18.3% | Ngang nhau (4 `Index Scan`) |
| `rec_2.1_work_email_other` | `rec_2.5_work_email_other` | 0.064 | 0.080 | -25.0% | Ngang nhau (dưới 0.1 ms) |
| `rec_2.3_company_name_tax_other` | `rec_2.7_company_name_other` | 0.076 | 0.095 | -25.0% | Gộp kiểm tra `name OR tax_code` trong 1 query |
| `rec_3.2_activity_stats_cte` | `rec_3.2_REFACTOR_cte_jobs` | 23.495 | 24.848 | -5.8% | Chậm hơn nhiều so với `mv_daily_recruiter_activity` (`0.084 ms`) |
| `ov_1.1_pending_sla_kpi` | `ov_1.1_pending_sla_kpi` | 0.403 | 0.307 | **+23.8%** | `Index Only Scan(idx_job_posts_pending_created)` |
| `ov_1.2_approved_rejected_30d` | `ov_1.2_approved_rejected_30d` | 2.267 | 1.339 | **+40.9%** | `Bitmap Index Scan` |
| `ov_1.3_top_rejection_reasons` | `ov_1.3_top_rejection_reasons` | 0.365 | 0.171 | **+53.2%** | `Bitmap Index Scan` |
| `ov_2.2_active_users_kpi` | `ov_2.2_active_users_kpi` | 36.550 | 36.472 | **+0.2%** | Ngang nhau (`Seq Scan`) |
| `ov_2.3_cv_analyses_30d` | `ov_2.3_cv_analyses_30d` | 5.345 | 14.103 | -163.9% | `Seq Scan(cv_analyses)` (dao động cache/CPU) |
| `ov_2.4_matching_quality_30d` | `ov_2.4_matching_quality_30d` | 0.070 | 212.537 | -303524.3% | Bản cũ dùng `mv_daily_matching_quality`, bản mới quét `Seq Scan(matched_results)` |
| `ov_2.5_cv_avg_latency_24h` | `ov_2.5_cv_avg_latency_24h` | 0.025 | 0.038 | -52.0% | Ngang nhau (dưới 0.1 ms) |
| `ov_2.6_sys_errors_summary_24h` | `ov_2.6_sys_errors_summary_24h` | 0.067 | 0.053 | **+20.9%** | `Bitmap Index Scan` |
| `ov_2.7_top5_sys_errors_24h` | `ov_2.7_top5_sys_errors_24h` | 0.105 | 0.075 | **+28.6%** | `Bitmap Index Scan` |
| `ov_2.8_priority_queue` | `ov_2.8_priority_queue` | 0.100 | 0.292 | -192.0% | Vẫn dưới 0.3 ms |
| `ov_2.9_account_growth_daily` | `ov_2.9_account_growth_daily` | 0.075 | 0.035 | **+53.3%** | `Index Only Scan` |
| `ov_2.10_resumes_uploaded_30d` | `ov_2.10_resumes_uploaded_30d` | 0.618 | 0.791 | -28.0% | `Index Only Scan` |
| `ov_2.11_new_job_posts_30d` | `ov_2.11_new_job_posts_30d` | 1.708 | 2.278 | -33.4% | `Index Only Scan` |
| `ov_2.12_mv_skill_gaps` | `ov_2.12_skill_gaps_30d` | 4923.690 | 0.154 | **+99.997%** | Cải thiện lớn nhất nhờ dùng `mv_daily_skill_gaps` |
| `ov_2.13_suspicious_ips_5_24h` | `ov_2.13_suspicious_ips_5_24h` | 0.175 | 0.054 | **+69.1%** | `Index Only Scan` |
| `ov_3.8_weekly_production_cte` | `ov_3.8_weekly_production` | 314.905 | 4.665 | **+98.5%** | Bỏ 4 correlated subqueries, thay bằng CTE + `LEFT JOIN` |
| `usr_1.1_candidates_kpi` | `usr_1.1_candidates_kpi` | 60.459 | 34.204 | **+43.4%** | `Seq Scan` |
| `usr_1.2_candidates_lateral` | `usr_1.3_candidates_list` | 486.310 | 779.108 | -60.2% | `LATERAL` cho `activity_logs` vẫn `Seq Scan` toàn bảng; chậm hơn bản `usr_1.3_REFACTOR_lateral_cand` (`33.733 ms`) |

---

## 2. Tổng kết nhanh

* **Cải thiện nổi bật nhất:**
  * `ov_2.12_mv_skill_gaps`: **4,923.69 ms → 0.154 ms (+99.997%)** nhờ Materialized View `mv_daily_skill_gaps`.
  * `ov_3.8_weekly_production_cte`: **314.905 ms → 4.665 ms (+98.5%)** nhờ CTE + `LEFT JOIN`.
  * `cand_3.2_saved_jobs_window`: **2.763 ms → 0.210 ms (+92.4%)**.
  * `auth_3.1` & `auth_4.3`: **+43.0%** và **+39.1%** nhờ tách `OR` thành `UNION ALL`.
* **Điểm cần sửa / tối ưu lại ở bản mới:**
  1. **`notif_3.1_job_notifs_window`**: Lỗi `column reference "created_at" is ambiguous` — cần đổi `created_at` thành `jn.created_at`.
  2. **`ov_2.4_matching_quality_30d`**: Chậm đi **212.537 ms** do quét lại `matched_results` thay vì `mv_daily_matching_quality` (`0.070 ms`).
  3. **`rec_3.2_activity_stats_cte`**: Chậm **24.848 ms**, nên giữ `mv_daily_recruiter_activity` (`0.084 ms`).
  4. **`job_9.1_search_jobs_window`** & **`job_8.1_pending_jobs_window`**: `COUNT(*) OVER()` khiến planner chuyển sang `Seq Scan` / `Bitmap Heap Scan` (chậm **24.714 ms** và **4.062 ms**).
  5. **`usr_1.2_candidates_lateral`**: `LATERAL` truy vấn `activity_logs` + `sessions` gây `Seq Scan` lặp lại theo từng dòng (`779.108 ms`), nên bỏ `LATERAL` đó hoặc tách riêng.