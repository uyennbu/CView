"""Script test trích xuất thông tin cho toàn bộ file CV PDF trong backend/uploads/resumes."""

import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import types

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEFAULT_RESUMES_DIR = BACKEND_DIR / "uploads" / "resumes"


def _load_extractor():
    """Nạp cv_extractor độc lập để chạy được cả khi môi trường chưa cài FastAPI/SQLAlchemy."""
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))

    if "app" not in sys.modules:
        sys.modules["app"] = types.ModuleType("app")
    if "app.services" not in sys.modules:
        sys.modules["app.services"] = types.ModuleType("app.services")

    services_dir = BACKEND_DIR / "app" / "services"
    for mod_name, file_name in [
        ("app.services.cv_patterns", "cv_patterns.py"),
        ("app.services.cv_detail_extractor", "cv_detail_extractor.py"),
        ("app.services.cv_extractor", "cv_extractor.py"),
    ]:
        if mod_name not in sys.modules:
            spec = importlib.util.spec_from_file_location(
                mod_name, services_dir / file_name
            )
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = mod
            assert spec.loader is not None
            spec.loader.exec_module(mod)

    from app.services.cv_extractor import extract_cv_profile

    return extract_cv_profile


def _extract_pdf_text(pdf_path: Path) -> str:
    """Đọc text từ PDF bằng pymupdf -> pdfplumber -> fallback mutool CLI."""
    file_bytes = pdf_path.read_bytes()

    try:
        import pymupdf

        doc = pymupdf.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        for page in doc:
            blocks = [b for b in page.get_text("blocks") if b[6] == 0]
            if not blocks:
                continue
            col_split = page.rect.width * 0.45
            has_two_col = any(b[0] < col_split for b in blocks) and any(
                b[0] >= col_split for b in blocks
            )
            if has_two_col:
                blocks.sort(
                    key=lambda b: (0 if b[0] < col_split else 1, round(b[1] / 6), b[0])
                )
            else:
                blocks.sort(key=lambda b: (round(b[1] / 8), b[0]))
            pages_text.append("\n".join(b[4].strip() for b in blocks if b[4].strip()))
        text = "\n\n".join(pages_text).strip()
        if text:
            return text
    except Exception:
        pass

    try:
        import io
        import pdfplumber

        parts = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                txt = page.extract_text()
                if txt:
                    parts.append(txt)
        text = "\n".join(parts).strip()
        if text:
            return text
    except Exception:
        pass

    mutool_bin = shutil.which("mutool")
    if mutool_bin:
        proc = subprocess.run(
            [mutool_bin, "draw", "-F", "txt", str(pdf_path)],
            capture_output=True,
            text=True,
            check=True,
        )
        return proc.stdout.strip()

    raise RuntimeError(
        "Không tìm thấy pymupdf, pdfplumber hoặc mutool để đọc file PDF."
    )


def _print_report(pdf_path: Path, profile: dict, full_desc: bool = False) -> None:
    print("=" * 80)
    print(f"FILE: {pdf_path.name}")
    print(f"- Sections       : {list(profile['sections'].keys())}")
    print(f"- Học vấn        : {profile['education_label']}")
    print(f"- Ngành học      : {profile['education_majors']}")
    print(f"- GPA            : {profile['gpa']}")
    print(f"- Chứng chỉ      : {profile['certificates']}")
    print(f"- Tổng kinh nghiệm: {profile['years_experience']} năm")
    print(f"- Kỹ năng ({len(profile['skills_raw'])}): {profile['skills_raw']}")

    experiences = profile.get("experiences", [])
    print(f"- Kinh nghiệm chi tiết ({len(experiences)} vị trí):")
    for idx, exp in enumerate(experiences, 1):
        desc = exp["description"]
        if not full_desc and len(desc) > 220:
            desc = desc[:220].replace("\n", " ") + "..."
        else:
            desc = desc.replace("\n", "\n    ")
        print(
            f"  [{idx}] {exp['position']} | {exp['period']} ({exp['duration_years']} năm)"
        )
        print(f"      Mô tả: {desc}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Test trích xuất thông tin cho toàn bộ file PDF trong uploads/resumes."
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=DEFAULT_RESUMES_DIR,
        help="Thư mục chứa các file PDF CV",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="In kết quả đầy đủ dạng JSON",
    )
    parser.add_argument(
        "--full-desc",
        action="store_true",
        help="Hiển thị toàn bộ mô tả công việc không rút gọn",
    )
    args = parser.parse_args()

    if not args.dir.exists():
        print(f"Thư mục không tồn tại: {args.dir}", file=sys.stderr)
        return 1

    pdf_files = sorted(args.dir.glob("*.pdf"))
    if not pdf_files:
        print(f"Không tìm thấy file .pdf nào trong {args.dir}")
        return 0

    extract_cv_profile = _load_extractor()
    all_results = []

    for pdf_path in pdf_files:
        text = _extract_pdf_text(pdf_path)
        profile = extract_cv_profile(text)
        if args.json:
            output_item = {k: v for k, v in profile.items() if k not in {"text", "sections"}}
            output_item["file_name"] = pdf_path.name
            output_item["sections"] = list(profile["sections"].keys())
            all_results.append(output_item)
        else:
            _print_report(pdf_path, profile, full_desc=args.full_desc)

    if args.json:
        print(json.dumps(all_results, ensure_ascii=False, indent=2))
    else:
        print("=" * 80)
        print(f"Đã kiểm tra xong {len(pdf_files)} file PDF trong {args.dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
