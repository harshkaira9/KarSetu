import { z } from "zod";

import { api } from "@/lib/api/client";

/** User as returned by the API (snake_case mirrors the backend UserResponse schema). */
export const userSchema = z.object({
  id: z.string(),
  email: z.string(),
  full_name: z.string().nullable(),
  role: z.string(),
  mfa_enabled: z.boolean(),
});
export type User = z.infer<typeof userSchema>;

const loginResponseSchema = z.object({
  mfa_required: z.boolean(),
  user: userSchema.nullable(),
});
export type LoginResponse = z.infer<typeof loginResponseSchema>;

export interface RegisterInput {
  email: string;
  password: string;
  fullName?: string;
}

export interface LoginInput {
  email: string;
  password: string;
  totpCode?: string;
}

export async function register(input: RegisterInput): Promise<User> {
  const data = await api.post<unknown>("/auth/register", {
    email: input.email,
    password: input.password,
    full_name: input.fullName ?? null,
  });
  return userSchema.parse(data);
}

export async function login(input: LoginInput): Promise<LoginResponse> {
  const data = await api.post<unknown>("/auth/login", {
    email: input.email,
    password: input.password,
    totp_code: input.totpCode ?? null,
  });
  return loginResponseSchema.parse(data);
}

export async function fetchCurrentUser(signal?: AbortSignal): Promise<User> {
  const data = await api.get<unknown>("/auth/me", signal);
  return userSchema.parse(data);
}

export async function logout(): Promise<void> {
  await api.post<unknown>("/auth/logout");
}
