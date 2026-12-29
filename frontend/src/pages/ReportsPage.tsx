import { useEffect, useState } from 'react';
import { Download, FilePlus } from 'lucide-react';
import api from '../services/api';

export default function ReportsPage() {
  const [reports, setReports] = useState<any[]>([]);
  const [format, setFormat] = useState('PDF');
  const [title, setTitle] = useState('EFAD Executive Fraud & Analytics Report');

  const loadReports = () => api.get('/reports').then((res) => setReports(res.data));

  useEffect(() => {
    loadReports();
  }, []);

  const generateReport = async () => {
    await api.post('/reports/generate', { title, report_format: format });
    loadReports();
  };

  const downloadReport = async (id: number, fmt: string) => {
    const res = await api.get(`/reports/${id}/download`, { responseType: 'blob' });
    const ext = fmt === 'Excel' ? 'xlsx' : fmt.toLowerCase();
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const a = document.createElement('a');
    a.href = url;
    a.download = `efad_report_${id}.${ext}`;
    a.click();
  };

  return (
    <div className="space-y-6">
      <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5 flex flex-wrap items-end gap-4">
        <div className="flex-1 min-w-[220px]">
          <label className="block text-xs text-slate-400 mb-1">Report Title</label>
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full px-3 py-2 rounded-lg bg-[#0a0f1c] border border-slate-700 text-sm text-white"
          />
        </div>
        <div>
          <label className="block text-xs text-slate-400 mb-1">Format</label>
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value)}
            className="px-3 py-2 rounded-lg bg-[#0a0f1c] border border-slate-700 text-sm text-white"
          >
            <option value="PDF">PDF</option>
            <option value="CSV">CSV</option>
            <option value="Excel">Excel (.xlsx)</option>
          </select>
        </div>
        <button
          onClick={generateReport}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-sm font-medium text-white"
        >
          <FilePlus className="w-4 h-4" />
          Generate Report
        </button>
      </div>

      <div className="bg-[#111827] border border-slate-800/80 rounded-xl overflow-hidden">
        <table className="w-full text-left text-xs">
          <thead className="bg-[#0d1424] text-slate-400 border-b border-slate-800">
            <tr>
              <th className="px-4 py-3">Title</th>
              <th className="px-4 py-3">Format</th>
              <th className="px-4 py-3">Generated At</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {reports.map((r) => (
              <tr key={r.id}>
                <td className="px-4 py-3 text-slate-200 font-medium">{r.title}</td>
                <td className="px-4 py-3">{r.report_format}</td>
                <td className="px-4 py-3 text-slate-400">{new Date(r.generated_at).toLocaleString()}</td>
                <td className="px-4 py-3 text-right">
                  <button
                    onClick={() => downloadReport(r.id, r.report_format)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-200"
                  >
                    <Download className="w-3.5 h-3.5" />
                    Download
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
