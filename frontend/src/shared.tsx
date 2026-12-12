import { refreshSession, client } from "./session";
import React, { useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Landmark, LoaderCircle } from "lucide-react";
import { Link } from "react-router-dom";
export type Row = Record<string, any>;
export async function api(
  path: string,
  data?: Row | FormData,
  method?: string,
) {
  const form = data instanceof FormData;
  const token =
    document.cookie
      .split("; ")
      .find((v) => v.startsWith("csrftoken="))
      ?.split("=")[1] || "";
  const res = await fetch("/api/" + path, {
    credentials: "same-origin",
    method: method || (data ? "POST" : "GET"),
    headers: {
      "X-CSRFToken": token,
      ...(data && !form ? { "Content-Type": "application/json" } : {}),
    },
    body: data ? (form ? (data as FormData) : JSON.stringify(data)) : undefined,
  });
  if (!res.ok) {
    if (res.status === 403 && path !== "health/")
      void client.invalidateQueries({ queryKey: ["health/"] });
    const error = await res.json().catch(() => null);
    throw Error(
      error?.detail ||
        (Array.isArray(error)
          ? error.join(" ")
          : error
            ? JSON.stringify(error)
            : "The server could not complete the request."),
    );
  }
  const result = res.status === 204 ? null : await res.json();
  if (path.startsWith("auth/")) await refreshSession();
  return result;
}
export function useData(path: string) {
  return useQuery<Row>({
    queryKey: [path],
    queryFn: () => api(path),
    refetchInterval: 30000,
    retry: 1,
  });
}
export function useAction() {
  const qc = useQueryClient();
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  async function run(fn: () => Promise<void>) {
    if (busy) return;
    setError("");
    setBusy(true);
    try {
      await fn();
      await qc.invalidateQueries();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return { run, busy, error };
}
export function Brand() {
  return (
    <Link className="brand" to="/">
      <span>
        <Landmark size={23} />
      </span>
      CampusFix
    </Link>
  );
}
export function Load({ error }: { error?: unknown }) {
  return (
    <div className="notice" role="status">
      {error ? (
        <div>
          <strong>Unable to load campus records</strong>
          <p>{String(error)}</p>
          <button onClick={() => window.location.reload()}>Try again</button>
        </div>
      ) : (
        <>
          <LoaderCircle size={18} className="spin" /> Loading campus records…
        </>
      )}
    </div>
  );
}
export const date = (s: string) =>
  new Date(s).toLocaleDateString(undefined, {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
export function Tag({ value }: { value: string }) {
  return (
    <span className={"tag " + value.toLowerCase().replaceAll(" ", "-")}>
      <i />
      {value}
    </span>
  );
}
export const states = [
  "Submitted",
  "Under review",
  "Assigned",
  "In progress",
  "Resolved",
  "Awaiting verification",
  "Closed",
  "Reopened",
  "Rejected",
];
export const priorities = ["Critical", "High", "Medium", "Low"];
export function Field({
  label,
  children,
}: {
  label: string;
  children: React.ReactNode;
}) {
  return (
    <label>
      {label}
      {children}
    </label>
  );
}
