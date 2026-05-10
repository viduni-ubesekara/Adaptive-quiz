/**
 * pages/ReportPage.jsx
 * Final assessment report showing all aggregated metrics:
 * - Total score, level-wise scores, concept-wise performance
 * - Most common expression, weak areas, hint usage, progress summary
 * - Learning state distribution
 */
import { useEffect, useState } from 'react';
import { useNavigate }         from 'react-router-dom';
import { useAssessment }       from '../context/AssessmentContext';
import { getReport, getProgressOverTime } from '../api/responseApi';
import {
  formatLevelScores, formatConceptPerformance, formatExpressionFrequency,
  formatLearningStates, getPerformanceBadge, formatTotalTime,
  generateStudyPlan, formatProgressHistory
} from '../utils/reportUtils';
import { getExpressionEmoji }  from '../utils/quizLogic';
import { useVoice } from '../context/VoiceContext';
import ResearchCharts      from '../components/research/ResearchCharts';
import './ReportPage.css';

const ScoreCircle = ({ score }) => {
  const badge = getPerformanceBadge(score);
  return (
    <div className="score-circle" style={{ '--score-color': badge.color }}>
      <svg viewBox="0 0 100 100">
        <circle cx="50" cy="50" r="42" className="circle-track" />
        <circle
          cx="50" cy="50" r="42"
          className="circle-fill"
          style={{
            strokeDasharray: `${(score / 100) * 263.9} 263.9`,
            stroke: badge.color,
          }}
        />
      </svg>
      <div className="score-inner">
        <span className="score-value">{Math.round(score)}%</span>
        <span className="score-badge-label" style={{ color: badge.color }}>{badge.label}</span>
      </div>
    </div>
  );
};

const ReportPage = () => {
  const navigate = useNavigate();
  const { student, lesson, sessionId, resetAssessment } = useAssessment();
  const { registerCommands, speak } = useVoice();

  // Register Voice Commands
  useEffect(() => {
    const unregister = registerCommands('report-page', {
      'retry': () => { speak("Restarting assessment."); handleRetry(); },
      'restart': () => { speak("Restarting assessment."); handleRetry(); },
      'logout': () => { speak("Logging out."); localStorage.clear(); navigate('/login'); },
      'login': () => { navigate('/login'); }
    });
    return unregister;
  }, [navigate, registerCommands, speak]);

  const [report,   setReport]   = useState(null);
  const [loading,  setLoading]  = useState(true);
  const [error,    setError]    = useState('');
  const [progress, setProgress] = useState([]);

  useEffect(() => {
    if (!student || !lesson) { navigate('/login'); return; }
    const fetchReport = async () => {
      try {
        const res = await getReport(student.studentId, lesson.lessonId, sessionId);
        setReport(res.data);
        // Load progress timeline in parallel (non-blocking — failure is silent)
        try {
          const prog = await getProgressOverTime(student.studentId, lesson.lessonId);
          setProgress(prog.data || []);
        } catch { /* no history yet */ }
      } catch (err) {
        setError(err.response?.data?.message || 'Failed to generate report.');
      } finally {
        setLoading(false);
      }
    };
    fetchReport();
  }, []);

  const handleRetry = () => {
    resetAssessment();
    navigate('/lesson-complete');
  };

  if (loading) return (
    <div className="report-page">
      <div className="report-loading"><div className="spin-ring"/><p>Generating your report…</p></div>
    </div>
  );

  if (error) return (
    <div className="report-page">
      <div className="report-error"><p>⚠️ {error}</p><button onClick={() => navigate('/lesson-complete')}>← Go Back</button></div>
    </div>
  );

  if (!report) return null;

  const levelScores     = formatLevelScores(report.levelScores);
  const concepts        = formatConceptPerformance(report.conceptPerformance);
  const expressions     = formatExpressionFrequency(report.expressionFrequency);
  const learningStates  = formatLearningStates(report.learningStateDistribution);

  return (
    <div className="report-page">
      <div className="report-container">

        {/* Header */}
        <div className="report-header">
          <h1 className="report-title">📊 Assessment Report</h1>
          <p className="report-meta">{lesson?.title} · {student?.name}</p>
        </div>

        {/* Score + Summary */}
        <div className="report-top">
          <ScoreCircle score={report.totalScore} />
          <div className="report-summary-box">
            <h3>Progress Summary</h3>
            <p className="summary-text">{report.progressSummary}</p>
            <div className="report-stats-row">
              <div className="stat-chip">⏱ {formatTotalTime(report.totalTime)}</div>
              <div className="stat-chip">💡 {report.hintUsageCount} Hints Used</div>
              <div className="stat-chip">{getExpressionEmoji(report.mostCommonExpression)} {report.mostCommonExpression}</div>
            </div>
          </div>
        </div>

        {/* Level-wise scores */}
        <div className="report-section">
          <h3 className="section-title">Level-Wise Performance</h3>
          <div className="level-bars">
            {levelScores.map(({ level, label, score }) => {
              const b = getPerformanceBadge(score);
              return (
                <div key={level} className="level-bar-row">
                  <span className="level-bar-label">L{level} — {label}</span>
                  <div className="level-bar-track">
                    <div className="level-bar-fill" style={{ width: `${score}%`, background: b.color }} />
                  </div>
                  <span className="level-bar-score" style={{ color: b.color }}>{score}%</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Concept-wise performance */}
        <div className="report-section">
          <h3 className="section-title">Concept-Wise Performance</h3>
          <div className="concept-grid">
            {concepts.map(({ concept, score }) => {
              const b = getPerformanceBadge(score);
              return (
                <div key={concept} className="concept-card" style={{ borderColor: b.color + '44' }}>
                  <div className="concept-name">{concept}</div>
                  <div className="concept-score" style={{ color: b.color }}>{score}%</div>
                  <div className="concept-bar-track">
                    <div className="concept-bar-fill" style={{ width: `${score}%`, background: b.color }} />
                  </div>
                  <div className="concept-badge" style={{ background: b.color + '22', color: b.color }}>{b.label}</div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Weak areas */}
        {report.weakAreas?.length > 0 && (
          <div className="report-section">
            <h3 className="section-title">⚠️ Weak Areas</h3>
            <div className="weak-area-list">
              {report.weakAreas.map((area) => (
                <div key={area} className="weak-area-chip">📌 {area}</div>
              ))}
            </div>
            <p className="weak-area-note">These concepts scored below 60%. Focus revision here.</p>
          </div>
        )}

        {/* Expression analysis */}
        <div className="report-section">
          <h3 className="section-title">Facial Expression Analysis</h3>
          <div className="expression-grid">
            {expressions.map(({ expression, count }) => (
              <div key={expression} className={`expression-chip ${expression === report.mostCommonExpression ? 'dominant' : ''}`}>
                <span className="exp-emoji">{getExpressionEmoji(expression)}</span>
                <span className="exp-name">{expression}</span>
                <span className="exp-count">{count}×</span>
              </div>
            ))}
          </div>
        </div>

        {/* Personalized Study Plan (Research Component) */}
        <div className="report-section" style={{ borderLeft: '4px solid #6366f1' }}>
          <h3 className="section-title">✨ Personalized Study Plan</h3>
          <p className="section-subtitle">Tailored recommendations based on your performance &amp; behavior signals</p>
          <div className="study-plan-cards">
            {generateStudyPlan(report).map((item, idx) => {
              const typeConfig = {
                conceptual: { color: '#ef4444', bg: 'rgba(239,68,68,0.08)',  border: 'rgba(239,68,68,0.22)',  badge: 'Review Needed',    badgeBg: 'rgba(239,68,68,0.15)' },
                behavioral: { color: '#a78bfa', bg: 'rgba(167,139,250,0.08)', border: 'rgba(167,139,250,0.22)', badge: 'Behavior Insight', badgeBg: 'rgba(167,139,250,0.15)' },
                resource:   { color: '#22c55e', bg: 'rgba(34,197,94,0.08)',  border: 'rgba(34,197,94,0.22)',  badge: 'Next Action',      badgeBg: 'rgba(34,197,94,0.15)' },
              };
              const cfg = typeConfig[item.type] || typeConfig.resource;
              return (
                <div key={idx} className="study-card" style={{ background: cfg.bg, borderColor: cfg.border }}>
                  <div className="study-card-header">
                    <span className="study-card-icon">{item.icon}</span>
                    <span className="study-card-badge" style={{ background: cfg.badgeBg, color: cfg.color }}>{cfg.badge}</span>
                  </div>
                  <div className="study-card-title" style={{ color: cfg.color }}>{item.title}</div>
                  <div className="study-card-content">{item.content}</div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Progress Over Time */}
        {progress.length > 1 && (
          <div className="report-section" style={{ borderLeft: '4px solid #22c55e' }}>
            <h3 className="section-title">📈 Progress Over Time</h3>
            <p className="section-subtitle">{progress.length} sessions tracked — your learning journey</p>
            <div className="progress-timeline-v2">
              {formatProgressHistory(progress).map((entry, idx) => {
                const b = getPerformanceBadge(entry.totalScore);
                const isLatest = idx === progress.length - 1;
                return (
                  <div key={entry.sessionIndex} className={`progress-card${isLatest ? ' progress-card-latest' : ''}`}>
                    <div className="progress-card-top">
                      <div className="progress-card-session">
                        <span className="progress-card-dot" style={{ background: b.color }} />
                        Session {entry.sessionIndex}
                        {isLatest && <span className="progress-card-latest-badge">Latest</span>}
                      </div>
                      {entry.date && <span className="progress-card-date">{entry.date}</span>}
                    </div>
                    <div className="progress-card-body">
                      <div className="progress-card-score-row">
                        <span className="progress-card-score" style={{ color: b.color }}>{entry.totalScore}%</span>
                        <span className="progress-card-badge-label" style={{ background: b.color + '22', color: b.color }}>{b.label}</span>
                        {entry.scoreDelta !== null && (
                          <span className={`progress-card-delta ${entry.scoreDelta >= 0 ? 'up' : 'down'}`}>
                            {entry.scoreDelta >= 0 ? '▲' : '▼'} {Math.abs(entry.scoreDelta)}%
                          </span>
                        )}
                      </div>
                      <div className="progress-card-bar-track">
                        <div className="progress-card-bar-fill" style={{ width: `${entry.totalScore}%`, background: b.color }} />
                      </div>
                      {(entry.improvedConcepts.length > 0 || entry.persistentWeakAreas.length > 0) && (
                        <div className="progress-card-tags">
                          {entry.improvedConcepts.map((c) => (
                            <span key={c} className="progress-tag-improved">✓ {c}</span>
                          ))}
                          {entry.persistentWeakAreas.map((c) => (
                            <span key={c} className="progress-tag-weak">⚠ {c}</span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Research Visualization */}
        <ResearchCharts responses={report.responses} />

        {/* Learning state distribution */}
        <div className="report-section">
          <h3 className="section-title">Learning State Distribution</h3>
          <div className="state-bars">
            {learningStates.map(({ state, label, count, color }) => {
              const total = Object.values(report.learningStateDistribution || {}).reduce((a, b) => a + b, 0);
              const pct   = total ? Math.round((count / total) * 100) : 0;
              return (
                <div key={state} className="state-bar-row">
                  <span className="state-bar-label" style={{ color }}>{label}</span>
                  <div className="state-bar-track">
                    <div className="state-bar-fill" style={{ width: `${pct}%`, background: color }} />
                  </div>
                  <span className="state-bar-pct" style={{ color }}>{count} ({pct}%)</span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Actions */}
        <div className="report-actions">
          <button id="btn-retry" className="btn-retry" onClick={handleRetry}>🔄 Retry Assessment</button>
          <button id="btn-logout" className="btn-logout" onClick={() => { localStorage.clear(); navigate('/login'); }}>← Logout</button>
        </div>

      </div>
    </div>
  );
};

export default ReportPage;
