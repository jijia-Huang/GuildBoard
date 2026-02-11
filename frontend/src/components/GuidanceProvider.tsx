import React, { createContext, useCallback, useContext, useMemo, useState } from 'react';
import type { GuidanceDisplay } from '../types/guidance';
import { Guidance } from './Guidance';

type GuidanceContextValue = {
  guidance: GuidanceDisplay | null;
  setGuidance: (guidance: GuidanceDisplay | null) => void;
  clearGuidance: () => void;
};

const GuidanceContext = createContext<GuidanceContextValue | null>(null);

export function GuidanceProvider({ children }: { children: React.ReactNode }) {
  const [guidance, setGuidance] = useState<GuidanceDisplay | null>(null);

  const clearGuidance = useCallback(() => setGuidance(null), []);

  const value = useMemo<GuidanceContextValue>(
    () => ({ guidance, setGuidance, clearGuidance }),
    [guidance, clearGuidance],
  );

  return (
    <GuidanceContext.Provider value={value}>{children}</GuidanceContext.Provider>
  );
}

export function useGuidance() {
  const ctx = useContext(GuidanceContext);
  if (!ctx) {
    throw new Error('useGuidance must be used within GuidanceProvider');
  }
  return ctx;
}

/**
 * A simple "global" outlet. Put this near the top of your App shell so any
 * page / MCP call can surface Guidance consistently.
 */
export function GuidanceGlobal({
  'aria-label': ariaLabel = 'Guidance',
}: {
  'aria-label'?: string;
}) {
  const { guidance, clearGuidance } = useGuidance();
  if (!guidance) return null;

  return <Guidance {...guidance} aria-label={ariaLabel} onDismiss={clearGuidance} />;
}

