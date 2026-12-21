// frontend/src/types/index.ts

export interface User {
  id: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface UserProfile {
  full_name: string | null;
  phone: string | null;
  home_city: string | null;
  travel_style: string | null;
  preferred_currency: string | null;
}

export interface Trip {
  id: string;
  title: string;
  destination: string;
  start_date: string | null;
  end_date: string | null;
  budget_usd: number | null;
  travelers: number;
  status: string;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface TripCreate {
  title: string;
  destination: string;
  start_date?: string | null;
  end_date?: string | null;
  budget_usd?: number | null;
  travelers: number;
  notes?: string | null;
}

export interface TripUpdate {
  title?: string;
  destination?: string;
  start_date?: string | null;
  end_date?: string | null;
  budget_usd?: number | null;
  travelers?: number;
  status?: string;
  notes?: string | null;
}

export interface PlanRequest {
  interests: string[];
  travel_style?: string;
  pace: "relaxed" | "moderate" | "packed";
  accommodation_preference?: string;
  transport_preference?: string;
  dietary_requirements: string[];
  accessibility_requirements?: string;
  special_requests?: string;
  duration_days?: number;
}

export interface TravelPlan {
  id: string;
  trip_id: string;
  status: string;
  request_data: Record<string, unknown> | null;
  destination_research: Record<string, any> | null;
  budget_analysis: Record<string, any> | null;
  itinerary: Record<string, any> | null;
  validation: Record<string, any> | null;
  final_plan: Record<string, any> | null;
  model_name: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}