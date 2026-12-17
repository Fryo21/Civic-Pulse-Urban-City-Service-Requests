import SearchableSelect from "../../../components/SearchableSelect";
import { MONTHS } from "../constants";
import type { DashboardFilters as Filters, CrimeMetadata } from "../types/dashboard";

interface DashboardFiltersProps {
  filters: Filters | null;
  metadata: CrimeMetadata | null;
  onChange: (filters: Filters) => void;
}

export default function DashboardFilters({
  filters,
  metadata,
  onChange,
}: DashboardFiltersProps) {
  const forces = (metadata?.forces ?? []).filter(force =>
    filters?.region === "all" || force.region === filters?.region
  );
  const neighbourhoods = (metadata?.neighbourhoods ?? []).filter(n =>
    n.forceId === filters?.policeForce
  );
  const monthsForYear = filters ? metadata?.monthsByYear[filters.year] ?? [] : [];

  function update(patch: Partial<Filters>) {
    if (filters) onChange({ ...filters, ...patch });
  }

  return (
    <section className="dashboard-filters">
      <div className="dashboard-filters-title">
        <span>DASHBOARD</span>
        <h2>Crime Intelligence</h2>
        <small>England · Recorded crime</small>
      </div>

      <fieldset className="dashboard-filters-controls" disabled={!filters}>
        <label>
          Year
          <select value={filters?.year ?? ""} onChange={event => update({year: Number(event.target.value)})}>
            {!filters && <option value="">No data available</option>}
            {(metadata?.years ?? []).map(year => <option key={year} value={year}>{year}</option>)}
          </select>
        </label>

        <label>
          Month
          <SearchableSelect
            options={monthsForYear.map(month => ({
              value: String(month),
              label: MONTHS.find(option => option.value === month)?.label ?? String(month),
            }))}
            value={filters ? String(filters.month) : ""}
            placeholder={filters ? "Search month..." : "No data available"}
            onChange={value => update({month: Number(value)})}
          />
        </label>

        <label>
          Region
          <select value={filters?.region ?? "all"} onChange={event =>
            update({region: event.target.value, policeForce: "all", neighbourhood: "all"})
          }>
            <option value="all">All regions</option>
            {(metadata?.regions ?? []).map(region => <option key={region}>{region}</option>)}
          </select>
        </label>

        <label>
          Police Force
          <select value={filters?.policeForce ?? "all"} onChange={event => {
            const force = forces.find(item => item.id === event.target.value);
            update({policeForce: event.target.value, neighbourhood: "all", ...(force ? {region: force.region} : {})});
          }}>
            <option value="all">All forces</option>
            {forces.map(force => <option key={force.id} value={force.id}>{force.name}</option>)}
          </select>
        </label>

        <label>
          Neighbourhood
          <select disabled={!filters || filters.policeForce === "all"} value={filters?.neighbourhood ?? "all"}
            onChange={event => update({neighbourhood: event.target.value})}>
            <option value="all">All neighbourhoods</option>
            {neighbourhoods.map(n => <option key={n.id} value={n.id}>{n.name}</option>)}
          </select>
        </label>

        <label>
          Crime category
          <select value={filters?.category ?? "all"} onChange={event => update({category: event.target.value})}>
            <option value="all">All categories</option>
            {(metadata?.categories ?? []).map(category => <option key={category}>{category}</option>)}
          </select>
        </label>
      </fieldset>
    </section>
  );
}
