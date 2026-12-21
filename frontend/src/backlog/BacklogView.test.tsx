import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { Story } from "../api/stories";
import { BacklogView } from "./BacklogView";

function story(overrides: Partial<Story>): Story {
  return {
    id: "1",
    title: "Tarina",
    description: null,
    status: "backlog",
    acceptance_criteria: [],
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

    render(<BacklogView />);

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("Toinen");
    expect(items[0]).toHaveTextContent("Kuvaus");
    expect(items[1]).toHaveTextContent("Ensimmäinen");
  });

  it("kertoo, kun backlog on tyhjä", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));

    render(<BacklogView />);

    expect(await screen.findByText("Backlogissa ei ole vielä tarinoita.")).toBeInTheDocument();
  });

  it("vaatii otsikon eikä lähetä tyhjää tarinaa", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([]));
    const user = userEvent.setup();
    render(<BacklogView />);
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
    render(<BacklogView />);
    await screen.findByText("Vanha");

    await user.type(screen.getByLabelText("Otsikko"), "Uusi");
    await user.type(screen.getByLabelText("Kuvaus"), "Kuvaus");
    await user.click(screen.getByRole("button", { name: "Lisää tarina" }));

    const items = await screen.findAllByRole("listitem");
    expect(items).toHaveLength(2);
    expect(items[0]).toHaveTextContent("Uusi");
    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ title: "Uusi", description: "Kuvaus" }),
      }),
    );
    expect(screen.getByLabelText("Otsikko")).toHaveValue("");
  });

  it("näyttää virheen, jos tarinoiden haku epäonnistuu", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse({}, 500));

    render(<BacklogView />);

    expect(await screen.findByRole("alert")).toHaveTextContent("Tarinoiden haku epäonnistui");
  });

  it("näyttää tarinan tilan ja tallentaa uuden tilan heti (B-05)", async () => {
    fetchMock
      .mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Kanban" })]))
      .mockResolvedValueOnce(
        jsonResponse(story({ id: "7", title: "Kanban", status: "in_progress" })),
      );
    const user = userEvent.setup();
    render(<BacklogView />);

    const select = await screen.findByLabelText("Tila: Kanban");
    expect(select).toHaveDisplayValue("Backlog");
    await user.selectOptions(select, "Työn alla");

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories/7",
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
    render(<BacklogView />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    const titleInput = within(form).getByLabelText("Otsikko");
    expect(titleInput).toHaveValue("Vanha");
    await user.clear(titleInput);
    await user.type(titleInput, " Uusi ");
    await user.clear(within(form).getByLabelText("Kuvaus"));
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories/7",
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
    render(<BacklogView />);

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
    render(<BacklogView />);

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
    render(<BacklogView />);

    await user.click(await screen.findByRole("button", { name: "Poista: Poistuu" }));
    expect(fetchMock).toHaveBeenCalledTimes(1);
    const confirmation = screen.getByRole("group", { name: "Vahvista poisto" });
    expect(confirmation).toHaveTextContent("Poistetaanko tarina ”Poistuu” pysyvästi?");
    await user.click(within(confirmation).getByRole("button", { name: "Poista pysyvästi" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories/2",
      expect.objectContaining({ method: "DELETE" }),
    );
    expect(await screen.findAllByRole("listitem")).toHaveLength(1);
    expect(screen.queryByText("Poistuu")).not.toBeInTheDocument();
  });

  it("perutettu poisto ei poista tarinaa", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "2", title: "Säilyy" })]));
    const user = userEvent.setup();
    render(<BacklogView />);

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
    render(<BacklogView />);

    await user.selectOptions(await screen.findByLabelText("Tila: Kanban"), "Valmis");

    expect(await screen.findByRole("alert")).toHaveTextContent("Tarinaa ei löydy");
    expect(screen.getByLabelText("Tila: Kanban")).toHaveDisplayValue("Backlog");
  });
  it("näyttää tarinan hyväksymiskriteerit listana (B-03)", async () => {
    fetchMock.mockResolvedValueOnce(
      jsonResponse([story({ id: "7", title: "Kriteerit", acceptance_criteria: ["Eka", "Toka"] })]),
    );

    render(<BacklogView />);

    const list = await screen.findByRole("list", { name: "Hyväksymiskriteerit: Kriteerit" });
    const items = within(list).getAllByRole("listitem");
    expect(items.map((item) => item.textContent)).toEqual(["Eka", "Toka"]);
  });

  it("ei näytä kriteerilistaa, jos kriteerejä ei ole (B-03)", async () => {
    fetchMock.mockResolvedValueOnce(jsonResponse([story({ id: "7", title: "Ilman" })]));

    render(<BacklogView />);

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
    render(<BacklogView />);
    await screen.findByText("Backlogissa ei ole vielä tarinoita.");
    const form = screen.getByRole("form", { name: "Uusi tarina" });

    await user.type(within(form).getByLabelText("Otsikko"), "Uusi");
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 1"), " Eka ");
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 3"), "Toka");
    await user.click(within(form).getByRole("button", { name: "Lisää tarina" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories",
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
    render(<BacklogView />);

    await user.click(await screen.findByRole("button", { name: "Muokkaa: Vanha" }));
    const form = screen.getByRole("form", { name: "Muokkaa tarinaa" });
    expect(within(form).getByLabelText("Hyväksymiskriteeri 1")).toHaveValue("Pois");
    expect(within(form).getByLabelText("Hyväksymiskriteeri 2")).toHaveValue("Jää");
    await user.click(within(form).getByRole("button", { name: "Poista kriteeri 1" }));
    await user.click(within(form).getByRole("button", { name: "Lisää kriteeri" }));
    await user.type(within(form).getByLabelText("Hyväksymiskriteeri 2"), "Uusi");
    await user.click(within(form).getByRole("button", { name: "Tallenna" }));

    expect(fetchMock).toHaveBeenLastCalledWith(
      "/api/stories/7",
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
});
