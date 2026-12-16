function SourceList({ sources }) {
  if (!sources?.length) return null;
  return (
    <div className="sources">
      <span className="sources-label">Sources</span>
      {sources.map((source) => (
        <a
          href={source.url}
          target="_blank"
          rel="noopener noreferrer"
          key={source.url}
        >
          <span aria-hidden="true">↗</span>
          {source.title}
        </a>
      ))}
    </div>
  );
}

export default function ChatMessage({ message }) {
  const isUser = message.role === 'user';
  return (
    <article className={`message ${isUser ? 'message--user' : 'message--assistant'}`}>
      {!isUser && (
        <div className="assistant-avatar" aria-hidden="true">N</div>
      )}
      <div className="message-stack">
        <div className="message-bubble">
          {message.content}
        </div>
        {!isUser && <SourceList sources={message.sources} />}
      </div>
    </article>
  );
}
