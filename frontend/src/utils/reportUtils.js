/**
 * utils/reportUtils.js
 * Helper functions for building the report display data from raw API response.
 */

/**
 * Convert a levelScores map object to a sorted array for charts/tables.
 * @param {object} levelScores  e.g. { "1": 66.7, "2": 33.3, "3": 100 }
 * @returns {Array} [{ level, label, score }]
 */
export const formatLevelScores = (levelScores = {}) => {
  const labels = { 1: 'Basic', 2: 'Concept', 3: 'Advanced' };
  return Object.entries(levelScores)
    .sort(([a], [b]) => Number(a) - Number(b))
    .map(([level, score]) => ({
      level: Number(level),
      label: labels[Number(level)] || `Level ${level}`,
      score: Number(score),
    }));
};

/**
 * Convert a conceptPerformance map to sorted array (worst first).
 * @param {object} conceptPerformance e.g. { "Heart Structure": 75 }
 * @returns {Array} [{ concept, score }]
 */
export const formatConceptPerformance = (conceptPerformance = {}) => {
  return Object.entries(conceptPerformance)
    .map(([concept, score]) => ({ concept, score: Number(score) }))
    .sort((a, b) => a.score - b.score); // worst first
};

/**
 * Convert expressionFrequency map to sorted array for display.
 * @param {object} freq e.g. { neutral: 4, confused: 2 }
 * @returns {Array} [{ expression, count }]
 */
export const formatExpressionFrequency = (freq = {}) => {
  return Object.entries(freq)
    .map(([expression, count]) => ({ expression, count: Number(count) }))
    .sort((a, b) => b.count - a.count);
};

/**
 * Determine performance badge label from a score percentage.
 */
export const getPerformanceBadge = (score) => {
  if (score >= 85) return { label: 'Excellent', color: '#22c55e' };
  if (score >= 70) return { label: 'Good',      color: '#84cc16' };
  if (score >= 50) return { label: 'Fair',      color: '#f59e0b' };
  return              { label: 'Needs Work',  color: '#ef4444' };
};

/**
 * Format total time in seconds to a readable string.
 */
export const formatTotalTime = (seconds) => {
  if (!seconds) return '0s';
  const m = Math.floor(seconds / 60);
  const s = Math.round(seconds % 60);
  return m > 0 ? `${m}m ${s}s` : `${s}s`;
};

/**
 * Convert learning state distribution map to display array.
 */
export const formatLearningStates = (distribution = {}) => {
  const labels = {
    strong_understanding:  'Strong',
    partial_understanding: 'Partial',
    weak_understanding:    'Weak',
    needs_hint:            'Needs Hint',
  };
  const colors = {
    strong_understanding:  '#22c55e',
    partial_understanding: '#f59e0b',
    weak_understanding:    '#f97316',
    needs_hint:            '#ef4444',
  };
  return Object.entries(distribution)
    .map(([state, count]) => ({
      state,
      label: labels[state] || state,
      count: Number(count),
      color: colors[state] || '#6b7280',
    }))
    .sort((a, b) => b.count - a.count);
};

/**
 * Format the progress timeline returned by GET /api/reports/progress/:studentId/:lessonId
 * into a display-ready array.
 * @param {Array} history  Raw timeline entries from the API
 * @returns {Array}        Cleaned entries safe for rendering
 */
export const formatProgressHistory = (history = []) => {
  return history.map((entry) => ({
    sessionIndex:        entry.sessionIndex,
    sessionId:           entry.sessionId,
    date:                entry.date ? new Date(entry.date).toLocaleDateString() : '',
    totalScore:          Number(entry.totalScore),
    scoreDelta:          entry.scoreDelta !== null ? Number(entry.scoreDelta) : null,
    weakAreas:           entry.weakAreas || [],
    improvedConcepts:    entry.improvedConcepts || [],
    persistentWeakAreas: entry.persistentWeakAreas || [],
    hintUsageCount:      entry.hintUsageCount || 0,
  }));
};

/**
 * RESEARCH COMPONENT: Generate Pedagogical Study Plan
 * Analyzes performance and behavior to provide actionable study advice.
 */
export const generateStudyPlan = (report) => {
  const plan = [];
  const { totalScore, weakAreas, responses, totalTime } = report;

  // 1. Conceptual Advice
  if (weakAreas && weakAreas.length > 0) {
    plan.push({
      type: 'conceptual',
      title: 'Targeted Review Required',
      content: `Focus your next study session on: ${weakAreas.join(', ')}. Your accuracy in these areas was below 60%.`,
      icon: '📚'
    });
  } else if (totalScore > 90) {
    plan.push({
      type: 'conceptual',
      title: 'Advanced Challenge Recommended',
      content: `Mastery achieved! You're ready for more complex applications of these STEM concepts.`,
      icon: '🚀'
    });
  }

  // 2. Behavioral Advice (Cognitive Load & Persistence)
  const avgLoad = responses?.reduce((sum, r) => sum + (r.cognitiveLoad || 0), 0) / (responses?.length || 1);
  
  if (avgLoad > 70) {
    plan.push({
      type: 'behavioral',
      title: 'Manage Cognitive Overload',
      content: `Your mental effort was high during this session. Try breaking the material into smaller chunks and taking 5-minute 'brain breaks'.`,
      icon: '🧠'
    });
  } else if (avgLoad < 30 && totalScore > 80) {
    plan.push({
      type: 'behavioral',
      title: 'High Fluency Detected',
      content: `You navigated these questions with very low mental strain. You are ready for a faster-paced curriculum.`,
      icon: '⚡'
    });
  }

  if (totalTime > 300) {
    plan.push({
      type: 'behavioral',
      title: 'Strong Persistence Habits',
      content: `Great work spending significant time analyzing each problem. Deep focus is a critical skill for STEM research.`,
      icon: '🔥'
    });
  }

  // 3. Recommended Actions
  plan.push({
    type: 'resource',
    title: 'Suggested Next Action',
    content: totalScore < 60 
      ? 'Review the basic AR heart model again to reinforce the foundations.' 
      : 'Explore the "Pathology & Disease" advanced module for this lesson.',
    icon: '✨'
  });

  return plan;
};
