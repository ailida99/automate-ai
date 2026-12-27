export interface ApiResponse<T> {
  code: number
  message: string
  data: T
  timestamp: number
}

export interface User {
  id: number
  username: string
  email: string
  is_active: boolean
  is_superuser: boolean
  created_at: string
}

export interface LoginResult {
  access_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface UserProfile {
  id?: number
  user_id?: number
  budget_min: string | number | null
  budget_max: string | number | null
  preferred_brand_ids: number[]
  energy_types: string[]
  car_types: string[]
  usage_scenes: string[]
  space_preference: string | null
  economy_preference: string | null
  comfort_preference: string | null
  power_preference: string | null
  extra_preferences: Record<string, unknown>
  notes: string | null
  created_at?: string
  updated_at?: string
}

export interface Brand {
  id: number
  name: string
  english_name?: string | null
  country?: string | null
  logo_url?: string | null
  description?: string | null
  status: string
  is_demo: boolean
}

export interface CarListItem {
  id: number
  brand_id: number
  brand_name: string
  series_id: number
  series_name: string
  name: string
  model_year: number
  price_min: string | number
  price_max: string | number
  energy_type: string
  car_type: string
  seats: number | null
  range_km: number | null
  fuel_consumption: string | number | null
  electric_consumption: string | number | null
  power_kw: string | number | null
  drive_type: string | null
  smart_driving_level: string | null
  is_demo: boolean
  images?: CarImage[]
}

export interface CarSpecification {
  id: number
  car_model_id: number
  battery_capacity_kwh: string | number | null
  fast_charge_minutes: number | null
  engine: string | null
  transmission: string | null
  front_suspension: string | null
  rear_suspension: string | null
  seat_material: string | null
  screen_size: string | null
  adas_level: string | null
  airbags: number | null
  extra_specs: Record<string, unknown>
}

export interface CarImage {
  id: number
  url: string
  image_type: string
  sort_order: number
  is_primary: boolean
}

export interface CarDetail extends CarListItem {
  description: string | null
  torque_nm: number | null
  length_mm: number | null
  width_mm: number | null
  height_mm: number | null
  wheelbase_mm: number | null
  specification: CarSpecification | null
  images: CarImage[]
}

export interface CarListResult {
  items: CarListItem[]
  total: number
  page: number
  page_size: number
}

export interface RecommendationItem {
  rank: number
  car: CarDetail
  total_score: string | number
  budget_score: string | number
  energy_score: string | number
  space_score: string | number
  economy_score: string | number
  preference_score: string | number
  reasons: string[]
}

export interface RecommendationResult {
  id: number
  created_at: string
  algorithm_version: string
  request: Record<string, unknown>
  weights: Record<string, number>
  result_count: number
  items: RecommendationItem[]
}

export interface KnowledgeHit {
  document_id?: number
  chunk_index?: number
  title: string
  source: string
  content: string
  score: number
}

export interface ChatSession {
  id: number
  session_id: string
  title: string
  message_count?: number
  last_message?: string | null
  created_at: string
  updated_at?: string
}

export interface ChatMessage {
  id?: number | string
  role: 'user' | 'assistant'
  content: string
  created_at?: string
  metadata?: Record<string, unknown>
  pending?: boolean
  meta?: ChatResponse
}

export interface ChatResponse {
  session_id: string
  intent: string
  answer: string
  citations: KnowledgeHit[]
  recommendations: RecommendationResult | null
  comparison: { cars: CarDetail[] } | null
  tool_results: Record<string, unknown>
  need_followup: boolean
  error: string | null
}

export interface ChatHistory {
  session_id: string
  messages: Array<{
    id: number
    role: 'user' | 'assistant'
    content: string
    metadata: Record<string, unknown>
    created_at: string
  }>
}


