import React from 'react';
import { X, FileText, Bookmark, Layers } from 'lucide-react';

export default function DocumentViewerModal({ citation, onClose }) {
  if (!citation) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-md flex items-center justify-center p-4">
      <div className="glass-panel border border-amber-600/40 rounded-3xl w-full max-w-2xl overflow-hidden shadow-2xl animate-in fade-in zoom-in-95 duration-200">
        {/* Modal Header */}
        <div className="px-6 py-4 border-b border-amber-600/30 flex items-center justify-between bg-slate-900/90">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-xl bg-amber-500/10 border border-amber-500/30 flex items-center justify-center text-amber-400">
              <FileText className="h-5 w-5" />
            </div>
            <div>
              <h3 className="font-bold text-amber-100 text-sm font-serif-royal">{citation.doc_name}</h3>
              <p className="text-xs text-amber-300/70 font-mono">Page {citation.page_number} • Section: {citation.section_heading}</p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="text-amber-300/60 hover:text-amber-200 p-1.5 rounded-xl hover:bg-slate-800 transition-colors cursor-pointer"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-6 space-y-4 max-h-[70vh] overflow-y-auto">
          {/* Metadata Badges */}
          <div className="flex items-center gap-2 flex-wrap text-xs">
            <span className="px-3 py-1 rounded-xl bg-slate-900 text-amber-300 border border-amber-500/30 flex items-center gap-1.5 font-mono font-bold">
              <Bookmark className="h-3.5 w-3.5 text-amber-400" />
              {citation.citation_id}
            </span>
            <span className="px-3 py-1 rounded-xl bg-slate-900 text-amber-200 border border-amber-500/30 flex items-center gap-1.5">
              <Layers className="h-3.5 w-3.5 text-amber-400" />
              {citation.section_heading}
            </span>
          </div>

          {/* Highlighted Passage Content */}
          <div className="space-y-2">
            <label className="text-[11px] font-bold text-amber-400 uppercase tracking-widest font-serif-royal">
              Exact Document Source Passage:
            </label>
            <div className="bg-slate-900 border border-amber-500/40 rounded-2xl p-4.5 text-sm text-amber-50 leading-relaxed font-sans relative shadow-inner">
              <div className="absolute left-0 top-0 bottom-0 w-1.5 bg-gradient-to-b from-amber-500 to-rose-500 rounded-l-2xl" />
              {citation.text}
            </div>
          </div>
        </div>

        {/* Modal Footer */}
        <div className="px-6 py-3 bg-slate-900/90 border-t border-amber-600/30 flex justify-end">
          <button
            onClick={onClose}
            className="px-5 py-2 rounded-xl bg-gradient-to-r from-amber-600 to-amber-500 text-slate-950 font-bold text-xs transition-all shadow-md cursor-pointer"
          >
            Close Passage
          </button>
        </div>
      </div>
    </div>
  );
}
