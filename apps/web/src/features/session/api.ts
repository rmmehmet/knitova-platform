import {
  type QueryClient,
  queryOptions,
  useQuery,
  useQueryClient,
} from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { useCallback, useEffect } from "react";
import { toast } from "sonner";

import type { Role } from "@/features/workspace/permissions";
import type messages from "@/messages/en.json";

export type Me = { id: string; name: string; email: string; platform_admin: boolean };
export type Company = { id: string; slug: string; name: string; country: string; role: Role };
export type Member = {
  user_id: string;
  name: string;
  email: string;
  role: Role;
  joined_at: string;
};

export type Invitation = { id: string; email: string; role: Role; expires_at: string };

export type ErrorCode = keyof typeof messages.errors;

/** An answer that is not a success. "offline" means that the API could not be reached. */
export class ApiError extends Error {
  constructor(
    readonly code: ErrorCode,
    /** Explanations by the Knit Engine, already in the language of the page. */
    readonly messages?: string[],
  ) {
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
  "already_member",
  "other_address",
  "version_conflict",
  "status_changed",
  "note_needed",
  "photo_unusable",
  "photo_too_large",
  "too_many_photos",
  "photo_unclear",
  "ai_not_configured",
  "ai_limit_reached",
  "ai_unavailable",
  "ai_invalid_reading",
  "invalid",
];

/** Every request to the API. An answer that is not a success becomes an ApiError. A file is sent as it is. */
export async function send(method: string, path: string, body?: object, signal?: AbortSignal) {
  let response: Response;
  const file = body instanceof Blob;
  try {
    response = await fetch(`/api/v1${path}`, {
      method,
      headers: body && { "Content-Type": file ? body.type : "application/json" },
      body: file ? body : body && JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("offline");
  }
  if (response.ok) return response;
  const answer = (await response.json().catch(() => null)) as {
    code?: ErrorCode;
    messages?: string[];
  } | null;
  if (answer?.messages) throw new ApiError("invalid", answer.messages);
  const code = KNOWN.find((known) => known === answer?.code) ?? "offline";
  if (code === "signed_out") window.dispatchEvent(new Event(SIGNED_OUT));
  throw new ApiError(code);
}

export async function api<Answer = void>(
  method: string,
  path: string,
  body?: object,
  signal?: AbortSignal,
) {
  const text = await (await send(method, path, body, signal)).text();
  return (text ? JSON.parse(text) : undefined) as Answer;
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

export const useInvitations = (companyId: string, enabled: boolean) =>
  useQuery({
    queryKey: ["invitations", companyId],
    queryFn: () => api<Invitation[]>("GET", `/companies/${companyId}/invitations`),
    enabled,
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
    (error: unknown) =>
      error instanceof ApiError
        ? (error.messages?.join(" ") ?? t(error.code))
        : t("offline"),
    [t],
  );
}

function useErrorToast() {
  const errorText = useErrorText();
  return (error: unknown) => void toast.error(errorText(error));
}

/** Run a change that was started by a button. Returns whether it worked; shows why it did not. */
export function useAttempt() {
  const showError = useErrorToast();
  return async (change: () => Promise<unknown>) => {
    try {
      await change();
      return true;
    } catch (error) {
      showError(error);
      return false;
    }
  };
}

/** Read everything again that the API stores, after a change. */
export function useRefresh() {
  const client = useQueryClient();
  return () =>
    client.invalidateQueries({ predicate: ({ queryKey }) => STORED.includes(String(queryKey[0])) });
}

const STORED = [
  "me",
  "companies",
  "members",
  "invitations",
  "projects",
  "designs",
  "design",
  "photos",
  "machines",
  "activity",
  "platform",
];
