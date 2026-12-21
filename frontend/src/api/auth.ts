// frontend/src/api/auth.ts

import { apiRequest } from "./client";
import type { TokenResponse, User } from "../types";

export async function login(email: string, password: string) {
  const form = new URLSearchParams();
  form.set("username", email);
  form.set("password", password);

  return apiRequest<TokenResponse>("/auth/login", {
    method: "POST",
    body: form,
  });
}

export function register(email: string, password: string) {
  return apiRequest<User>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function getCurrentUser() {
  return apiRequest<User>("/auth/me");
}