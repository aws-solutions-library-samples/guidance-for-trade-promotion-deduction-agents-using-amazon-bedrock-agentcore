import React, { useState, useEffect, useRef } from 'react';
import './App.css';

function App() {
  const [s3Uri, setS3Uri] = useState('s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/');
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [logs, setLogs] = useState([]);
  const [currentAgent, setCurrentAgent] = useState(null);
  const [documents, setDocuments] = useState([]);
  const logsEndRef = useRef(null);

  const addLog = (message, type = 'info') => {
    setLogs(prev => [...prev, { message, type, timestamp: new Date().toLocaleTimeString() }]);
  };

  // Auto-scroll to bottom when logs update
  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const simulateProcessing = async () => {
    setProcessing(true);
    setResult(null);
    setLogs([]);
    setCurrentAgent(null);
    setDocuments([]);

    addLog('🚀 Starting trade promotion deduction processing...', 'orchestrator');
    await sleep(800);

    // Data Agent - Extract documents
    setCurrentAgent('data');
    addLog('📄 Data Agent: Extracting documents from S3...', 'data');
    await sleep(1200);
    
    setDocuments([
      { name: 'Remittance Advice', type: 'PDF', status: 'extracted', data: 'Deduction: $5,000 | Retailer: AnyRetailer Inc.' },
      { name: 'Deal Sheet', type: 'XLSX', status: 'extracted', data: 'Campaign: DS-2024-001 | Promo: Buy 3 Get 1 Free' },
      { name: 'Scan Back Report', type: 'CSV', status: 'extracted', data: 'Units Sold: 8,000 | Period: Q1 2024' }
    ]);
    
    addLog('✓ Found: Remittance Advice, Deal Sheet, Scan Back Report', 'data');
    await sleep(600);

    // Matching Agent
    setCurrentAgent('matching');
    addLog('🔍 Matching Agent: Performing three-way match...', 'matching');
    await sleep(1500);
    addLog('  → Comparing remittance vs campaign agreement', 'matching');
    await sleep(800);
    addLog('  → Validating against sales data', 'matching');
    await sleep(800);
    addLog('  → Running amount verification', 'matching');
    await sleep(1000);
    addLog('✓ Three-way match completed successfully!', 'matching');
    await sleep(600);

    // Categorization Agent
    setCurrentAgent('categorization');
    addLog('🏷️ Categorization Agent: Analyzing deduction type...', 'categorization');
    await sleep(1000);
    addLog('✓ Classified as: Off-Invoice Promotion', 'categorization');
    await sleep(600);

    const mockResult = {
      deduction_id: 'DED-2024-' + Math.floor(Math.random() * 10000),
      retailer: 'AnyRetailer Inc.',
      manufacturer: 'CleanCo Products',
      campaign_id: 'DS-2024-001',
      promotion_type: 'Buy 3, Get 1 Free',
      claimed_amount: 5000.00,
      validated_amount: 4875.00,
      variance: 2.5,
      units_sold: 8000,
      expected_volume: 7800,
      match_status: 'AUTO_APPROVED',
      confidence_score: 94.5,
      processing_time: '3.2s'
    };

    setCurrentAgent('complete');
    addLog('✅ Categorization completed successfully!', 'complete');
    await sleep(500);
    
    setResult(mockResult);
    setProcessing(false);
    addLog('🎉 Processing complete - Deduction auto-approved', 'complete');
  };

  const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));

  return (
    <div className="app">
      <header className="header">
        <div className="header-left">
          <h1>Trade Promotion Deduction Agent</h1>
          <p>Automated three-way matching powered by Amazon Bedrock AgentCore</p>
        </div>
        <div className="header-center">
          <div className="agent-flow">
            <div className={`agent-node ${currentAgent === 'orchestrator' || processing ? 'active' : currentAgent ? 'complete' : ''}`}>
              <div className="agent-icon">🎯</div>
              <div className="agent-label">Orchestrator</div>
            </div>
            <div className={`flow-arrow ${processing ? 'active' : ''}`}>→</div>
            <div className={`agent-node ${currentAgent === 'data' ? 'active' : currentAgent && currentAgent !== 'orchestrator' ? 'complete' : ''}`}>
              <div className="agent-icon">📄</div>
              <div className="agent-label">Data Extraction</div>
            </div>
            <div className={`flow-arrow ${currentAgent === 'data' || currentAgent === 'matching' || currentAgent === 'categorization' || currentAgent === 'complete' ? 'active' : ''}`}>→</div>
            <div className={`agent-node ${currentAgent === 'matching' ? 'active' : currentAgent === 'categorization' || currentAgent === 'complete' ? 'complete' : ''}`}>
              <div className="agent-icon">🔍</div>
              <div className="agent-label">Three-Way Matching</div>
            </div>
            <div className={`flow-arrow ${currentAgent === 'matching' || currentAgent === 'categorization' || currentAgent === 'complete' ? 'active' : ''}`}>→</div>
            <div className={`agent-node ${currentAgent === 'categorization' ? 'active' : currentAgent === 'complete' ? 'complete' : ''}`}>
              <div className="agent-icon">🏷️</div>
              <div className="agent-label">Categorization</div>
            </div>
          </div>
        </div>
        <div className="header-right">
          <div className="status-indicator">
            <span className="status-dot"></span>
            System Ready
          </div>
        </div>
      </header>

      <div className="container">
        {documents.length === 0 && (
          <div className="input-section">
            <label>Document Package Location</label>
            <input
              type="text"
              value={s3Uri}
              onChange={(e) => setS3Uri(e.target.value)}
              disabled={processing}
              placeholder="s3://bucket-name/path/to/documents/"
            />
            <button 
              onClick={simulateProcessing} 
              disabled={processing}
              className="process-btn"
            >
              {processing ? (
                <>⏳ Processing Deduction...</>
              ) : (
                <>▶ Process Deduction</>
              )}
            </button>
          </div>
        )}

        {documents.length > 0 && (
          <div className="documents-panel">
            <div className="documents-grid">
              <h3>📄 Extracted Documents</h3>
              {documents.map((doc, idx) => (
                <div key={idx} className="document-card">
                  <div className="doc-icon">{doc.type === 'PDF' ? '📕' : doc.type === 'XLSX' ? '📊' : '📈'}</div>
                  <div className="doc-info">
                    <div className="doc-name">{doc.name}</div>
                    <div className="doc-type">{doc.type}</div>
                    <div className="doc-data">{doc.data}</div>
                  </div>
                  <div className="doc-status">✓</div>
                </div>
              ))}
            </div>
          </div>
        )}

        <div className="content">
          <div className="panel">
            <div className="panel-header">
              <h3>📋 Agent Activity Log</h3>
            </div>
            <div className="panel-body">
              <div className="logs">
                {logs.length === 0 && (
                  <div className="log-entry info">
                    <span className="timestamp">--:--:--</span>
                    <span className="message">Waiting for processing to start...</span>
                  </div>
                )}
                {logs.map((log, idx) => (
                  <div key={idx} className={`log-entry ${log.type}`}>
                    <span className="timestamp">{log.timestamp}</span>
                    <span className="message">{log.message}</span>
                  </div>
                ))}
                <div ref={logsEndRef} />
              </div>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3>✓ Validation Results</h3>
            </div>
            <div className="panel-body">
              {!result ? (
                <div style={{ textAlign: 'center', padding: '3rem', color: '#9ca3af' }}>
                  <p>No results yet. Click "Process Deduction" to begin.</p>
                </div>
              ) : (
                <div className="result-grid">
                  <div className="result-card">
                    <label>Deduction ID</label>
                    <span className="value">{result.deduction_id}</span>
                  </div>
                  <div className="result-card">
                    <label>Status</label>
                    <span className="status-badge">{result.match_status}</span>
                  </div>
                  <div className="result-card">
                    <label>Retailer</label>
                    <span className="value">{result.retailer}</span>
                  </div>
                  <div className="result-card">
                    <label>Campaign ID</label>
                    <span className="value">{result.campaign_id}</span>
                  </div>
                  <div className="result-card">
                    <label>Promotion Type</label>
                    <span className="value">{result.promotion_type}</span>
                  </div>
                  <div className="result-card">
                    <label>Claimed Amount</label>
                    <span className="value">${result.claimed_amount.toLocaleString('en-US', {minimumFractionDigits: 2})}</span>
                  </div>
                  <div className="result-card">
                    <label>Validated Amount</label>
                    <span className="value">${result.validated_amount.toLocaleString('en-US', {minimumFractionDigits: 2})}</span>
                  </div>
                  <div className="result-card">
                    <label>Variance</label>
                    <span className="value">{result.variance}%</span>
                  </div>
                  <div className="result-card">
                    <label>Units Sold</label>
                    <span className="value">{result.units_sold.toLocaleString()}</span>
                  </div>
                  <div className="result-card">
                    <label>Expected Volume</label>
                    <span className="value">{result.expected_volume.toLocaleString()}</span>
                  </div>
                  <div className="result-card highlight">
                    <label>Confidence Score</label>
                    <span className="confidence">{result.confidence_score}%</span>
                  </div>
                  <div className="result-card">
                    <label>Processing Time</label>
                    <span className="value">{result.processing_time}</span>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
