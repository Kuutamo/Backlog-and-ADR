// Rajapinta-asiakkaiden yhteiset apufunktiot.

/** Muodostaa virheen, jossa on palvelimen syy, jos se on luettavissa (FastAPI:n `detail`). */
export async function responseError(response: Response, message: string): Promise<Error> {
  try {
    const body: unknown = await response.json();
    const detail = detailText(body);
    if (detail) return new Error(`${message}: ${detail}`);
  } catch {
    // Vastauksessa ei ollut JSONia; käytetään pelkkää viestiä.
  }
  return new Error(`${message} (${response.status})`);
}

/** FastAPI:n `detail` on merkkijono tai validointivirheissä lista olioita, joilla on `msg`. */
function detailText(body: unknown): string | null {
  if (typeof body !== "object" || body === null || !("detail" in body)) return null;
  const detail: unknown = body.detail;
  if (typeof detail === "string") return detail;
  if (!Array.isArray(detail)) return null;
  const messages = detail
    .map((item: unknown) =>
      typeof item === "object" && item !== null && "msg" in item && typeof item.msg === "string"
        ? item.msg
        : null,
    )
    .filter((msg): msg is string => msg !== null);
  return messages.length > 0 ? messages.join("; ") : null;
}

export async function sendJson(url: string, method: string, body: unknown): Promise<Response> {
  return fetch(url, {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
