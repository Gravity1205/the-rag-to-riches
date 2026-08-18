import React from 'react';
import { X, Terminal, GitMerge, Award, Clock, ShieldCheck } from 'lucide-react';

export default function DebugPanel({ telemetry, retrievedChunks, isOpen, onClose }) {
  if (!isOpen) return null;

  return (
    <aside className="w-96 h-[calc(100vh-65px)] border-l border-amber-600/30 bg-slate-950/95 backdrop-blur-md p-4 flex flex-col gap-4 overflow-y-auto z-30">
      {/* Header */}
      <div className="flex items-center justify-between border-b border-amber-600/30 pb-3">
        <div className="flex items-center gap-2 font-bold text-amber-200 text-sm font-serif-royal">
          <Terminal className="h-4 w-4 text-amber-400" />
          RAG Pipeline Transparency
        </div>
        <button
          onClick={onClose}
          className="text-amber-300/60 hover:text-amber-200 p-1 rounded-lg hover:bg-slate-900 cursor-pointer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {!telemetry ? (
        <div className="text-center py-12 text-amber-200/40 text-xs italic">
          Run a query to inspect query rewrites, hybrid search ranks, cross-encoder scores, and latency breakdowns.
        </div>
      ) : (
        <div className="space-y-4 text-xs">
          {/* Query Rewrite Card */}
          <div className="glass-card rounded-2xl p-3.5 space-y-1.5 border-amber-600/30">
            <span className="font-bold text-amber-400 uppercase tracking-widest text-[10px] flex items-center gap-1.5 font-serif-royal">
              <GitMerge className="h-3.5 w-3.5 text-amber-400" />
              1. Query Expansion & Rewrite:
            </span>
            <p className="text-amber-100 font-mono text-[11px] bg-slate-900/90 p-2.5 rounded-xl border border-amber-600/20">
              "{telemetry.rewritten_query || telemetry.user_query}"
            </p>
          </div>

          {/* Latency & Telemetry */}
          <div className="glass-card rounded-2xl p-3.5 space-y-2.5 border-amber-600/30">
            <span className="font-bold text-amber-400 uppercase tracking-widest text-[10px] flex items-center gap-1.5 font-serif-royal">
              <Clock className="h-3.5 w-3.5 text-amber-400" />
              2. Stage Latency Telemetry:
            </span>

            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <div className="bg-slate-900/90 p-2.5 rounded-xl border border-amber-600/20">
                <span className="text-amber-300/60">Vector Search</span>
                <p className="font-mono text-amber-200 font-semibold">{telemetry.latency_vector_ms} ms</p>
              </div>
              <div className="bg-slate-900/90 p-2.5 rounded-xl border border-amber-600/20">
                <span className="text-amber-300/60">BM25 Search</span>
                <p className="font-mono text-amber-200 font-semibold">{telemetry.latency_bm25_ms} ms</p>
              </div>
              <div className="bg-slate-900/90 p-2.5 rounded-xl border border-amber-600/20">
                <span className="text-amber-300/60">Cross Reranker</span>
                <p className="font-mono text-amber-200 font-semibold">{telemetry.latency_rerank_ms} ms</p>
              </div>
              <div className="bg-slate-900/90 p-2.5 rounded-xl border border-amber-600/20">
                <span className="text-amber-300/60">LLM Generation</span>
                <p className="font-mono text-amber-200 font-semibold">{telemetry.latency_llm_ms} ms</p>
              </div>
            </div>

            <div className="flex items-center justify-between bg-amber-500/15 p-2.5 rounded-xl border border-amber-500/30 text-amber-200 font-mono text-xs">
              <span>Total: <strong>{telemetry.latency_total_ms} ms</strong></span>
              <span>Cost: <strong>${telemetry.estimated_cost}</strong></span>
            </div>
          </div>

          {/* Retrieved Chunks */}
          <div className="space-y-2.5">
            <span className="font-bold text-amber-400 uppercase tracking-widest text-[10px] flex items-center gap-1.5 font-serif-royal">
              <Award className="h-3.5 w-3.5 text-amber-400" />
              3. Retrieved & Reranked Chunks ({retrievedChunks ? retrievedChunks.length : 0}):
            </span>

            {retrievedChunks && retrievedChunks.map((chunk, idx) => (
              <div key={idx} className="glass-card rounded-2xl p-3 border-amber-600/30 space-y-1.5">
                <div className="flex items-center justify-between text-[11px]">
                  <span className="font-mono text-amber-300 font-bold">{chunk.citation_id || `Chunk #${idx+1}`}</span>
                  <span className="px-2 py-0.5 rounded-md bg-amber-500/10 text-amber-300 font-mono text-[10px] border border-amber-500/20">
                    Rerank: {(chunk.rerank_score || 0).toFixed(3)}
                  </span>
                </div>

                <div className="flex items-center gap-3 text-[10px] text-amber-300/70 font-mono">
                  <span>Vector: {(chunk.vector_score || 0).toFixed(2)}</span>
                  <span>RRF: {(chunk.rrf_score || 0).toFixed(4)}</span>
                </div>

                <p className="text-[11px] text-amber-100/90 line-clamp-2 bg-slate-900/90 p-2 rounded-xl border border-amber-600/20">
                  {chunk.text}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </aside>
  );
}
