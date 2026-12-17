import type {
  CrimeLocation,
  CrimeMetadata,
  DashboardData,
  DashboardFilters,
} from "../types/dashboard";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").trim().replace(/\/+$/, "");


async function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  if (!API_BASE_URL) throw new Error("API connection is not configured.");
  const timeout = AbortSignal.timeout(120000);
  const response = await fetch(`${API_BASE_URL}${path}`, {
    signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
  });

  if (!response.ok) {
    throw new Error(`Request to ${path} failed with status ${response.status}`);
  }

  return response.json() as T;
}

export async function getCrimeMetadata(signal?: AbortSignal): Promise<CrimeMetadata> {
  const data = await getJson<CrimeMetadata>("/api/crime/metadata", signal);
  if (!data || !Array.isArray(data.regions) || !Array.isArray(data.forces) ||
      !Array.isArray(data.neighbourhoods) || !Array.isArray(data.categories) ||
      !Array.isArray(data.years) || !data.monthsByYear) {
    throw new Error("API metadata does not match the Gold-layer frontend contract.");
  }
  return data;
}

function queryParams(filters: DashboardFilters) {
  return new URLSearchParams({
    year: String(filters.year),
    month: String(filters.month),
    region: filters.region,
    force_id: filters.policeForce,
    neighbourhood_id: filters.neighbourhood,
    category: filters.category,
  });
}

export async function getDashboardData(
  filters: DashboardFilters, signal?: AbortSignal
): Promise<DashboardData> {
  const data = await getJson<DashboardData>(`/api/crime/dashboard?${queryParams(filters)}`, signal);
  if (!data?.summary || !data.coverage || !Array.isArray(data.categories) ||
      !Array.isArray(data.locations) || !Array.isArray(data.monthlyTrend) ||
      !Array.isArray(data.regionalComparison) || !Array.isArray(data.forceComparison)) {
    throw new Error("API dashboard does not match the Gold-layer frontend contract.");
  }
  return data;
}

export async function getCrimeHotspots(
  filters: DashboardFilters, signal?: AbortSignal
): Promise<CrimeLocation[]> {
  return getJson<CrimeLocation[]>(`/api/crime/hotspots?${queryParams(filters)}`, signal);
}
