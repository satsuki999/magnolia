"use client";

import { useEffect, useState } from "react";
import { AuthForm } from "@/components/auth-form";
import { CaseList } from "@/components/case-list";
import { ApiError, api, messageOf, type Me } from "@/lib/api";

export default function Home() {
  const [me, setMe] = useState<Me | null>();
  const [error, setError] = useState("");

  useEffect(() => {
    api<Me>("/auth/me").then(setMe, (cause) => {
      if (cause instanceof ApiError && cause.status === 401) setMe(null);
      else setError(messageOf(cause));
    });
  }, []);

  if (error) return <p role="alert" className="text-pink p-8">{error}</p>;
  if (me === undefined) return <p className="text-muted p-8">Chargement…</p>;
  if (me === null) return <AuthForm onDone={setMe} />;
  return <CaseList me={me} onLogout={() => setMe(null)} />;
}
