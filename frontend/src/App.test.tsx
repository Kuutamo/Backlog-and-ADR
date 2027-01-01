import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { Project } from "./api/projects";
import { App } from "./App";

function project(overrides: Partial<Project>): Project {
  return {
    id: "00000000-0000-4000-8000-000000000001",
    key: "backlog-and-adr",
    name: "Backlog-and-ADR",
    description: null,
    archived: false,
    archived_at: null,
    created_at: "2027-01-01T10:00:00Z",
    ...overrides,
  };
}

const DEFAULT = project({});
const UTO = project({ id: "2", key: "uto", name: "Uto", description: "JRPG" });
const OLD = project({
  id: "3",
  key: "vanha",
  name: "Vanha",
  archived: true,
  archived_at: "2027-01-01T11:00:00Z",
});

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

type Handler = (init: RequestInit | undefined) => Response;

/** Vale-rajapinta: projektilista ja tyhjät tarina- ja ADR-listat, ellei testi korvaa reittiä. */
function mockApi(projects: Project[], overrides: Record<string, Handler> = {}) {
  const fetchMock = vi.fn<typeof fetch>().mockImplementation((input, init) => {
    const url = String(input);
    const method = init?.method ?? "GET";
    const handler = overrides[`${method} ${url}`];
    if (handler) return Promise.resolve(handler(init));
    if (method === "GET" && url === "/api/projects?include_archived=true") {
      return Promise.resolve(jsonResponse(projects));
    }
    if (method === "GET" && /^\/api\/projects\/[^/]+\/(stories|adrs)$/.test(url)) {
      return Promise.resolve(jsonResponse([]));
    }
    return Promise.resolve(jsonResponse({ detail: `Ei reittiä: ${method} ${url}` }, 404));
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function calledUrls(fetchMock: ReturnType<typeof mockApi>): string[] {
  return fetchMock.mock.calls.map(([input]) => String(input));
}

beforeEach(() => {
  window.history.replaceState(null, "", "/");
  window.localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("App", () => {
  it("näyttää oletuksena backlog-näkymän", async () => {
    mockApi([DEFAULT]);
    render(<App />);

    expect(screen.getByRole("heading", { name: "Backlog ja ADR" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Backlog" })).toBeInTheDocument();
    const backlogButton = screen.getByRole("button", { name: "Backlog" });
    expect(backlogButton).toHaveAttribute("aria-current", "page");
  });

  it("vaihtaa navigaatiosta arkkitehtuuripäätöksiin ja takaisin", async () => {
    mockApi([DEFAULT]);
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Arkkitehtuuripäätökset" }));
    const adrHeading = await screen.findByRole("heading", { name: "Arkkitehtuuripäätökset" });
    expect(adrHeading).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Backlog" }));
    expect(await screen.findByRole("heading", { name: "Backlog" })).toBeInTheDocument();
  });

  it("avaa oletuksena projektin Backlog-and-ADR ja näyttää sen osoitteessa (P-03)", async () => {
    const fetchMock = mockApi([DEFAULT, UTO]);
    render(<App />);

    expect(await screen.findByLabelText("Projekti")).toHaveDisplayValue("Backlog-and-ADR");
    expect(window.location.pathname).toBe("/backlog-and-adr");
    await waitFor(() =>
      expect(calledUrls(fetchMock)).toContain("/api/projects/backlog-and-adr/stories"),
    );
  });

  it("osoitteen projekti avautuu, joten valinta säilyy uudelleenlatauksessa (P-03)", async () => {
    window.history.replaceState(null, "", "/uto");
    const fetchMock = mockApi([DEFAULT, UTO]);
    render(<App />);

    expect(await screen.findByLabelText("Projekti")).toHaveDisplayValue("Uto");
    await waitFor(() => expect(calledUrls(fetchMock)).toContain("/api/projects/uto/stories"));
    expect(calledUrls(fetchMock)).not.toContain("/api/projects/backlog-and-adr/stories");
  });

  it("projektin valinta näyttää sen tarinat ja päivittää osoitteen (P-03)", async () => {
    const fetchMock = mockApi([DEFAULT, UTO], {
      "GET /api/projects/uto/stories": () =>
        jsonResponse([
          {
            id: "7",
            project_id: "2",
            title: "Taistelujärjestelmän prototyyppi",
            description: null,
            status: "backlog",
            priority: null,
            acceptance_criteria: [],
            business_value: null,
            time_criticality: null,
            risk_reduction: null,
            job_size: null,
            wsjf: null,
            created_at: "2027-01-01T10:00:00Z",
          },
        ]),
    });
    const user = userEvent.setup();
    render(<App />);

    await user.selectOptions(await screen.findByLabelText("Projekti"), "Uto");

    expect(await screen.findByText("Taistelujärjestelmän prototyyppi")).toBeInTheDocument();
    expect(window.location.pathname).toBe("/uto");
    expect(calledUrls(fetchMock)).toContain("/api/projects/uto/stories");
  });

  it("ADR-näkymä näyttää valitun projektin päätökset, ja näkymä on osoitteessa (P-03)", async () => {
    window.history.replaceState(null, "", "/uto/adr");
    const fetchMock = mockApi([DEFAULT, UTO]);
    const user = userEvent.setup();
    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "Arkkitehtuuripäätökset" }),
    ).toBeInTheDocument();
    await waitFor(() => expect(calledUrls(fetchMock)).toContain("/api/projects/uto/adrs"));

    await user.click(screen.getByRole("button", { name: "Backlog" }));
    expect(window.location.pathname).toBe("/uto");
    await user.click(screen.getByRole("button", { name: "Arkkitehtuuripäätökset" }));
    expect(window.location.pathname).toBe("/uto/adr");
  });

  it("selaimen takaisin-painike palaa edelliseen projektiin (P-03)", async () => {
    mockApi([DEFAULT, UTO]);
    const user = userEvent.setup();
    render(<App />);
    await user.selectOptions(await screen.findByLabelText("Projekti"), "Uto");

    window.history.back();

    await waitFor(() =>
      expect(screen.getByLabelText("Projekti")).toHaveDisplayValue("Backlog-and-ADR"),
    );
  });

  it("muistaa viimeksi valitun projektin, kun sovellus avataan juuresta (P-03)", async () => {
    mockApi([DEFAULT, UTO]);
    const user = userEvent.setup();
    const { unmount } = render(<App />);
    await user.selectOptions(await screen.findByLabelText("Projekti"), "Uto");
    unmount();

    window.history.replaceState(null, "", "/");
    render(<App />);

    expect(await screen.findByLabelText("Projekti")).toHaveDisplayValue("Uto");
    expect(window.location.pathname).toBe("/uto");
  });

  it("kertoo, jos osoitteen projektia ei löydy (P-03)", async () => {
    window.history.replaceState(null, "", "/ei-ole");
    mockApi([DEFAULT]);
    const user = userEvent.setup();
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Projektia ”ei-ole” ei löydy.");

    await user.click(screen.getByRole("button", { name: "Avaa Backlog-and-ADR" }));
    expect(await screen.findByLabelText("Projekti")).toHaveDisplayValue("Backlog-and-ADR");
  });

  it("uuden projektin voi luoda, ja se avautuu (P-03)", async () => {
    const created = project({ id: "4", key: "uto", name: "Uto", description: "JRPG" });
    const fetchMock = mockApi([DEFAULT], {
      "POST /api/projects": () => jsonResponse(created, 201),
    });
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Uusi projekti" }));
    const form = screen.getByRole("form", { name: "Uusi projekti" });
    await user.type(within(form).getByLabelText("Nimi"), "Uto");
    await user.clear(within(form).getByLabelText("Tunniste"));
    await user.type(within(form).getByLabelText("Tunniste"), "uto");
    await user.type(within(form).getByLabelText("Kuvaus"), "JRPG");
    await user.click(within(form).getByRole("button", { name: "Luo projekti" }));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/projects",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ key: "uto", name: "Uto", description: "JRPG" }),
      }),
    );
    expect(await screen.findByLabelText("Projekti")).toHaveDisplayValue("Uto");
    expect(window.location.pathname).toBe("/uto");
    expect(screen.queryByRole("form", { name: "Uusi projekti" })).not.toBeInTheDocument();
  });

  it("ehdottaa tunnistetta nimestä, ja ehdotusta voi muuttaa (P-03)", async () => {
    mockApi([DEFAULT]);
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Uusi projekti" }));
    const form = screen.getByRole("form", { name: "Uusi projekti" });
    await user.type(within(form).getByLabelText("Nimi"), "Äänten Saaga 2");

    expect(within(form).getByLabelText("Tunniste")).toHaveValue("aanten-saaga-2");

    await user.clear(within(form).getByLabelText("Tunniste"));
    await user.type(within(form).getByLabelText("Tunniste"), "saaga");
    await user.type(within(form).getByLabelText("Nimi"), "!");
    expect(within(form).getByLabelText("Tunniste")).toHaveValue("saaga");
  });

  it("näyttää palvelimen syyn, jos projektin luonti epäonnistuu (P-03)", async () => {
    mockApi([DEFAULT], {
      "POST /api/projects": () =>
        jsonResponse({ detail: "Projektin tunniste backlog-and-adr on jo käytössä" }, 409),
    });
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Uusi projekti" }));
    const form = screen.getByRole("form", { name: "Uusi projekti" });
    await user.type(within(form).getByLabelText("Nimi"), "Backlog and ADR");
    await user.clear(within(form).getByLabelText("Tunniste"));
    await user.type(within(form).getByLabelText("Tunniste"), "backlog-and-adr");
    await user.click(within(form).getByRole("button", { name: "Luo projekti" }));

    expect(await within(form).findByRole("alert")).toHaveTextContent(
      "Projektin luonti epäonnistui: Projektin tunniste backlog-and-adr on jo käytössä",
    );
  });

  it("projektin arkistointi kysyy vahvistuksen ja siirtää sen arkistoituihin (P-03)", async () => {
    window.history.replaceState(null, "", "/uto");
    const fetchMock = mockApi([DEFAULT, UTO], {
      "PUT /api/projects/uto/archive": () =>
        jsonResponse({ ...UTO, archived: true, archived_at: "2027-01-02T10:00:00Z" }),
    });
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Arkistoi projekti" }));
    const confirm = screen.getByRole("group", { name: "Vahvista arkistointi" });
    expect(confirm).toHaveTextContent("Arkistoidaanko projekti ”Uto”?");
    await user.click(within(confirm).getByRole("button", { name: "Arkistoi" }));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/projects/uto/archive",
      expect.objectContaining({ method: "PUT", body: JSON.stringify({ archived: true }) }),
    );
    expect(await screen.findByRole("status")).toHaveTextContent("Projekti on arkistoitu.");
    const options = within(screen.getByLabelText("Projekti"))
      .getAllByRole("option")
      .map((option) => option.textContent);
    expect(options).toEqual(["Backlog-and-ADR", "Uto (arkistoitu)"]);
    const archivedList = screen.getByRole("list", { name: "Arkistoidut projektit" });
    expect(within(archivedList).getByText("Uto")).toBeInTheDocument();
  });

  it("peruttu arkistointi ei arkistoi (P-03)", async () => {
    const fetchMock = mockApi([DEFAULT]);
    const user = userEvent.setup();
    render(<App />);

    await user.click(await screen.findByRole("button", { name: "Arkistoi projekti" }));
    await user.click(screen.getByRole("button", { name: "Peruuta" }));

    expect(screen.queryByRole("group", { name: "Vahvista arkistointi" })).not.toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([, init]) => init?.method === "PUT")).toBe(false);
  });

  it("arkistoidut näytetään erikseen, ja ne voi avata ja palauttaa (P-03)", async () => {
    const fetchMock = mockApi([DEFAULT, UTO, OLD], {
      "PUT /api/projects/vanha/archive": () =>
        jsonResponse({ ...OLD, archived: false, archived_at: null }),
    });
    const user = userEvent.setup();
    render(<App />);

    const select = await screen.findByLabelText("Projekti");
    const options = within(select)
      .getAllByRole("option")
      .map((option) => option.textContent);
    expect(options).toEqual(["Backlog-and-ADR", "Uto"]);
    const archivedList = screen.getByRole("list", { name: "Arkistoidut projektit" });

    await user.click(within(archivedList).getByRole("button", { name: "Avaa Vanha" }));
    expect(window.location.pathname).toBe("/vanha");
    expect(await screen.findByRole("status")).toHaveTextContent("Projekti on arkistoitu.");

    await user.click(screen.getByRole("button", { name: "Palauta projekti" }));
    expect(fetchMock).toHaveBeenCalledWith(
      "/api/projects/vanha/archive",
      expect.objectContaining({ method: "PUT", body: JSON.stringify({ archived: false }) }),
    );
    await waitFor(() =>
      expect(screen.queryByRole("list", { name: "Arkistoidut projektit" })).not.toBeInTheDocument(),
    );
    expect(screen.getByLabelText("Projekti")).toHaveDisplayValue("Vanha");
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("näyttää virheen, jos projektien haku epäonnistuu (P-03)", async () => {
    mockApi([], {
      "GET /api/projects?include_archived=true": () => jsonResponse({ detail: "Virhe" }, 500),
    });
    render(<App />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Projektien haku epäonnistui");
  });
});
