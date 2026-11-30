/** Shapes returned by the ProofLab REST API. */

export type AlgorithmSummary = {
  slug: string
  title: string
  category: string
  short_description: string
  difficulty: string
}

export type AlgorithmDetail = AlgorithmSummary & {
  description: string
  input_data: string
  output_data: string
  preconditions: string
  postconditions: string
  invariant_description: string | null
  pseudocode: string
  default_proof: string
  proof_template: string
}

export type User = {
  id: number
  email: string
  display_name: string
  role: string
  created_at: string
}

export type ProofStatus =
  | 'proved'
  | 'not_proved'
  | 'timeout'
  | 'engine_unavailable'
  | 'request_error'

export type ProofResult = {
  status: ProofStatus
  duration_ms: number
  diagnostic: string
  engine_available: boolean
  run_id: number | null
}

export type AutoProofResult = ProofResult & {
  proof_code: string | null
  tried_candidates: number
}

export type AttemptSummary = {
  id: number
  title: string
  algorithm_slug: string
  algorithm_title: string
  created_at: string
  updated_at: string
  last_status: ProofStatus | null
}

export type AttemptDetail = AttemptSummary & {
  proof_code: string
}

export type Run = {
  id: number
  algorithm_slug: string
  attempt_id: number | null
  mode: string
  status: ProofStatus
  duration_ms: number
  diagnostic: string
  proof_code: string
  created_at: string
}
