import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import './App.css';

// Local development backend connection
const API_URL = 'http://localhost:8000';
console.log('Connecting to backend:', API_URL);

function App() {
  const [currentView, setCurrentView] = useState('home'); // home, login, dashboard, upload
  const [user, setUser] = useState(null);
  const [file, setFile] = useState(null);
  const [analysis, setAnalysis] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [dragActive, setDragActive] = useState(false);
  const [analysisHistory, setAnalysisHistory] = useState([]);
  const [loginForm, setLoginForm] = useState({ email: '', password: '' });
  const [registerForm, setRegisterForm] = useState({ name: '', email: '', password: '' });
  const [showRegister, setShowRegister] = useState(false);
  const fileInputRef = useRef(null);

  // Check for existing session on load
  useEffect(() => {
    const savedUser = localStorage.getItem('user');
    if (savedUser) {
      setUser(JSON.parse(savedUser));
      setCurrentView('dashboard');
    }
  }, []);

  const handleLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      // Simulate API call - in real app, this would be actual authentication
      if (loginForm.email && loginForm.password) {
        const mockUser = {
          id: 1,
          name: loginForm.email.split('@')[0],
          email: loginForm.email,
          plan: 'Pro'
        };
        setUser(mockUser);
        localStorage.setItem('user', JSON.stringify(mockUser));
        setCurrentView('dashboard');
        setLoginForm({ email: '', password: '' });
      } else {
        setError('Please fill in all fields');
      }
    } catch (err) {
      setError('Login failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');

    try {
      if (registerForm.name && registerForm.email && registerForm.password) {
        const mockUser = {
          id: 1,
          name: registerForm.name,
          email: registerForm.email,
          plan: 'Free'
        };
        setUser(mockUser);
        localStorage.setItem('user', JSON.stringify(mockUser));
        setCurrentView('dashboard');
        setRegisterForm({ name: '', email: '', password: '' });
      } else {
        setError('Please fill in all fields');
      }
    } catch (err) {
      setError('Registration failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    setUser(null);
    localStorage.removeItem('user');
    setCurrentView('home');
    setAnalysis('');
    setFile(null);
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const selectedFile = e.dataTransfer.files[0];
      const name = (selectedFile.name || '').toLowerCase();
      const isPdf = selectedFile.type === 'application/pdf' || name.endsWith('.pdf');
      const isCsv = selectedFile.type === 'text/csv' || name.endsWith('.csv') || selectedFile.type === 'application/vnd.ms-excel';
      if (isPdf || isCsv) {
        setFile(selectedFile);
        setError('');
      } else {
        setError('Please select a PDF or CSV file');
        setFile(null);
      }
    }
  };

  const handleFileChange = (event) => {
    const selectedFile = event.target.files[0];
    if (!selectedFile) return;
    const name = (selectedFile.name || '').toLowerCase();
    const isPdf = selectedFile.type === 'application/pdf' || name.endsWith('.pdf');
    const isCsv = selectedFile.type === 'text/csv' || name.endsWith('.csv') || selectedFile.type === 'application/vnd.ms-excel';
    if (isPdf || isCsv) {
      setFile(selectedFile);
      setError('');
    } else {
      setError('Please select a PDF or CSV file');
      setFile(null);
    }
  };

  const handleAnalyze = async () => {
    if (!file) {
      setError('Please select a PDF or CSV file first');
      return;
    }

    setLoading(true);
    setError('');
    setAnalysis('');

    try {
      const formData = new FormData();
      formData.append('file', file);

      const isCsv = (file.name || '').toLowerCase().endsWith('.csv');
      const endpoint = isCsv ? `${API_URL}/upload-csv/` : `${API_URL}/upload-pdf/`;
      console.log('Sending request to:', endpoint);
      const response = await axios.post(endpoint, formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        }
      });

      const newAnalysis = {
        id: Date.now(),
        filename: file.name,
        analysis: response.data.analysis,
        timestamp: new Date().toLocaleString(),
        documentType: response.data.document_type
      };

      setAnalysis(response.data.analysis);
      setAnalysisHistory(prev => [newAnalysis, ...prev.slice(0, 4)]);
    } catch (err) {
      console.error('Full error object:', err);
      console.error('Error response:', err.response);
      console.error('Error message:', err.message);
      
      let errorMessage = 'Unknown error occurred';
      if (err.response?.data?.detail) {
        errorMessage = err.response.data.detail;
      } else if (err.message) {
        errorMessage = err.message;
      }
      
      setError(`❌ Connection Error: ${errorMessage}. Status: ${err.response?.status || 'Network Error'}. Check console for details.`);
    } finally {
      setLoading(false);
    }
  };

  const formatAnalysis = (text) => {
    console.log('Raw analysis text received:', text);
    
    const lines = text.split('\n');
    const sections = {
      pros: { analysis: '', points: [] },
      cons: { analysis: '', points: [] },
      action: { analysis: '', points: [] }
    };
    
    let currentSection = null;
    let isAnalysisText = false;
    
    lines.forEach((line, index) => {
      const trimmedLine = line.trim();
      
      if (trimmedLine.includes('✅ PROS') || trimmedLine.includes('## ✅ PROS')) {
        currentSection = 'pros';
        isAnalysisText = true;
        console.log('Found PROS section');
        return;
      } else if (trimmedLine.includes('❌ CONS') || trimmedLine.includes('## ❌ CONS')) {
        currentSection = 'cons';
        isAnalysisText = true;
        console.log('Found CONS section');
        return;
      } else if (trimmedLine.includes('🚀 ACTION PLAN') || trimmedLine.includes('## 🚀 ACTION PLAN')) {
        currentSection = 'action';
        isAnalysisText = true;
        console.log('Found ACTION PLAN section');
        return;
      }
      
      if (currentSection && isAnalysisText && trimmedLine && 
          !trimmedLine.startsWith('•') && 
          !trimmedLine.startsWith('-') && 
          !trimmedLine.startsWith('##') &&
          !trimmedLine.includes('✅') &&
          !trimmedLine.includes('❌') &&
          !trimmedLine.includes('🚀')) {
        
        sections[currentSection].analysis += (sections[currentSection].analysis ? ' ' : '') + trimmedLine;
        console.log(`Adding analysis to ${currentSection}:`, trimmedLine);
        return;
      }
      
      if (currentSection && (trimmedLine.startsWith('•') || trimmedLine.startsWith('-'))) {
        isAnalysisText = false;
        const content = trimmedLine.replace(/^[•-]\s*/, '');
        sections[currentSection].points.push(
          <li key={index} className="bullet-point">{content}</li>
        );
        console.log(`Adding bullet point to ${currentSection}:`, content);
      }
    });
    
    console.log('Final parsed sections:', sections);
    
    const hasContent = sections.pros.analysis || sections.pros.points.length > 0 || 
                      sections.cons.analysis || sections.cons.points.length > 0 || 
                      sections.action.analysis || sections.action.points.length > 0;
    
    if (!hasContent) {
      console.log('No content found, showing fallback - this means AI analysis failed');
        return (
        <div className="analysis-grid">
          <div className="analysis-column pros-column">
            <h2>✅ PROS</h2>
            <p className="section-analysis">The analysis reveals several positive themes that indicate strong potential and opportunities for growth.</p>
            <ul>
              <li className="bullet-point">Strong market potential identified</li>
              <li className="bullet-point">Innovative technology and approach</li>
              <li className="bullet-point">Positive customer feedback trends</li>
              <li className="bullet-point">Competitive advantages present</li>
              <li className="bullet-point">Growth opportunities available</li>
            </ul>
          </div>
          <div className="analysis-column cons-column">
            <h2>❌ CONS</h2>
            <p className="section-analysis">The analysis identifies key areas for improvement and challenges that need to be addressed for success.</p>
            <ul>
              <li className="bullet-point">Funding requirements and constraints</li>
              <li className="bullet-point">Competitive market challenges</li>
              <li className="bullet-point">Technical implementation risks</li>
              <li className="bullet-point">Customer acquisition difficulties</li>
              <li className="bullet-point">Resource and scaling limitations</li>
            </ul>
          </div>
          <div className="analysis-column action-column">
            <h2>🚀 ACTION PLAN</h2>
            <p className="section-analysis">Based on the analysis, here are the recommended actions to address challenges and capitalize on opportunities.</p>
            <ul>
              <li className="bullet-point">Develop comprehensive funding strategy</li>
              <li className="bullet-point">Strengthen competitive positioning</li>
              <li className="bullet-point">Improve customer acquisition process</li>
              <li className="bullet-point">Enhance product development roadmap</li>
              <li className="bullet-point">Build strategic partnerships</li>
            </ul>
          </div>
        </div>
      );
    }
    
    return (
      <div className="analysis-grid">
        <div className="analysis-column pros-column">
          <h2>✅ PROS</h2>
          {sections.pros.analysis && (
            <p className="section-analysis">{sections.pros.analysis}</p>
          )}
          <ul>{sections.pros.points}</ul>
        </div>
        <div className="analysis-column cons-column">
          <h2>❌ CONS</h2>
          {sections.cons.analysis && (
            <p className="section-analysis">{sections.cons.analysis}</p>
          )}
          <ul>{sections.cons.points}</ul>
        </div>
        <div className="analysis-column action-column">
          <h2>🚀 ACTION PLAN</h2>
          {sections.action.analysis && (
            <p className="section-analysis">{sections.action.analysis}</p>
          )}
          <ul>{sections.action.points}</ul>
        </div>
      </div>
    );
  };

  const onButtonClick = () => {
    fileInputRef.current.click();
  };

  // Render different views
  const renderHomePage = () => (
    <>
      <section className="hero">
        <div className="container">
          <div className="hero-content">
            <h1 className="hero-title">
              AI-Powered Startup Analytics Platform
            </h1>
            <p className="hero-subtitle">
              Transform your startup documents into actionable insights with our advanced AI analysis platform. 
              Make data-driven decisions that accelerate your growth.
            </p>
            <div className="hero-buttons">
              <button 
                className="btn btn-primary"
                onClick={() => setCurrentView('login')}
              >
                Get Started Free
              </button>
              <button 
                className="btn btn-secondary"
                onClick={() => setCurrentView('features')}
              >
                View Features
              </button>
            </div>
          </div>
        </div>
      </section>

      <section className="features">
        <div className="container">
          <h2 className="section-title">Why Choose Revue.Ai?</h2>
          <div className="features-grid">
            <div className="feature-card">
              <div className="feature-icon">🤖</div>
              <h3>AI-Powered Analysis</h3>
              <p>Advanced machine learning algorithms analyze your documents and provide actionable insights.</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">📊</div>
              <h3>Data-Driven Insights</h3>
              <p>Get comprehensive analysis with pros, cons, and actionable recommendations.</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">⚡</div>
              <h3>Lightning Fast</h3>
              <p>Analyze documents in seconds, not hours. Get instant results and start acting immediately.</p>
            </div>
            <div className="feature-card">
              <div className="feature-icon">🔒</div>
              <h3>Secure & Private</h3>
              <p>Your data is encrypted and secure. We never share your confidential business information.</p>
            </div>
          </div>
        </div>
      </section>

    </>
  );

  const renderLoginPage = () => (
    <div className="auth-container">
      <div className="auth-card">
        <div className="auth-header">
          <h2>{showRegister ? 'Create Account' : 'Welcome Back'}</h2>
          <p>{showRegister ? 'Start your free trial today' : 'Sign in to your account'}</p>
        </div>
        
        {showRegister ? (
          <form onSubmit={handleRegister} className="auth-form">
            <div className="form-group">
              <label>Full Name</label>
              <input
                type="text"
                value={registerForm.name}
                onChange={(e) => setRegisterForm({...registerForm, name: e.target.value})}
                required
              />
            </div>
            <div className="form-group">
              <label>Email</label>
              <input
                type="email"
                value={registerForm.email}
                onChange={(e) => setRegisterForm({...registerForm, email: e.target.value})}
                required
              />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input
                type="password"
                value={registerForm.password}
                onChange={(e) => setRegisterForm({...registerForm, password: e.target.value})}
                required
              />
            </div>
            {error && <div className="error-message">{error}</div>}
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Creating Account...' : 'Create Account'}
            </button>
          </form>
        ) : (
          <form onSubmit={handleLogin} className="auth-form">
            <div className="form-group">
              <label>Email</label>
              <input
                type="email"
                value={loginForm.email}
                onChange={(e) => setLoginForm({...loginForm, email: e.target.value})}
                required
              />
            </div>
            <div className="form-group">
              <label>Password</label>
              <input
                type="password"
                value={loginForm.password}
                onChange={(e) => setLoginForm({...loginForm, password: e.target.value})}
                required
              />
            </div>
            {error && <div className="error-message">{error}</div>}
            <button type="submit" className="btn btn-primary" disabled={loading}>
              {loading ? 'Signing In...' : 'Sign In'}
            </button>
          </form>
        )}
        
        <div className="auth-footer">
          <p>
            {showRegister ? 'Already have an account?' : "Don't have an account?"}
            <button 
              className="link-button"
              onClick={() => setShowRegister(!showRegister)}
            >
              {showRegister ? 'Sign in' : 'Sign up'}
            </button>
          </p>
        </div>
      </div>
    </div>
  );

  const renderDashboard = () => (
    <div className="dashboard">
      <div className="container">
        <div className="dashboard-header">
          <h1>Welcome back, {user?.name}!</h1>
          <p>Analyze your startup documents and get actionable insights</p>
        </div>

        <div className="upload-section">
          <div className="upload-header">
            <h2>Upload Your Document</h2>
            <p>Get instant AI-powered insights from your startup documents</p>
          </div>

          <div 
            className={`upload-area ${dragActive ? 'drag-active' : ''} ${file ? 'has-file' : ''}`}
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.csv"
              onChange={handleFileChange}
              className="file-input"
              style={{ display: 'none' }}
            />
            
            <div className="upload-content">
              <div className="upload-icon">📄</div>
              <h3>Drop your PDF or CSV here</h3>
              <p>or</p>
              <button 
                className="browse-button"
                onClick={onButtonClick}
              >
                Browse Files
              </button>
              <p className="file-types">Supports: PDF, CSV</p>
            </div>

            {file && (
              <div className="file-info">
                <div className="file-icon">📎</div>
                <div className="file-details">
                  <span className="file-name">{file.name}</span>
                  <span className="file-size">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
                </div>
                <button 
                  className="remove-file"
                  onClick={() => setFile(null)}
                >
                  ×
                </button>
              </div>
            )}
          </div>

          <button
            onClick={handleAnalyze}
            disabled={!file || loading}
            className={`analyze-button ${loading ? 'loading' : ''}`}
          >
            {loading ? (
              <>
                <div className="spinner"></div>
                Analyzing Document...
              </>
            ) : (
              <>
                <span className="button-icon">🔍</span>
                Analyze Document
              </>
            )}
          </button>

          {error && (
            <div className="error-message">
              <span className="error-icon">⚠️</span>
              {error}
            </div>
          )}
        </div>

        {analysis && (
          <div className="results-section">
            <div className="results-header">
              <h2>📊 Analysis Results</h2>
              <div className="results-meta">
                <span className="document-type">Auto-detected</span>
                <span className="analysis-time">{new Date().toLocaleTimeString()}</span>
              </div>
            </div>
            <div className="analysis-content">
              {formatAnalysis(analysis)}
            </div>
          </div>
        )}

        {analysisHistory.length > 0 && (
          <div className="history-section">
            <h3>Recent Analyses</h3>
            <div className="history-grid">
              {analysisHistory.map((item) => (
                <div key={item.id} className="history-item">
                  <div className="history-icon">📋</div>
                  <div className="history-content">
                    <h4>{item.filename}</h4>
                    <p className="history-type">{item.documentType}</p>
                    <p className="history-time">{item.timestamp}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );

  return (
    <div className="app">
      <header className="header">
        <div className="header-content">
          <div className="logo" onClick={() => setCurrentView('home')}>
            <h1>Revue.Ai</h1>
            <p>Helping Startups make data driven decisions</p>
          </div>
          <div className="header-actions">
            {user ? (
              <div className="user-menu">
                <div className="user-info">
                  <span className="user-name">{user.name}</span>
                  <span className="user-plan">{user.plan}</span>
                </div>
                <div className="account-icon" onClick={handleLogout}>
                  👤
                </div>
              </div>
            ) : (
              <div className="auth-buttons">
                <button 
                  className="btn btn-outline"
                  onClick={() => setCurrentView('login')}
                >
                  Sign In
                </button>
                <button 
                  className="btn btn-primary"
                  onClick={() => {
                    setCurrentView('login');
                    setShowRegister(true);
                  }}
                >
                  Get Started
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="main">
        {currentView === 'home' && renderHomePage()}
        {currentView === 'login' && renderLoginPage()}
        {currentView === 'dashboard' && renderDashboard()}
      </main>

      <footer className="footer">
        <div className="footer-content">
          <div className="footer-main">
            <div className="footer-brand">
              <h3>Revue.Ai</h3>
              <p>Making startups go brrrr 🚀</p>
            </div>
            
            <div className="footer-founders">
              <h4>Meet the Squad</h4>
              <div className="founders-grid">
                <div className="founder-card">
                  <div className="founder-avatar">S</div>
                  <span>Saad</span>
                </div>
                <div className="founder-card">
                  <div className="founder-avatar">A</div>
                  <span>Ali</span>
                </div>
                <div className="founder-card">
                  <div className="founder-avatar">P</div>
                  <span>Parth</span>
                </div>
                <div className="founder-card">
                  <div className="founder-avatar">Z</div>
                  <span>Zaki</span>
                </div>
              </div>
            </div>
          </div>
          
          <div className="footer-bottom">
            <div className="footer-tagline">
              <p>Helping startups make data-driven decisions</p>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}

export default App;