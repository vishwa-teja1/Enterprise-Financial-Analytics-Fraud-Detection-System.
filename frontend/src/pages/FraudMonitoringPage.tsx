import { useEffect, useState } from 'react';
import api from '../services/api';

export default function FraudMonitoringPage() {
  const [investigations, setInvestigations] = useState<any[]>([]);
  const [selectedTxnId, setSelectedTxnId] = useState<number | null>(null);
  const [explanation, setExplanation] = useState<any>(null);

  const loadInvestigations = async () => {
    const res = await api.get('/investigations');
    setInvestigations(res.data);
  };

  useEffect(() => {
    loadInvestigations();
  }, []);

  const viewExplanation = async (txnId: number) => {
    setSelectedTxnId(txnId);
    try {
      const res = await api.get(`/fraud/predictions/${txnId}/explanation`);
      setExplanation(res.data);
    } catch {
      setExplanation(null);
    }
  };

  const updateStatus = async (invId: number, status: string) => {
    await api.patch(`/investigations/${invId}`, { status });
    loadInvestigations();
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      <div className="lg:col-span-2 bg-[#111827] border border-slate-800/80 rounded-xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-800 flex items-center justify-between">
          <h2 className="text-sm font-semibold text-white">Suspicious Transaction Queue</h2>
          <span className="text-xs text-slate-400">{investigations.length} flagged cases</span>
        </div>
        <div className="divide-y divide-slate-800/60">
          {investigations.map((inv) => (
            <div key={inv.id} className="p-4 flex flex-wrap items-center justify-between gap-3 hover:bg-slate-800/20">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-white">{inv.transaction_code}</span>
                  <span className={`px-2 py-0.5 rounded-full text-[11px] ${
                    inv.risk_classification === 'High' ? 'bg-red-500/15 text-red-400' : 'bg-amber-500/15 text-amber-400'
                  }`}>
                    Score: {inv.risk_score}/100 ({inv.risk_classification})
                  </span>
                </div>
                <div className="text-xs text-slate-400 mt-1">Amount: ${inv.amount?.toLocaleString()}</div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  onClick={() => viewExplanation(inv.transaction_id)}
                  className="px-2.5 py-1.5 rounded bg-blue-600/20 text-blue-400 hover:bg-blue-600/30 text-xs"
                >
                  Explain (SHAP)
                </button>
                <select
                  value={inv.status}
                  onChange={(e) => updateStatus(inv.id, e.target.value)}
                  className="px-2.5 py-1.5 rounded bg-[#0a0f1c] border border-slate-700 text-xs text-slate-200"
                >
                  <option value="New">New</option>
                  <option value="Under Investigation">Under Investigation</option>
                  <option value="Confirmed Fraud">Confirmed Fraud</option>
                  <option value="False Positive">False Positive</option>
                  <option value="Resolved">Resolved</option>
                </select>
              </div>
            </div>
          ))}
          {investigations.length === 0 && (
            <div className="p-8 text-center text-xs text-slate-400">
              No flagged investigations yet. Score transactions to populate alerts.
            </div>
          )}
        </div>
      </div>

      {/* SHAP Explanation Panel */}
      <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5">
        <h2 className="text-sm font-semibold text-white mb-3">Explainable AI (SHAP)</h2>
        {!selectedTxnId ? (
          <p className="text-xs text-slate-400">Select a flagged transaction to inspect its SHAP feature contributions.</p>
        ) : !explanation ? (
          <p className="text-xs text-slate-400">No SHAP explanation available for this transaction.</p>
        ) : (
          <div className="space-y-4">
            <div className="p-3 rounded-lg bg-[#0a0f1c] border border-slate-800">
              <div className="text-xs text-slate-400">Fraud Probability</div>
              <div className="text-lg font-semibold text-white">{(explanation.fraud_probability * 100).toFixed(1)}%</div>
              <div className="text-xs text-slate-400 mt-1">Model: {explanation.explanation?.model_identifier}</div>
            </div>

            <div className="space-y-2">
              <div className="text-xs font-medium text-slate-300">Top 5 Contributing Factors</div>
              {(explanation.explanation?.top_factors || []).map((f: any, idx: number) => (
                <div key={idx} className="p-2.5 rounded-lg bg-[#0a0f1c] border border-slate-800/80 flex items-center justify-between text-xs">
                  <span className="text-slate-200">{f.feature}</span>
                  <span className={f.contribution > 0 ? 'text-red-400 font-mono' : 'text-emerald-400 font-mono'}>
                    {f.contribution > 0 ? `+${f.contribution}` : f.contribution}
                  </span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
