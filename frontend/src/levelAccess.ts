import { apiFetch } from './api';

/** Levels the learner may see now (N5 up to the chosen level, never above the unlocked level). */
export function fetchVisibleLevels(): Promise<string[]> {
  return apiFetch<{ visible_levels?: string[] }>('/api/v1/auth/me')
    .then((user) => user.visible_levels ?? ['n5'])
    .catch(() => ['n5']);
}

export const JLPT_LEVEL_ORDER = ['n5', 'n4', 'n3', 'n2', 'n1'] as const;
