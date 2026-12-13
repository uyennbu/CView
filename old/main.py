import os
import shutil
from pathlib import Path
from fastapi import FastAPI, File, UploadFile, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from pydantic import BaseModel
from project.app.matcher import (
    SkillKnowledgeGraphEngine,
    extract_text_from_pdf,
    generate_cv_evaluation_with_llm,
    generate_job_explanation_with_llm
)

app = FastAPI(title="CView - Job Matching & CV Analyzer")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
DATA_FILES = [
    BASE_DIR.parent / "crawler" / "output" / "topcv_jobs_detailed.json",
    BASE_DIR.parent / "crawler" / "output" / "topcv_marketing_jobs_detailed.json",
    BASE_DIR.parent / "crawler" / "output" / "Finance" / "jobs_detailed.json",
]

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

# Khởi tạo Engine Skill Graph khi ứng dụng nạp với toàn bộ dữ liệu đa ngành (IT, Marketing, Finance)
matcher_engine = SkillKnowledgeGraphEngine(data_paths=DATA_FILES)

@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    """Trang Landing Page giới thiệu dự án CView."""
    return templates.TemplateResponse(
        request=request,
        name="landing.html",
        context={
            "total_jobs": len(matcher_engine.jobs),
            "total_skills": matcher_engine.graph.number_of_nodes(),
            "total_edges": matcher_engine.graph.number_of_edges()
        }
    )

@app.get("/analyze", response_class=HTMLResponse)
async def analyze_page(request: Request):
    # Lấy danh sách các tỉnh/thành phố để làm bộ lọc dropdown
    cities = set()
    for j in matcher_engine.jobs:
        for c in j.get('cities', []):
            cities.add(c)
    sorted_cities = sorted(list(cities))

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "cities": sorted_cities,
            "total_jobs": len(matcher_engine.jobs),
            "total_skills": len(matcher_engine.all_skills)
        }
    )

@app.get("/graph", response_class=HTMLResponse)
async def skill_graph_page(request: Request):
    """Trang trực quan hóa Đồ thị Tri thức Kỹ năng (Skill Knowledge Graph)."""
    return templates.TemplateResponse(
        request=request,
        name="graph.html",
        context={
            "total_jobs": len(matcher_engine.jobs),
            "total_skills": matcher_engine.graph.number_of_nodes(),
            "total_edges": matcher_engine.graph.number_of_edges()
        }
    )

@app.get("/api/skill-graph")
async def get_skill_graph_data(
    min_weight: float = 0.5,
    search: str = "",
    max_nodes: int = 80,
    top_k: int = 4,
    domain: str = "all"
):
    """API trả về dữ liệu nút và cạnh của Skill Knowledge Graph hỗ trợ lọc theo lĩnh vực."""
    data = matcher_engine.get_graph_visualization_data(
        min_weight=min_weight,
        search_skill=search,
        max_nodes=max_nodes,
        top_k_edges=top_k,
        domain=domain
    )
    return JSONResponse(content=data)


@app.post("/api/analyze")
async def analyze_cv(
    cv_file: UploadFile = File(...),
    keyword: str = Form(""),
    location: str = Form("Tất cả"),
    salary_min: float = Form(0.0)
):
    try:
        content = await cv_file.read()
        if not content:
            return JSONResponse(status_code=400, content={"error": "File tải lên không có nội dung."})

        # 1. Trích xuất text từ file PDF
        cv_text = extract_text_from_pdf(content)
        if not cv_text or len(cv_text.strip()) < 20:
            return JSONResponse(
                status_code=400,
                content={"error": "Không thể trích xuất văn bản từ file PDF (file có thể là ảnh quét hoặc bị mã hóa)."}
            )

        # 2. So khớp và xếp hạng danh sách công việc bằng Skill Knowledge Graph Engine
        results = matcher_engine.match_and_rank(
            cv_text=cv_text,
            keyword=keyword,
            location=location,
            salary_min=salary_min
        )

        cv_summary = results['cv_summary']
        top_jobs = results['jobs'][:10]

        # 3. Đánh giá tổng thể CV (tổng điểm, điểm mạnh, điểm yếu) bằng DeepSeek LLM
        cv_evaluation = generate_cv_evaluation_with_llm(
            cv_text=cv_text,
            cv_summary=cv_summary,
            top_jobs=top_jobs
        )

        return JSONResponse(content={
            "success": True,
            "cv_text": cv_text,
            "cv_summary": cv_summary,
            "cv_evaluation": cv_evaluation,
            "jobs": results['jobs'][:20]  # Trả về tối đa 20 công việc phù hợp nhất
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": f"Lỗi xử lý hệ thống: {str(e)}"})

@app.get("/api/demo-sample")
async def get_demo_sample():
    """Tải nội dung CV mẫu để người dùng thử nghiệm nhanh mà không cần upload file thủ công."""
    sample_path = BASE_DIR.parent / "sample_cv.pdf"
    if sample_path.exists():
        with open(sample_path, "rb") as f:
            cv_text = extract_text_from_pdf(f.read())
        results = matcher_engine.match_and_rank(cv_text=cv_text)
        evaluation = generate_cv_evaluation_with_llm(cv_text, results['cv_summary'], results['jobs'][:5])
        return JSONResponse(content={
            "success": True,
            "cv_text": cv_text,
            "cv_summary": results['cv_summary'],
            "cv_evaluation": evaluation,
            "jobs": results['jobs'][:15]
        })
    return JSONResponse(status_code=404, content={"error": "Không tìm thấy CV mẫu"})


class JobExplainRequest(BaseModel):
    cv_text: str
    cv_summary: dict
    job: dict


@app.post("/api/explain-job")
async def explain_job(payload: JobExplainRequest):
    """Gọi DeepSeek LLM để giải thích chi tiết điểm số và độ phù hợp của CV với một công việc cụ thể."""
    try:
        explanation = generate_job_explanation_with_llm(
            cv_text=payload.cv_text,
            cv_summary=payload.cv_summary,
            job=payload.job
        )
        return JSONResponse(content={
            "success": True,
            "explanation": explanation
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JSONResponse(status_code=500, content={"error": f"Lỗi khi gọi AI giải thích: {str(e)}"})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("project.app.main:app", host="0.0.0.0", port=8501, reload=True)


