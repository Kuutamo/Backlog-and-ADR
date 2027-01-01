import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { Story } from "../api/stories";
import { BacklogView } from "./BacklogView";

function story(overrides: Partial<Story>): Story {
  return {
    id: "1",
    project_id: "00000000-0000-4000-8000-000000000001",
    title: "Tarina",
    description: null,
    status: "backlog",
    priority: null,
    acceptance_criteria: [],
    business_value: null,
    time_criticality: null,
    risk_reduction: null,
    job_size: null,
    wsjf: null,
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

describe("BacklogView", () => {
  it("näyttää rajapinnasta ladatut tarinat", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        story({ id: "2", title: "Toinen", description: "Kuvaus" }),
        story({ id: "1", title: "Ensimmäinen" }),
      ]),
    );

    render(<BacklogView projectKey="backlog-and-adr" />);

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("Toinen");
    expect(items[0]).toHaveTextContent("Kuvaus");
    expect(items[1]).toHaveTextContent("Ensimmäinen");
  });

  it("kertoo, kun backlog on tyhjä", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));

    render(<BacklogView projectKey="backlog-and-adr" />);

    expect(await screen.findByText("Backlogissa ei ole vielä tarinoita.")).toBeInTheDocument();
  });

  it("vaatii otsikon eikä lähetä tyhjää tarinaa", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Backlogissa ei ole vielä tarinoita.");

    await user.type(screen.getByLabelText("Otsikko"), "   ");
    await user.click(screen.getByRole("button", { name: "Lisää tarina" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Otsikko on pakollinen.");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("tallentaa uuden tarinan ja näyttää sen listan ensimmäisenä", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([story({ id: "1", title: "Vanha" })]))
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "2", title: "Uusi", description: "Kuvaus" }), 201),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Vanha");

    await user.type(screen.getByLabelText("Otsikko"), "Uusi");
    await user.type(screen.getByLabelText("Kuvaus"), "Kuvaus");
    await user.click(screen.getByRole("button", { name: "Lisää tarina" }));

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("Uusi");
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ title: "Uusi", description: "Kuvaus" }),
      }),
    );
    expect(screen.getByLabelText("Otsikko")).toHaveValue("");
  });

  it("näyttää virheen, jos tarinoiden haku epäonnistuu", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({}, 500));

    render(<BacklogView projectKey="backlog-and-adr" />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Tarinoiden haku epäonnistui");
  });

  it("näyttää tarinan tilan ja tallentaa uuden tilan heti (B-05)", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Kanban" })]))
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "7", title: "Kanban", status: "in_progress" })),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    const select = await screen.findByLabelText("Tila: Kanban");
    expect(select).toHaveDisplayValue("Backlog");
    await user.selectOptions(select, "Työn alla");

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/7",
      expect.objectContaining({ method: "PATCH", body: JSON.stringify({ status: "in_progress" }) }),
    );
    expect(await screen.findByLabelText("Tila: Kanban")).toHaveDisplayValue("Työn alla");
  });

  it("muokkaa tarinaa, ja muutos näkyy heti (B-02)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([story({ id: "7", title: "Vanha", description: "Kuvaus" })]),
      )
      .mockResolvedValueOnce(jsonResponse(story({ id: "7", title: "Uusi", description: null })));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    const titleInput = within(form).getByLabelText("Otsikko");
    expect(titleInput).toHaveValue("Vanha");
    await user.clear(titleInput);
    await user.type(titleInput, " Uusi ");
    await user.clear(within(form).getByLabelText("Kuvaus"));
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/7",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({ title: "Uusi", description: null }),
      }),
    );
    const list = await screen.findByRole("list", { name: "Tarinat" });
    expect(await within(list).findByText("Uusi")).toBeInTheDocument();
    expect(screen.queryByRole("form", { name: "Muokkaa tarinaa" })).not.toBeInTheDocument();
  });

  it("ei tallenna muokkausta ilman otsikkoa", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Vanha" })]));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    await user.clear(within(form).getByLabelText("Otsikko"));
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(within(form).getByRole("alert")).toHaveTextContent("Otsikko on pakollinen.");
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("muokkauksen voi perua", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Vanha" })]));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    await user.click(screen.getByRole("button", { name: "Peruuta" }));

    expect(screen.queryByRole("form", { name: "Muokkaa tarinaa" })).not.toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("poisto kysyy vahvistuksen ennen poistamista (B-02)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([story({ id: "1", title: "Jää" }), story({ id: "2", title: "Poistuu" })]),
      )
      .mockResolvedValueOnce(new Response(null, { status: 204 }));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Poista: Poistuu" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const confirmation = screen.getByRole("group", { name: "Vahvista poisto" });
    expect(confirmation).toHaveTextContent("Poistetaanko tarina ”Poistuu” pysyvästi?");
    await user.click(within(confirmation).getByRole("button", { name: "Poista pysyvästi" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/2",
      expect.objectContaining({ method: "DELETE" }),
    );
    expect(await screen.findAllByRole("listitem")).toHaveLength(1);
    expect(screen.queryByText("Poistuu")).not.toBeInTheDocument();
  });

  it("perutettu poisto ei poista tarinaa", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "2", title: "Säilyy" })]));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Poista: Säilyy" }));
    await user.click(screen.getByRole("button", { name: "Peruuta" }));

    expect(screen.getByText("Säilyy")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledTimes(1);
  });

  it("näyttää virheen, jos tilan tallennus epäonnistuu", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Kanban" })]))
      .mockResolvedValueOnce(jsonResponse({ detail: "Tarinaa ei löydy" }, 404));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.selectOptions(await screen.findByLabelText("Tila: Kanban"), "Valmis");

    expect(await screen.findByRole("alert")).toHaveTextContent("Tarinaa ei löydy");
    expect(screen.getByLabelText("Tila: Kanban")).toHaveDisplayValue("Backlog");
  });
  it("näyttää tarinan hyväksymiskriteerit listana (B-03)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([story({ id: "7", title: "Kriteerit", acceptance_criteria: ["Eka", "Toka"] })]),
    );

    render(<BacklogView projectKey="backlog-and-adr" />);

    const list = await screen.findByRole("list", { name: "Hyväksymiskriteerit: Kriteerit" });
    const items = within(list).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual(["Eka", "Toka"]);
  });

  it("ei näytä kriteerilistaa, jos kriteerejä ei ole (B-03)", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Ilman" })]));

    render(<BacklogView projectKey="backlog-and-adr" />);

    await screen.findByText("Ilman");
    expect(screen.queryByRole("list", { name: /Hyväksymiskriteerit/ })).not.toBeInTheDocument();
  });

  it("lisää uudelle tarinalle useita kriteerejä ja ohittaa tyhjät (B-03)", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([]))
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "2", title: "Uusi", acceptance_criteria: ["Eka", "Toka"] }), 201),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Backlogissa ei ole vielä tarinoita.");
    const form = screen.getByRole("form", { name: "Uusi tarina" });

    await user.type(within(form).getByLabelText("Otsikko"), "Uusi");
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 1"), " Eka ");
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 3"), "Toka");
    await user.click(within(form).getByRole("button", { name: "Lisää tarina" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ title: "Uusi", acceptance_criteria: ["Eka", "Toka"] }),
      }),
    );
    expect(
      await screen.findByRole("list", { name: "Hyväksymiskriteerit: Uusi" }),
    ).toBeInTheDocument();
    expect(within(form).getByLabelText("Hyväksymiskriteeri 1")).toHaveValue("");
    expect(within(form).queryByLabelText("Hyväksymiskriteeri 2")).not.toBeInTheDocument();
  });

  it("muokkaa tarinan kriteerejä: lisää ja poistaa rivejä (B-03)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([story({ id: "7", title: "Vanha", acceptance_criteria: ["Pois", "Jää"] })]),
      )
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "7", title: "Vanha", acceptance_criteria: ["Jää", "Uusi"] })),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    expect(within(form).getByLabelText("Hyväksymiskriteeri 1")).toHaveValue("Pois");
    expect(within(form).getByLabelText("Hyväksymiskriteeri 2")).toHaveValue("Jää");
    await user.click(within(form).getByRole("button", { name: "Poista kriteeri 1" }));
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 2"), "Uusi");
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/7",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({
          title: "Vanha",
          description: null,
          acceptance_criteria: ["Jää", "Uusi"],
        }),
      }),
    );
    const list = await screen.findByRole("list", { name: "Hyväksymiskriteerit: Vanha" });
    expect(
      within(list)
        .getAllByRole("listitem")
        .map((item) => item.textContent),
    ).toEqual(["Jää", "Uusi"]);
  });
  it("näyttää jokaisen tarinan prioriteetin (B-04)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        story({ id: "1", title: "Must", priority: "must" }),
        story({ id: "2", title: "Wont", priority: "wont" }),
        story({ id: "3", title: "Ilman" }),
      ]),
    );

    render(<BacklogView projectKey="backlog-and-adr" />);

    expect(await screen.findByLabelText("Prioriteetti: Must")).toHaveDisplayValue("Must");
    expect(screen.getByLabelText("Prioriteetti: Wont")).toHaveDisplayValue("Won't");
    expect(screen.getByLabelText("Prioriteetti: Ilman")).toHaveDisplayValue("Ei priorisoitu");
  });

  it("prioriteetin vaihto tallentuu ja järjestää listan heti uudelleen (B-04)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          story({ id: "1", title: "Should", priority: "should" }),
          story({ id: "2", title: "Nousija", priority: "could" }),
        ]),
      )
      .mockResolvedValueOnce(jsonResponse(story({ id: "2", title: "Nousija", priority: "must" })));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.selectOptions(await screen.findByLabelText("Prioriteetti: Nousija"), "Must");

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/2",
      expect.objectContaining({ method: "PATCH", body: JSON.stringify({ priority: "must" }) }),
    );
    await screen.findByDisplayValue("Must");
    const list = screen.getByRole("list", { name: "Tarinat" });
    const titles = within(list)
      .getAllByRole("strong")
      .map((element) => element.textContent);
    expect(titles).toEqual(["Nousija", "Should"]);
  });

  it("prioriteetin voi poistaa (B-04)", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([story({ id: "1", title: "Tarina", priority: "must" })]))
      .mockResolvedValueOnce(jsonResponse(story({ id: "1", title: "Tarina", priority: null })));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.selectOptions(
      await screen.findByLabelText("Prioriteetti: Tarina"),
      "Ei priorisoitu",
    );

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/1",
      expect.objectContaining({ method: "PATCH", body: JSON.stringify({ priority: null }) }),
    );
    expect(await screen.findByLabelText("Prioriteetti: Tarina")).toHaveDisplayValue(
      "Ei priorisoitu",
    );
  });

  it("uudelle tarinalle voi antaa prioriteetin, ja se sijoittuu oikeaan kohtaan (B-04)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          story({ id: "1", title: "Must", priority: "must" }),
          story({ id: "2", title: "Could", priority: "could" }),
        ]),
      )
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "3", title: "Should", priority: "should" }), 201),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Could", { selector: "strong" });
    const form = screen.getByRole("form", { name: "Uusi tarina" });

    await user.type(within(form).getByLabelText("Otsikko"), "Should");
    await user.selectOptions(within(form).getByLabelText("Prioriteetti"), "Should");
    await user.click(within(form).getByRole("button", { name: "Lisää tarina" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ title: "Should", priority: "should" }),
      }),
    );
    await screen.findByLabelText("Prioriteetti: Should");
    const list = screen.getByRole("list", { name: "Tarinat" });
    const titles = within(list)
      .getAllByRole("strong")
      .map((element) => element.textContent);
    expect(titles).toEqual(["Must", "Should", "Could"]);
    expect(within(form).getByLabelText("Prioriteetti")).toHaveDisplayValue("Ei priorisoitu");
  });

  it("listan voi suodattaa prioriteetilla (B-04)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        story({ id: "1", title: "Must", priority: "must" }),
        story({ id: "2", title: "Should", priority: "should" }),
        story({ id: "3", title: "Ilman" }),
      ]),
    );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Ilman");

    await user.selectOptions(screen.getByLabelText("Suodata prioriteetilla"), "Should");

    expect(screen.getByText("Should", { selector: "strong" })).toBeInTheDocument();
    expect(screen.queryByText("Must", { selector: "strong" })).not.toBeInTheDocument();
    expect(screen.queryByText("Ilman")).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("Suodata prioriteetilla"), "Ei priorisoitu");
    expect(screen.getByText("Ilman")).toBeInTheDocument();
    expect(screen.queryByText("Should", { selector: "strong" })).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText("Suodata prioriteetilla"), "Kaikki");
    expect(
      within(screen.getByRole("list", { name: "Tarinat" })).getAllByRole("strong"),
    ).toHaveLength(3);
  });

  it("kertoo, jos suodatukseen ei osu tarinoita (B-04)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([story({ id: "1", title: "Must", priority: "must" })]),
    );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Must", { selector: "strong" });

    await user.selectOptions(screen.getByLabelText("Suodata prioriteetilla"), "Could");

    expect(screen.getByText("Valitulla prioriteetilla ei ole tarinoita.")).toBeInTheDocument();
  });

  it("näyttää tarinan WSJF:n ja kertoo, jos tarinaa ei ole pisteytetty (B-06)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        story({ id: "1", title: "Pisteytetty", wsjf: 0.77 }),
        story({ id: "2", title: "Ilman" }),
      ]),
    );

    render(<BacklogView projectKey="backlog-and-adr" />);

    expect(await screen.findByLabelText("WSJF: Pisteytetty")).toHaveTextContent("WSJF 0,77");
    expect(screen.getByLabelText("WSJF: Ilman")).toHaveTextContent("WSJF ei pisteytetty");
  });

  it("uudelle tarinalle syötetään WSJF:n osatekijät (B-06)", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([])).mockResolvedValueOnce(
      jsonResponse(
        story({
          id: "1",
          title: "Uusi",
          business_value: 8,
          time_criticality: 5,
          risk_reduction: 3,
          job_size: 2,
          wsjf: 8,
        }),
        201,
      ),
    );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Backlogissa ei ole vielä tarinoita.");
    const form = screen.getByRole("form", { name: "Uusi tarina" });

    await user.type(within(form).getByLabelText("Otsikko"), "Uusi");
    await user.selectOptions(within(form).getByLabelText("Liiketoiminta-arvo"), "8");
    await user.selectOptions(within(form).getByLabelText("Aikakriittisyys"), "5");
    await user.selectOptions(within(form).getByLabelText("Riskin pieneneminen"), "3");
    await user.selectOptions(within(form).getByLabelText("Työmäärä"), "2");
    await user.click(within(form).getByRole("button", { name: "Lisää tarina" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          title: "Uusi",
          business_value: 8,
          time_criticality: 5,
          risk_reduction: 3,
          job_size: 2,
        }),
      }),
    );
    expect(await screen.findByLabelText("WSJF: Uusi")).toHaveTextContent("WSJF 8");
    expect(within(form).getByLabelText("Työmäärä")).toHaveDisplayValue("–");
  });

  it("WSJF-asteikko on muokattu Fibonacci (B-06)", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Backlogissa ei ole vielä tarinoita.");
    const form = screen.getByRole("form", { name: "Uusi tarina" });

    const options = within(within(form).getByLabelText("Työmäärä"))
      .getAllByRole("option")
      .map((option) => option.textContent);

    expect(options).toEqual(["–", "1", "2", "3", "5", "8", "13", "20"]);
  });

  it("muokkauksessa muuttuneet WSJF-pisteet tallentuvat, ja pisteen voi tyhjentää (B-06)", async () => {
    const scored = story({
      id: "1",
      title: "Tarina",
      business_value: 8,
      time_criticality: 5,
      risk_reduction: 3,
      job_size: 2,
      wsjf: 8,
    });
    fetchMock
      .mockResolvedValueOnce(jsonResponse([scored]))
      .mockResolvedValueOnce(
        jsonResponse({ ...scored, job_size: 13, risk_reduction: null, wsjf: null }),
      );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Tarina" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    expect(within(form).getByLabelText("Liiketoiminta-arvo")).toHaveDisplayValue("8");
    await user.selectOptions(within(form).getByLabelText("Työmäärä"), "13");
    await user.selectOptions(within(form).getByLabelText("Riskin pieneneminen"), "–");
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/projects/backlog-and-adr/stories/1",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({
          title: "Tarina",
          description: null,
          risk_reduction: null,
          job_size: 13,
        }),
      }),
    );
    expect(await screen.findByLabelText("WSJF: Tarina")).toHaveTextContent("WSJF ei pisteytetty");
  });

  it("listan voi järjestää WSJF:n mukaan, pisteyttämättömät viimeisenä (B-06)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([
        story({ id: "1", title: "Must ilman", priority: "must" }),
        story({ id: "2", title: "Could suuri", priority: "could", wsjf: 60 }),
        story({ id: "3", title: "Should pieni", priority: "should", wsjf: 0.15 }),
      ]),
    );
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Must ilman");
    const shownTitles = () =>
      within(screen.getByRole("list", { name: "Tarinat" }))
        .getAllByRole("strong")
        .map((element) => element.textContent);

    expect(shownTitles()).toEqual(["Must ilman", "Should pieni", "Could suuri"]);

    await user.selectOptions(screen.getByLabelText("Järjestä"), "WSJF");
    expect(shownTitles()).toEqual(["Could suuri", "Should pieni", "Must ilman"]);

    await user.selectOptions(screen.getByLabelText("Järjestä"), "Prioriteetti");
    expect(shownTitles()).toEqual(["Must ilman", "Should pieni", "Could suuri"]);
  });

  it("WSJF-järjestys säilyy, kun tarinan pisteet muuttuvat (B-06)", async () => {
    fetchMock
      .mockResolvedValueOnce(
        jsonResponse([
          story({ id: "1", title: "Ensin", wsjf: 5 }),
          story({ id: "2", title: "Nousija", wsjf: 1 }),
        ]),
      )
      .mockResolvedValueOnce(jsonResponse(story({ id: "2", title: "Nousija", wsjf: 9 })));
    const user = userEvent.setup();
    render(<BacklogView projectKey="backlog-and-adr" />);
    await screen.findByText("Nousija");
    await user.selectOptions(screen.getByLabelText("Järjestä"), "WSJF");

    await user.click(screen.getByRole("button", { name: "Muokkaa: Nousija" }));
    await user.click(screen.getByRole("button", { name: "Tallenna" }));

    await screen.findByLabelText("WSJF: Nousija");
    expect(
      within(screen.getByRole("list", { name: "Tarinat" }))
        .getAllByRole("strong")
        .map((element) => element.textContent),
    ).toEqual(["Nousija", "Ensin"]);
  });
});
