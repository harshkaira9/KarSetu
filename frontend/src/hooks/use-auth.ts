import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
  type UseQueryResult,
} from "@tanstack/react-query";

import {
  fetchCurrentUser,
  login as loginRequest,
  logout as logoutRequest,
  type LoginInput,
  type LoginResponse,
  type User,
} from "@/lib/api/auth";
import { ApiError } from "@/lib/api/client";

export const currentUserQueryKey = ["auth", "me"] as const;

/**
 * Resolve the signed-in user from the session cookie. A 401 is the expected "not signed in"
 * state — it resolves to `null` (not a thrown error), so route guards can branch cleanly.
 */
export function useCurrentUser(): UseQueryResult<User | null> {
  return useQuery<User | null>({
    queryKey: currentUserQueryKey,
    queryFn: async ({ signal }) => {
      try {
        return await fetchCurrentUser(signal);
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          return null;
        }
        throw err;
      }
    },
  });
}

export function useLogin(): UseMutationResult<LoginResponse, Error, LoginInput> {
  const queryClient = useQueryClient();
  return useMutation<LoginResponse, Error, LoginInput>({
    mutationFn: (input) => loginRequest(input),
    onSuccess: (result) => {
      if (result.user) {
        queryClient.setQueryData(currentUserQueryKey, result.user);
      }
    },
  });
}

export function useLogout(): UseMutationResult<void, Error, void> {
  const queryClient = useQueryClient();
  return useMutation<void, Error, void>({
    mutationFn: () => logoutRequest(),
    onSuccess: () => {
      queryClient.setQueryData(currentUserQueryKey, null);
    },
  });
}
