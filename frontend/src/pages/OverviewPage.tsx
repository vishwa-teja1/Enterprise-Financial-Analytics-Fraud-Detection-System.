import { useEffect, useState } from 'react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import api from '../services/api';

const RISK_COLORS: Record<string, string> = {
  High: '#ef4444',
  Medium: '#f59e0b',
  Low: '#10b981',
  Unscored: '#64748b',
};

export default function OverviewPage() {
  const [overview, setOverview] = useState<any>(null);
  const [trends, setTrends] = useState<any>(null);
  const [riskDist, setRiskDist] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get('/analytics/overview'),
      api.get('/analytics/trends'),
      api.get('/analytics/risk-distribution'),
    ])
      .then(([ov, tr, rd]) => {
        setOverview(ov.data);
        setTrends(tr.data);
        setRiskDist(rd.data);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-sm text-slate-400">Loading financial analytics...</div>;
  }

  const kpis = [
    { label: 'Total Transactions', value: overview?.total_transactions?.toLocaleString() ?? '0' },
    { label: 'Total Value', value: `$${(overview?.total_transaction_value ?? 0).toLocaleString()}` },
    { label: 'Flagged Transactions', value: overview?.flagged_transactions?.toLocaleString() ?? '0', accent: 'text-amber-400' },
    { label: 'High-Risk Transactions', value: overview?.high_risk_transactions?.toLocaleString() ?? '0', accent: 'text-red-400' },
    { label: 'Confirmed Fraud', value: overview?.confirmed_fraud_cases?.toLocaleString() ?? '0', accent: 'text-red-400' },
    { label: 'Suspicious Value', value: `$${(overview?.total_suspicious_value ?? 0).toLocaleString()}`, accent: 'text-amber-400' },
    { label: 'Detection Rate', value: `${overview?.fraud_detection_rate ?? 0}%`, accent: 'text-blue-400' },
    { label: 'Avg Transaction', value: `$${(overview?.average_transaction_value ?? 0).toLocaleString()}` },
  ];

  return (
    <div className="space-y-6">
      {/* KPI Grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {kpis.map((k) => (
          <div key={k.label} className="bg-[#111827] border border-slate-800/80 rounded-xl p-4">
            <div className="text-xs text-slate-400">{k.label}</div>
            <div className={`text-2xl font-semibold mt-1 ${k.accent || 'text-white'}`}>{k.value}</div>
          </div>
        ))}
      </div>

      {/* Charts Row 1 */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-[#111827] border border-slate-800/80 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-200 mb-4">Daily Transaction & Flagged Trends</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trends?.daily_trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b' }} />
                <Area type="monotone" dataKey="total" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.15} name="Total" />
                <Area type="monotone" dataKey="flagged" stroke="#ef4444" fill="#ef4444" fillOpacity={0.2} name="Flagged" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-200 mb-4">Risk Distribution</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie data={riskDist} dataKey="count" nameKey="risk_level" cx="50%" cy="50%" innerRadius={50} outerRadius={80} paddingAngle={3}>
                  {riskDist.map((entry, idx) => (
                    <Cell key={idx} fill={RISK_COLORS[entry.risk_level] || '#64748b'} />
                  ))}
                </Pie>
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b' }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Charts Row 2 */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-200 mb-4">Transactions by Type</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trends?.by_type || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="type" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b' }} />
                <Bar dataKey="total" fill="#3b82f6" name="Total" radius={[4, 4, 0, 0]} />
                <Bar dataKey="flagged" fill="#ef4444" name="Flagged" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-slate-200 mb-4">High-Risk Merchant Categories</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={trends?.by_merchant || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis dataKey="category" type="category" stroke="#94a3b8" fontSize={11} width={110} />
                <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#1e293b' }} />
                <Bar dataKey="high_risk" fill="#ef4444" name="High Risk" radius={[0, 4, 4, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
