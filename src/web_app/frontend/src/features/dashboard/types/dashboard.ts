export interface DashboardFilters {
  policeForce: string;
  year: number;
  month: number;
  region: string;
  category: string;
  neighbourhood: string;
}

export interface PoliceForce {
  id: string;
  name: string;
  region: string;
}

export interface Neighbourhood {
  id: string;
  name: string;
  forceId: string;
}

export interface DashboardSummary {
  totalCrimes: number;
  topCategory: string | null;
  topLocation: string | null;
  uniqueStreets: number;
  previousMonthCrimes: number | null;
  monthOnMonthChange: number | null;
  mappedCrimes: number;
}

export interface CrimeCategory {
  category: string;
  count: number;
}

export interface CrimeLocation {
  street: string;
  latitude: number;
  longitude: number;
  count: number;
  streetId: string;
}

export interface CategoryMonthlyTrend {
  month: number;
  year: number;
  label: string;
  /** A missing reporting period is null, not zero. */
  count: number | null;
}

export interface GeographicComparison {
  id: string;
  name: string;
  count: number;
  change: number | null;
}

export interface DataCoverage {
  regionsWithRecords: number;
  forcesWithRecords: number;
  neighbourhoodsWithRecords: number;
  mappedCrimes: number;
  totalCrimes: number;
}

export interface DashboardData {
  summary: DashboardSummary;
  categories: CrimeCategory[];
  locations: CrimeLocation[];
  monthlyTrend: CategoryMonthlyTrend[];
  regionalComparison: GeographicComparison[];
  forceComparison: GeographicComparison[];
  coverage: DataCoverage;
}

export interface CrimeMetadata {
  years: number[];
  monthsByYear: Record<number, number[]>;
  categories: string[];
  latest: { year: number; month: number } | null;
  regions: string[];
  forces: PoliceForce[];
  neighbourhoods: Neighbourhood[];
  /** ISO time of last completed publication, if supplied. */
  completedAt: string | null;
}
