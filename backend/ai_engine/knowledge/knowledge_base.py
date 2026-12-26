"""Module VI — Knowledge Representation and Reasoning.

Creates a structured career knowledge base and implements reasoning over it.

Represents:
- Career roles with required skills, prerequisites, and learning tasks
- Skill definitions with proficiency levels and categories
- Learning tasks with estimated durations and prerequisites
- Relationships between skills, careers, and tasks
- Rules for inference and recommendation

Reasoning engine returns traceable evidence rather than unexplained recommendations.
"""

from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, field
import logging

from app.database.connection import get_db

logger = logging.getLogger(__name__)


@dataclass
class SkillInfo:
    """Information about a skill."""
    skill_id: str
    name: str
    category: str
    description: str
    proficiency_levels: Dict[str, str] = field(default_factory=dict)
    prerequisites: List[str] = field(default_factory=list)
    related_skills: List[str] = field(default_factory=list)
    difficulty_weight: float = 1.0


@dataclass
class CareerInfo:
    """Information about a career role."""
    career_id: str
    title: str
    description: str
    required_skills: List[SkillInfo] = field(default_factory=list)
    preferred_skills: List[str] = field(default_factory=list)
    skill_proficiency_expectations: Dict[str, str] = field(default_factory=dict)
    learning_prerequisites: List[str] = field(default_factory=list)
    recommended_resources: List[Dict[str, str]] = field(default_factory=list)
    suggested_projects: List[str] = field(default_factory=list)
    assessment_requirements: List[str] = field(default_factory=list)


@dataclass
class TaskInfo:
    """Information about a learning task."""
    task_id: str
    title: str
    description: str
    required_skills: List[str] = field(default_factory=list)
    estimated_duration: int = 30  # minutes
    prerequisite_task_ids: List[str] = field(default_factory=list)
    priority: int = 1
    completion_status: str = "not_started"
    recommended_resources: List[Dict[str, str]] = field(default_factory=list)


class CareerKnowledgeBase:
    """Structured career knowledge base with reasoning capabilities.
    
    Represents career roles, required skills, prerequisites, learning tasks,
    relationships, and rules in a structured format that supports traceable
    reasoning and evidence-based recommendations.
    """
    
    def __init__(self, db=None):
        """Initialize the knowledge base.
        
        Args:
            db: MongoDB database connection (optional, for live queries)
        """
        self.db = db
        self.skills: Dict[str, SkillInfo] = {}
        self.careers: Dict[str, CareerInfo] = {}
        self.tasks: Dict[str, TaskInfo] = {}
        self._initialized = False
    
    def initialize(self) -> None:
        """Initialize the knowledge base from database and seed data."""
        if self._initialized:
            return
        
        # Load from MongoDB
        self._load_from_mongodb()
        
        # Enrich with structured data
        self._enrich_structured_data()
        
        self._initialized = True
        logger.info("Knowledge base initialized with %d skills, %d careers, %d tasks",
                   len(self.skills), len(self.careers), len(self.tasks))
    
    def _load_from_mongodb(self) -> None:
        """Load career and skill data from MongoDB collections."""
        if not self.db:
            return
        
        # Load skills
        try:
            skills_cursor = self.db.skills.find()
            for skill_doc in skills_cursor:
                skill_id = skill_doc.get("skill_id", "")
                skill = SkillInfo(
                    skill_id=skill_id,
                    name=skill_doc.get("name", skill_id),
                    category=skill_doc.get("category", "General"),
                    description=skill_doc.get("description", ""),
                    proficiency_levels=skill_doc.get("proficiency_levels", {}),
                    prerequisites=skill_doc.get("prerequisite_skills", []),
                    related_skills=skill_doc.get("related_skills", []),
                    difficulty_weight=skill_doc.get("difficulty_weight", 1.0),
                )
                self.skills[skill_id] = skill
        except Exception as e:
            logger.warning("Could not load skills from MongoDB: %s", e)
        
        # Load careers
        try:
            careers_cursor = self.db.careers.find()
            for career_doc in careers_cursor:
                career_id = career_doc.get("career_id", "")
                
                # Convert raw skill data to SkillInfo objects
                required_skills = []
                for rs in career_doc.get("required_skills", []):
                    sid = rs.get("skill_id", "") if isinstance(rs, dict) else ""
                    required_skills.append(SkillInfo(
                        skill_id=sid,
                        name=rs.get("name", sid),
                        category="Required",
                        description=f"Required for {career_id}",
                        difficulty_weight=rs.get("weight", 1.0),
                    ))
                
                career = CareerInfo(
                    career_id=career_id,
                    title=career_doc.get("title", career_id),
                    description=career_doc.get("description", ""),
                    required_skills=required_skills,
                    preferred_skills=career_doc.get("preferred_skills", []),
                    skill_proficiency_expectations=career_doc.get("skill_proficiency_expectations", {}),
                    learning_prerequisites=career_doc.get("learning_prerequisites", []),
                    recommended_resources=career_doc.get("recommended_resources", []),
                    suggested_projects=career_doc.get("suggested_projects", []),
                    assessment_requirements=career_doc.get("assessment_requirements", []),
                )
                self.careers[career_id] = career
        except Exception as e:
            logger.warning("Could not load careers from MongoDB: %s", e)
    
    def _enrich_structured_data(self) -> None:
        """Enrich knowledge base with structured rule definitions and relationships."""
        
        # Define prerequisite relationships between skills
        # These represent "must learn before" relationships
        prerequisite_chain = {
            "html": ["css"],  # HTML before advanced CSS
            "css": ["javascript"],  # CSS before JavaScript framework
            "python": ["data-structures"],  # Python before DS
            "javascript": ["react", "nodejs"],  # JS before frameworks
            "statistics": ["data-visualization"],  # Stats before viz
            "sql": ["data-analysis"],  # SQL before data analysis
        }
        
        # Add prerequisite relationships to skills
        for skill_id, prereqs in prerequisite_chain.items():
            if skill_id in self.skills:
                for prereq in prereqs:
                    if prereq not in self.skills[skill_id].prerequisites:
                        self.skills[skill_id].prerequisites.append(prereq)
                        # Add reverse relationship: prereq is related to skill
                        if skill_id not in self.skills[prereq].related_skills:
                            self.skills[prereq].related_skills.append(skill_id)
        
        # Define career rules for reasoning
        self._define_career_rules()
        
        # Define learning task templates
        self._define_task_templates()
    
    def _define_career_rules(self) -> None:
        """Define IF-THEN rules for career-matching reasoning."""
        # These rules can be used by the inference engine
        # stored as metadata for traceability
        if not hasattr(self, '_career_rules'):
            self._career_rules = []
        
        # Rule: If student knows core web tech, suggest Frontend roles
        self._career_rules.append({
            "name": "web_tech_to_frontend",
            "premises": ["student_knows_html", "student_knows_css", "student_knows_javascript"],
            "conclusion": "suggest_frontend_role",
            "confidence": 0.8,
        })
        
        # Rule: If student knows Python + SQL + stats, suggest Data Analyst
        self._career_rules.append({
            "name": "python_sql_stats_to_da",
            "premises": ["student_knows_python", "student_knows_sql", "student_knows_statistics"],
            "conclusion": "suggest_data_analyst",
            "confidence": 0.85,
        })
        
        # Rule: If student knows Python + ML + math, suggest AI/ML Engineer
        self._career_rules.append({
            "name": "python_ml_math_to_ml_engineer",
            "premises": ["student_knows_python", "student_knows_mathematics", "student_knows_statistics"],
            "conclusion": "suggest_ai_ml_engineer",
            "confidence": 0.82,
        })
    
    def _define_task_templates(self) -> None:
        """Define learning task templates for each career."""
        if not hasattr(self, '_task_templates'):
            self._task_templates = {}
        
        # Full Stack Developer tasks
        self._task_templates["full-stack-developer"] = [
            TaskInfo(
                task_id="js-fundamentals",
                title="JavaScript Fundamentals",
                description="Master JavaScript basics: variables, types, functions, DOM manipulation, ES6+ features",
                required_skills=["javascript"],
                estimated_duration=40,
                priority=1,
            ),
            TaskInfo(
                task_id="react-basics",
                title="React Basics",
                description="Learn React components, state, props, hooks, and component lifecycle",
                required_skills=["react", "javascript"],
                estimated_duration=30,
                priority=2,
                prerequisite_task_ids=["js-fundamentals"],
            ),
            TaskInfo(
                task_id="node-basics",
                title="Node.js Basics",
                description="Server-side JavaScript with Node.js: npm, modules, Express setup",
                required_skills=["nodejs", "javascript"],
                estimated_duration=25,
                priority=3,
                prerequisite_task_ids=["js-fundamentals"],
            ),
        ]
        
        # Data Analyst tasks
        self._task_templates["data-analyst"] = [
            TaskInfo(
                task_id="stats-fundamentals",
                title="Statistics Fundamentals",
                description="Descriptive and inferential statistics: mean, median, mode, standard deviation",
                required_skills=["statistics"],
                estimated_duration=30,
                priority=1,
            ),
            TaskInfo(
                task_id="python-fundamentals",
                title="Python Fundamentals",
                description="Python programming: data types, control flow, functions, pandas, numpy",
                required_skills=["python", "statistics"],
                estimated_duration=35,
                priority=2,
                prerequisite_task_ids=["stats-fundamentals"],
            ),
        ]
        
        # AI/ML Engineer tasks
        self._task_templates["ai-ml-engineer"] = [
            TaskInfo(
                task_id="math-fundamentals",
                title="Mathematics Fundamentals",
                description="Linear algebra and calculus basics: matrices, vectors, derivatives, gradients",
                required_skills=["mathematics"],
                estimated_duration=40,
                priority=1,
            ),
            TaskInfo(
                task_id="python-fundamentals-ml",
                title="Python for ML",
                description="Python programming for machine learning: scikit-learn, numpy, pandas",
                required_skills=["python", "mathematics"],
                estimated_duration=35,
                priority=2,
                prerequisite_task_ids=["math-fundamentals"],
            ),
        ]
    
    def get_career(self, career_id: str) -> Optional[CareerInfo]:
        """Get career information by ID."""
        return self.careers.get(career_id)
    
    def get_skill(self, skill_id: str) -> Optional[SkillInfo]:
        """Get skill information by ID."""
        return self.skills.get(skill_id)
    
    def get_tasks_for_career(self, career_id: str) -> List[TaskInfo]:
        """Get learning tasks for a career."""
        return self._task_templates.get(career_id, [])
    
    def query(
        self,
        query_type: str,
        target_career: str = None,
        **kwargs,
    ) -> Dict[str, Any]:
        """Query the knowledge base.
        
        Args:
            query_type: Type of query (e.g., "career_match", "skill_prerequisites", etc.)
            target_career: Optional target career ID
            **kwargs: Additional query parameters
        
        Returns:
            Dictionary with query results and traceable evidence
        """
        self.initialize()
        
        if query_type == "career_match":
            return self._query_career_match(target_career)
        elif query_type == "skill_prerequisites":
            return self._query_skill_prerequisites(target_career, **kwargs)
        elif query_type == "task_sequence":
            return self._query_task_sequence(target_career, **kwargs)
        elif query_type == "career_info":
            return self._query_career_info(target_career)
        else:
            return {
                "success": False,
                "error": f"Unknown query type: {query_type}",
                "evidence": [],
            }
    
    def _query_career_match(self, target_career: str = None) -> Dict[str, Any]:
        """Query for career matching analysis."""
        if not target_career:
            target_career = "full-stack-developer"
        
        career = self.get_career(target_career)
        if not career:
            return {
                "error": f"Career '{target_career}' not found in knowledge base",
                "evidence": [],
            }
        
        # Build evidence for the match
        evidence = {
            "career_title": career.title,
            "career_description": career.description,
            "required_skills": [
                {"skill_id": s.skill_id, "name": s.name, "category": s.category}
                for s in career.required_skills
            ],
            "skill_expectations": career.skill_proficiency_expectations,
            "learning_prerequisites": career.learning_prerequisites,
            "suggested_projects": career.suggested_projects,
            "assessment_requirements": career.assessment_requirements,
        }
        
        return {
            "career_id": target_career,
            "career_match_analysis": evidence,
            "traceable_evidence": {
                "source": "career_knowledge_base",
                "query": f"career_match:{target_career}",
                "retrieved_from": "mongodb_careers_collection",
                "version": "1.0",
            }
        }
    
    def _query_skill_prerequisites(self, skill_id: str, **kwargs) -> Dict[str, Any]:
        """Query for skill prerequisite information."""
        skill = self.get_skill(skill_id)
        if not skill:
            return {
                "error": f"Skill '{skill_id}' not found in knowledge base",
                "evidence": [],
            }
        
        evidence = {
            "skill_id": skill.skill_id,
            "skill_name": skill.name,
            "skill_category": skill.category,
            "description": skill.description,
            "prerequisites": skill.prerequisites,
            "related_skills": skill.related_skills,
            "difficulty_weight": skill.difficulty_weight,
        }
        
        return {
            "skill_id": skill_id,
            "skill_prerequisite_analysis": evidence,
            "traceable_evidence": {
                "source": "skill_knowledge_base",
                "query": f"skill_prerequisites:{skill_id}",
                "retrieved_from": "mongodb_skills_collection",
                "version": "1.0",
            }
        }
    
    def _query_task_sequence(self, career_id: str, **kwargs) -> Dict[str, Any]:
        """Query for learning task sequence."""
        tasks = self.get_tasks_for_career(career_id)
        
        # Sort by priority
        sorted_tasks = sorted(tasks, key=lambda t: t.priority)
        
        # Build sequence with dependency info
        task_sequence = []
        for i, task in enumerate(sorted_tasks):
            deps = []
            for t in sorted_tasks[:i]:
                if task.task_id in t.prerequisite_task_ids:
                    deps.append(t.task_id)
            
            task_sequence.append({
                "task_id": task.task_id,
                "title": task.title,
                "description": task.description,
                "priority": task.priority,
                "estimated_duration": task.estimated_duration,
                "prerequisite_task_ids": task.prerequisite_task_ids,
                "can_start_now": len(deps) == 0,
                "dependency_count": len(task.prerequisite_task_ids),
            })
        
        return {
            "career_id": career_id,
            "task_sequence": task_sequence,
            "total_tasks": len(task_sequence),
            "traceable_evidence": {
                "source": "task_knowledge_base",
                "query": f"task_sequence:{career_id}",
                "retrieved_from": "structured_task_templates",
                "version": "1.0",
            }
        }
    
    def _query_career_info(self, career_id: str) -> Dict[str, Any]:
        """Query for career information."""
        career = self.get_career(career_id)
        if not career:
            return {
                "error": f"Career '{career_id}' not found",
                "evidence": [],
            }
        
        return {
            "career_id": career_id,
            "career_info": {
                "title": career.title,
                "description": career.description,
                "required_skills": [
                    {"skill_id": s.skill_id, "name": s.name}
                    for s in career.required_skills
                ],
                "preferred_skills": career.preferred_skills,
                "learning_prerequisites": career.learning_prerequisites,
                "assessment_requirements": career.assessment_requirements,
            },
            "traceable_evidence": {
                "source": "career_knowledge_base",
                "query": f"career_info:{career_id}",
                "retrieved_from": "mongodb_careers_collection",
                "version": "1.0",
            }
        }


# Global knowledge base instance
_knowledge_base_instance: CareerKnowledgeBase = None


def get_knowledge_base(db=None) -> CareerKnowledgeBase:
    """Get the global knowledge base instance.
    
    Args:
        db: MongoDB database connection
    
    Returns:
        CareerKnowledgeBase instance
    """
    global _knowledge_base_instance
    if _knowledge_base_instance is None:
        _knowledge_base_instance = CareerKnowledgeBase(db=db)
        _knowledge_base_instance.initialize()
    return _knowledge_base_instance