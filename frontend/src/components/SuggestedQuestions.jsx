export default function SuggestedQuestions({ questions, onSelect, disabled }) {
  return (
    <div className="suggestions" aria-label="Suggested questions">
      {questions.map((question) => (
        <button
          type="button"
          key={question}
          onClick={() => onSelect(question)}
          disabled={disabled}
        >
          {question}
          <span aria-hidden="true">→</span>
        </button>
      ))}
    </div>
  );
}
