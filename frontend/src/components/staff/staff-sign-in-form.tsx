"use client";

import { useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function StaffSignInForm() {
  const router = useRouter();
  const params = useSearchParams();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(params.get("expired") ? "Your staff session expired. Sign in again." : null);
  const [busy, setBusy] = useState(false);

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const response = await fetch("/api/staff/session", {
        method: "POST", cache: "no-store", headers: { "content-type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      if (!response.ok) {
        const payload = await response.json().catch(() => null) as { error?: { message?: string } } | null;
        throw new Error(payload?.error?.message ?? "Staff sign-in was not accepted.");
      }
      router.replace("/staff");
      router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Staff sign-in could not be completed.");
    } finally {
      setBusy(false);
    }
  }

  return <form className="staff-sign-in-form" onSubmit={submit}>
    <label htmlFor="staff-username">Staff username</label>
    <Input id="staff-username" value={username} onChange={(event) => setUsername(event.target.value)} autoComplete="username" maxLength={120} required />
    <label htmlFor="staff-password">Password</label>
    <Input id="staff-password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete="current-password" minLength={12} maxLength={1024} required />
    {error && <p className="staff-error" role="alert">{error}</p>}
    <Button type="submit" disabled={busy || !username || password.length < 12}>{busy ? "Signing in…" : "Sign in securely"}</Button>
  </form>;
}
