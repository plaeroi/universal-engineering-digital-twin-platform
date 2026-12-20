export async function request<T>(
  base: string,
  path: string,
  body?: unknown,
): Promise<T> {
  const response = await fetch(`${base.replace(/\/$/, "")}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...(body !== undefined
      ? { method: "POST", body: JSON.stringify(body) }
      : {}),
  });
  let data: unknown;
  try {
    data = await response.json();
  } catch {
    throw Error(`Backend returned HTTP ${response.status} without JSON`);
  }
  if (!response.ok) {
    const detail = (data as { detail?: unknown }).detail;
    throw Error(
      typeof detail === "string" ? detail : JSON.stringify(detail ?? data),
    );
  }
  return data as T;
}
export function rows<T>(data: T[] | { items: T[] }): T[] {
  return Array.isArray(data) ? data : data.items;
}
export async function paginated<T>(base: string, path: string): Promise<T[]> {
  const result: T[] = [];
  for (let offset = 0; offset <= 10000; offset += 1000) {
    const page = rows(
      await request<T[]>(base, `${path}?limit=1000&offset=${offset}`),
    );
    result.push(...page);
    if (page.length < 1000) return result;
  }
  throw Error(
    "History exceeds supported 11000-record client limit; narrow the dataset before charting.",
  );
}
