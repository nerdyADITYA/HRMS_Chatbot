import React, { useState, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const RenderMarkdown = ({ children }) => {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        h1: ({ node, ...props }) => <h1 style={{ fontSize: '1.3rem', color: '#f8fafc', margin: '0.8rem 0 0.4rem', fontWeight: 700 }} {...props} />,
        h2: ({ node, ...props }) => <h2 style={{ fontSize: '1.15rem', color: '#38bdf8', margin: '0.8rem 0 0.4rem', fontWeight: 600 }} {...props} />,
        h3: ({ node, ...props }) => <h3 style={{ fontSize: '1.05rem', color: '#38bdf8', margin: '0.6rem 0 0.3rem', fontWeight: 600 }} {...props} />,
        p: ({ node, ...props }) => <p style={{ margin: '0.4rem 0', lineHeight: 1.6, color: '#f1f5f9' }} {...props} />,
        ul: ({ node, ...props }) => <ul style={{ paddingLeft: '1.4rem', margin: '0.4rem 0' }} {...props} />,
        ol: ({ node, ...props }) => <ol style={{ paddingLeft: '1.4rem', margin: '0.4rem 0' }} {...props} />,
        li: ({ node, ...props }) => <li style={{ margin: '0.2rem 0', lineHeight: 1.5 }} {...props} />,
        strong: ({ node, ...props }) => <strong style={{ color: '#e0f2fe', fontWeight: 700 }} {...props} />,
        hr: ({ node, ...props }) => <hr style={{ borderColor: '#334155', margin: '1rem 0' }} {...props} />,
        code: ({ node, inline, ...props }) => (
          <code style={{ background: '#090d16', padding: '0.15rem 0.4rem', borderRadius: '4px', fontSize: '0.88rem', fontFamily: 'monospace', color: '#38bdf8' }} {...props} />
        ),
        table: ({ node, ...props }) => (
          <div style={{ overflowX: 'auto', margin: '1rem 0', borderRadius: '6px', border: '1px solid #334155' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '0.88rem' }} {...props} />
          </div>
        ),
        th: ({ node, ...props }) => (
          <th style={{ background: '#1e293b', borderBottom: '2px solid #334155', borderRight: '1px solid #334155', padding: '0.6rem 0.8rem', fontWeight: '600', textAlign: 'left', color: '#38bdf8' }} {...props} />
        ),
        td: ({ node, ...props }) => (
          <td style={{ borderBottom: '1px solid #1e293b', borderRight: '1px solid #1e293b', padding: '0.6rem 0.8rem', color: '#cbd5e1' }} {...props} />
        ),
        tr: ({ node, ...props }) => (
          <tr style={{ background: '#0f172a' }} {...props} />
        )
      }}
    >
      {children}
    </ReactMarkdown>
  );
};

export default function App() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am your local HR & Compliance AI Assistant. How can I help you today with HRMS, Payroll, or Company Policies?' }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [token, setToken] = useState(null);
  const [sessionId, setSessionId] = useState(null);

  const login = async () => {
    try {
      const res = await fetch('http://127.0.0.1:8000/api/v1/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: 'admin@hrms.com', password: 'admin123' })
      });
      if (res.ok) {
        const data = await res.json();
        setToken(data.access_token);
        return data.access_token;
      }
    } catch (e) {
      console.error('Failed to authenticate with backend:', e);
    }
    return null;
  };

  useEffect(() => {
    login();
  }, []);

  const formatThinkBlocks = (text) => {
    if (!text || typeof text !== 'string') return text;
    if (text.includes('<think>')) {
      const parts = text.split('<think>');
      const before = parts[0];
      const remainder = parts[1] || '';
      if (remainder.includes('</think>')) {
        const [thinkContent, after] = remainder.split('</think>');
        return (
          <div>
            {before && <RenderMarkdown>{before}</RenderMarkdown>}
            <details open style={{ margin: '0.6rem 0', padding: '0.6rem 0.8rem', background: '#0f172a', borderRadius: '6px', borderLeft: '3px solid #38bdf8' }}>
              <summary style={{ cursor: 'pointer', fontWeight: '600', color: '#38bdf8', fontSize: '0.85rem' }}>🧠 Thinking Process</summary>
              <div style={{ marginTop: '0.4rem', color: '#94a3b8', fontSize: '0.85rem', whiteSpace: 'pre-wrap', lineHeight: '1.4' }}>{thinkContent.trim()}</div>
            </details>
            {after && <RenderMarkdown>{after}</RenderMarkdown>}
          </div>
        );
      } else {
        return (
          <div>
            {before && <RenderMarkdown>{before}</RenderMarkdown>}
            <div style={{ margin: '0.6rem 0', padding: '0.6rem 0.8rem', background: '#0f172a', borderRadius: '6px', borderLeft: '3px solid #eab308' }}>
              <div style={{ fontWeight: '600', color: '#eab308', fontSize: '0.85rem', marginBottom: '0.3rem' }}>🧠 Thinking ...</div>
              <div style={{ color: '#94a3b8', fontSize: '0.85rem', whiteSpace: 'pre-wrap', lineHeight: '1.4' }}>{remainder.trim()}</div>
            </div>
          </div>
        );
      }
    }
    return <RenderMarkdown>{text}</RenderMarkdown>;
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim() || loading) return;

    let currentToken = token;
    if (!currentToken) {
      currentToken = await login();
    }

    const userMessage = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    const promptText = input;
    setInput('');
    setLoading(true);

    // Initial assistant streaming placeholder
    setMessages((prev) => [
      ...prev,
      { role: 'assistant', content: '', sources: [], thinking: true, completed: false, generationTime: '0.0' }
    ]);

    let timerInterval;
    try {
      const startTime = Date.now();
      timerInterval = setInterval(() => {
        const elapsed = ((Date.now() - startTime) / 1000).toFixed(1);
        setMessages((prev) => {
          const updated = [...prev];
          const lastMsg = updated[updated.length - 1];
          if (lastMsg && lastMsg.role === 'assistant' && !lastMsg.completed) {
            updated[updated.length - 1] = {
              ...lastMsg,
              generationTime: elapsed
            };
          }
          return updated;
        });
      }, 100);

      const response = await fetch('http://127.0.0.1:8000/api/v1/chat/stream', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(currentToken ? { 'Authorization': `Bearer ${currentToken}` } : {})
        },
        body: JSON.stringify({
          session_id: sessionId,
          question: promptText
        })
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let fullResponse = '';
      let sourcesList = [];
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) {
          if (timerInterval) clearInterval(timerInterval);
          setMessages((prev) => {
            const updated = [...prev];
            const lastMsg = updated[updated.length - 1];
            if (lastMsg && lastMsg.role === 'assistant') {
              updated[updated.length - 1] = {
                ...lastMsg,
                content: lastMsg.content || '⚠️ Connection closed without response. Please try again or check the server status.',
                thinking: false,
                completed: true
              };
            }
            return updated;
          });
          break;
        }

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (trimmed.startsWith('data: ')) {
            const dataStr = trimmed.slice(6).trim();
            if (dataStr === '[DONE]') {
              if (timerInterval) clearInterval(timerInterval);
              setMessages((prev) => {
                const updated = [...prev];
                const lastMsg = updated[updated.length - 1];
                if (lastMsg && lastMsg.role === 'assistant') {
                  updated[updated.length - 1] = {
                    ...lastMsg,
                    thinking: false,
                    completed: true
                  };
                }
                return updated;
              });
              break;
            }
            try {
              const event = JSON.parse(dataStr);
              if (event.type === 'init') {
                if (event.session_id) setSessionId(event.session_id);
              } else if (event.type === 'sources') {
                sourcesList = event.sources || [];
                setMessages((prev) => {
                  const updated = [...prev];
                  const lastMsg = updated[updated.length - 1];
                  if (lastMsg && lastMsg.role === 'assistant') {
                    updated[updated.length - 1] = {
                      ...lastMsg,
                      sources: sourcesList
                    };
                  }
                  return updated;
                });
              } else if (event.type === 'chunk' || event.content) {
                fullResponse += (event.content || '');
                setMessages((prev) => {
                  const updated = [...prev];
                  updated[updated.length - 1] = {
                    ...updated[updated.length - 1],
                    content: fullResponse,
                    sources: sourcesList,
                    thinking: false
                  };
                  return updated;
                });
              }
            } catch (err) {
              fullResponse += dataStr;
              setMessages((prev) => {
                const updated = [...prev];
                updated[updated.length - 1] = {
                  ...updated[updated.length - 1],
                  content: fullResponse,
                  sources: sourcesList,
                  thinking: false
                };
                return updated;
              });
            }
          }
        }
      }
    } catch (err) {
      console.error(err);
      if (timerInterval) clearInterval(timerInterval);
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          ...updated[updated.length - 1],
          content: `⚠️ Error connecting to local HRMS backend: ${err.message}`,
          thinking: false,
          completed: true
        };
        return updated;
      });
    } finally {
      if (timerInterval) clearInterval(timerInterval);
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
          <strong>Status:</strong> <span style={{ color: '#4ade80' }}>{token ? 'Logged In & Ready' : 'Connecting...'}</span>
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
                
                {msg.thinking && !msg.content ? (
                  <div style={{ color: '#eab308', fontSize: '0.9rem', fontStyle: 'italic' }}>
                    🧠 Thinking ... {msg.generationTime ? `(${msg.generationTime}s)` : ''}
                  </div>
                ) : (
                  <div>
                    {formatThinkBlocks(msg.content)}
                    {msg.generationTime && (
                      <div style={{ color: '#64748b', fontSize: '0.75rem', marginTop: '0.5rem', fontStyle: 'italic' }}>
                        {msg.completed ? `⏱️ Response generated in ${msg.generationTime}s` : `⏱️ Generating: ${msg.generationTime}s`}
                      </div>
                    )}
                  </div>
                )}

                {msg.sources && msg.sources.length > 0 && (
                  <div style={{ marginTop: '0.8rem', paddingTop: '0.5rem', borderTop: '1px solid #334155', fontSize: '0.8rem', color: '#cbd5e1' }}>
                    <strong>Sources:</strong> {msg.sources.map(s => `${s.document_name} (Pg ${s.page_number || '1'})`).join(', ')}
                  </div>
                )}
              </div>
            </div>
          ))}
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
              cursor: 'pointer',
              opacity: loading ? 0.6 : 1
            }}
          >
            {loading ? 'Sending...' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}
