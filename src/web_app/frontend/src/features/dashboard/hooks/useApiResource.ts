import { useEffect, useState } from "react";

type Resource<T> =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "success"; data: T }
  | { status: "error"; error: string };

export function useApiResource<T>(
  key: string | null,
  request: (signal: AbortSignal) => Promise<T>
): Resource<T> {
  const [result, setResult] = useState<{ key: string; resource: Resource<T> } | null>(null);

  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();

    request(controller.signal).then(data => {
      if (!controller.signal.aborted) setResult({ key, resource: { status: "success", data } });
    }).catch((error: unknown) => {
      if (!controller.signal.aborted) {
        setResult({ key, resource: { status: "error",
          error: error instanceof Error ? error.message : "Unable to retrieve data" } });
      }
    });
    return () => controller.abort();
  }, [key, request]);

  if (key === null) return { status: "idle" };
  return result?.key === key ? result.resource : { status: "loading" };
}
