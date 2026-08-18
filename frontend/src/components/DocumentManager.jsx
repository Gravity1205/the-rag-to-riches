import React, { useState, useRef } from 'react';
import { UploadCloud, FileText, Trash2, Layers, Shield, Sparkles } from 'lucide-react';

export default function DocumentManager({
  documents,
  onUploadSuccess,
  onDeleteDocument,
  selectedDocIds,
  setSelectedDocIds
}) {
  const [isDragging, setIsDragging] = useState(false);
  const [uploadingJobs, setUploadingJobs] = useState([]);
  const fileInputRef = useRef(null);

  const handleFileDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      uploadFiles(Array.from(e.dataTransfer.files));
    }
  };

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files.length > 0) {
      uploadFiles(Array.from(e.target.files));
    }
  };

  const uploadFiles = async (files) => {
    const formData = new FormData();
    files.forEach(f => formData.append('files', f));

    try {
      const res = await fetch('/api/documents/upload', {
        method: 'POST',
        body: formData
      });
      const data = await res.json();
      if (data.jobs) {
        setUploadingJobs(prev => [...prev, ...data.jobs]);
        data.jobs.forEach(job => pollJobStatus(job.job_id));
      }
    } catch (err) {
      console.error("Upload error:", err);
    }
  };

  const pollJobStatus = (jobId) => {
    const interval = setInterval(async () => {
      try {
        const res = await fetch(`/api/documents/jobs/${jobId}`);
        const job = await res.json();
        
        setUploadingJobs(prev => prev.map(j => j.job_id === jobId ? job : j));

        if (job.status === 'completed' || job.status === 'failed') {
          clearInterval(interval);
          onUploadSuccess();
          setTimeout(() => {
            setUploadingJobs(prev => prev.filter(j => j.job_id !== jobId));
          }, 3000);
        }
      } catch (err) {
        clearInterval(interval);
      }
    }, 1000);
  };

  const toggleDocSelection = (docId) => {
    if (selectedDocIds.includes(docId)) {
      setSelectedDocIds(selectedDocIds.filter(id => id !== docId));
    } else {
      setSelectedDocIds([...selectedDocIds, docId]);
    }
  };

  const formatBytes = (bytes) => {
    if (!bytes) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  return (
    <aside className="w-80 h-[calc(100vh-65px)] border-r border-amber-600/30 bg-slate-950/80 p-4 flex flex-col gap-4 overflow-y-auto">
      {/* Section Header */}
      <div className="flex items-center justify-between border-b border-amber-600/20 pb-3">
        <h2 className="text-xs font-bold gold-gradient-text uppercase tracking-widest flex items-center gap-2 font-serif-royal">
          <Shield className="h-4 w-4 text-amber-400" />
          Document Treasury
        </h2>
        <span className="text-[11px] font-semibold text-amber-300/80 px-2 py-0.5 rounded-full bg-amber-500/10 border border-amber-500/20">
          {documents.length} Vault Items
        </span>
      </div>

      {/* Upload Drop Zone */}
      <div
        onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={handleFileDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`border-2 border-dashed rounded-2xl p-5 text-center cursor-pointer transition-all flex flex-col items-center justify-center gap-2.5 ${
          isDragging
            ? 'border-amber-400 bg-amber-500/15 glow-gold'
            : 'border-amber-600/40 hover:border-amber-400/80 bg-gradient-to-b from-slate-900/90 to-slate-950/90'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.docx,.txt,.md"
          onChange={handleFileSelect}
          className="hidden"
        />
        <div className="h-11 w-11 rounded-xl bg-gradient-to-tr from-amber-600 to-rose-600 p-0.5 shadow-md">
          <div className="h-full w-full bg-slate-950 rounded-[10px] flex items-center justify-center text-amber-300">
            <UploadCloud className="h-5 w-5" />
          </div>
        </div>
        <div>
          <p className="text-xs font-semibold text-amber-100">
            <span className="gold-gradient-text">Click to ingest</span> or drop docs
          </p>
          <p className="text-[11px] text-amber-200/60 mt-0.5">PDF (with tables), DOCX, TXT, MD</p>
        </div>
      </div>

      {/* Active Ingestion Progress Bar */}
      {uploadingJobs.length > 0 && (
        <div className="space-y-2">
          <h3 className="text-[11px] font-semibold text-amber-400 uppercase tracking-wider">Ingestion Pipeline Active</h3>
          {uploadingJobs.map((job) => (
            <div key={job.job_id} className="glass-card rounded-xl p-3 space-y-1.5 text-xs border-amber-500/30">
              <div className="flex items-center justify-between text-amber-100">
                <span className="truncate font-medium max-w-[170px]">{job.filename}</span>
                <span className="text-amber-400 font-mono text-[10px]">{job.progress || 0}%</span>
              </div>
              <div className="w-full bg-slate-900 rounded-full h-1.5 overflow-hidden border border-amber-500/20">
                <div
                  className="bg-gradient-to-r from-amber-500 to-rose-500 h-1.5 transition-all duration-300"
                  style={{ width: `${job.progress || 10}%` }}
                />
              </div>
              <p className="text-[10px] text-amber-300/70 truncate">{job.message || 'Processing layout & embeddings...'}</p>
            </div>
          ))}
        </div>
      )}

      {/* Document List */}
      <div className="flex-1 space-y-2.5 overflow-y-auto pr-1">
        {documents.length === 0 ? (
          <div className="text-center py-10 text-amber-200/50 text-xs italic">
            Vault empty. Upload PDF or Word documents to initiate RAG retrieval.
          </div>
        ) : (
          documents.map((doc) => {
            const isSelected = selectedDocIds.includes(doc.doc_id);
            return (
              <div
                key={doc.doc_id}
                className={`group glass-card rounded-2xl p-3.5 border transition-all flex items-start justify-between gap-2.5 ${
                  isSelected 
                    ? 'border-amber-400/80 bg-amber-500/10 shadow-lg shadow-amber-900/20' 
                    : 'border-amber-600/20 hover:border-amber-500/40'
                }`}
              >
                <div className="flex items-start gap-2.5 min-w-0">
                  <input
                    type="checkbox"
                    checked={isSelected}
                    onChange={() => toggleDocSelection(doc.doc_id)}
                    className="mt-1 rounded border-amber-600/40 bg-slate-900 text-amber-500 focus:ring-0 cursor-pointer accent-amber-500"
                  />
                  <div className="min-w-0">
                    <p className="text-xs font-semibold text-amber-100 truncate">{doc.filename}</p>
                    <div className="flex items-center gap-2 mt-1.5 text-[11px] text-amber-200/70">
                      <span className="uppercase text-[9px] font-bold px-1.5 py-0.5 rounded bg-rose-950/80 text-rose-300 border border-rose-500/30">
                        {doc.file_type}
                      </span>
                      <span>{doc.chunk_count} Chunks</span>
                      <span>•</span>
                      <span>{formatBytes(doc.file_size)}</span>
                    </div>
                  </div>
                </div>

                <button
                  onClick={() => onDeleteDocument(doc.doc_id)}
                  className="text-amber-200/40 hover:text-rose-400 opacity-0 group-hover:opacity-100 transition-opacity p-1 cursor-pointer"
                  title="Remove Document from Vault"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            );
          })
        )}
      </div>
    </aside>
  );
}
