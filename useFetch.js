import { useCallback, useEffect, useRef, useState } from "react";
import { errMsg } from "../services/api";

/** Loads data with loading + error state. `interval` (ms) enables quiet background refresh. */
export function useFetch(fn, deps = [], interval = 0) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const fnRef = useRef(fn);
  fnRef.current = fn;
  const run = useCallback(async (silent = false) => {
    if (!silent) setLoading(true);
    try { setData(await fnRef.current()); setError(null); }
    catch (e) { setError(errMsg(e)); }
    finally { setLoading(false); }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  useEffect(() => {
    run();
    if (!interval) return undefined;
    const id = setInterval(() => run(true), interval);
    return () => clearInterval(id);
  }, [run, interval]);
  return { data, error, loading, reload: run };
}
