import { useEffect, useState } from "react";

import { AdrView } from "./adr/AdrView";
import { DEFAULT_PROJECT_KEY, fetchProjects, type Project, sortProjects } from "./api/projects";
import { BacklogView } from "./backlog/BacklogView";
import { ProjectBar } from "./projects/ProjectBar";
import { lastProjectKey, rememberProjectKey, useRoute, type View } from "./projects/route";

const VIEWS: { id: View; label: string }[] = [
  { id: "backlog", label: "Backlog" },
  { id: "adr", label: "Arkkitehtuuripäätökset" },
];

export function App() {
  const [projects, setProjects] = useState<Project[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [route, navigate] = useRoute();

  useEffect(() => {
    let cancelled = false;
    fetchProjects()
      .then((loaded) => {
        if (!cancelled) setProjects(loaded);
      })
      .catch((reason: unknown) => {
        if (!cancelled) setError(errorMessage(reason));
      });
    return () => {
      cancelled = true;
    };
  }, []);

  // Juuresta avattu sovellus jatkaa viimeksi valitusta projektista tai oletusprojektista.
  useEffect(() => {
    if (!projects || route.projectKey !== null) return;
    const last = lastProjectKey();
    const key = projects.some((project) => project.key === last) ? last : null;
    navigate(key ?? DEFAULT_PROJECT_KEY, route.view, true);
  }, [projects, route, navigate]);

  const current = projects?.find((project) => project.key === route.projectKey) ?? null;

  useEffect(() => {
    if (current) rememberProjectKey(current.key);
  }, [current]);

  function replaceProject(changed: Project) {
    setProjects((list) =>
      sortProjects((list ?? []).filter((project) => project.id !== changed.id).concat(changed)),
    );
  }

  return (
    <main>
      <h1>Backlog ja ADR</h1>
      {error && <p role="alert">{error}</p>}
      {projects && route.projectKey !== null && !current && (
        <div role="alert">
          <p>Projektia ”{route.projectKey}” ei löydy.</p>
          <button type="button" onClick={() => navigate(DEFAULT_PROJECT_KEY, "backlog")}>
            Avaa {projectName(projects, DEFAULT_PROJECT_KEY)}
          </button>
        </div>
      )}
      {projects && current && (
        <>
          <ProjectBar
            projects={projects}
            current={current}
            onSelect={(key) => navigate(key, route.view)}
            onCreated={(created) => {
              replaceProject(created);
              navigate(created.key, route.view);
            }}
            onChanged={replaceProject}
          />
          <nav aria-label="Päänavigaatio">
            <ul>
              {VIEWS.map((item) => (
                <li key={item.id}>
                  <button
                    type="button"
                    aria-current={route.view === item.id ? "page" : undefined}
                    onClick={() => navigate(current.key, item.id)}
                  >
                    {item.label}
                  </button>
                </li>
              ))}
            </ul>
          </nav>
          {route.view === "backlog" ? (
            <BacklogView key={current.key} projectKey={current.key} />
          ) : (
            <AdrView key={current.key} projectKey={current.key} />
          )}
        </>
      )}
    </main>
  );
}

function projectName(projects: Project[], key: string): string {
  return projects.find((project) => project.key === key)?.name ?? key;
}

function errorMessage(reason: unknown): string {
  return reason instanceof Error ? reason.message : "Tuntematon virhe";
}
