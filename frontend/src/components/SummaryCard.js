import React, { useState } from 'react';

export default function SummaryCard({ summary }) {
  const [expanded, setExpanded] = useState(false);

  const formattedDate = summary.created_at
    ? new Date(summary.created_at).toLocaleDateString()
    : '';

  return (
    <div className={`summary-card${expanded ? ' expanded' : ''}`}>
      <h3
        className="summary-title clickable"
        onClick={() => setExpanded(!expanded)}
      >
        {summary.article_title}
      </h3>
      <div className="summary-meta">
        <span className="importance-score">Score: {summary.importance_score}</span>
        <span className="summary-date">{formattedDate}</span>
        <span className="source-name">{summary.source_name}</span>
      </div>
      {expanded && (
        <p className="summary-text">{summary.summary_text}</p>
      )}
      {summary.top_source_url && (
        <a
          className="source-link"
          href={summary.top_source_url}
          target="_blank"
          rel="noopener noreferrer"
        >
          View Original
        </a>
      )}
    </div>
  );
}
