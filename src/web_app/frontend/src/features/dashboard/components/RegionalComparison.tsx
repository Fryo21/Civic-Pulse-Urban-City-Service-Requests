import type { GeographicComparison } from "../types/dashboard";

interface Props {
  rows: GeographicComparison[];
  total: number;
  onSelect: (region: string) => void;
}

export default function RegionalComparison({ rows, total, onSelect }: Props) {
  return (
    <div className="regional-list">
      {rows.map(row => {
        const share = total > 0 ? row.count / total * 100 : 0;
        return (
          <button className="regional-row" type="button" key={row.id} onClick={() => onSelect(row.id)}>
            <div className="regional-label"><strong>{row.name}</strong><span>{row.count.toLocaleString()}</span></div>
            <div className="regional-track"><div style={{width: `${share}%`}} /></div>
            <small>{share.toFixed(1)}% of selected total</small>
          </button>
        );
      })}
    </div>
  );
}
