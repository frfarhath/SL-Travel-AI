// frontend/src/api/trips.ts

import { apiRequest } from "./client";
import type { Trip, TripCreate, TripUpdate } from "../types";

export function getTrips() {
  return apiRequest<Trip[]>("/trips");
}

export function getTrip(id: string) {
  return apiRequest<Trip>(`/trips/${id}`);
}

export function createTrip(data: TripCreate) {
  return apiRequest<Trip>("/trips", {
    method: "POST",
    body: JSON.stringify(data),
  });
}

export function updateTrip(id: string, data: TripUpdate) {
  return apiRequest<Trip>(`/trips/${id}`, {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}

export function deleteTrip(id: string) {
  return apiRequest<void>(`/trips/${id}`, {
    method: "DELETE",
  });
}