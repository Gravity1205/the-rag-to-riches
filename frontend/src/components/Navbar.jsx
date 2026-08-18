import React from 'react';
import { Crown, Terminal, FileText, BarChart3, Sparkles } from 'lucide-react';

export default function Navbar({
  showDebug,
  setShowDebug,
  onOpenAblation,
  docCount,
  apiOnline
}) {
  return (
    <header className="sticky top-0 z-40 glass-panel border-b border-amber-600/30 px-6 py-3 flex items-center justify-between shadow-xl">
      {/* Brand Logo & Title */}
      <div className="flex items-center gap-3.5">
        <div className="h-11 w-11 rounded-2xl bg-gradient-to-tr from-amber-600 via-rose-700 to-amber-400 p-0.5 shadow-lg glow-gold">
          <div className="h-full w-full bg-slate-950 rounded-[14px] flex items-center justify-center">
            <Crown className="h-6 w-6 text-amber-400" />
          </div>
        </div>
        <div>
          <div className="flex items-center gap-2.5">
            <h1 className="font-bold text-xl gold-gradient-text tracking-wide font-serif-royal">
              RAG to RICHES
            </h1>
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-300 border border-amber-500/30 uppercase tracking-widest">
              Maximalist RAG
            </span>
          </div>
          <p className="text-xs text-amber-200/70 tracking-wide font-light">
            Retrieval Augmented Wealth of Knowledge & Precision Citations
          </p>
        </div>
      </div>

      {/* Control Actions & Status */}
      <div className="flex items-center gap-3">
        {/* API Health Badge */}
        <div className={`flex items-center gap-1.5 text-xs px-3.5 py-1.5 rounded-full border font-medium ${
          apiOnline 
            ? 'bg-emerald-950/60 text-emerald-300 border-emerald-500/40 shadow-sm shadow-emerald-900/40' 
            : 'bg-rose-950/60 text-rose-300 border-rose-500/40'
        }`}>
          <span className={`h-2 w-2 rounded-full ${apiOnline ? 'bg-emerald-400 animate-pulse' : 'bg-rose-400'}`} />
          {apiOnline ? 'Backend Online' : 'Connecting...'}
        </div>

        {/* Document Count Badge */}
        <div className="flex items-center gap-1.5 text-xs px-3.5 py-1.5 rounded-xl bg-slate-900/90 text-amber-200/90 border border-amber-500/25">
          <FileText className="h-3.5 w-3.5 text-amber-400" />
          <span>{docCount} {docCount === 1 ? 'Doc' : 'Docs'} Vault</span>
        </div>

        {/* Ablation Benchmark Modal Trigger */}
        <button
          onClick={onOpenAblation}
          className="flex items-center gap-1.5 text-xs font-semibold px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-amber-600/20 to-rose-600/20 hover:from-amber-600/30 hover:to-rose-600/30 text-amber-200 border border-amber-500/30 transition-all cursor-pointer shadow-md"
        >
          <BarChart3 className="h-3.5 w-3.5 text-amber-400" />
          Ablation Benchmark
        </button>

        {/* Debug Panel Toggle */}
        <button
          onClick={() => setShowDebug(!showDebug)}
          className={`flex items-center gap-1.5 text-xs font-semibold px-3.5 py-1.5 rounded-xl border transition-all cursor-pointer ${
            showDebug
              ? 'bg-gradient-to-r from-amber-600 to-amber-500 text-slate-950 font-bold border-amber-400 glow-gold'
              : 'bg-slate-900/90 hover:bg-slate-800 text-amber-100 border-amber-500/25'
          }`}
        >
          <Terminal className="h-3.5 w-3.5" />
          Debug Telemetry
        </button>
      </div>
    </header>
  );
}
