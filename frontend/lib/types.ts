export type Language = "ar" | "en";
export type AnswerMode = "short" | "detailed" | "star";
export type Difficulty = "junior" | "mid" | "senior";
export type QuestionType = "technical" | "behavioral";

export type Category =
  | "linux"
  | "aws"
  | "docker"
  | "kubernetes"
  | "terraform"
  | "cicd"
  | "git"
  | "monitoring"
  | "devsecops"
  | "sre"
  | "soft_skills"
  | "behavioral";

export interface InterviewAnswer {
  category: Category;
  subcategory: string | null;
  type: QuestionType;
  language: Language;
  difficulty: Difficulty;
  requires_star: boolean;
  answer: string;
  key_points: string[];
  follow_up_questions: string[];
  common_mistakes: string[];
  strong_interview_point: string | null;
}

export interface EvaluationResult {
  score: number;
  technical_correctness: number;
  completeness: number;
  communication: number;
  key_points_covered: string[];
  missing_points: string[];
  strengths: string[];
  improvements: string[];
  better_answer: string;
}

export interface ApiErrorBody {
  detail: string | { msg: string; loc?: (string | number)[] }[];
}
