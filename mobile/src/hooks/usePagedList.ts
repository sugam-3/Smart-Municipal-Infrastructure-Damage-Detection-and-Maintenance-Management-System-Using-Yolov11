import { useFocusEffect } from '@react-navigation/native';
import { useCallback, useRef, useState } from 'react';

import { parseApiError } from '../api/errors';
import type { PageMeta } from '../api/types';

type Fetcher<T, F> = (filters: F, page: number) => Promise<{ items: T[]; meta: PageMeta }>;

/**
 * A list read from the server one page at a time. It reloads when the filters
 * change and whenever the screen comes back into view.
 * `filters` must be a stable value (use useMemo) or the list reloads on every render.
 */
export function usePagedList<T extends { id: number }, F>(filters: F, fetchPage: Fetcher<T, F>) {
  const [items, setItems] = useState<T[]>([]);
  const [total, setTotal] = useState(0);
  const [pages, setPages] = useState(1);
  const [page, setPage] = useState(1);
  const [firstLoad, setFirstLoad] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const latest = useRef(0);

  const reload = useCallback(async () => {
    const ticket = ++latest.current;
    try {
      const result = await fetchPage(filters, 1);
      if (ticket !== latest.current) return; // a newer request replaced this one
      setItems(result.items);
      setTotal(result.meta.total);
      setPages(result.meta.pages);
      setPage(1);
      setError(null);
    } catch (failure) {
      if (ticket === latest.current) setError(parseApiError(failure).message);
    } finally {
      if (ticket === latest.current) {
        setFirstLoad(false);
        setRefreshing(false);
      }
    }
  }, [filters, fetchPage]);

  useFocusEffect(
    useCallback(() => {
      void reload();
    }, [reload]),
  );

  const loadMore = useCallback(async () => {
    if (loadingMore || firstLoad || page >= pages) return;
    const ticket = latest.current;
    setLoadingMore(true);
    try {
      const result = await fetchPage(filters, page + 1);
      if (ticket !== latest.current) return;
      setItems((current) => [...current, ...result.items.filter((n) => !current.some((c) => c.id === n.id))]);
      setPage(page + 1);
      setPages(result.meta.pages);
    } catch (failure) {
      setError(parseApiError(failure).message);
    } finally {
      setLoadingMore(false);
    }
  }, [filters, fetchPage, firstLoad, loadingMore, page, pages]);

  const refresh = useCallback(() => {
    setRefreshing(true);
    void reload();
  }, [reload]);

  return { items, total, firstLoad, loadingMore, refreshing, error, reload, loadMore, refresh };
}
