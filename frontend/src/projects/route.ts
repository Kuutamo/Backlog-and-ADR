// Valittu projekti ja näkymä ovat osoitteessa, esim. /uto tai /uto/adr (P-03).
// Osoite säilyy uudelleenlatauksessa ja sen voi jakaa, ja selaimen takaisin-painike toimii.

import { useCallback, useEffect, useState } from "react";

export type View = "backlog" | "adr";

export interface Route {
  /** Projektin tunniste, tai null, jos sovellus avattiin juuresta. */
  projectKey: string | null;
  view: View;
}

const LAST_PROJECT_KEY = "backlog-and-adr.viimeisin-projekti";

export function parseRoute(pathname: string): Route {
  const [key, view] = pathname.split("/").filter(Boolean);
  return {
    projectKey: key ? decodeURIComponent(key) : null,
    view: view === "adr" ? "adr" : "backlog",
  };
}

export function routePath(projectKey: string, view: View): string {
  const base = `/${encodeURIComponent(projectKey)}`;
  return view === "adr" ? `${base}/adr` : base;
}

/** Viimeksi valittu projekti, jotta juuresta avattu sovellus jatkaa siitä. */
export function lastProjectKey(): string | null {
  try {
    return window.localStorage.getItem(LAST_PROJECT_KEY);
  } catch {
    return null;
  }
}

export function rememberProjectKey(key: string): void {
  try {
    window.localStorage.setItem(LAST_PROJECT_KEY, key);
  } catch {
    // Selaimen tallennustila ei ole käytettävissä; valinta säilyy silti osoitteessa.
  }
}

/** Nykyinen reitti ja siirtyminen. `replace` korvaa historiamerkinnän lisäämättä uutta. */
export function useRoute(): [Route, (projectKey: string, view: View, replace?: boolean) => void] {
  const [route, setRoute] = useState<Route>(() => parseRoute(window.location.pathname));

  useEffect(() => {
    const onPopState = () => setRoute(parseRoute(window.location.pathname));
    window.addEventListener("popstate", onPopState);
    return () => window.removeEventListener("popstate", onPopState);
  }, []);

  const navigate = useCallback((projectKey: string, view: View, replace = false) => {
    const path = routePath(projectKey, view);
    if (replace) {
      window.history.replaceState(null, "", path);
    } else if (window.location.pathname !== path) {
      window.history.pushState(null, "", path);
    }
    setRoute({ projectKey, view });
  }, []);

  return [route, navigate];
}
