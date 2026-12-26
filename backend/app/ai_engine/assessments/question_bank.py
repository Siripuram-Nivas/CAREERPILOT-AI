"""Authored multiple-choice question bank for skill assessments.

Each skill has three questions (two beginner, one intermediate). Content is
original educational material written for fundamental concepts of the seeded
skills. ``correct_index`` and ``explanation`` are SERVER-SIDE ONLY: the API
strips them from question payloads until after submission.
"""

from typing import Dict, List


# Phase 4: index-aligned topic per question (q1, q2, q3) for coverage checks.
TOPICS: Dict[str, List[str]] = {
    "html": ["structure", "accessibility", "semantics"],
    "css": ["box-model", "selectors", "layout"],
    "javascript": ["variables", "types", "async"],
    "react": ["components", "state", "lists"],
    "nodejs": ["runtime", "http", "packages"],
    "mongodb": ["documents", "queries", "indexes"],
    "rest-api": ["methods", "status-codes", "resource-design"],
    "fullstack-projects": ["layering", "secrets", "end-to-end"],
    "statistics": ["descriptive", "robustness", "inference"],
    "python": ["collections", "sequences", "comprehensions"],
    "sql": ["grouping", "selection", "joins"],
    "data-cleaning": ["missing-data", "types", "missingness-strategy"],
    "data-visualization": ["chart-selection", "misleading-charts", "composition"],
    "data-analysis-projects": ["framing", "documentation", "validation"],
    "mathematics": ["calculus", "linear-algebra", "optimization"],
    "machine-learning-fundamentals": ["supervised-learning", "overfitting", "evaluation"],
    "model-evaluation": ["metrics", "cross-validation", "overfitting-diagnosis"],
    "ai-project-development": ["framing", "provenance", "baselines"],
}


def _q(skill: str, number: int, prompt: str, options: List[str], correct: int, difficulty: str, explanation: str) -> Dict:
    topics = TOPICS.get(skill, [])
    return {
        "question_id": f"{skill}-q{number}",
        "skill_id": skill,
        "topic": topics[number - 1] if number - 1 < len(topics) else "general",
        "prompt": prompt,
        "options": options,
        "correct_index": correct,
        "difficulty": difficulty,
        "explanation": explanation,
    }


_QUESTIONS: Dict[str, List[Dict]] = {}


def _add(skill: str, rows) -> None:
    _QUESTIONS[skill] = [
        _q(skill, i + 1, prompt, options, correct, difficulty, explanation)
        for i, (prompt, options, correct, difficulty, explanation) in enumerate(rows)
    ]


_add("html", [
    ("Which HTML element creates a hyperlink?",
     ["<link>", "<a>", "<href>", "<url>"], 1, "beginner",
     "The <a> (anchor) element defines a hyperlink."),
    ("Which attribute provides alternative text for an image?",
     ["alt", "title-only", "caption", "src"], 0, "beginner",
     "The alt attribute provides text for assistive technology and broken-image fallback."),
    ("Which element represents the main content of a page?",
     ["<main>", "<content>", "<body-main>", "<center>"], 0, "intermediate",
     "<main> marks the dominant content of the document for landmark navigation."),
])
_add("css", [
    ("Which CSS property controls space outside an element's border?",
     ["padding", "margin", "border-spacing", "gap"], 1, "beginner",
     "margin is the space outside the border; padding is inside."),
    ("Which selector targets an element with id 'header'?",
     [".header", "#header", "header", "*header"], 1, "beginner",
     "ID selectors use a hash prefix: #header."),
    ("Which display value creates a flexible one-dimensional layout?",
     ["block", "inline", "flex", "table"], 2, "intermediate",
     "display:flex enables flexbox layout along a single axis."),
])
_add("javascript", [
    ("Which keyword declares a block-scoped variable that cannot be reassigned?",
     ["var", "let", "const", "static"], 2, "beginner",
     "const declares a binding that cannot be reassigned."),
    ("What does typeof null return in JavaScript?",
     ["'null'", "'object'", "'undefined'", "'symbol'"], 1, "beginner",
     "A well-known historical quirk: typeof null is 'object'."),
    ("Which method waits for a promise and returns its resolved value?",
     ["await", "yield-value", "thenSync", "wait"], 0, "intermediate",
     "await pauses an async function until the promise settles."),
])
_add("react", [
    ("What does a React component return to describe its UI?",
     ["An HTML string", "JSX describing the element tree", "A CSS file", "A database record"], 1, "beginner",
     "Components return JSX which React renders to DOM elements."),
    ("Which hook stores local state that survives re-renders?",
     ["useEffect", "useState", "useFetch", "useRef-value-only"], 1, "beginner",
     "useState creates stateful values and a setter for the component."),
    ("What is the purpose of the keys prop in a list?",
     ["Styling items", "Helping React identify stable list items", "Sorting items", "Hiding items"], 1, "intermediate",
     "Stable keys let React reconcile list changes efficiently and correctly."),
])
_add("nodejs", [
    ("What is Node.js?",
     ["A browser", "A JavaScript runtime built on V8", "A CSS framework", "A database"], 1, "beginner",
     "Node.js runs JavaScript outside the browser using the V8 engine."),
    ("Which built-in module creates HTTP servers?",
     ["http", "server", "web", "net-server"], 0, "beginner",
     "The http module provides server creation and request handling."),
    ("Why is npm used with Node.js projects?",
     ["To compile CSS", "To manage packages and dependencies", "To host databases", "To render templates"], 1, "intermediate",
     "npm installs and manages third-party packages declared in package.json."),
])
_add("mongodb", [
    ("What is the primary data unit in MongoDB?",
     ["Table row", "Document", "Cell", "Column"], 1, "beginner",
     "MongoDB stores documents (BSON objects) in collections."),
    ("Which query matches documents where age is greater than 20?",
     ["{age: {gt: 20}}", "{age: {$gt: 20}}", "{age: > 20}", "{age: 'gt20'}"], 1, "beginner",
     "Comparison operators are written with a $ prefix, e.g. $gt."),
    ("What does an index primarily improve?",
     ["Insert speed only", "Query lookup speed for indexed fields", "Disk encryption", "Backup speed"], 1, "intermediate",
     "Indexes speed up reads on indexed fields at some write cost."),
])
_add("rest-api", [
    ("Which HTTP method is typically used to retrieve a resource?",
     ["POST", "GET", "DELETE", "PATCH"], 1, "beginner",
     "GET retrieves a resource without side effects."),
    ("What HTTP status means 'resource not found'?",
     ["200", "201", "404", "500"], 2, "beginner",
     "404 indicates the requested resource was not found."),
    ("Which practice makes an API resource-oriented?",
     ["Using verbs in every path", "Addressing resources with nouns and sub-resources", "Returning HTML", "Using only POST"], 1, "intermediate",
     "REST addresses resources (nouns) and uses HTTP verbs for operations."),
])
_add("fullstack-projects", [
    ("What typically separates frontend and backend responsibilities?",
     ["The database", "Client presentation vs server logic and data", "The operating system", "The browser version"], 1, "beginner",
     "The frontend renders UI; the backend handles logic, auth and data access."),
    ("Why should secrets stay on the server?",
     ["For faster rendering", "Because client code is visible to users", "To reduce bundle size", "For caching"], 1, "beginner",
     "Anything shipped to the browser is inspectable, so secrets must remain server-side."),
    ("What is an end-to-end flow in a full stack app?",
     ["UI rendering only", "UI request through API and database back to UI", "Deploying only", "Writing tests only"], 1, "intermediate",
     "A complete flow crosses frontend, API and database layers."),
])
_add("statistics", [
    ("What does the mean of [2, 4, 6] equal?",
     ["3", "4", "6", "12"], 1, "beginner",
     "Mean = (2+4+6)/3 = 4."),
    ("Which measure is most resistant to extreme outliers?",
     ["Mean", "Median", "Range", "Variance"], 1, "beginner",
     "The median is unaffected by extreme values unlike the mean."),
    ("A p-value below the significance level suggests:",
     ["The null hypothesis is certainly true", "Evidence against the null hypothesis", "A larger sample size", "No effect exists"], 1, "intermediate",
     "Small p-values indicate the observed pattern is unlikely under the null."),
])
_add("python", [
    ("Which syntax creates a list in Python?",
     ["(1, 2)", "[1, 2]", "{1, 2}", "<1, 2>"], 1, "beginner",
     "Square brackets create a list."),
    ("What does len('career') return?",
     ["5", "6", "7", "Error"], 1, "beginner",
     "'career' has six characters."),
    ("Which comprehension builds squares of even numbers?",
     ["[x*x for x in xs if x % 2 == 0]", "[x for x in xs if x*x]", "{x: x*x for xs}", "map(xs, square)"], 0, "intermediate",
     "List comprehensions filter with if and transform each item."),
])
_add("sql", [
    ("Which clause filters rows after grouping?",
     ["WHERE", "HAVING", "ORDER", "LIMIT"], 1, "beginner",
     "HAVING filters groups; WHERE filters rows before grouping."),
    ("What does SELECT * return?",
     ["Only the id column", "All columns", "Count of rows", "Distinct values"], 1, "beginner",
     "The * wildcard selects every column."),
    ("A JOIN combines rows based on:",
     ["Column names only", "A related-column condition", "Row numbers", "Table order"], 1, "intermediate",
     "Joins match rows using an ON condition over related columns."),
])
_add("data-cleaning", [
    ("What is a missing value?",
     ["A zero that is measured", "An absent/unknown measurement", "A duplicate row", "A text column"], 1, "beginner",
     "Missing values indicate data that was not recorded."),
    ("Why check data types during cleaning?",
     ["Only for display", "Numbers stored as text break calculations", "To speed up wifi", "For legal reasons only"], 1, "beginner",
     "Wrong types silently corrupt aggregations and arithmetic."),
    ("What is the first step before imputing missing values?",
     ["Deleting columns", "Understanding why values are missing", "Rounding values", "Sorting rows"], 1, "intermediate",
     "The missingness mechanism determines a safe handling strategy."),
])
_add("data-visualization", [
    ("Which chart best shows change over time?",
     ["Pie chart", "Line chart", "Bar chart of categories", "Scatter with no order"], 1, "beginner",
     "Line charts emphasize trends across an ordered time axis."),
    ("What makes a chart misleading?",
     ["A labeled axis", "A truncated axis that exaggerates differences", "A legend", "Gridlines"], 1, "beginner",
     "Truncated axes can exaggerate small differences visually."),
    ("When is a stacked bar appropriate?",
     ["Showing parts of a whole per category", "Showing exact values only", "Showing correlations", "Showing missing data"], 0, "intermediate",
     "Stacked bars compare compositions within categories."),
])
_add("data-analysis-projects", [
    ("What should an analysis begin with?",
     ["A chart", "A clear question and success criteria", "A dashboard tool", "More data at any cost"], 1, "beginner",
     "Framing the question guides data and method choices."),
    ("Why document assumptions in an analysis?",
     ["For decoration", "So conclusions can be audited and reproduced", "To lengthen reports", "To hide uncertainty"], 1, "beginner",
     "Transparent assumptions make findings checkable."),
    ("What strengthens an analytic conclusion?",
     ["A single chart", "Reproducible steps and sensitivity checks", "Bigger fonts", "Ignoring outliers silently"], 1, "intermediate",
     "Reproducibility and checks increase confidence in conclusions."),
])
_add("mathematics", [
    ("What is the derivative of x^2 with respect to x?",
     ["x", "2x", "x^2/2", "2"], 1, "beginner",
     "d/dx x^2 = 2x by the power rule."),
    ("What does a matrix-vector multiplication require?",
     ["Square matrices only", "Compatible dimensions (inner axes match)", "Equal vectors", "Determinants"], 1, "beginner",
     "Inner dimensions must match for the product to be defined."),
    ("Why does gradient descent subtract the gradient?",
     ["To increase the loss", "To move opposite the uphill direction", "To normalize data", "To shuffle samples"], 1, "intermediate",
     "Moving against the gradient decreases the loss function."),
])
_add("machine-learning-fundamentals", [
    ("What is supervised learning?",
     ["Learning from unlabeled data only", "Learning a mapping from labeled examples", "Rule programming", "Clustering only"], 1, "beginner",
     "Supervised learning trains on input-output pairs."),
    ("What does overfitting mean?",
     ["The model is too simple", "The model memorizes training noise and generalizes poorly", "The data is too large", "Training converged"], 1, "beginner",
     "Overfit models perform well on train but poorly on new data."),
    ("Why hold out a test set?",
     ["To train faster", "To estimate performance on unseen data", "To balance classes", "To store models"], 1, "intermediate",
     "Held-out evaluation approximates generalization to new examples."),
])
_add("model-evaluation", [
    ("Which metric suits imbalanced classification awareness?",
     ["Accuracy only", "Recall/precision trade-off (e.g. F1)", "Mean of inputs", "Training loss"], 1, "beginner",
     "Per-class precision/recall reveal errors accuracy can hide."),
    ("What does cross-validation estimate?",
     ["Training speed", "Generalization across data splits", "Model size", "Label noise"], 1, "beginner",
     "Repeated folds estimate out-of-sample performance."),
    ("High train but low validation accuracy indicates:",
     ["Underfitting", "Overfitting", "Perfect generalization", "Data leakage in test"], 1, "intermediate",
     "A large gap between train and validation performance signals overfitting."),
])
_add("ai-project-development", [
    ("What should be defined before building an ML project?",
     ["Only the algorithm", "Problem, data, metrics and constraints", "Only the UI", "Only deployment"], 1, "beginner",
     "Clear problem framing and evaluation criteria guide the whole project."),
    ("Why track data provenance in AI projects?",
     ["For reproducibility and auditability", "To increase model size", "To skip evaluation", "For styling"], 0, "beginner",
     "Knowing where data came from supports reproducibility and trust."),
    ("What is a baseline model for?",
     ["Final deployment always", "A simple reference to beat", "Replacing evaluation", "Data collection"], 1, "intermediate",
     "Baselines show whether complexity actually helps."),
])


def questions_for_skill(skill_id: str) -> List[Dict]:
    """Server-side records (includes answers) for one skill."""
    return [dict(q) for q in _QUESTIONS.get(skill_id, [])]


def public_questions(skill_id: str) -> List[Dict]:
    """Client-safe questions: no correct_index, no explanation."""
    return [
        {
            "question_id": q["question_id"],
            "skill_id": q["skill_id"],
            "topic": q.get("topic", "general"),
            "prompt": q["prompt"],
            "options": list(q["options"]),
            "difficulty": q["difficulty"],
        }
        for q in _QUESTIONS.get(skill_id, [])
    ]


def known_skills() -> List[str]:
    return sorted(_QUESTIONS.keys())
