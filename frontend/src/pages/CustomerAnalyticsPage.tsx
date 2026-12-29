import { useEffect, useState } from 'react';
import api from '../services/api';

export default function CustomerAnalyticsPage() {
  const [customers, setCustomers] = useState<any[]>([]);

  useEffect(() => {
    api.get('/analytics/customer-behaviour').then((res) => setCustomers(res.data));
  }, []);

  return (
    <div className="bg-[#111827] border border-slate-800/80 rounded-xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-800">
        <h2 className="text-sm font-semibold text-white">Customer Behaviour & Anomaly Indicators</h2>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#0d1424] text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Customer Code</th>
              <th className="px-4 py-3">Transactions</th>
              <th className="px-4 py-3">Avg Amount</th>
              <th className="px-4 py-3">Max Amount</th>
              <th className="px-4 py-3">Total Spend</th>
              <th className="px-4 py-3">Locations</th>
              <th className="px-4 py-3">High-Risk Txns</th>
              <th className="px-4 py-3">Activity Flag</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {customers.map((c) => (
              <tr key={c.customer_id} className="hover:bg-slate-800/30">
                <td className="px-4 py-3 font-mono text-slate-200">{c.customer_code}</td>
                <td className="px-4 py-3">{c.transaction_count}</td>
                <td className="px-4 py-3">${c.avg_amount.toLocaleString()}</td>
                <td className="px-4 py-3">${c.max_amount.toLocaleString()}</td>
                <td className="px-4 py-3 font-medium text-white">${c.total_spend.toLocaleString()}</td>
                <td className="px-4 py-3">{c.unique_locations}</td>
                <td className="px-4 py-3 text-red-400 font-medium">{c.high_risk_count}</td>
                <td className="px-4 py-3">
                  <span className={`px-2 py-0.5 rounded-full text-[11px] ${
                    c.unusual_activity_flag ? 'bg-amber-500/15 text-amber-400' : 'bg-emerald-500/15 text-emerald-400'
                  }`}>
                    {c.unusual_activity_flag ? 'Unusual Pattern' : 'Normal'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
