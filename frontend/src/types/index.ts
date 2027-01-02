export interface UserSummary {
  id: number;
  full_name: string;
  email: string;
  is_demo: boolean;
  role: "student" | "admin";
  email_verified: boolean;
  degree: string | null;
  department: string | null;
  college: string | null;
  current_year: number | null;
  cgpa: number | null;
  cgpa_scale: number;
  target_role: string | null;
}

export interface LlmStatus {
  configured: boolean;
  provider: string;
  mode: string;
  model: string | null;
  message: string;
  agents?: string[];
}

export interface MatchInfo {
  match_score: number;
  tfidf_similarity: number;
  skill_coverage_pct: number;
  matching_skills: string[];
  missing_skills: string[];
  explanation: string;
  score_source: string;
}

export interface EligibilityCheck {
  criterion: string;
  result: "pass" | "fail" | "warn" | "unknown";
  detail: string;
}

export interface EligibilityInfo {
  status: "eligible_likely" | "needs_attention" | "not_eligible" | "verify_official";
  summary: string;
  checks: EligibilityCheck[];
  disclaimer: string;
}

export interface OpportunityItem {
  id: number;
  external_id: string | null;
  category: "job" | "internship" | "hackathon" | "scholarship" | "research" | "fellowship";
  title: string;
  organization: string;
  summary: string;
  domain: string | null;
  mode: string;
  location: string;
  required_skills: string[];
  eligibility_text: string;
  min_cgpa: number | null;
  eligible_degrees: string[];
  eligible_years: number[];
  deadline: string | null;
  deadline_note: string | null;
  official_url: string;
  source_name: string;
  source_type: "live_api" | "curated_official" | "demo_sample";
  last_verified_at: string | null;
  is_expired: boolean;
  is_verified: boolean;
  tags: string[];
  detail: Record<string, any>;
  match: MatchInfo | null;
  eligibility: EligibilityInfo | null;
  is_saved: boolean;
  application_status: string | null;
}

export interface CareerScorePart {
  earned: number;
  max: number;
  detail: string;
}

export interface CareerScoreBreakdown {
  skill_coverage: CareerScorePart;
  tfidf_similarity: CareerScorePart;
  interest_alignment: CareerScorePart;
  degree_fit: CareerScorePart;
  target_role_bonus: CareerScorePart;
  per_skill_impact_pts: number;
  missing_potential_pts: number;
  score_label: string;
}

export interface CareerRecommendation {
  role_id: string;
  title: string;
  family: string;
  description: string;
  match_score: number;
  tfidf_similarity: number;
  skill_coverage_pct: number;
  required_skills: string[];
  matching_skills: string[];
  missing_skills: string[];
  why_recommended: string;
  score_breakdown?: CareerScoreBreakdown;
  score_label?: string;
  suggested_projects: string[];
  roadmap_preview: { skill_name: string; resource_title: string; resource_url: string }[];
  score_source: string;
}

export interface ReadinessInfo {
  overall_score: number;
  tier: string;
  target_role: string;
  score_type: string;
  score_disclaimer: string;
  breakdown: { dimension: string; earned: number; max: number; detail: string }[];
  actionable_tips: string[];
}

export interface RoadmapStep {
  id: number;
  phase_order: number;
  skill_name: string;
  priority: "high" | "medium" | "low";
  resource_title: string | null;
  resource_url: string | null;
  estimated_hours: number | null;
  completed: boolean;
}

export interface ChatMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  mode: string;
  agents_invoked: string[];
  links: { title: string; url: string; type: string }[];
  created_at: string | null;
}

export interface NotificationItem {
  id: number;
  category: string;
  title: string;
  body: string;
  action_url: string | null;
  severity: "info" | "warning" | "success";
  is_read: boolean;
  created_at: string | null;
}

export interface ProfileData {
  user_id: number;
  full_name: string;
  email: string;
  college: string | null;
  university: string | null;
  degree: string | null;
  department: string | null;
  current_year: number | null;
  graduation_year: number | null;
  cgpa: number | null;
  cgpa_scale: number;
  skills: string[];
  skill_items: { id: number; name: string; category: string; proficiency: string; status: string }[];
  programming_languages: string[];
  interests: string[];
  career_goals: string;
  achievements: string[];
  preferred_locations: string[];
  internship_preferences: string[];
  academic_progress_pct: number;
  courses_completed: number;
  hackathons_participated: number;
  target_role: string | null;
  preferred_modes: string[];
  preferred_domains: string[];
  bio: string;
  github_url: string;
  linkedin_url: string;
  portfolio_url: string;
  projects: {
    id: number;
    title: string;
    description: string;
    tech_stack: string[];
    status: string;
    repo_url: string | null;
    live_url: string | null;
  }[];
  certificates: {
    id: number;
    title: string;
    issuer: string;
    skills_covered: string[];
    issue_date: string | null;
  }[];
  application_count: number;
  completed_roadmap_count: number;
}
