import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { Adr } from "../api/adrs";
import { AdrView } from "./AdrView";

function adr(overrides: Partial<Adr>): Adr {
  return {
    id: "1",
    number: 1,
    identifier: "ADR-001",
    title: "Päätös",
    context: "Konteksti",
    decision: "Päätös",
    alternatives: null,
    consequences: null,
    status: "proposed",
    status_changed_at: "2026-11-22T10:00:00Z",
    superseded_by: null,
    supersedes: [],
    created_at: "2026-11-22T10:00:00Z",
    ...overrides,
  };
}

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const fetchMock = vi.fn<typeof fetch>();

beforeEach(() => {
  fetchMock.mockReset();
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("AdrView", () => {
  it("näyttää ADR:t tunnisteineen numerojärjestyksessä", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        adr({ id: "1", number: 1, identifier: "ADR-001", title: "Teknologiapino" }),
        adr({ id: "2", number: 2, identifier: "ADR-002", title: "Repon rakenne" }),
      ]),
    );

    render(<AdrView />);

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("ADR-001");
    expect(items[0]).toHaveTextContent("Teknologiapino");
    expect(items[1]).toHaveTextContent("ADR-002");
  });

  it("kertoo, kun päätöksiä ei vielä ole", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));

    render(<AdrView />);

    expect(await screen.findByText("Päätöksiä ei ole vielä kirjattu.")).toBeInTheDocument();
  });

  it("vaatii otsikon, kontekstin ja päätöksen", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    const user = userEvent.setup();
    render(<AdrView />);
    await screen.findByText("Päätöksiä ei ole vielä kirjattu.");

    await user.type(screen.getByLabelText("Otsikko"), "Vain otsikko");
    await user.click(screen.getByRole("button", { name: "Lisää päätös" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Täytä pakolliset kentät: Konteksti, Päätös.",
    );
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("tallentaa uuden ADR:n ja lisää sen listan loppuun", async () => {
    const created = adr({ id: "2", number: 2, identifier: "ADR-002", title: "Lisenssi" });
    fetchMock
      .mockResolvedValueOnce(jsonResponse([adr({ title: "Teknologiapino" })]))
      .mockResolvedValueOnce(jsonResponse(created, 201));
    const user = userEvent.setup();
    render(<AdrView />);
    await screen.findByText("Teknologiapino");

    await user.type(screen.getByLabelText("Otsikko"), "Lisenssi");
    await user.type(screen.getByLabelText("Konteksti"), "GPLv3 rajoittaa");
    await user.type(screen.getByLabelText("Päätös"), "MIT");
    await user.type(screen.getByLabelText("Vaihtoehdot"), "Apache 2.0");
    await user.click(screen.getByRole("button", { name: "Lisää päätös" }));

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[1]).toHaveTextContent("ADR-002");
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/adrs",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          title: "Lisenssi",
          context: "GPLv3 rajoittaa",
          decision: "MIT",
          alternatives: "Apache 2.0",
        }),
      }),
    );
    expect(screen.getByLabelText("Otsikko")).toHaveValue("");
  });

  it("näyttää tilan, tilan vaihtopäivän ja korvaavan ADR:n (A-02)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        adr({
          title: "Vanha",
          status: "superseded",
          status_changed_at: "2026-11-30T09:00:00Z",
          superseded_by: 2,
        }),
        adr({ id: "2", number: 2, identifier: "ADR-002", title: "Uusi", status: "accepted" }),
      ]),
    );

    render(<AdrView />);

    const items = await screen.findAllByRole("listitem");
    expect(items[0]).toHaveTextContent("Korvattu 30.11.2026");
    expect(items[0]).toHaveTextContent("korvaava: ADR-002");
    expect(items[1]).toHaveTextContent("Hyväksytty");
    expect(screen.queryByRole("button", { name: /ADR-001/ })).not.toBeInTheDocument();
  });

  it("hyväksyy ehdotetun ADR:n ja näyttää uuden tilan heti", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([adr({ title: "Pino" })]))
      .mockResolvedValueOnce(
        jsonResponse(
          adr({ title: "Pino", status: "accepted", status_changed_at: "2026-12-01T10:00:00Z" }),
        ),
      );
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Hyväksy ADR-001" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/adrs/1/status",
      expect.objectContaining({ method: "PUT", body: JSON.stringify({ status: "accepted" }) }),
    );
    const item = await screen.findByText(/Hyväksytty 1\.12\.2026/);
    expect(item).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Muokkaa ADR-001" })).not.toBeInTheDocument();
  });

  it("hylkää ehdotetun ADR:n", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([adr({})]))
      .mockResolvedValueOnce(jsonResponse(adr({ status: "rejected" })));
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Hylkää ADR-001" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/adrs/1/status",
      expect.objectContaining({ body: JSON.stringify({ status: "rejected" }) }),
    );
    expect(await screen.findByText(/Hylätty/)).toBeInTheDocument();
  });

  it("korvaa hyväksytyn ADR:n toisella hyväksytyllä", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          adr({ title: "Vanha", status: "accepted" }),
          adr({ id: "2", number: 2, identifier: "ADR-002", title: "Ehdotus" }),
          adr({ id: "3", number: 3, identifier: "ADR-003", title: "Uusi", status: "accepted" }),
        ]),
      )
      .mockResolvedValueOnce(
        jsonResponse(adr({ title: "Vanha", status: "superseded", superseded_by: 3 })),
      );
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Korvaa ADR-001" }));
    const form = screen.getByRole("form", { name: "Korvaa ADR-001" });
    const select = within(form).getByLabelText("Korvaava päätös");
    expect(
      within(select)
        .getAllByRole("option")
        .map((option) => option.textContent),
    ).toEqual(["Valitse…", "ADR-003 Uusi"]);
    await user.selectOptions(select, "ADR-003 Uusi");
    await user.click(within(form).getByRole("button", { name: "Merkitse korvatuksi" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/adrs/1/status",
      expect.objectContaining({
        method: "PUT",
        body: JSON.stringify({ status: "superseded", superseded_by: 3 }),
      }),
    );
    expect(await screen.findByText(/korvaava: ADR-003/)).toBeInTheDocument();
  });

  it("linkittää korvatun ja korvaavan ADR:n toisiinsa (A-03)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        adr({ status: "superseded", superseded_by: 3 }),
        adr({
          id: "2",
          number: 2,
          identifier: "ADR-002",
          status: "superseded",
          superseded_by: 3,
        }),
        adr({
          id: "3",
          number: 3,
          identifier: "ADR-003",
          status: "accepted",
          supersedes: [1, 2],
        }),
      ]),
    );

    render(<AdrView />);

    const items = await screen.findAllByRole("listitem");
    const [first, , replacement] = items as [HTMLElement, HTMLElement, HTMLElement];
    const toReplacement = within(first).getByRole("link", { name: "korvaava: ADR-003" });
    expect(toReplacement).toHaveAttribute("href", `#${replacement.id}`);
    const toFirst = within(replacement).getByRole("link", { name: "korvaa: ADR-001" });
    expect(toFirst).toHaveAttribute("href", `#${first.id}`);
    expect(within(replacement).getByRole("link", { name: "korvaa: ADR-002" })).toBeInTheDocument();
  });

  it("näyttää linkin molemmissa heti korvaamisen jälkeen (A-03)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          adr({ status: "accepted" }),
          adr({ id: "2", number: 2, identifier: "ADR-002", status: "accepted" }),
        ]),
      )
      .mockResolvedValueOnce(jsonResponse(adr({ status: "superseded", superseded_by: 2 })));
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Korvaa ADR-001" }));
    await user.selectOptions(screen.getByLabelText("Korvaava päätös"), "2");
    await user.click(screen.getByRole("button", { name: "Merkitse korvatuksi" }));

    expect(await screen.findByRole("link", { name: "korvaava: ADR-002" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "korvaa: ADR-001" })).toBeInTheDocument();
  });

  it("muokkaa ehdotettua ADR:ää", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([adr({ title: "Pino", alternatives: "Java" })]))
      .mockResolvedValueOnce(jsonResponse(adr({ title: "Teknologiapino" })));
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa ADR-001" }));
    const form = screen.getByRole("form", { name: "Muokkaa ADR-001" });
    const title = within(form).getByLabelText("Otsikko");
    expect(title).toHaveValue("Pino");
    await user.clear(title);
    await user.type(title, "Teknologiapino");
    await user.clear(within(form).getByLabelText("Vaihtoehdot"));
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/adrs/1",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({
          title: "Teknologiapino",
          context: "Konteksti",
          decision: "Päätös",
          alternatives: null,
          consequences: null,
        }),
      }),
    );
    expect(await screen.findByText("Teknologiapino")).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Muokkaa ADR-001" })).not.toBeInTheDocument();
  });

  it("muokkaus vaatii pakolliset kentät", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([adr({})]));
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa ADR-001" }));
    const form = screen.getByRole("form", { name: "Muokkaa ADR-001" });
    await user.clear(within(form).getByLabelText("Päätös"));
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(within(form).getByRole("alert")).toHaveTextContent("Täytä pakolliset kentät: Päätös.");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("hyväksyttyä ADR:ää ei voi muokata", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([adr({ status: "accepted" })]));

    render(<AdrView />);

    expect(await screen.findByRole("button", { name: "Korvaa ADR-001" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Muokkaa ADR-001" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Hyväksy ADR-001" })).not.toBeInTheDocument();
  });

  it("näyttää palvelimen syyn, jos tilan vaihto estetään", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([adr({})]))
      .mockResolvedValueOnce(jsonResponse({ detail: "Tilaa ei voi vaihtaa" }, 409));
    const user = userEvent.setup();
    render(<AdrView />);

    await user.click(await screen.findByRole("button", { name: "Hyväksy ADR-001" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Tilaa ei voi vaihtaa");
  });
});
