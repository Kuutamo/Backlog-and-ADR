// Rajapinta-asiakkaiden yhteiset apufunktiot.

/** Muodostaa virheen, jossa on palvelimen syy, jos se on luettavissa (FastAPI:n `detail`). */
export async function responseError(response: Response, message: string): Promise<Error> {
  try {
    const body: unknown = await response.json();
    if (isDetail(body)) return new Error(`${message}: ${body.detail}`);
  } catch {
    // Vastauksessa ei ollut JSONia; käytetään pelkkää viestiä.
  }
  return new Error(`${message} (${response.status})`);
}

function isDetail(body: unknown): body is { detail: string } {
  return (
    typeof body === "object" &&
    body !== null &&
    "detail" in body &&
    typeof (body as { detail: unknown }).detail === "string"
  );
}

export async function sendJson(url: string, method: string, body: unknown): Promise<Response> {
  return fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
