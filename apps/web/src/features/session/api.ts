import {
  type QueryClient,
  queryOptions,
  useMutation,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useCallback, useEffect } from "react";
import { toast } from "sonner";

import type { Role } from "@/features/workspace/permissions";
import type messages from "@/messages/en.json";

export type Me = { id: string; name: string; email: string };
export type Company = { id: string; slug: string; name: string; country: string; role: Role };
export type Member = {
  user_id: string;
  name: string;
  email: string;
  role: Role;
  joined_at: string;
};

export type ErrorCode = keyof typeof messages.errors;

/** An answer that is not a success. "offline" means that the API could not be reached. */
export class ApiError extends Error {
  constructor(readonly code: ErrorCode) {
    super(code);
  }
}

/** Sent when the API says that nobody is signed in any more, for example after two weeks. */
const SIGNED_OUT = "knitova:signed-out";

const KNOWN: ErrorCode[] = [
  "signed_out",
  "wrong_login",
  "email_unconfirmed",
  "link_invalid",
  "too_many_attempts",
  "other_site",
  "not_found",
  "forbidden",
  "last_owner",
  "invalid",
];

export async function api<Answer = void>(method: string, path: string, body?: object) {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: body && { "Content-Type": "application/json" },
      body: body && JSON.stringify(body),
    });
  } catch {
    throw new ApiError("offline");
  }
  if (response.ok) {
    const text = await response.text();
    return (text ? JSON.parse(text) : undefined) as Answer;
  }
  const answer = (await response.json().catch(() => null)) as { code?: ErrorCode } | null;
  const code = KNOWN.find((known) => known === answer?.code) ?? "offline";
  if (code === "signed_out") window.dispatchEvent(new Event(SIGNED_OUT));
  throw new ApiError(code);
}

const sessionQuery = queryOptions({
  queryKey: ["me"],
  queryFn: async () => {
    try {
      return await api<Me>("GET", "/me");
    } catch (error) {
      if (error instanceof ApiError && error.code === "signed_out") return null;
      throw error;
    }
  },
  retry: false,
});

/** Pages that need a login move to the login page as soon as the session has ended. */
export const useSignedOutListener = (client: QueryClient) =>
  useEffect(() => {
    const forget = () => client.setQueryData(sessionQuery.queryKey, null);
    window.addEventListener(SIGNED_OUT, forget);
    return () => window.removeEventListener(SIGNED_OUT, forget);
  }, [client]);

/** The signed-in person, or null when nobody is signed in. */
export const useSession = () => useQuery(sessionQuery);

export const useCompanies = () => {
  const { data: me } = useSession();
  return useQuery({
    queryKey: ["companies", me?.id],
    queryFn: () => api<Company[]>("GET", "/companies"),
    enabled: Boolean(me),
    retry: false,
  });
};

export const useMembers = (companyId: string) =>
  useQuery({
    queryKey: ["members", companyId],
    queryFn: () => api<Member[]>("GET", `/companies/${companyId}/members`),
    retry: false,
  });

/** Nothing of the previous person stays in memory. */
async function refreshSession(client: QueryClient) {
  client.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== "me" });
  await client.fetchQuery({ ...sessionQuery, staleTime: 0 });
}

export function useSignIn() {
  const client = useQueryClient();
  return async (values: { email: string; password: string }) => {
    await api("POST", "/auth/login", values);
    await refreshSession(client);
  };
}

export function useSignOut() {
  const client = useQueryClient();
  const showError = useErrorToast();
  return async () => {
    try {
      await api("POST", "/auth/logout");
      await refreshSession(client);
    } catch (error) {
      showError(error);
    }
  };
}

export function useErrorText() {
  const t = useTranslations("errors");
  return useCallback(
    (error: unknown) => t(error instanceof ApiError ? error.code : "offline"),
    [t],
  );
}

function useErrorToast() {
  const errorText = useErrorText();
  return (error: unknown) => void toast.error(errorText(error));
}

/** A change started by a button or select, followed by fresh session, company and member data. */
export function useChange(done: string) {
  const client = useQueryClient();
  const showError = useErrorToast();
  return useMutation({
    mutationFn: ({ method, path, body }: { method: string; path: string; body?: object }) =>
      api(method, path, body),
    onSuccess: () => void toast(done),
    onError: showError,
    onSettled: () => client.invalidateQueries({ predicate: isAccountData }),
  });
}

export const isAccountData = ({ queryKey }: { queryKey: readonly unknown[] }) =>
  ["me", "companies", "members"].includes(String(queryKey[0]));
