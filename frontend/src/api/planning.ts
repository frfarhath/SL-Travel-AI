// frontend/src/api/planning.ts

import { apiRequest } from "./client";
import type { PlanRequest, TravelPlan } from "../types";

export function generateTravelPlan(tripId: string, data: PlanRequest) {
  return apiRequest<TravelPlan>(`/trips/${tripId}/plans`, {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function getTravelPlans(tripId: string) {
  return apiRequest<TravelPlan[]>(`/trips/${tripId}/plans`);
}

export function getTravelPlan(tripId: string, planId: string) {
  return apiRequest<TravelPlan>(`/trips/${tripId}/plans/${planId}`);
}