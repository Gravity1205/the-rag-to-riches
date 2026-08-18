import React, { useState, useRef, useEffect } from 'react';
import { Send, Bot, User, Crown, Clock, Zap, FileSearch, ShieldCheck, AlertTriangle, Sparkles } from 'lucide-react';

export default function ChatInterface({
  messages,
  onSendMessage,
  isStreaming,
  onSelectCitation,
  selectedDocIds
}) {
  const [inputQuery, setInputQuery] = useState('');
  const messagesEndRef = useRef(null);

  const samplePrompts = [
    "What was Acme Corporation's total revenue in FY 2025?",
    "How is data at rest encrypted in Acme's security architecture?",
    "What is the annual home-office stipend and laptop replacement cycle?",
    "What are the planned data center expansions for 2026?"
  ];

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isStreaming]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!inputQuery.trim() || isStreaming) return;
    onSendMessage(inputQuery.trim());
    setInputQuery('');
  };

  const handlePromptClick = (prompt) => {
    if (isStreaming) return;
    onSendMessage(prompt);
  };

  const renderMessageContent = (text, citations = []) => {
    return (
      <div className="space-y-3">
        <p className="text-sm text-amber-50 leading-relaxed whitespace-pre-wrap">{text}</p>
        
        {citations && citations.length > 0 && (
          <div className="pt-3 border-t border-amber-600/25">
            <p className="text-[11px] font-bold text-amber-400 uppercase tracking-widest mb-2 flex items-center gap-1.5 font-serif-royal">
              <FileSearch className="h-3.5 w-3.5 text-amber-400" />
              Retrieved Citations & Context Sources:
            </p>
            <div className="flex flex-wrap gap-2">
              {citations.map((cite, idx) => (
                <button
                  key={idx}
                  onClick={() => onSelectCitation(cite)}
                  className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-xl bg-amber-500/10 hover:bg-amber-500/20 text-amber-200 border border-amber-500/30 transition-all cursor-pointer group shadow-sm"
                >
                  <span className="font-mono text-[10px] text-amber-400 font-bold">{cite.citation_id}</span>
                  <span className="text-[11px] text-amber-200/80 group-hover:text-amber-100 truncate max-w-[170px]">
                    {cite.section_heading}
                  </span>
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    );
  };

  return (
    <main className="flex-1 h-[calc(100vh-65px)] flex flex-col bg-slate-950 relative overflow-hidden">
      {/* Background Indian Motif Mesh Accent */}
      <div className="absolute inset-0 bg-[radial-gradient(#d97706_1px,transparent_1px)] [background-size:32px_32px] opacity-10 pointer-events-none" />

      {/* Messages Feed */}
      <div className="flex-1 overflow-y-auto p-6 space-y-6 relative z-10">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto space-y-6">
            <div className="h-20 w-20 rounded-3xl bg-gradient-to-tr from-amber-600 via-rose-700 to-amber-400 p-0.5 shadow-2xl glow-gold">
              <div className="h-full w-full bg-slate-950 rounded-[22px] flex items-center justify-center">
                <Crown className="h-10 w-10 text-amber-400" />
              </div>
            </div>

            <div>
              <h2 className="text-2xl font-bold gold-gradient-text tracking-wide font-serif-royal">
                RAG to RICHES
              </h2>
              <p className="text-xs text-amber-200/70 mt-1.5 leading-relaxed max-w-md mx-auto">
                Ask questions grounded strictly in your uploaded document treasury with inline citations, hybrid RRF search, and post-generation claim verification.
              </p>
            </div>

            {/* Prompt Suggestion Cards */}
            <div className="grid grid-cols-2 gap-3 w-full text-left pt-2">
              {samplePrompts.map((prompt, idx) => (
                <button
                  key={idx}
                  onClick={() => handlePromptClick(prompt)}
                  className="glass-card hover:border-amber-400/50 p-4 rounded-2xl text-xs text-amber-100/90 hover:text-white transition-all text-left flex flex-col justify-between gap-2.5 group cursor-pointer border border-amber-600/20 shadow-md"
                >
                  <span className="leading-relaxed">{prompt}</span>
                  <span className="text-[10px] font-bold text-amber-400 group-hover:translate-x-1 transition-transform flex items-center gap-1 uppercase tracking-wider">
                    Query Vault →
                  </span>
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3.5 max-w-3xl ${
                msg.role === 'user' ? 'ml-auto flex-row-reverse' : 'mr-auto'
              }`}
            >
              {/* Avatar */}
              <div
                className={`h-9 w-9 rounded-xl flex items-center justify-center text-white shrink-0 shadow-md ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-tr from-amber-600 to-rose-600 border border-amber-400/40'
                    : 'bg-gradient-to-tr from-indigo-900 via-rose-900 to-amber-700 border border-amber-500/40'
                }`}
              >
                {msg.role === 'user' ? <User className="h-4 w-4 text-amber-100" /> : <Crown className="h-4 w-4 text-amber-300" />}
              </div>

              {/* Message Bubble */}
              <div className="space-y-2 max-w-2xl">
                <div
                  className={`rounded-2xl p-4 border shadow-lg ${
                    msg.role === 'user'
                      ? 'bg-amber-600/15 border-amber-500/40 text-amber-100 rounded-tr-none'
                      : 'glass-panel text-amber-50 rounded-tl-none border-amber-600/30'
                  }`}
                >
                  {msg.role === 'user' ? (
                    <p className="text-sm font-medium">{msg.content}</p>
                  ) : (
                    renderMessageContent(msg.content, msg.citations)
                  )}
                </div>

                {/* Telemetry pill for assistant response */}
                {msg.role === 'assistant' && msg.telemetry && (
                  <div className="flex items-center gap-3 text-[11px] text-amber-300/70 px-1 font-mono">
                    <span className="flex items-center gap-1">
                      <Clock className="h-3 w-3 text-amber-400" />
                      {msg.telemetry.latency_total_ms}ms
                    </span>
                    <span>•</span>
                    <span className="flex items-center gap-1">
                      <Zap className="h-3 w-3 text-amber-400" />
                      {msg.telemetry.tokens_in + msg.telemetry.tokens_out} tokens
                    </span>
                    <span>•</span>
                    <span>${msg.telemetry.estimated_cost}</span>
                    <span>•</span>
                    {msg.telemetry.verified_supported ? (
                      <span className="text-emerald-400 flex items-center gap-1 font-medium font-sans">
                        <ShieldCheck className="h-3.5 w-3.5" /> Verified Grounded
                      </span>
                    ) : (
                      <span className="text-amber-400 flex items-center gap-1 font-medium font-sans">
                        <AlertTriangle className="h-3.5 w-3.5" /> Claim Flagged
                      </span>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Area */}
      <div className="p-4 border-t border-amber-600/30 glass-panel relative z-20">
        <form onSubmit={handleSubmit} className="flex gap-3 max-w-4xl mx-auto">
          <input
            type="text"
            value={inputQuery}
            onChange={(e) => setInputQuery(e.target.value)}
            placeholder={
              selectedDocIds.length > 0
                ? `Query across ${selectedDocIds.length} selected document vault item(s)...`
                : "Ask a question about your documents..."
            }
            disabled={isStreaming}
            className="flex-1 bg-slate-900/90 border border-amber-600/40 focus:border-amber-400 rounded-2xl px-4 py-3 text-sm text-amber-100 placeholder-amber-200/40 focus:outline-none transition-all shadow-inner"
          />
          <button
            type="submit"
            disabled={!inputQuery.trim() || isStreaming}
            className="bg-gradient-to-r from-amber-600 to-amber-500 hover:from-amber-500 hover:to-amber-400 disabled:opacity-50 text-slate-950 font-bold rounded-2xl px-6 py-3 flex items-center justify-center font-medium transition-all shadow-lg glow-gold cursor-pointer"
          >
            <Send className="h-4 w-4" />
          </button>
        </form>
      </div>
    </main>
  );
}
