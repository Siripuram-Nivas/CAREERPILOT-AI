"""Educational demonstration seed data for CareerPilot AI.

All records here are synthetic educational content clearly labeled with
``is_demonstration_data=True`` and ``data_source=DATA_SOURCE``. No student
accounts/profiles are seeded, so demonstration data never mixes with real
user records. No external course URLs are invented.
"""

from typing import Any, Dict, List

SEED_VERSION = "phase2-2026.1"
DATA_SOURCE = "CareerPilot AI educational demonstration seed"

PROFICIENCY_DESCRIPTIONS: Dict[str, str] = {
    "beginner": "Explain core concepts and complete guided exercises.",
    "intermediate": "Apply the skill independently to small, well-defined projects.",
    "advanced": "Design, debug, and explain complex work involving the skill.",
}


def _levels() -> Dict[str, str]:
    return dict(PROFICIENCY_DESCRIPTIONS)


# ---------------------------------------------------------------------------
# Skills (18 unique skill definitions across the three pathways)
# ---------------------------------------------------------------------------

_SKILL_ROWS: List[Dict[str, Any]] = [
    # Full Stack Developer pathway
    {
        "skill_id": "html",
        "name": "HTML",
        "category": "Frontend",
        "description": "Semantic document structure, forms, accessibility basics and page metadata.",
        "prerequisite_skills": [],
        "related_skills": ["css"],
        "difficulty_weight": 2,
    },
    {
        "skill_id": "css",
        "name": "CSS",
        "category": "Frontend",
        "description": "Styling, layout systems (flexbox/grid), responsive design and visual hierarchy.",
        "prerequisite_skills": ["html"],
        "related_skills": ["javascript"],
        "difficulty_weight": 3,
    },
    {
        "skill_id": "javascript",
        "name": "JavaScript",
        "category": "Frontend",
        "description": "Core language features, DOM interaction, asynchronous programming and modules.",
        "prerequisite_skills": ["html"],
        "related_skills": ["react", "nodejs"],
        "difficulty_weight": 8,
    },
    {
        "skill_id": "react",
        "name": "React",
        "category": "Frontend",
        "description": "Component-based user interfaces, props/state, hooks and client-side routing.",
        "prerequisite_skills": ["html", "css", "javascript"],
        "related_skills": ["javascript"],
        "difficulty_weight": 7,
    },
    {
        "skill_id": "nodejs",
        "name": "Node.js",
        "category": "Backend",
        "description": "Server-side JavaScript runtime, modules, HTTP servers and package management.",
        "prerequisite_skills": ["javascript"],
        "related_skills": ["rest-api", "mongodb"],
        "difficulty_weight": 7,
    },
    {
        "skill_id": "mongodb",
        "name": "MongoDB",
        "category": "Database",
        "description": "Document data modeling, CRUD operations, indexing and aggregation basics.",
        "prerequisite_skills": [],
        "related_skills": ["nodejs", "rest-api"],
        "difficulty_weight": 6,
    },
    {
        "skill_id": "rest-api",
        "name": "REST API Development",
        "category": "Backend",
        "description": "Designing resource-oriented HTTP APIs, validation, authentication and error handling.",
        "prerequisite_skills": ["javascript"],
        "related_skills": ["nodejs", "mongodb"],
        "difficulty_weight": 7,
    },
    {
        "skill_id": "fullstack-projects",
        "name": "Full Stack Projects",
        "category": "Project Practice",
        "description": "Integrating frontend, backend and database layers into complete deployed applications.",
        "prerequisite_skills": [
            "html", "css", "javascript", "react", "nodejs", "mongodb", "rest-api",
        ],
        "related_skills": [],
        "difficulty_weight": 8,
    },
    # Data Analyst pathway
    {
        "skill_id": "statistics",
        "name": "Statistics",
        "category": "Mathematics",
        "description": "Descriptive statistics, distributions, sampling and hypothesis testing.",
        "prerequisite_skills": [],
        "related_skills": ["python", "data-visualization", "mathematics"],
        "difficulty_weight": 8,
    },
    {
        "skill_id": "python",
        "name": "Python",
        "category": "Programming",
        "description": "Python fundamentals and using libraries for data manipulation and automation.",
        "prerequisite_skills": [],
        "related_skills": ["statistics", "sql"],
        "difficulty_weight": 8,
    },
    {
        "skill_id": "sql",
        "name": "SQL",
        "category": "Database",
        "description": "Relational queries, joins, aggregation and window functions for analysis.",
        "prerequisite_skills": [],
        "related_skills": ["data-cleaning"],
        "difficulty_weight": 8,
    },
    {
        "skill_id": "data-cleaning",
        "name": "Data Cleaning",
        "category": "Data Analysis",
        "description": "Profiling, cleaning, transforming and validating raw datasets for analysis.",
        "prerequisite_skills": ["python", "sql"],
        "related_skills": ["statistics", "data-visualization"],
        "difficulty_weight": 7,
    },
    {
        "skill_id": "data-visualization",
        "name": "Data Visualization",
        "category": "Data Analysis",
        "description": "Choosing and building clear charts and dashboards that communicate findings.",
        "prerequisite_skills": ["statistics", "data-cleaning"],
        "related_skills": ["data-analysis-projects"],
        "difficulty_weight": 6,
    },
    {
        "skill_id": "data-analysis-projects",
        "name": "Analytical Projects",
        "category": "Project Practice",
        "description": "End-to-end analytical case studies: question, data, analysis and communication.",
        "prerequisite_skills": [
            "statistics", "python", "sql", "data-cleaning", "data-visualization",
        ],
        "related_skills": [],
        "difficulty_weight": 8,
    },
    # AI/ML Engineer pathway
    {
        "skill_id": "mathematics",
        "name": "Mathematics",
        "category": "Mathematics",
        "description": "Linear algebra, calculus and probability foundations used in machine learning.",
        "prerequisite_skills": [],
        "related_skills": ["statistics", "machine-learning-fundamentals"],
        "difficulty_weight": 8,
    },
    {
        "skill_id": "machine-learning-fundamentals",
        "name": "Machine Learning Fundamentals",
        "category": "AI/ML",
        "description": "Supervised and unsupervised learning concepts, model training and generalization.",
        "prerequisite_skills": ["python", "mathematics", "statistics"],
        "related_skills": ["model-evaluation", "ai-project-development"],
        "difficulty_weight": 9,
    },
    {
        "skill_id": "model-evaluation",
        "name": "Model Evaluation",
        "category": "AI/ML",
        "description": "Train/validation/test splits, metrics, baselines, overfitting and error analysis.",
        "prerequisite_skills": ["machine-learning-fundamentals", "statistics"],
        "related_skills": [],
        "difficulty_weight": 7,
    },
    {
        "skill_id": "ai-project-development",
        "name": "AI Project Development",
        "category": "Project Practice",
        "description": "Building, evaluating and documenting end-to-end AI/ML projects.",
        "prerequisite_skills": [
            "python", "machine-learning-fundamentals", "model-evaluation",
        ],
        "related_skills": [],
        "difficulty_weight": 8,
    },
]


def skill_documents() -> List[Dict[str, Any]]:
    """Return fresh skill seed documents (timestamps are added by the seed run)."""
    docs: List[Dict[str, Any]] = []
    for row in _SKILL_ROWS:
        docs.append(
            {
                **row,
                "proficiency_levels": _levels(),
                "is_active": True,
                "is_demonstration_data": True,
                "data_source": DATA_SOURCE,
                "seed_version": SEED_VERSION,
            }
        )
    return docs


_SKILL_INDEX: Dict[str, Dict[str, Any]] = {s["skill_id"]: s for s in _SKILL_ROWS}


def _requirement(skill_id: str, required_proficiency: str, weight: int) -> Dict[str, Any]:
    skill = _SKILL_INDEX[skill_id]
    return {
        "skill_id": skill_id,
        "name": skill["name"],
        "required_proficiency": required_proficiency,
        "weight": weight,
        "prerequisites": list(skill["prerequisite_skills"]),
    }


def _task(
    task_id: str,
    skill_id: str,
    title: str,
    description: str,
    estimated_hours: int,
    prerequisite_task_ids: List[str],
    order: int,
) -> Dict[str, Any]:
    return {
        "task_id": task_id,
        "skill_id": skill_id,
        "title": title,
        "description": description,
        "estimated_hours": estimated_hours,
        "prerequisites": prerequisite_task_ids,
        "order": order,
    }


_CAREER_ROWS: List[Dict[str, Any]] = [
    {
        "career_id": "full-stack-developer",
        "title": "Full Stack Developer",
        "description": (
            "Educational demonstration pathway for building web applications end to end: "
            "accessible interfaces with HTML/CSS/JavaScript and React, backend services "
            "with Node.js, REST APIs, and MongoDB persistence."
        ),
        "required_skills": [
            _requirement("html", "beginner", 4),
            _requirement("css", "beginner", 4),
            _requirement("javascript", "intermediate", 9),
            _requirement("react", "intermediate", 8),
            _requirement("nodejs", "intermediate", 8),
            _requirement("mongodb", "intermediate", 7),
            _requirement("rest-api", "intermediate", 6),
            _requirement("fullstack-projects", "intermediate", 4),
        ],
        "preferred_skills": [],
        "learning_prerequisites": [],
        "learning_tasks": [
            _task(
                "fs-01-html", "html", "Semantic HTML foundations",
                "Build accessible multi-page layouts using semantic elements, forms and proper document structure.",
                8, [], 1,
            ),
            _task(
                "fs-02-css", "css", "Responsive CSS layouts",
                "Style the HTML pages with flexbox and grid, then make them responsive across screen sizes.",
                10, ["fs-01-html"], 2,
            ),
            _task(
                "fs-03-javascript", "javascript", "JavaScript essentials",
                "Practice language fundamentals, DOM events, fetch requests and promises in small browser exercises.",
                24, ["fs-01-html"], 3,
            ),
            _task(
                "fs-04-react", "react", "React component applications",
                "Build a component-based interface with hooks, state management and form handling.",
                20, ["fs-02-css", "fs-03-javascript"], 4,
            ),
            _task(
                "fs-05-nodejs", "nodejs", "Node.js backend services",
                "Create an HTTP service with routing, configuration, validation and structured error handling.",
                18, ["fs-03-javascript"], 5,
            ),
            _task(
                "fs-06-mongodb", "mongodb", "MongoDB data modeling",
                "Model documents, perform CRUD operations, create indexes and write basic aggregation queries.",
                12, [], 6,
            ),
            _task(
                "fs-07-rest-api", "rest-api", "REST API design",
                "Design and implement resource endpoints with validation, authentication and consistent errors.",
                12, ["fs-05-nodejs", "fs-06-mongodb"], 7,
            ),
            _task(
                "fs-08-capstone", "fullstack-projects", "Full stack capstone project",
                "Connect the React frontend, Node.js API and MongoDB database in one complete application.",
                30, ["fs-04-react", "fs-07-rest-api"], 8,
            ),
        ],
        "suggested_projects": [
            "Personal portfolio site with a contact form",
            "Task manager application with user accounts",
            "Study-group planner with a React frontend and Node.js/MongoDB API",
        ],
    },
    {
        "career_id": "data-analyst",
        "title": "Data Analyst",
        "description": (
            "Educational demonstration pathway for turning raw data into decisions using "
            "statistics, Python, SQL, data cleaning, visualization and end-to-end analytical projects."
        ),
        "required_skills": [
            _requirement("statistics", "intermediate", 9),
            _requirement("python", "intermediate", 9),
            _requirement("sql", "intermediate", 9),
            _requirement("data-cleaning", "intermediate", 8),
            _requirement("data-visualization", "intermediate", 7),
            _requirement("data-analysis-projects", "intermediate", 4),
        ],
        "preferred_skills": [],
        "learning_prerequisites": [],
        "learning_tasks": [
            _task(
                "da-01-statistics", "statistics", "Statistics for analysts",
                "Summarize datasets, interpret distributions and apply hypothesis testing to real questions.",
                20, [], 1,
            ),
            _task(
                "da-02-python", "python", "Python for data analysis",
                "Use Python to load, transform, summarize and reshape tabular datasets.",
                24, [], 2,
            ),
            _task(
                "da-03-sql", "sql", "SQL querying",
                "Write SELECT queries with joins, grouping, subqueries and window functions.",
                18, [], 3,
            ),
            _task(
                "da-04-cleaning", "data-cleaning", "Data cleaning workflow",
                "Profile a messy dataset, handle missing values and outliers, and document every transformation.",
                14, ["da-02-python", "da-03-sql"], 4,
            ),
            _task(
                "da-05-visualization", "data-visualization", "Data visualization and storytelling",
                "Choose appropriate chart types and build a dashboard that communicates key findings honestly.",
                12, ["da-01-statistics", "da-04-cleaning"], 5,
            ),
            _task(
                "da-06-capstone", "data-analysis-projects", "Analytical capstone project",
                "Complete an end-to-end analysis with a clear question, cleaned data, visualizations and recommendations.",
                30, ["da-01-statistics", "da-04-cleaning", "da-05-visualization"], 6,
            ),
        ],
        "suggested_projects": [
            "Analyze a public education dataset and present three actionable findings",
            "Build a sales dashboard from a cleaned transactions dataset",
            "Run an A/B test analysis and communicate the business conclusion",
        ],
    },
    {
        "career_id": "ai-ml-engineer",
        "title": "AI/ML Engineer",
        "description": (
            "Educational demonstration pathway covering Python, mathematics, statistics, "
            "machine learning fundamentals, model evaluation and applied AI project development."
        ),
        "required_skills": [
            _requirement("python", "intermediate", 9),
            _requirement("mathematics", "intermediate", 9),
            _requirement("statistics", "intermediate", 8),
            _requirement("machine-learning-fundamentals", "advanced", 10),
            _requirement("model-evaluation", "advanced", 8),
            _requirement("ai-project-development", "intermediate", 6),
        ],
        "preferred_skills": [],
        "learning_prerequisites": [],
        "learning_tasks": [
            _task(
                "ml-01-python", "python", "Python for machine learning",
                "Practice Python data structures, functions and array/vector operations used in ML workflows.",
                20, [], 1,
            ),
            _task(
                "ml-02-mathematics", "mathematics", "Mathematics foundations for ML",
                "Review linear algebra, derivatives and probability concepts that explain how models learn.",
                24, [], 2,
            ),
            _task(
                "ml-03-statistics", "statistics", "Statistics for machine learning",
                "Study distributions, estimation and uncertainty to reason about model behavior.",
                16, [], 3,
            ),
            _task(
                "ml-04-ml-fundamentals", "machine-learning-fundamentals", "Machine learning fundamentals",
                "Train and compare baseline supervised and unsupervised models on small datasets.",
                28, ["ml-01-python", "ml-02-mathematics", "ml-03-statistics"], 4,
            ),
            _task(
                "ml-05-evaluation", "model-evaluation", "Model evaluation and error analysis",
                "Evaluate models with appropriate metrics and splits, then diagnose overfitting and failure cases.",
                16, ["ml-03-statistics", "ml-04-ml-fundamentals"], 5,
            ),
            _task(
                "ml-06-capstone", "ai-project-development", "Applied AI capstone project",
                "Build, evaluate and document an end-to-end ML project with an honest discussion of limitations.",
                32, ["ml-01-python", "ml-04-ml-fundamentals", "ml-05-evaluation"], 6,
            ),
        ],
        "suggested_projects": [
            "Train and evaluate a classifier on a small tabular dataset",
            "Compare a baseline and improved model with a documented error analysis",
            "Build a simple recommendation prototype and evaluate its ranking quality",
        ],
    },
]


def career_documents() -> List[Dict[str, Any]]:
    """Return fresh career seed documents (timestamps are added by the seed run)."""
    docs: List[Dict[str, Any]] = []
    for row in _CAREER_ROWS:
        required = row["required_skills"]
        doc = {
            **row,
            "skill_proficiency_expectations": {
                req["skill_id"]: req["required_proficiency"] for req in required
            },
            "recommended_resources": [],
            "assessment_requirements": [],
            "estimated_total_hours": sum(
                task["estimated_hours"] for task in row["learning_tasks"]
            ),
            "is_active": True,
            "is_demonstration_data": True,
            "data_source": DATA_SOURCE,
            "seed_version": SEED_VERSION,
        }
        docs.append(doc)
    return docs
