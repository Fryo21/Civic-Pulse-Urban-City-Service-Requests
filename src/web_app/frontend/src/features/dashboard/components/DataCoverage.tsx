import type { DataCoverage as Coverage } from "../types/dashboard";

export default function DataCoverage({ data }: { data: Coverage | null }) {
  const percent = data && data.totalCrimes > 0 ? data.mappedCrimes / data.totalCrimes * 100 : null;
  return (
    <div className="coverage-grid">
      <div><span>Regions with records</span><strong>{data?.regionsWithRecords ?? "—"}</strong></div>
      <div><span>Forces with records</span><strong>{data?.forcesWithRecords ?? "—"}</strong></div>
      <div><span>Neighbourhoods with records</span><strong>{data?.neighbourhoodsWithRecords ?? "—"}</strong></div>
      <div><span>Records with coordinates</span><strong>{percent === null ? "—" : percent.toFixed(1) + "%"}</strong></div>
      <small>Coverage describes records in the current selection, not ingestion completion.</small>
    </div>
  );
}
