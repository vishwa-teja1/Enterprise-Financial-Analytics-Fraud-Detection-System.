import { useEffect, useState } from 'react';
import api from '../services/api';

export default function AuditLogsPage() {
  const [logs, setLogs] = useState<any[]>([]);

  useEffect(() => {
    api.get('/audit-logs').then((res) => setLogs(res.data));
  }, []);

  return (
    <div className="bg-[#111827] border border-slate-800/80 rounded-xl overflow-hidden">
      <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white">System Audit Trail</h2>
        <button
          onClick={async () => {
            await api.delete('/audit-logs');
            setLogs([]);
          }}
          className="px-3 py-1.5 rounded-lg bg-red-600/20 hover:bg-red-600/30 border border-red-500/30 text-xs font-medium text-red-400"
        >
          Clear History
        </button>
      </div>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#0d1424] text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Timestamp</th>
              <th className="px-4 py-3">User ID</th>
              <th className="px-4 py-3">Action</th>
              <th className="px-4 py-3">Resource</th>
              <th className="px-4 py-3">Result</th>
              <th className="px-4 py-3">Details</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {logs.map((l) => (
              <tr key={l.id}>
                <td className="px-4 py-3 text-slate-400">{new Date(l.timestamp).toLocaleString()}</td>
                <td className="px-4 py-3 font-mono">{l.user_id ?? '—'}</td>
                <td className="px-4 py-3 font-mono text-blue-400">{l.action}</td>
                <td className="px-4 py-3">{l.resource_type} {l.resource_id ? `#${l.resource_id}` : ''}</td>
                <td className="px-4 py-3">
                  <span className={l.result === 'Success' ? 'text-emerald-400' : 'text-red-400'}>{l.result}</span>
                </td>
                <td className="px-4 py-3 text-slate-300">{l.details}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
