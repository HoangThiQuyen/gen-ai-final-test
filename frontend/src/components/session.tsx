"use client";

import { createContext, useContext, useEffect, useState } from "react";
import { api, type Me } from "@/lib/api";

const SessionContext = createContext<Me | null>(null);

/** Loads /me once. The UI hides admin links for non-admins; the API still enforces it. */
export function SessionProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  useEffect(() => {
    api<Me>("/me").then(setMe).catch(() => {});
  }, []);
  return <SessionContext.Provider value={me}>{children}</SessionContext.Provider>;
}

export const useMe = () => useContext(SessionContext);
