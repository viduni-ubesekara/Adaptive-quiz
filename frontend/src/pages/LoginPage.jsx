import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { loginStudent, registerStudent } from '../api/authApi';
import { useAssessment } from '../context/AssessmentContext';
import { useVoice } from '../context/VoiceContext';
import './LoginPage.css';

const LoginPage = () => {
  const navigate = useNavigate();
  const { setStudent } = useAssessment();
  const { registerCommands, speak } = useVoice();

  // Register Voice Commands
  useEffect(() => {
    const unregister = registerCommands('login-page', {
      'register': () => { setMode('register'); speak("Switched to registration mode."); },
      'login': () => { setMode('login'); speak("Switched to login mode."); },
      'teacher': () => { speak("Navigating to teacher dashboard."); navigate('/teacher'); },
      'dashboard': () => { speak("Navigating to teacher dashboard."); navigate('/teacher'); }
    });
    return unregister;
  }, [navigate, registerCommands, speak]);

  const [mode, setMode]         = useState('login'); // 'login' | 'register'
  const [loading, setLoading]   = useState(false);
  const [error, setError]       = useState('');

  // Form fields
  const [form, setForm] = useState({
    studentId: '', name: '', email: '', password: '', gradeLevel: 'Year 1',
  });

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
    setError('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      let data;
      if (mode === 'login') {
        data = await loginStudent({ email: form.email, password: form.password });
      } else {
        data = await registerStudent(form);
      }

      // Persist token and student info
      localStorage.setItem('stemToken',   data.data.token);
      localStorage.setItem('stemStudent', JSON.stringify(data.data));
      setStudent(data.data);
      navigate('/lesson-complete');
    } catch (err) {
      setError(err.response?.data?.message || 'Something went wrong. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-card">
        {/* Header */}
        <div className="login-header">
          <div className="login-logo">🧠</div>
          <h1 className="login-title">STEM Assessment</h1>
          <p className="login-subtitle">Behavior-Aware Multi-Level Learning System</p>
        </div>

        {/* Tab switch */}
        <div className="login-tabs">
          <button id="tab-login"    className={`tab-btn ${mode === 'login'    ? 'active' : ''}`} onClick={() => { setMode('login');    setError(''); }}>Login</button>
          <button id="tab-register" className={`tab-btn ${mode === 'register' ? 'active' : ''}`} onClick={() => { setMode('register'); setError(''); }}>Register</button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="login-form">
          {mode === 'register' && (
            <>
              <div className="form-group">
                <label htmlFor="studentId">Student ID</label>
                <input id="studentId" name="studentId" type="text" placeholder="e.g. IT22001234" value={form.studentId} onChange={handleChange} required />
              </div>
              <div className="form-group">
                <label htmlFor="name">Full Name</label>
                <input id="name" name="name" type="text" placeholder="Your full name" value={form.name} onChange={handleChange} required />
              </div>
              <div className="form-group">
                <label htmlFor="gradeLevel">Grade Level</label>
                <select id="gradeLevel" name="gradeLevel" value={form.gradeLevel} onChange={handleChange}>
                  {['Year 1','Year 2','Year 3','Year 4'].map(y => <option key={y}>{y}</option>)}
                </select>
              </div>
            </>
          )}

          <div className="form-group">
            <label htmlFor="email">Email Address</label>
            <input id="email" name="email" type="email" placeholder="student@university.edu" value={form.email} onChange={handleChange} required />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input id="password" name="password" type="password" placeholder="••••••••" value={form.password} onChange={handleChange} required minLength={6} />
          </div>

          {error && <div className="form-error">⚠️ {error}</div>}

          <button id="btn-submit" type="submit" className="btn-primary" disabled={loading}>
            {loading ? <span className="spinner" /> : mode === 'login' ? '🔐 Login' : '📝 Create Account'}
          </button>

          <div style={{ marginTop: '20px', textAlign: 'center', opacity: 0.6, fontSize: '12px' }}>
            <span 
              onClick={() => navigate('/teacher')} 
              style={{ cursor: 'pointer', color: '#6366f1', textDecoration: 'underline' }}
            >
              👩‍🏫 Teacher Research Portal
            </span>
          </div>
        </form>
      </div>
    </div>
  );
};

export default LoginPage;
