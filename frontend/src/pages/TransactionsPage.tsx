import { useEffect, useState, ChangeEvent } from 'react';
import { Upload, Download, Play, Search, Trash2 } from 'lucide-react';
import api from '../services/api';

export default function TransactionsPage() {
  const [data, setData] = useState<any>({ items: [], total: 0, page: 1, total_pages: 1 });
  const [search, setSearch] = useState('');
  const [riskLevel, setRiskLevel] = useState('');
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState('');

  const fetchTransactions = async () => {
    const params: any = { page, page_size: 15 };
    if (search) params.search = search;
    if (riskLevel) params.risk_level = riskLevel;
    const res = await api.get('/transactions', { params });
    setData(res.data);
  };

  useEffect(() => {
    fetchTransactions();
  }, [page, riskLevel]);

  const handleUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await api.post('/datasets/upload', formData);
      setMessage(`Uploaded ${res.data.filename}: ${res.data.processed_records}/${res.data.total_records} processed.`);
      fetchTransactions();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || 'Upload failed');
    }
  };

  const handleBatchPredict = async () => {
    try {
      const res = await api.post('/fraud/batch-predict');
      setMessage(res.data.message);
      fetchTransactions();
    } catch (err: any) {
      setMessage(err.response?.data?.detail || 'Batch prediction failed');
    }
  };

  const handleExport = async () => {
    const res = await api.get('/transactions/export', { responseType: 'blob' });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = 'transactions_export.csv';
    a.click();
  };

  const riskBadge = (risk?: string) => {
    if (risk === 'High') return 'bg-red-500/15 text-red-400 border-red-500/30';
    if (risk === 'Medium') return 'bg-amber-500/15 text-amber-400 border-amber-500/30';
    if (risk === 'Low') return 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
    return 'bg-slate-700/40 text-slate-400 border-slate-700';
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              placeholder="Search ID, account, location..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && fetchTransactions()}
              className="pl-9 pr-3 py-2 rounded-lg bg-[#111827] border border-slate-800 text-sm text-white focus:outline-none focus:border-blue-500"
            />
          </div>
          <select
            value={riskLevel}
            onChange={(e) => { setRiskLevel(e.target.value); setPage(1); }}
            className="px-3 py-2 rounded-lg bg-[#111827] border border-slate-800 text-sm text-white"
          >
            <option value="">All Risk Levels</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>
        </div>

        <div className="flex items-center gap-2">
          <label className="cursor-pointer inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200">
            <Upload className="w-3.5 h-3.5" />
            Upload CSV/Excel
            <input type="file" accept=".csv,.xlsx,.xls" className="hidden" onChange={handleUpload} />
          </label>
          <button
            onClick={handleBatchPredict}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-xs font-medium text-white"
          >
            <Play className="w-3.5 h-3.5" />
            Score Unscored
          </button>
          <button
            onClick={handleExport}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium text-slate-200"
          >
            <Download className="w-3.5 h-3.5" />
            Export CSV
          </button>
          <button
            onClick={async () => {
              const res = await api.delete('/transactions');
              setMessage(res.data.message);
              fetchTransactions();
            }}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-lg bg-red-600/20 hover:bg-red-600/30 border border-red-500/30 text-xs font-medium text-red-400"
          >
            <Trash2 className="w-3.5 h-3.5" />
            Clear All
          </button>
        </div>
      </div>

      {message && (
        <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/30 text-blue-300 text-xs">
          {message}
        </div>
      )}

      <div className="bg-[#111827] border border-slate-800/80 rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0d1424] text-slate-400 border-b border-slate-800">
              <tr>
                <th className="px-4 py-3 font-medium">Transaction ID</th>
                <th className="px-4 py-3 font-medium">Amount</th>
                <th className="px-4 py-3 font-medium">Type</th>
                <th className="px-4 py-3 font-medium">Location</th>
                <th className="px-4 py-3 font-medium">Merchant</th>
                <th className="px-4 py-3 font-medium">Risk Score</th>
                <th className="px-4 py-3 font-medium">Classification</th>
                <th className="px-4 py-3 font-medium text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {data.items.map((t: any) => (
                <tr key={t.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3 font-mono text-slate-200">{t.transaction_id}</td>
                  <td className="px-4 py-3 font-medium text-white">${t.amount.toLocaleString()}</td>
                  <td className="px-4 py-3 text-slate-300">{t.transaction_type}</td>
                  <td className="px-4 py-3 text-slate-300">{t.location}</td>
                  <td className="px-4 py-3 text-slate-300">{t.merchant_category}</td>
                  <td className="px-4 py-3 font-mono text-slate-200">{t.risk_score ?? '—'}</td>
                  <td className="px-4 py-3">
                    <span className={`px-2 py-0.5 rounded-full border text-[11px] ${riskBadge(t.risk_classification)}`}>
                      {t.risk_classification || 'Unscored'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={async () => {
                        await api.delete(`/transactions/${t.id}`);
                        fetchTransactions();
                      }}
                      title="Delete transaction"
                      className="p-1.5 rounded text-slate-400 hover:text-red-400 hover:bg-slate-800"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
              {data.items.length === 0 && (
                <tr>
                  <td colSpan={7} className="px-4 py-8 text-center text-slate-400">
                    No transactions found. Upload a CSV/Excel dataset to begin.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs text-slate-400">
        <span>Total: {data.total} records</span>
        <div className="flex items-center gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="px-3 py-1.5 rounded bg-slate-800 disabled:opacity-40"
          >
            Previous
          </button>
          <span>Page {data.page} of {data.total_pages}</span>
          <button
            disabled={page >= data.total_pages}
            onClick={() => setPage((p) => p + 1)}
            className="px-3 py-1.5 rounded bg-slate-800 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  );
}
