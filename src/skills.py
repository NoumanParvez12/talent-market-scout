from collections import Counter

ALIASES = {
    "postgres": "postgresql",
    "postgre sql": "postgresql",
    "ms excel": "excel",
    "microsoft excel": "excel",
    "advanced excel": "excel",
    "powerbi": "power bi",
    "microsoft power bi": "power bi",
    "py": "python",
    "python3": "python",
    "mssql": "sql server",
    "ms sql": "sql server",
    "microsoft sql server": "sql server",
    "js": "javascript",
    "nodejs": "node.js",
    "node": "node.js",
    "ml": "machine learning",
    "gcp": "google cloud",
    "google cloud platform": "google cloud",
    "amazon web services": "aws",
}

DISPLAY = {
    "power bi": "Power BI",
    "postgresql": "PostgreSQL",
    "sql server": "SQL Server",
    "node.js": "Node.js",
    "mysql": "MySQL",
    "nosql": "NoSQL",
    "google cloud": "Google Cloud",
    "pl/sql": "PL/SQL",
    "pyspark": "PySpark",
    "dax": "DAX",
    "sas": "SAS", 
    "power query": "Power Query",
    "devops": "DevOps", "typescript": "TypeScript",     "javascript": "JavaScript", "ci/cd": "CI/CD",
    "aws": "AWS"
}


def normalize_skill(name):
    skill = " ".join(name.strip().lower().split())
    if skill in ALIASES:
        return ALIASES[skill]
    return skill


def display_name(skill):
    if skill in DISPLAY:
        return DISPLAY[skill]
    if len(skill) <= 3:
        return skill.upper()
    return skill.title()


def count_skills(skills_per_posting):
    counts = Counter()
    for skills in skills_per_posting:
        seen = set()
        for name in skills:
            cleaned = normalize_skill(name)
            if cleaned != "":
                seen.add(cleaned)
        for cleaned in sorted(seen):
            counts[cleaned] += 1  # once per posting
    return counts