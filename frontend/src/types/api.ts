/** Types mirroring the actual FastAPI contracts (see docs/PHASE_5_FRONTEND_ASSESSMENT.md). */

export interface ApiErrorBody {
  code: string;
  message: string;
  details?: Array<{ field?: string; message?: string; type?: string }>;
}

export interface UserOut {
  id: string;
  email: string;
  full_name: string;
  is_active: boolean;
  created_at?: string | null;
}

export interface AuthTokenData {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: UserOut;
  profile_created?: boolean;
}

export interface ProjectItem {
  title: string;
  description?: string;
  technologies?: string[];
  link?: string | null;
}

export interface Profile {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  college: string;
  academic_branch: string;
  current_year: number | null;
  education_level: string;
  programming_languages: string[];
  technical_skills: string[];
  skill_proficiency: Record<string, string>;
  tools_and_frameworks: string[];
  projects: ProjectItem[];
  certifications: string[];
  interests: string[];
  target_career: string | null;
  preferred_learning_path: string | null;
  career_preferences: string[];
  available_hours_per_week: number;
  learning_preferences: string | null;
  completed_courses: string[];
  assessment_ids: string[];
  learning_goals: string[];
  current_roadmap_id?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
  [key: string]: unknown;
}

export interface ProfileCompletion {
  completion_percentage: number;
  completed_fields: string[];
  missing_fields: string[];
  total_fields: number;
  is_complete: boolean;
}

export interface MeData {
  user: UserOut;
  profile: Profile | null;
}

export interface CareerSummary {
  career_id: string;
  title: string;
  description: string;
  is_active: boolean;
  is_demonstration_data: boolean;
  required_skill_count: number;
}

export interface CareerRequirement {
  skill_id: string;
  name: string;
  required_proficiency: string;
  weight: number;
  prerequisites: string[];
}

export interface CareerDetail extends CareerSummary {
  required_skills: CareerRequirement[];
  skill_proficiency_expectations: Record<string, string>;
  preferred_skills: string[];
  learning_prerequisites: string[];
  learning_tasks: Array<{
    task_id: string;
    skill_id?: string | null;
    title: string;
    description: string;
    estimated_hours?: number | null;
    prerequisites: string[];
    order?: number | null;
  }>;
  recommended_resources: Array<Record<string, unknown>>;
  suggested_projects: string[];
  assessment_requirements: string[];
}

export interface SkillSummary {
  skill_id: string;
  name: string;
  category: string;
  description: string;
  proficiency_levels: Record<string, string>;
  prerequisite_skills: string[];
  difficulty_weight: number;
  is_demonstration_data: boolean;
}

export interface ScoreBreakdownComponent {
  score: number;
  weight_used: number;
  matched?: boolean;
  matched_skill_ids?: string[];
  matched_details?: Array<{
    evidence_entry: string;
    normalized_skill: string;
    matching_rule: string;
    exactness: string;
  }>;
}

export interface Recommendation {
  career_id: string;
  career_title: string;
  compatibility_score: number;
  match_score: number;
  skill_score: number;
  score_breakdown: Record<string, ScoreBreakdownComponent>;
  weights?: Record<string, number>;
  matched_skills: string[];
  met_skills: string[];
  partial_skills: string[];
  missing_skills: string[];
  top_priority_gaps: string[];
  explanation: string;
  explanation_factors: string[];
  is_demonstration_data?: boolean;
}

export interface RecommendationData {
  analysis_id: string;
  recommendations: Recommendation[];
  explanation: string;
  algorithm_version: string;
  generated_at: string;
}

export interface SkillGap {
  skill_id: string;
  name: string;
  current_proficiency: string;
  required_proficiency: string;
  gap: string;
  gap_levels: number;
  severity: string;
  priority: string;
  priority_score: number;
  weight: number;
  downstream_count: number;
  is_met: boolean;
  prerequisite_dependencies: string[];
  prerequisite_status: Record<string, string>;
  learning_task_id: string | null;
  recommended_learning_task: string;
}

export interface RoadmapTask {
  task_id: string;
  skill_id?: string | null;
  title: string;
  description: string;
  required_skills: string[];
  estimated_duration: number;
  estimated_hours?: number;
  estimated_weeks?: number | null;
  prerequisite_task_ids: string[];
  satisfied_prerequisite_task_ids?: string[];
  phase_number?: number;
  can_start_immediately?: boolean;
  completion_status: string;
  task_kind?: string;
  learning_objectives?: string[];
  practical_assignment?: string;
  mini_project?: string | null;
  major_project?: string | null;
  completion_criteria?: string[];
  current_proficiency?: string;
  required_proficiency?: string;
  priority?: number;
  recommended_resources?: Array<Record<string, unknown>>;
  [key: string]: unknown;
}

export interface Roadmap {
  roadmap_id: string;
  roadmap_name: string;
  target_career: string;
  career_title: string;
  career_id: string;
  tasks: RoadmapTask[];
  phases: Array<{
    phase_number: number;
    title: string;
    task_ids: string[];
    skill_ids: string[];
    estimated_hours: number;
    depends_on_phase_numbers: number[];
    can_run_in_parallel: boolean;
  }>;
  milestones: Array<{
    milestone_id: string;
    phase_number: number;
    title: string;
    task_ids: string[];
    skill_ids: string[];
    criteria: string[];
  }>;
  already_mastered_tasks: Array<Record<string, unknown>>;
  total_estimated_hours: number;
  available_hours_per_week: number;
  completion_percentage: number;
  weighted_completion_percentage: number;
  completed_tasks: number;
  in_progress_tasks: number;
  pending_tasks: number;
  total_tasks: number;
  next_task_ids: string[];
  resume_task_ids: string[];
  schedule?: Schedule | null;
  generated_at?: string;
  [key: string]: unknown;
}

export interface Schedule {
  available_hours_per_week: number;
  weeks: Array<{
    week_number: number;
    week_start_date: string;
    task_ids: string[];
    allocated_hours: number;
    capacity_hours: number;
    remaining_capacity_hours: number;
    tasks?: Array<{ task_id: string; estimated_hours: number; exceeds_weekly_capacity: boolean }>;
  }>;
  total_weeks: number;
  estimated_finish_week_start: string | null;
  remaining_workload_hours: number;
  pending_workload_hours: number;
  unscheduled_tasks: Array<{ task_id: string; reason: string }>;
  is_estimate_only: boolean;
  note?: string;
}

export interface AssessmentQuestion {
  question_id: string;
  skill_id: string;
  topic: string;
  prompt: string;
  options: string[];
  difficulty: string;
}

export interface AssessmentSubmitResult {
  assessment_id: string;
  skill_id: string;
  score: number;
  max_score: number;
  percentage: number;
  result: string;
  passed: boolean;
  suggested_proficiency: string | null;
  observed_score: { score: number; max_score: number; percentage: number; result: string };
  estimated_mastery: { ratio: number; suggested_proficiency: string | null; basis: string; confidence: string };
  confirmed_proficiency: string;
  current_proficiency: string;
  profile_updated: boolean;
  answers: Array<{
    question_id: string;
    selected_index: number;
    is_correct: boolean;
    explanation?: string;
  }>;
  recommendation: string;
  next_steps: string[];
  career_recommendations: Array<{
    career_id: string;
    career_title: string;
    required_proficiency: string;
    current_proficiency: string;
    suggested_learning_task: string | null;
    note: string;
  }>;
  recorded_at: string;
}

export interface AssessmentRecord {
  id?: string;
  assessment_id: string;
  assessment_type?: string;
  skill_id?: string | null;
  score?: number | null;
  max_score?: number | null;
  percentage?: number | null;
  result?: string | null;
  suggested_proficiency?: string | null;
  taken_at?: string | null;
  [key: string]: unknown;
}

/** Analytics payloads are intentionally loose index-signature objects whose
 * fields are documented in docs/ANALYTICS_API.md; pages read known keys. */
export type AnalyticsData = Record<string, unknown>;
