import { useEffect, useRef, useState } from 'react';
import Logo from './components/Logo';
import ChatMessage from './components/ChatMessage';
import SuggestedQuestions from './components/SuggestedQuestions';
import { getHealth, getKnowledgeStatus, sendChat } from './services/api';

const suggestedQuestions = [
  'Tell me about NYB Infotech.',
  'What services does the company provide?',
  'What technologies does the company work with?',
  'How can I contact the company?',
];

const welcomeMessage = {
  id: 'welcome',
  role: 'assistant',
  content: 'Hello! I’m the NYB Infotech assistant. Ask me about our services, technologies, industries, or contact details.',
  sources: [],
};

export default function App() {
  const [messages, setMessages] = useState([welcomeMessage]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [knowledge, setKnowledge] = useState(null);
  const [isOnline, setIsOnline] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    getHealth()
      .then(() => setIsOnline(true))
      .catch(() => setIsOnline(false));
    getKnowledgeStatus()
      .then(setKnowledge)
      .catch(() => setKnowledge({ processed: false, indexed_pages: 0, knowledge_chunks: 0 }));
  }, []);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isLoading]);

  async function submitQuestion(question) {
    const cleanQuestion = question.trim();
    if (!cleanQuestion || isLoading) return;

    setError('');
    setInput('');
    setMessages((current) => [
      ...current,
      { id: `user-${Date.now()}`, role: 'user', content: cleanQuestion },
    ]);
    setIsLoading(true);

    try {
      const response = await sendChat(
        cleanQuestion,
        messages.filter((message) => message.id !== 'welcome').slice(-10),
      );
      setMessages((current) => [
        ...current,
        {
          id: `assistant-${Date.now()}`,
          role: 'assistant',
          content: response.answer,
          sources: response.sources || [],
        },
      ]);
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsLoading(false);
    }
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      submitQuestion(input);
    }
  }

  function clearConversation() {
    setMessages([welcomeMessage]);
    setError('');
  }

  return (
    <div className="page-shell">
      <header className="topbar">
        <div className="topbar-inner">
          <Logo />
          <div className={`status ${isOnline ? '' : 'status--offline'}`} title="Chat backend status">
            <span aria-hidden="true" />
            {isOnline ? 'AI Assistant Online' : 'AI Assistant Offline'}
          </div>
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <p className="eyebrow">NYB INFOTECH AI</p>
            <h1>Discover <span>NYB Infotech</span></h1>
            <p className="hero-subtitle">
              Your intelligent assistant for company information.
            </p>
          </div>

          <div className="chat-card">
            <div className="chat-header">
              <div>
                <span className="chat-header-dot" />
                <div>
                  <strong>Company Assistant</strong>
                  <small>Official website information</small>
                </div>
              </div>
              <button type="button" className="clear-button" onClick={clearConversation}>
                Clear chat
              </button>
            </div>

            <div className="messages" role="log" aria-live="polite">
              {messages.map((message) => (
                <ChatMessage message={message} key={message.id} />
              ))}

              {messages.length === 1 && (
                <SuggestedQuestions
                  questions={suggestedQuestions}
                  onSelect={submitQuestion}
                  disabled={isLoading}
                />
              )}

              {isLoading && (
                <div className="message message--assistant">
                  <div className="assistant-avatar" aria-hidden="true">N</div>
                  <div className="typing" aria-label="Assistant is typing">
                    <span /><span /><span />
                  </div>
                </div>
              )}

              {error && (
                <div className="error-banner" role="alert">
                  <strong>Unable to answer</strong>
                  <span>{error}</span>
                </div>
              )}
              <div ref={messagesEndRef} />
            </div>

            <div className="composer">
              <label htmlFor="chat-input" className="sr-only">Ask a question</label>
              <textarea
                id="chat-input"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask about NYB Infotech..."
                maxLength={2000}
                rows={1}
              />
              <button
                type="button"
                className="send-button"
                onClick={() => submitQuestion(input)}
                disabled={!input.trim() || isLoading}
                aria-label="Send message"
              >
                <svg viewBox="0 0 24 24" aria-hidden="true">
                  <path d="M4 20V4l16 8-16 8Zm2-3 10-5L6 7v3l6 2-6 2v3Z" />
                </svg>
              </button>
            </div>
            <div className="chat-footnote">
              Answers are grounded in publicly available website content
              {knowledge?.processed && ` · ${knowledge.indexed_pages} pages indexed`}
            </div>
          </div>
        </section>
      </main>

      <footer>
        <div className="footer-inner">
          <Logo compact />
          <p>© {new Date().getFullYear()} NavayuvaBharat Infotech</p>
          <a href="https://nybinfotech.com" target="_blank" rel="noopener noreferrer">
            Visit official website <span aria-hidden="true">↗</span>
          </a>
        </div>
      </footer>
    </div>
  );
}
