import React, { useState } from 'react';

export default function App() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am your local HR & Compliance AI Assistant. How can I help you today with HRMS, Payroll, or Company Policies?' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch('http://localhost:8000/api/v1/chat/message', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: input })
      });
      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: data.content, sources: data.sources }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: '⚠️ Error connecting to local HRMS backend service.' }
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: 'flex', height: '100vh', width: '100vw', background: '#0f172a', color: '#f8fafc' }}>
      <div style={{ width: '260px', borderRight: '1px solid #1e293b', padding: '1.5rem', background: '#020617' }}>
        <h2 style={{ fontSize: '1.25rem', color: '#38bdf8', marginTop: 0 }}>🏢 HRMS RAG AI</h2>
        <p style={{ fontSize: '0.85rem', color: '#94a3b8' }}>100% Local Enterprise Intelligence</p>
        <hr style={{ borderColor: '#1e293b', margin: '1.5rem 0' }} />
        <div style={{ background: '#1e293b', padding: '0.75rem', borderRadius: '6px', fontSize: '0.85rem' }}>
          <strong>Status:</strong> <span style={{ color: '#4ade80' }}>Local Ollama Ready</span>
        </div>
      </div>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', height: '100%' }}>
        <div style={{ padding: '1rem 2rem', borderBottom: '1px solid #1e293b', background: '#090d16' }}>
          <h1 style={{ fontSize: '1.2rem', margin: 0 }}>HR Policy & Labour Laws Assistant</h1>
        </div>

        <div style={{ flex: 1, overflowY: 'auto', padding: '2rem' }}>
          {messages.map((msg, idx) => (
            <div key={idx} style={{ marginBottom: '1.5rem', display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
              <div style={{
                maxWidth: '75%',
                padding: '1rem',
                borderRadius: '8px',
                background: msg.role === 'user' ? '#0284c7' : '#1e293b',
                color: '#ffffff',
                boxShadow: '0 2px 4px rgba(0,0,0,0.2)'
              }}>
                <div style={{ fontWeight: '600', marginBottom: '0.3rem', fontSize: '0.85rem', color: msg.role === 'user' ? '#e0f2fe' : '#38bdf8' }}>
                  {msg.role === 'user' ? 'You' : 'HR AI Assistant'}
                </div>
                <div style={{ lineHeight: '1.5', whiteSpace: 'pre-wrap' }}>{msg.content}</div>
                {msg.sources && msg.sources.length > 0 && (
                  <div style={{ marginTop: '0.8rem', paddingTop: '0.5rem', borderTop: '1px solid #334155', fontSize: '0.8rem', color: '#cbd5e1' }}>
                    <strong>Sources:</strong> {msg.sources.map(s => `${s.document_name} (Pg ${s.page_number || '1'})`).join(', ')}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <div style={{ color: '#38bdf8', fontSize: '0.9rem' }}>Thinking & searching HR documents...</div>}
        </div>

        <form onSubmit={sendMessage} style={{ padding: '1.5rem 2rem', borderTop: '1px solid #1e293b', background: '#090d16', display: 'flex', gap: '1rem' }}>
          <input
            type="text"
            placeholder="Ask about leave policies, payroll deductions, SOPs..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            style={{
              flex: 1,
              padding: '0.8rem 1rem',
              borderRadius: '6px',
              border: '1px solid #334155',
              background: '#0f172a',
              color: '#ffffff',
              fontSize: '1rem'
            }}
          />
          <button
            type="submit"
            disabled={loading}
            style={{
              padding: '0.8rem 1.5rem',
              borderRadius: '6px',
              border: 'none',
              background: '#0284c7',
              color: '#ffffff',
              fontWeight: '600',
              cursor: 'pointer'
            }}
          >
            Send
          </button>
        </form>
      </div>
    </div>
  );
}
