export type ID = number;

export interface Skill {
  id?: ID;
  name: string;
  category?: string | null;
  proficiency?: string | null;
  years?: number | null;
  source?: string;
  verified?: boolean;
}

export interface Experience {
  id?: ID;
  title: string;
  company?: string | null;
  location?: string | null;
  employment_type?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  is_current?: boolean;
  description?: string | null;
  achievements?: string[];
  source?: string;
  verified?: boolean;
}

export interface Education {
  id?: ID;
  institution: string;
  degree?: string | null;
  field?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  grade?: string | null;
  description?: string | null;
  source?: string;
  verified?: boolean;
}

export interface Profile {
  id: ID;
  full_name?: string | null;
  headline?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  website?: string | null;
  summary?: string | null;
  years_experience?: number | null;
  experience_level?: string | null;
  target_roles?: string[];
  preferred_locations?: string[];
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  employment_preferences?: string[];
  relocation?: string | null;
  career_objective?: string | null;
  education?: Education[];
  experiences?: Experience[];
  projects?: any[];
  skills?: Skill[];
  certifications?: any[];
  unverified_items?: number;
}

export interface JobSkill {
  id: ID;
  skill_name: string;
  requirement: string;
  weight: number;
}

export interface Job {
  id: ID;
  title: string;
  company_name: string;
  company_id?: ID | null;
  location?: string | null;
  employment_type?: string | null;
  experience_level?: string | null;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  description: string;
  responsibilities?: string[];
  qualifications?: string[];
  skill_links?: JobSkill[];
  required_skills?: string[];
  preferred_skills?: string[];
  application_url?: string | null;
  source: string;
  source_posting_id?: string | null;
  status: string;
  date_discovered: string;
  closing_date?: string | null;
}

export interface JobMatch {
  id: ID;
  job_id: ID;
  profile_id?: ID | null;
  overall_score: number;
  skill_score: number;
  eligibility_score: number;
  suitability_score: number;
  confidence: number;
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  relevant_experience: string[];
  relevant_projects: string[];
  concerns: string[];
  recommendations: string[];
  explanation: string;
  scoring_version?: string;
  ai_model?: string | null;
  job?: Job;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface ResumeVersion {
  id: ID;
  resume_id: ID;
  version_number: number;
  content: string;
  format: string;
  status: string;
  source_job_id?: ID | null;
  changes_summary?: string | null;
  ai_generated: boolean;
  approved: boolean;
  created_at: string;
}

export interface Resume {
  id: ID;
  profile_id?: ID | null;
  title: string;
  original_filename?: string | null;
  file_type?: string | null;
  status: string;
  created_at: string;
  updated_at: string;
  version_count?: number;
  versions?: ResumeVersion[];
}

export interface ApplicationActivity {
  id: ID;
  activity_type: string;
  message: string;
  created_at: string;
}

export interface Application {
  id: ID;
  job_id?: ID | null;
  title: string;
  company_name: string;
  status: string;
  applied_at?: string | null;
  source_url?: string | null;
  recruiter_name?: string | null;
  recruiter_email?: string | null;
  notes?: string | null;
  rejection_reason?: string | null;
  archived: boolean;
  created_at: string;
  updated_at: string;
  activities?: ApplicationActivity[];
  interviews?: any[];
  followups?: any[];
}

export interface KanbanColumn {
  status: string;
  applications: Application[];
}

export interface KanbanResponse {
  columns: KanbanColumn[];
}

export interface Company {
  id: ID;
  name: string;
  website?: string | null;
  careers_url?: string | null;
  industry?: string | null;
  size?: string | null;
  overview?: string | null;
  technology_stack?: string[];
  verified_info?: Record<string, any>;
  inferred_info?: Record<string, any>;
  sources?: string[];
  application_notes?: string | null;
  open_jobs?: number;
  applications_count?: number;
}

export interface AnalyticsOverview {
  metrics: {
    total_jobs: number;
    matching_jobs: number;
    high_priority_jobs: number;
    applications_submitted: number;
    interviews_received: number;
    rejections: number;
    pending_applications: number;
    success_rate: number;
    upcoming_followups: number;
    skill_gaps: string[];
  };
  recent_activity: { type: string; message: string; created_at?: string | null }[];
  recommendations: { id: string; title: string; rationale: string; evidence: Record<string, any>; confidence: number; dismissed?: boolean }[];
}

export interface AIModel {
  name: string;
  size?: number | null;
  modified_at?: string | null;
  digest?: string | null;
  details?: Record<string, any>;
}

export interface AIStatus {
  provider: string;
  enabled: boolean;
  available: boolean;
  base_url: string;
  default_model: string;
  selected_model?: string | null;
  embedding_model?: string | null;
  models: AIModel[];
  selected_model_installed?: boolean | null;
  prompt_version?: string;
  cache_size?: number;
  error?: string | null;
}

export interface Plugin {
  id: string;
  name: string;
  version: string;
  plugin_type: string;
  capabilities: string[];
  enabled: boolean;
  health_status: string;
  last_error?: string | null;
  last_checked_at?: string | null;
}
