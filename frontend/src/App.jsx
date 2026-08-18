import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import DocumentManager from './components/DocumentManager';
import ChatInterface from './components/ChatInterface';
import DebugPanel from './components/DebugPanel';
import DocumentViewerModal from './components/DocumentViewerModal';
import AblationModal from './components/AblationModal';

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDocIds, setSelectedDocIds] = useState([]);
  const [messages, setMessages] = useState([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [apiOnline, setApiOnline] = useState(true);
  
  // Modals & Drawers state
  const [showDebug, setShowDebug] = useState(false);
  const [showAblation, setShowAblation] = useState(false);
  const [activeCitation, setActiveCitation] = useState(null);
  
  // Debug / Telemetry state
  const [lastTelemetry, setLastTelemetry] = useState(null);
  const [lastRetrievedChunks, setLastRetrievedChunks] = useState([]);

  useEffect(() => {
    fetchDocuments();
    checkHealth();
  }, []);

  const checkHealth = async () => {
    try {
      const res = await fetch('/api/health');
      if (res.ok) setApiOnline(true);
    } catch (err) {
      setApiOnline(false);
    }
  };

  const fetchDocuments = async () => {
    try {
      const res = await fetch('/api/documents');
      const data = await res.json();
      if (data.documents) {
        setDocuments(data.documents);
      }
    } catch (err) {
      console.error("Failed to fetch documents:", err);
    }
  };

  const handleDeleteDocument = async (docId) => {
    try {
      await fetch(`/api/documents/${docId}`, { method: 'DELETE' });
      fetchDocuments();
      setSelectedDocIds(prev => prev.filter(id => id !== docId));
    } catch (err) {
      console.error("Delete document error:", err);
    }
  };

  const handleSendMessage = async (queryText) => {
    const userMsg = { role: 'user', content: queryText };
    setMessages(prev => [...prev, userMsg]);
    setIsStreaming(true);

    const historyPayload = messages.slice(-6).map(m => ({
      role: m.role,
      content: m.content
    }));

    const assistantMsg = {
      role: 'assistant',
      content: '',
      citations: [],
      telemetry: null
    };

    setMessages(prev => [...prev, assistantMsg]);

    try {
      const res = await fetch('/api/chat/stream', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          query: queryText,
          conversation_history: historyPayload,
          doc_ids: selectedDocIds.length > 0 ? selectedDocIds : null
        })
      });

      const reader = res.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startswith?.('data:') || line.startsWith('data:')) {
            const jsonStr = line.replace('data:', '').trim();
            if (!jsonStr) continue;

            try {
              const pkt = JSON.parse(jsonStr);

              if (pkt.type === 'metadata') {
                setMessages(prev => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  last.citations = pkt.citations;
                  return updated;
                });
                setLastRetrievedChunks(pkt.retrieved_chunks || []);
              } else if (pkt.type === 'token') {
                setMessages(prev => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  last.content += pkt.token;
                  return updated;
                });
              } else if (pkt.type === 'done') {
                setMessages(prev => {
                  const updated = [...prev];
                  const last = updated[updated.length - 1];
                  last.telemetry = pkt.telemetry;
                  return updated;
                });
                setLastTelemetry(pkt.telemetry);
              }
            } catch (e) {
              console.error("SSE parse error:", e);
            }
          }
        }
      }
    } catch (err) {
      console.error("Stream request error:", err);
    } finally {
      setIsStreaming(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-slate-950 text-slate-100 font-sans">
      <Navbar
        showDebug={showDebug}
        setShowDebug={setShowDebug}
        onOpenAblation={() => setShowAblation(true)}
        docCount={documents.length}
        apiOnline={apiOnline}
      />

      <div className="flex-1 flex overflow-hidden">
        <DocumentManager
          documents={documents}
          onUploadSuccess={fetchDocuments}
          onDeleteDocument={handleDeleteDocument}
          selectedDocIds={selectedDocIds}
          setSelectedDocIds={setSelectedDocIds}
        />

        <ChatInterface
          messages={messages}
          onSendMessage={handleSendMessage}
          isStreaming={isStreaming}
          onSelectCitation={(citation) => setActiveCitation(citation)}
          selectedDocIds={selectedDocIds}
        />

        <DebugPanel
          telemetry={lastTelemetry}
          retrievedChunks={lastRetrievedChunks}
          isOpen={showDebug}
          onClose={() => setShowDebug(false)}
        />
      </div>

      <DocumentViewerModal
        citation={activeCitation}
        onClose={() => setActiveCitation(null)}
      />

      <AblationModal
        isOpen={showAblation}
        onClose={() => setShowAblation(false)}
      />
    </div>
  );
}
