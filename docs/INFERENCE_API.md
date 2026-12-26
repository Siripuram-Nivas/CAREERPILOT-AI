# Module V — Inference API

`POST /api/v1/ai-lab/inference` wraps the existing
`app/ai_engine/reasoning/inference_engine.InferenceEngine` (forward chaining
over the 3 career-guidance rules) — no duplicate engine was created.

## Request

```json
{ "facts": ["student_knows_html", "student_knows_css", "student_knows_javascript"] }
```

`facts` must be a list of strings (`422` otherwise). Known fact vocabulary:
`student_knows_{html,css,javascript,python,sql,statistics}`, `prerequisite_not_met`.

## Response (200)

```json
{
  "input_facts": [...],
  "applicable_rules": {"rule1": {"premises": [...], "conclusion": "...", "description": "..."}, ...},
  "activated_rules": ["rule1"],
  "rule_details": {...},
  "derived_facts": ["suggest_react_readiness"],
  "conclusions": ["suggest_react_readiness"],
  "all_facts": [...],
  "explanation": "Rule 'rule1': Since ..., inferred: suggest_react_readiness. ...",
  "no_match": false
}
```

Rules: html+css+javascript → `suggest_react_readiness`;
python+sql+statistics → `suggest_data_analyst`;
`prerequisite_not_met` → `identify_missing_prerequisite`.
No activated rules → `no_match: true`, empty conclusions (verified in tests).
Frontend AI Lab Module V posts facts and renders activated rules/conclusions/explanation.
