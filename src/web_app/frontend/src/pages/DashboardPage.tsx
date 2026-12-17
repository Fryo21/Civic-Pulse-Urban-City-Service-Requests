import { useCallback, useMemo, useState } from "react";

import CrimeCategoryChart from "../features/dashboard/components/CrimeCategoryChart";
import CrimeTrendChart from "../features/dashboard/components/CrimeTrendChart";
import DashboardFilters from "../features/dashboard/components/DashboardFilters";
import MetricCard from "../features/dashboard/components/MetricCard";
import Panel from "../features/dashboard/components/Panel";
import CrimeMap from "../features/dashboard/components/CrimeMap";
import RegionalComparison from "../features/dashboard/components/RegionalComparison";
import PoliceForceTable from "../features/dashboard/components/PoliceForceTable";
import DataCoverage from "../features/dashboard/components/DataCoverage";
import { useApiResource } from "../features/dashboard/hooks/useApiResource";

import {
  getCrimeHotspots,
  getCrimeMetadata,
  getDashboardData,
} from "../features/dashboard/services/dashboardService";

import type {
  CrimeLocation,
  DashboardFilters as Filters,
} from "../features/dashboard/types/dashboard";

type Status = "idle" | "loading" | "success" | "error";
const EMPTY_LOCATIONS: CrimeLocation[] = [];

function emptyMessage(status: Status) {
  switch (status) {
    case "loading": return "Loading crime data...";
    case "error": return "Unable to retrieve crime data.";
    case "success": return "No records for the selected filters.";
    default: return "Waiting for available data.";
  }
}

export default function DashboardPage() {
  const [selectedFilters, setSelectedFilters] = useState<Filters | null>(null);
  const [attempt, setAttempt] = useState(0);
  const [focusedLocation, setFocusedLocation] = useState<CrimeLocation | null>(null);
  const [mapMode, setMapMode] = useState<"heatmap" | "points">("heatmap");

  // Discover what data actually exists in the database, then open on the
  // most recent period available rather than any hardcoded default.
  // Mock mode supplies an equivalent set of fictional reporting periods.
  const metadataResource = useApiResource(`metadata-${attempt}`, getCrimeMetadata);
  const metadata = metadataResource.status === "success" ? metadataResource.data : null;

  const filters = useMemo<Filters | null>(() => {
    if (!metadata?.latest) return null;
    if (selectedFilters && metadata.monthsByYear[selectedFilters.year]?.includes(selectedFilters.month)) {
      const region = metadata.regions.includes(selectedFilters.region) ? selectedFilters.region : "all";
      const force = metadata.forces.find(item =>
        item.id === selectedFilters.policeForce && (region === "all" || item.region === region));
      const neighbourhood = metadata.neighbourhoods.find(item =>
        item.id === selectedFilters.neighbourhood && item.forceId === force?.id);
      return {
        ...selectedFilters, region,
        policeForce: force?.id ?? "all",
        neighbourhood: neighbourhood?.id ?? "all",
        category: metadata.categories.includes(selectedFilters.category) ? selectedFilters.category : "all",
      };
    }
    return {
      policeForce: "all", region: "all", neighbourhood: "all", category: "all",
      year: metadata.latest.year, month: metadata.latest.month,
    };
  }, [metadata, selectedFilters]);

  const key = filters ? JSON.stringify([attempt, filters]) : null;
  const loadDashboard = useCallback((signal: AbortSignal) => {
    if (!filters) return Promise.reject(new Error("No reporting period."));
    return getDashboardData(filters, signal);
  }, [filters]);
  const dashboardResource = useApiResource(key, loadDashboard);
  const data = dashboardResource.status === "success" ? dashboardResource.data : null;

  // Kept separate from the dashboard fetch so hotspot failures do not
  // hide the summary, rankings or charts.
  const loadHotspots = useCallback((signal: AbortSignal) => {
    if (!filters) return Promise.reject(new Error("No reporting period."));
    return getCrimeHotspots(filters, signal);
  }, [filters]);
  const hotspotResource = useApiResource(key, loadHotspots);
  const hotspots = hotspotResource.status === "success" ? hotspotResource.data : EMPTY_LOCATIONS;

  function updateFilters(nextFilters: Filters) {
    const monthsForNextYear = metadata?.monthsByYear[nextFilters.year] ?? [];
    if (!monthsForNextYear.length) return;
    const stillValid = monthsForNextYear.includes(nextFilters.month);

    // The year changed — snap the month to a valid one for that year
    // instead of carrying over a month that may not exist there.
    setSelectedFilters({
      ...nextFilters,
      month: stillValid ? nextFilters.month : monthsForNextYear[monthsForNextYear.length - 1],
    });
    setFocusedLocation(null);
  }

  function selectRegion(region: string) {
    if (filters) updateFilters({...filters, region, policeForce: "all", neighbourhood: "all"});
  }

  function selectForce(forceId: string) {
    const force = metadata?.forces.find(item => item.id === forceId);
    if (filters && force) updateFilters({...filters, region: force.region, policeForce: forceId, neighbourhood: "all"});
  }

  function resetGeography() {
    if (filters) updateFilters({...filters, region: "all", policeForce: "all", neighbourhood: "all"});
  }

  const summary = data?.summary;
  const trendData = data?.monthlyTrend ?? [];
  const total = summary?.totalCrimes ?? 0;
  const change = summary?.monthOnMonthChange;
  const changeText = change == null ? "—" : `${change > 0 ? "+" : ""}${change.toFixed(1)}%`;
  const forceName = metadata?.forces.find(force => force.id === filters?.policeForce)?.name;
  const neighbourhoodName = metadata?.neighbourhoods.find(n => n.id === filters?.neighbourhood)?.name;
  const geoScope = ["England", filters?.region !== "all" ? filters?.region : null, forceName, neighbourhoodName].filter(Boolean).join(" / ");
  const hasError = [metadataResource.status, dashboardResource.status, hotspotResource.status].includes("error");
  const isLoading = [metadataResource.status, dashboardResource.status, hotspotResource.status].includes("loading");
  const statusMessage = hasError ? "Some crime data is unavailable."
    : isLoading ? "Retrieving crime data..." : !filters ? "No reporting periods available." : "Data available";

  // Render the full dashboard even if the API is unavailable.
  return (
    <main className="dashboard">
      <header className="dashboard-header">
        <div><span className="dashboard-eyebrow">CIVICPULSE</span><span className="dashboard-subtitle">England Crime Intelligence</span></div>
        <div className="data-date">
          <span>Data period</span>
          <strong>{filters ? `${filters.year} / ${String(filters.month).padStart(2, "0")}` : "Not available"}</strong>
        </div>
      </header>

     
      <div className={`dashboard-status ${hasError ? "is-error" : ""}`} role="status">
        <span>{statusMessage}</span>
        {hasError && <button type="button" className="retry-button" onClick={() => {setFocusedLocation(null); setAttempt(value => value + 1);}}>Retry connection</button>}
      </div>

      <DashboardFilters filters={filters} metadata={metadata} onChange={updateFilters} />

      <div className="geography-scope">
        <span>{geoScope || "England"}</span>
        {filters && filters.region !== "all" && <button type="button" className="retry-button" onClick={resetGeography}>Reset geography</button>}
      </div>

      <section className="metric-grid">
        <MetricCard label="Total recorded crimes" value={summary?.totalCrimes.toLocaleString() ?? "—"} />
        <MetricCard label="Month-on-month change" value={changeText}
          detail={summary?.previousMonthCrimes != null ? `Previous month: ${summary.previousMonthCrimes.toLocaleString()}` : "No comparable count"} />
        <MetricCard label="Leading crime category" value={summary?.topCategory ?? "—"}
          detail={data?.categories[0] && total > 0 ? `${(data.categories[0].count / total * 100).toFixed(1)}% of selected crimes` : undefined} />
        <MetricCard label="Unique recorded locations" value={summary?.uniqueStreets.toLocaleString() ?? "—"}
          detail="Distinct valid street IDs" />
      </section>

      <section className="dashboard-grid">
        <Panel title="Crime hotspots" className="map-panel">
          <CrimeMap locations={hotspots} mapMode={mapMode} category={filters?.category ?? "all"}
            scopeKey={key ?? "idle"} focusLocation={focusedLocation} />
          {!hotspots.length && <p className="map-data-status">{emptyMessage(hotspotResource.status)}</p>}
          <div className="map-footer">
            <div className="map-switch">
              <button type="button" className={mapMode === "heatmap" ? "active" : ""} onClick={() => setMapMode("heatmap")}>Heatmap</button>
              <button type="button" className={mapMode === "points" ? "active" : ""} onClick={() => setMapMode("points")}>Points</button>
            </div>
            <small>{mapMode === "heatmap" ? "Intensity relative to the current selection" : "Point size relative to location count"}</small>
          </div>
        </Panel>

        <Panel title="Regional comparison" className="regions-panel">
          {data?.regionalComparison.length ? <RegionalComparison rows={data.regionalComparison} total={total} onSelect={selectRegion} />
            : <div className="panel-empty-state">{emptyMessage(dashboardResource.status)}</div>}
        </Panel>

        <Panel title="Crimes by category" className="category-panel">
          {data?.categories.length ? <CrimeCategoryChart data={data.categories} />
            : <div className="panel-empty-state">{emptyMessage(dashboardResource.status)}</div>}
        </Panel>

        <Panel title="Crime trend · Rolling 12 months" className="distribution-panel">
          {trendData.some(row => row.count !== null) ? <CrimeTrendChart data={trendData} />
            : <div className="panel-empty-state">{emptyMessage(dashboardResource.status)}</div>}
        </Panel>

        <Panel title="Police force comparison" className="forces-panel">
          {data?.forceComparison.length ? <PoliceForceTable rows={data.forceComparison} total={total} onSelect={selectForce} />
            : <div className="panel-empty-state">{emptyMessage(dashboardResource.status)}</div>}
        </Panel>

        <Panel title="Top crime locations" className="locations-panel">
          {data?.locations.length ? (
            <div className="location-list">
              {data.locations.map((location, index) => (
                <button type="button" className="location-row"
                  key={`${location.streetId}-${location.latitude}-${location.longitude}-${index}`}
                  onClick={() => setFocusedLocation({...location})}>
                  <span className="location-position">{String(index + 1).padStart(2, "0")}</span>
                  <div><strong>{location.street}</strong><span>{location.latitude.toFixed(4)}, {location.longitude.toFixed(4)}</span></div>
                  <strong>{location.count.toLocaleString()}</strong>
                </button>
              ))}
            </div>
          ) : <div className="panel-empty-state">{emptyMessage(dashboardResource.status)}</div>}
        </Panel>

        <Panel title="Data coverage" className="coverage-panel"><DataCoverage data={data?.coverage ?? null} /></Panel>
      </section>
    </main>
  );
}
