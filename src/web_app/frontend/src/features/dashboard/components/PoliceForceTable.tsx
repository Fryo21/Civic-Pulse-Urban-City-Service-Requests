import type { GeographicComparison } from "../types/dashboard";

interface Props {
  rows: GeographicComparison[];
  total: number;
  onSelect: (forceId: string) => void;
}

export default function PoliceForceTable({rows, total, onSelect}: Props) {
  return (
    <div className="force-table-scroll">
      <table className="force-table">
        <thead><tr><th scope="col">Police force</th><th scope="col">Recorded crimes</th><th scope="col">Share of selection</th><th scope="col">Monthly change</th></tr></thead>
        <tbody>{rows.map(row => (
          <tr key={row.id}>
            <td><button type="button" onClick={() => onSelect(row.id)}>{row.name}</button></td>
            <td>{row.count.toLocaleString()}</td>
            <td>{total > 0 ? (row.count / total * 100).toFixed(1) + "%" : "—"}</td>
            <td>{row.change === null ? "—" : (row.change > 0 ? "+" : "") + row.change.toFixed(1) + "%"}</td>
          </tr>
        ))}</tbody>
      </table>
    </div>
  );
}
