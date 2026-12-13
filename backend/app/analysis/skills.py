"""Skill name canonicalisation.

The LLM is asked for canonical names, but models are inconsistent ("Postgres",
"PostgreSQL", "postgre sql"). Every skill string goes through ``canonical_skill`` so
counts merge correctly. Unknown skills are kept, keyed by a normalised form, and shown
with their most common spelling.

The lexicon doubles as a keyword matcher (``extract_skills_from_text``) used only when
LLM extraction fails for a batch, so the brief still has skills, at lower confidence.
"""

from __future__ import annotations

import re
from collections import Counter

# canonical name -> aliases (the canonical name itself is always an alias)
SKILL_ALIASES: dict[str, list[str]] = {
    # data & analytics
    "SQL": ["sql", "structured query language", "t-sql", "tsql", "pl/sql", "plsql"],
    "Python": ["python", "python3", "py"],
    "R": ["r", "r programming", "r language"],
    "Excel": ["excel", "ms excel", "microsoft excel", "advanced excel", "spreadsheets"],
    "Power BI": ["power bi", "powerbi", "microsoft power bi"],
    "Tableau": ["tableau"],
    "Looker": ["looker", "looker studio", "google data studio", "data studio"],
    "Statistics": ["statistics", "statistical analysis", "statistical modelling", "statistical modeling"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning", "dl"],
    "Data Visualization": ["data visualization", "data visualisation", "dashboarding", "dashboards"],
    "ETL": ["etl", "elt", "data pipelines", "data pipeline"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Spark": ["spark", "apache spark", "pyspark"],
    "Hadoop": ["hadoop"],
    "Airflow": ["airflow", "apache airflow"],
    "dbt": ["dbt", "data build tool"],
    "Snowflake": ["snowflake"],
    "BigQuery": ["bigquery", "big query", "google bigquery"],
    "Redshift": ["redshift", "amazon redshift"],
    "Databricks": ["databricks"],
    "Kafka": ["kafka", "apache kafka"],
    "SAS": ["sas"],
    "SPSS": ["spss"],
    "Google Analytics": ["google analytics", "ga4"],
    # databases
    "PostgreSQL": ["postgresql", "postgres", "postgre sql", "postgre", "psql"],
    "MySQL": ["mysql", "my sql"],
    "SQL Server": ["sql server", "mssql", "ms sql", "microsoft sql server"],
    "Oracle": ["oracle", "oracle db", "oracle database"],
    "MongoDB": ["mongodb", "mongo", "mongo db"],
    "Redis": ["redis"],
    "Elasticsearch": ["elasticsearch", "elastic search", "elk"],
    "DynamoDB": ["dynamodb", "dynamo db"],
    # languages & frameworks
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "ecmascript", "es6"],
    "TypeScript": ["typescript", "ts"],
    "C#": ["c#", "csharp", "c sharp"],
    "C++": ["c++", "cpp"],
    "C": ["c", "c language", "c programming"],
    "Go": ["go", "golang"],
    "Rust": ["rust"],
    "Ruby": ["ruby"],
    "Ruby on Rails": ["ruby on rails", "rails", "ror"],
    "PHP": ["php"],
    "Kotlin": ["kotlin"],
    "Swift": ["swift"],
    "Scala": ["scala"],
    ".NET": [".net", "dotnet", "dot net", "asp.net", ".net core", "asp.net core"],
    "React": ["react", "react.js", "reactjs", "react js"],
    "Angular": ["angular", "angularjs", "angular.js"],
    "Vue.js": ["vue", "vue.js", "vuejs"],
    "Node.js": ["node", "node.js", "nodejs", "node js"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi", "fast api"],
    "Spring": ["spring", "spring boot", "springboot"],
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "GraphQL": ["graphql"],
    "REST APIs": ["rest", "rest api", "rest apis", "restful", "restful apis", "restful api"],
    "Microservices": ["microservices", "micro services", "microservice architecture"],
    # cloud & devops
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "GCP": ["gcp", "google cloud", "google cloud platform"],
    "Docker": ["docker", "containers", "containerization", "containerisation"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Terraform": ["terraform"],
    "CI/CD": ["ci/cd", "cicd", "ci cd", "continuous integration", "continuous delivery", "continuous deployment"],
    "Jenkins": ["jenkins"],
    "Git": ["git", "github", "gitlab", "version control", "bitbucket"],
    "Linux": ["linux", "unix"],
    "Agile": ["agile", "scrum", "kanban", "agile methodologies"],
    "Jira": ["jira"],
    # engineering (civil / mechanical / electrical)
    "AutoCAD": ["autocad", "auto cad", "autodesk autocad"],
    "Civil 3D": ["civil 3d", "civil3d", "autocad civil 3d"],
    "Revit": ["revit", "autodesk revit"],
    "SolidWorks": ["solidworks", "solid works"],
    "CATIA": ["catia"],
    "ANSYS": ["ansys"],
    "MATLAB": ["matlab"],
    "CAD": ["cad", "computer aided design", "computer-aided design"],
    "FEA": ["fea", "finite element analysis"],
    "GD&T": ["gd&t", "gdt", "geometric dimensioning and tolerancing"],
    "PLC Programming": ["plc", "plc programming", "plcs"],
    "BIM": ["bim", "building information modeling", "building information modelling"],
    "PE License": ["pe", "pe license", "professional engineer", "p.e.", "pe licence"],
    "EIT": ["eit", "engineer in training", "e.i.t."],
    "Project Management": ["project management", "pm"],
    "PMP": ["pmp", "project management professional"],
    "Six Sigma": ["six sigma", "lean six sigma", "6 sigma"],
    "Lean Manufacturing": ["lean manufacturing", "lean"],
    # business
    "Salesforce": ["salesforce", "sfdc"],
    "SAP": ["sap"],
    "CRM": ["crm", "customer relationship management"],
    "Stakeholder Management": ["stakeholder management", "stakeholder engagement"],
    "Communication": ["communication", "communication skills", "written communication", "verbal communication"],
    "Problem Solving": ["problem solving", "problem-solving"],
    "Financial Modeling": ["financial modeling", "financial modelling"],
    "Business Analysis": ["business analysis"],
    "Requirements Gathering": ["requirements gathering", "requirement gathering", "requirements analysis"],
}

_ALIAS_INDEX: dict[str, str] = {}


def _key(s: str) -> str:
    """Normalise for matching: lowercase, drop everything but letters, digits, + and #."""
    return re.sub(r"[^a-z0-9+#]", "", s.lower())


for _canon, _aliases in SKILL_ALIASES.items():
    for _a in [_canon, *_aliases]:
        _ALIAS_INDEX.setdefault(_key(_a), _canon)

_NOISE_SUFFIX = re.compile(r"\s+(skills?|experience|knowledge|proficiency|expertise)$", re.I)


def canonical_skill(raw: str) -> tuple[str, str]:
    """Return (merge_key, display_name) for a raw skill string."""
    s = _NOISE_SUFFIX.sub("", (raw or "").strip().strip(".,;:"))
    k = _key(s)
    if k in _ALIAS_INDEX:
        canon = _ALIAS_INDEX[k]
        return _key(canon), canon
    return k, s


def merge_skill_counts(per_posting_skills: list[list[str]]) -> list[tuple[str, int]]:
    """Count each skill once per posting, merging spelling variants. Returns [(name, count)] desc."""
    counts: Counter[str] = Counter()
    spellings: dict[str, Counter[str]] = {}
    for skills in per_posting_skills:
        seen: set[str] = set()
        for raw in skills:
            k, display = canonical_skill(raw)
            if not k or len(k) > 40 or k in seen:
                continue
            seen.add(k)
            counts[k] += 1
            spellings.setdefault(k, Counter())[display] += 1
    return [(spellings[k].most_common(1)[0][0], c) for k, c in counts.most_common()]


# Short/ambiguous aliases we never keyword-match in free text (too many false positives).
_UNSAFE_FOR_TEXT = {"r", "c", "go", "pm", "pe", "ts", "py", "ml", "dl", "lean", "rest", "node", "spring",
                    "swift", "rust", "containers", "communication", "oracle", "sap", "spark"}


def extract_skills_from_text(text: str) -> list[str]:
    """Keyword fallback when the LLM is unavailable: lexicon matches on word boundaries."""
    low = f" {text.lower()} "
    found: list[str] = []
    for canon, aliases in SKILL_ALIASES.items():
        for a in {canon.lower(), *aliases}:
            if a in _UNSAFE_FOR_TEXT or len(a) < 2:
                continue
            if re.search(rf"(?<![a-z0-9]){re.escape(a)}(?![a-z0-9])", low):
                found.append(canon)
                break
    return found
