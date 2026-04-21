import React, { useState, useEffect, useCallback, useRef } from 'react';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { useInView } from 'react-intersection-observer';
import { getDigest, getUserTopics } from '../api';
import SummaryCard from '../components/SummaryCard';

const PAGE_SIZE = 10;
const MAX_ITEMS = 100;

function TopicDigest({ topicId, isActive }) {
  const { ref, inView } = useInView();
  const listRef = useRef(null);

  const {
    data,
    fetchNextPage,
    hasNextPage,
    isFetchingNextPage,
    isLoading,
    isError,
    error,
  } = useInfiniteQuery({
    queryKey: ['digest', topicId],
    queryFn: ({ pageParam = 0 }) =>
      getDigest({ topic_id: topicId, limit: PAGE_SIZE, offset: pageParam }),
    getNextPageParam: (lastPage, allPages) => {
      const totalLoaded = allPages.reduce((acc, p) => acc + p.items.length, 0);
      if (totalLoaded >= MAX_ITEMS) return undefined;
      if (totalLoaded >= lastPage.total_count) return undefined;
      return totalLoaded;
    },
    enabled: isActive,
    refetchInterval: 600000, // 10 minutes
  });

  const allItems = data?.pages?.flatMap((p) => p.items) || [];
  const totalCount = data?.pages?.[0]?.total_count || 0;
  const canFetchMore =
    hasNextPage && allItems.length < MAX_ITEMS && allItems.length < totalCount;

  // Trigger fetchNextPage when sentinel is in view
  useEffect(() => {
    if (inView && canFetchMore && !isFetchingNextPage) {
      fetchNextPage();
    }
  }, [inView, canFetchMore, isFetchingNextPage, fetchNextPage]);

  // Auto-fetch if list is too short to scroll (no scrollbar)
  const autoFetchChecked = useRef(false);
  useEffect(() => {
    if (!isActive || isLoading || autoFetchChecked.current) return;
    // Check after initial render
    const timer = setTimeout(() => {
      if (listRef.current && canFetchMore && !isFetchingNextPage) {
        const el = listRef.current;
        if (el.scrollHeight <= el.clientHeight || el.scrollHeight <= window.innerHeight) {
          fetchNextPage();
        }
      }
      autoFetchChecked.current = true;
    }, 100);
    return () => clearTimeout(timer);
  }, [isActive, isLoading, canFetchMore, isFetchingNextPage, fetchNextPage]);

  if (!isActive) return null;

  if (isLoading) return <div className="loading">Loading digest...</div>;
  if (isError) return <div className="error-message">{error?.message || 'Failed to load digest'}</div>;

  if (allItems.length === 0) {
    return (
      <div className="empty-state">
        <h2>No articles available</h2>
        <p>Check back later for news on this topic.</p>
      </div>
    );
  }

  return (
    <div className="topic-digest" ref={listRef}>
      <div className="cards-grid">
        {allItems.map((summary) => (
          <SummaryCard key={summary.id} summary={summary} />
        ))}
      </div>
      {canFetchMore && (
        <div ref={ref} className="scroll-sentinel">
          {isFetchingNextPage && <div className="loading">Loading more...</div>}
        </div>
      )}
    </div>
  );
}

export default function DigestPage() {
  const {
    data: userTopics,
    isLoading: topicsLoading,
    isError: topicsError,
  } = useQuery({
    queryKey: ['userTopics'],
    queryFn: getUserTopics,
  });

  const [activeTab, setActiveTab] = useState(null);

  // Set default active tab to first topic
  useEffect(() => {
    if (userTopics && userTopics.length > 0 && activeTab === null) {
      setActiveTab(userTopics[0].id);
    }
  }, [userTopics, activeTab]);

  // If active tab is no longer in the topic list, fall back to first
  useEffect(() => {
    if (userTopics && userTopics.length > 0 && activeTab !== null) {
      const stillExists = userTopics.some((t) => t.id === activeTab);
      if (!stillExists) {
        setActiveTab(userTopics[0].id);
      }
    }
  }, [userTopics, activeTab]);

  if (topicsLoading) return <div className="loading">Loading...</div>;
  if (topicsError) return <div className="error-message">Failed to load topics</div>;

  if (!userTopics || userTopics.length === 0) {
    return (
      <div className="empty-state">
        <h2>No topics selected</h2>
        <p>Open settings to choose your preferred topics.</p>
      </div>
    );
  }

  return (
    <div className="digest-page">
      <h1>Today's Briefing</h1>
      <div className="topic-tabs">
        {userTopics.map((topic) => (
          <button
            key={topic.id}
            className={`topic-tab${activeTab === topic.id ? ' active' : ''}`}
            onClick={() => setActiveTab(topic.id)}
          >
            {topic.name}
          </button>
        ))}
      </div>
      {userTopics.map((topic) => (
        <TopicDigest
          key={topic.id}
          topicId={topic.id}
          isActive={activeTab === topic.id}
        />
      ))}
    </div>
  );
}
