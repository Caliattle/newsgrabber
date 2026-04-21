import React, { useState, useEffect, useRef } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { getTopics, getUserTopics, saveUserTopics } from '../api';

export default function SettingsMenu({ onLogout }) {
  const [open, setOpen] = useState(false);
  const [selectedIds, setSelectedIds] = useState([]);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const menuRef = useRef(null);
  const queryClient = useQueryClient();

  const { data: allTopics } = useQuery({
    queryKey: ['topics'],
    queryFn: getTopics,
  });

  const { data: userTopics } = useQuery({
    queryKey: ['userTopics'],
    queryFn: getUserTopics,
  });

  // Sync selectedIds when userTopics loads or changes
  useEffect(() => {
    if (userTopics) {
      setSelectedIds(userTopics.map((t) => t.id));
    }
  }, [userTopics]);

  // Close menu on outside click
  useEffect(() => {
    function handleClickOutside(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    if (open) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [open]);

  const toggleTopic = (topicId) => {
    setSelectedIds((prev) =>
      prev.includes(topicId)
        ? prev.filter((id) => id !== topicId)
        : [...prev, topicId]
    );
    setError('');
  };

  const handleSave = async () => {
    if (selectedIds.length === 0) {
      setError('At least one topic must be selected.');
      return;
    }
    setSaving(true);
    setError('');
    try {
      await saveUserTopics(selectedIds);
      queryClient.invalidateQueries({ queryKey: ['userTopics'] });
      queryClient.invalidateQueries({ queryKey: ['digest'] });
      setOpen(false);
    } catch (err) {
      setError(err.message || 'Failed to save preferences.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="settings-menu" ref={menuRef}>
      <button
        className="settings-gear-btn"
        onClick={() => setOpen(!open)}
        aria-label="Settings"
      >
        &#9881;
      </button>
      {open && (
        <div className="settings-panel">
          <h4>Topic Preferences</h4>
          {allTopics && allTopics.length > 0 && (
            <div className="topic-checkboxes">
              {allTopics.map((topic) => (
                <label key={topic.id} className="topic-checkbox-label">
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(topic.id)}
                    onChange={() => toggleTopic(topic.id)}
                  />
                  {topic.name}
                </label>
              ))}
            </div>
          )}
          {error && <p className="settings-error">{error}</p>}
          <button
            className="btn btn-primary"
            onClick={handleSave}
            disabled={saving || selectedIds.length === 0}
          >
            {saving ? 'Saving...' : 'Save'}
          </button>
          <hr />
          <button className="btn btn-sm" onClick={onLogout}>
            Logout
          </button>
        </div>
      )}
    </div>
  );
}
