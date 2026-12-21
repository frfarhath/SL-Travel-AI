// frontend/src/api/profile.ts

import { apiRequest } from "./client";
import type { UserProfile } from "../types";

export function getProfile() {
  return apiRequest<UserProfile>("/users/me/profile");
}

export function updateProfile(data: Partial<UserProfile>) {
  return apiRequest<UserProfile>("/users/me/profile", {
    method: "PATCH",
    body: JSON.stringify(data),
  });
}