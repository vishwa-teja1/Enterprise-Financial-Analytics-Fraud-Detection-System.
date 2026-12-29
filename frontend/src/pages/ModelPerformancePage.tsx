import { useEffect, useState } from 'react';
import api from '../services/api';

export default function ModelPerformancePage() {
  const [registry, setRegistry] = useState<any>(null);
  const [error, setError] = useState('');

  useEffect(() => {
    api
      .get('/models/performance')
      .then((res) => setRegistry(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Model metrics unavailable'));
  }, []);

  if (error) {
    return <div className="p-4 rounded-xl bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs">{error}</div>;
  }
  if (!registry) {
    return <div className="text-xs text-slate-400">Loading model evaluations...</div>;
  }

  const models = Object.entries(registry.evaluations || {});

  return (
    <div className="space-y-6">
      <div className="bg-[#111827] border border-slate-800/80 rounded-xl p-5 flex items-center justify-between">
        <div>
          <div className="text-xs text-slate-400">Active Production Model</div>
          <div className="text-lg font-semibold text-blue-400 mt-0.5 uppercase">{registry.best_model}</div>
        </div>
        <div className="text-xs text-slate-400">Trained: {new Date(registry.trained_at).toLocaleString()}</div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {models.map(([name, metrics]: any) => {
          const test = metrics.test;
          return (
            <div key={name} className="bg-[#111827] border border-slate-800/80 rounded-xl p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-semibold text-white uppercase">{name.replace('_', ' ')}</h3>
                {name === registry.best_model && (
                  <span className="px-2 py-0.5 rounded-full bg-blue-500/20 text-blue-400 text-[10px]">Selected</span>
                )}
              </div>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div className="p-2 rounded bg-[#0a0f1c]">
                  <div className="text-slate-400">PR-AUC</div>
                  <div className="font-mono text-white font-semibold">{test.pr_auc}</div>
                </div>
                <div className="p-2 rounded bg-[#0a0f1c]">
                  <div className="text-slate-400">ROC-AUC</div>
                  <div className="font-mono text-white font-semibold">{test.roc_auc}</div>
                </div>
                <div className="p-2 rounded bg-[#0a0f1c]">
                  <div className="text-slate-400">F1-Score</div>
                  <div className="font-mono text-white font-semibold">{test.f1_score}</div>
                </div>
                <div className="p-2 rounded bg-[#0a0f1c]">
                  <div className="text-slate-400">Recall / Prec</div>
                  <div className="font-mono text-white font-semibold">{test.recall} / {test.precision}</div>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
