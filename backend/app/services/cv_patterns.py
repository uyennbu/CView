"""Constants, synonym dictionaries, and bilingual ATS regex patterns for CV parsing."""

import re

EDU_LABELS = {
    0: "0 - Không yêu cầu / Không rõ",
    1: "1 - Cao đẳng / Chứng chỉ (Associate/Diploma)",
    2: "2 - Đại học / Cử nhân / Kỹ sư (Bachelor)",
    3: "3 - Thạc sĩ / MBA (Master)",
    4: "4 - Tiến sĩ (PhD/Doctorate)",
}

SKILL_SYNONYMS = {
    "coding experience in php": ["php"],
    "coding experience in java": ["java"],
    "coding experience in python": ["python"],
    "coding experience in ruby": ["ruby"],
    "coding experience in c#": ["c#"],
    "coding experience in golang": ["golang"],
    "lập trình python": ["python"],
    "lập trình javascript": ["javascript"],
    "lập trình c/c++": ["c/c++"],
    "js": ["javascript"],
    "node.js": ["nodejs"],
    "next.js": ["nextjs"],
    "flutter (dart)": ["flutter", "dart"],
    "android (kotlin/java)": ["android", "kotlin", "java"],
    "ios (swift)": ["ios", "swift"],
    "cloud services (aws/gcp)": ["aws", "gcp", "cloud"],
    "database (sql / nosql)": ["sql", "nosql"],
    "csdl": ["sql", "database"],
    "cơ sở dữ liệu": ["database", "sql"],
    "cơ sở dữ liệu quan hệ": ["sql", "database"],
    "truy vấn sql": ["sql"],
    "sử dụng sql": ["sql"],
    "kiểm thử api": ["api testing", "postman"],
    "test api": ["api testing"],
    "làm việc với api": ["restful api", "api"],
    "dữ liệu/api cơ bản": ["api"],
    "viết testcase": ["test case"],
    "thực hiện test case": ["test case"],
    "test case writing": ["test case"],
    "viết test plan": ["test plan"],
    "báo cáo lỗi (bug report)": ["bug tracking"],
    "báo cáo lỗi (bug reporting)": ["bug tracking"],
    "bug report": ["bug tracking"],
    "quản lý lỗi": ["bug tracking", "jira"],
    "kiểm thử phần mềm": ["software testing"],
    "kiểm tra chất lượng phần mềm": ["qa/qc", "software testing"],
    "quy trình kiểm thử phần mềm": ["software testing", "qa/qc"],
    "testing": ["software testing"],
    "uiux": ["ui/ux"],
    "ui/ux cho ứng dụng di động": ["ui/ux", "mobile ui"],
    "agile/scrum": ["agile", "scrum"],
    "jira/confluence": ["jira", "confluence"],
    "ai/ml/llm": ["ai", "machine learning", "llm"],
    "sử dụng công cụ ai/genai": ["genai", "llm"],
    "experience using generative ai tools": ["genai", "llm"],
    "development experience with ai coding agents": ["ai agent", "genai"],
    "ai coding tools": ["genai"],
    "xây dựng ai agent": ["ai agent", "llm"],
    "photoshop/ai": ["photoshop", "illustrator"],
    "adobe photoshop": ["photoshop"],
    "microsoft excel (cao cấp)": ["excel"],
    "kiểm thử tự động": ["automation testing"],
    "automation test": ["automation testing"],
    "manual test": ["manual testing"],
    "phân tích dữ liệu": ["data analysis"],
    "trực quan hóa dữ liệu": ["data visualization"],
    "học máy": ["machine learning"],
    "học sâu": ["deep learning"],
    "trí tuệ nhân tạo": ["ai"],
    "lập trình hướng đối tượng": ["oop"],
    "rest api": ["restful api"],
    "restful apis": ["restful api"],
    "micro-services": ["microservices"],
    "ci / cd": ["ci/cd"],
    "reactjs": ["react"],
    "react.js": ["react"],
    "vuejs": ["vue"],
    "vue.js": ["vue"],
    "angular.js": ["angular"],
    "postgres": ["postgresql"],
    "mongo": ["mongodb"],
    "k8s": ["kubernetes"],
    "tin học văn phòng": ["microsoft office", "excel", "word"],
}

GENERIC_NOISE_TOKENS = {
    "system", "software", "technology", "data", "process", "management",
    "development", "business", "support", "service", "services", "project",
    "application", "applications", "information", "industry", "company",
    "client", "clients", "team", "user", "users", "work", "experience",
    "knowledge", "skill", "skills", "ability", "solution", "solutions",
    "environment", "level", "quality", "standard", "standards", "program",
    "programs", "tool", "tools", "method", "methods", "practice", "practices",
    "activity", "activities", "issue", "issues", "need", "needs", "result",
    "results", "goal", "goals", "plan", "plans", "strategy", "strategies",
    "analysis", "design", "implementation", "testing", "maintenance",
    "operations", "operation", "production", "product", "products", "code",
    "coding", "web", "mobile", "network", "security", "database", "server",
    "cloud", "platform", "framework", "library", "interface", "module",
    "component", "feature", "function", "functionality", "performance",
    "document", "documentation", "report", "reporting", "file", "files",
    "record", "records", "form", "forms", "list", "table", "page", "site",
    "account", "accounts", "profile", "customer", "customers", "member",
    "partner", "vendor", "supplier", "department", "organization", "group",
    "office", "center", "unit", "role", "position", "job", "career", "field",
    "area", "domain", "sector", "market", "value", "cost", "price", "rate",
    "time", "schedule", "period", "date", "day", "week", "month", "year",
    "step", "stage", "phase", "part", "section", "item", "point", "case",
    "example", "type", "kind", "model", "version", "change", "update",
    "review", "check", "control", "test", "research", "study", "training",
    "learning", "education", "degree", "certificate", "certification",
    "language", "english", "vietnamese", "japanese", "chinese", "korean",
    "and", "or", "the", "for", "with", "from", "into", "that", "this",
    "của", "cho", "với", "trên", "trong", "được", "các", "những",
    "thành thạo", "cơ bản", "nâng cao", "trung bình", "khá", "tốt", "chuyên sâu",
    "beginner", "intermediate", "advanced", "fluent", "basic", "proficient",
}

ATS_SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "summary",
        re.compile(
            r"^(?:professional\s+summary|career\s+summary|executive\s+summary|summary|"
            r"career\s+objective|objective|profile|about\s+me|"
            r"mục\s+tiêu\s+nghề\s+nghiệp|tóm\s+tắt(?:\s+bản\s+thân|\s+chuyên\s+môn)?|giới\s+thiệu(?:\s+bản\s+thân)?)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "experience",
        re.compile(
            r"^(?:work\s+experience|professional\s+experience|employment\s+history|"
            r"career\s+history|relevant\s+experience|experience|"
            r"kinh\s+nghiệm\s+làm\s+việc|kinh\s+nghiệm\s+chuyên\s+môn|kinh\s+nghiệm|"
            r"quá\s+trình\s+công\s+tác)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "education",
        re.compile(
            r"^(?:education(?:\s+&\s+(?:qualifications|certifications))?|academic\s+background|qualifications|"
            r"học\s+vấn(?:\s+&\s+chứng\s+chỉ)?|trình\s+độ\s+học\s+vấn|quá\s+trình\s+học\s+tập)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "skills",
        re.compile(
            r"^(?:technical\s+skills|key\s+skills|core\s+competencies|core\s+skills|"
            r"hard\s+skills|soft\s+skills|skills(?:\s*&\s*(?:tools|projects|achievements))?|"
            r"tools\s+&\s+technologies|technologies|tech\s+stack|"
            r"kỹ\s+năng(?:\s+kỹ\s+thuật|\s+chuyên\s+môn|\s+mềm)?(?:\s*[,&]\s*(?:dự\s+án|thành\s+tích|công\s+nghệ|chứng\s+chỉ))*|"
            r"công\s+nghệ\s+sử\s+dụng|công\s+cụ\s+&\s+kỹ\s+năng)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "projects",
        re.compile(
            r"^(?:personal\s+projects|key\s+projects|featured\s+projects|projects|"
            r"dự\s+án\s+(?:cá\s+nhân|tham\s+gia|tiêu\s+biểu|nổi\s+bật)|dự\s+án)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "activities",
        re.compile(
            r"^(?:extracurricular\s+activities|activities(?:\s*&\s*organizations)?|research\s+experience(?:\s+&\s+activities)?|"
            r"volunteer(?:\s+experience)?|leadership|"
            r"kinh\s+nghiệm\s+nghiên\s+cứu(?:\s+&\s+hoạt\s+động(?:\s+học\s+thuật)?)?|"
            r"hoạt\s+động(?:\s+ngoại\s+khóa|\s+học\s+thuật|\s+xã\s+hội)?(?:\s*&\s*tổ\s+chức)?)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "certifications",
        re.compile(
            r"^(?:licenses\s+&\s+certifications|certifications|certificates|awards(?:\s+&\s+honors)?|"
            r"chứng\s+chỉ(?:\s+chuyên\s+môn|\s+chuyên\s+ngành|\s+nghề\s+nghiệp)?|"
            r"giải\s+thưởng(?:\s+&\s+chứng\s+chỉ)?)"
            r"\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
    (
        "languages",
        re.compile(
            r"^(?:foreign\s+languages|languages|ngoại\s+ngữ|ngôn\s+ngữ)\s*:?\s*$",
            re.IGNORECASE,
        ),
    ),
]

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}
