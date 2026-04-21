import React, { useState, useEffect, useCallback } from 'react';
import DatePicker from 'react-datepicker';
import 'react-datepicker/dist/react-datepicker.css';
import { getArchive, getTopics } from '../api';
import SummaryCard from '../components/SummaryCard';

function formatDate(date) {
  if (!date) return '';
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export default function ArchivePage() {
  const [topics, setTopics] = useState([]);
  const [selectedTopic, setSelectedTopic] = useState(null);
  const [keyword, setKeyword] = useState('');
  const [dateFrom, setDateFrom] = useState(null);
  const [dateTo, setDateTo] = useState(null);
  const [results, setResults] = useState([]);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    getTopics()
      .then(setTopics)
      .catch(() => {});
  }, []);

  const search = useCallback(async (pageNum) => {
    setLoading(true);
    setError('');
    try {
      const params = { page: pageNum, page_size: 20 };
      if (selectedTopic) params.topic_id = selectedTopic;
      if (keyword.trim()) params.keyword = keyword.trim();
      if (dateFrom) params.date_from = formatDate(dateFrom);
      if (dateTo) params.date_to = formatDate(dateTo);
      const data = await getArchive(params);
      const items = data?.items || data?.results || data || [];
      setResults(Array.isArray(items) ? items : []);
      setTotalPages(data?.total_pages || Math.ceil((data?.total || 1) / 20));
      setPage(pageNum);
    } catch (err) {
      setError(err.message || 'Search failed');
    } finally {
      setLoading(false);
    }
  }, [selectedTopic, keyword, dateFrom, dateTo]);

  useEffect(() => {
    search(1);
  }, [search]);

  const handleSubmit = (e) => {
    e.preventDefault();
    search(1);
  };

  return (
    <div className="archive-page">
      <h1>Archive</h1>
      <form className="archive-filters" onSubmit={handleSubmit}>
        <div className="filter-row">
          <div className="filter-group">
            <label>From</label>
            <DatePicker
              selected={dateFrom}
              onChange={setDateFrom}
              dateFormat="yyyy-MM-dd"
              placeholderText="Start date"
              isClearable
            />
          </div>
          <div className="filter-group">
            <label>To</label>
            <DatePicker
              selected={dateTo}
              onChange={setDateTo}
              dateFormat="yyyy-MM-dd"
              placeholderText="End date"
              isClearable
            />
          </div>
          <div className="filter-group">
            <label>Keyword</label>
            <input
              type="text"
              value={keyword}
              onChange={(e) => setKeyword(e.target.value)}
              placeholder="Search..."
            />
          </div>
          <button type="submit" className="btn btn-primary">
            Search
          </button>
        </div>
        {topics.length > 0 && (
          <div className="topic-chips">
            <button
              type="button"
              className={`chip ${selectedTopic === null ? 'chip-active' : ''}`}
              onClick={() => setSelectedTopic(null)}
            >
              All
            </button>
            {topics.map((t) => (
              <button
                type="button"
                key={t.id}
                className={`chip ${selectedTopic === t.id ? 'chip-active' : ''}`}
                onClick={() => setSelectedTopic(selectedTopic === t.id ? null : t.id)}
              >
                {t.name}
              </button>
            ))}
          </div>
        )}
      </form>

      {error && <div className="error-message">{error}</div>}
      {loading && <div className="loading">Searching...</div>}

      {!loading && results.length === 0 && (
        <div className="empty-state">
          <p>No results found.</p>
        </div>
      )}

      <div className="cards-grid">
        {results.map((item, idx) => (
          <SummaryCard key={item.id || idx} summary={item} />
        ))}
      </div>

      {totalPages > 1 && (
        <div className="pagination">
          <button
            className="btn btn-sm"
            disabled={page <= 1}
            onClick={() => search(page - 1)}
          >
            Previous
          </button>
          <span className="page-info">
            Page {page} of {totalPages}
          </span>
          <button
            className="btn btn-sm"
            disabled={page >= totalPages}
            onClick={() => search(page + 1)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
