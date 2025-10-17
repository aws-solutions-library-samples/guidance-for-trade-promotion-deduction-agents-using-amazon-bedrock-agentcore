import React, { useState, useEffect, useRef } from 'react';
import './App.css';
import { invokeAgent } from './services/agentcore';

function App() {
  const [s3Uri, setS3Uri] = useState('s3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/');
  const [processing, setProcessing] = useState(false);
  const [result, setResult] = useState(null);
  const [logs, setLogs] = useState([]);
  const [currentAgent, setCurrentAgent] = useState(null);
  const [streamingText, setStreamingText] = useState('');
  const logsEndRef = useRef(null);

  useEffect(() => {
    logsEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs]);

  const processDeductions = async () => {
    setProcessing(true);
    setResult(null);
    setLogs([]);
    setStreamingText('');
    setCurrentAgent('orchestrator');

    try {
      setLogs([{ message: '🚀 Invoking AgentCore orchestrator...', type: 'orchestrator', timestamp: new Date().toLocaleTimeString() }]);
      
      await invokeAgent(s3Uri, (chunk) => {
        setStreamingText(prev => prev + chunk);
        setLogs(prev => [...prev, { message: chunk, type: 'stream', timestamp: new Date().toLocaleTimeString() }]);
      });

      setLogs(prev => [...prev, { message: '✅ Processing complete', type: 'success', timestamp: new Date().toLocaleTimeString() }]);
    } catch (error) {
      setLogs(prev => [...prev, { message: `❌ Error: ${error.message}`, type: 'error', timestamp: new Date().toLocaleTimeString() }]);
    } finally {
      setProcessing(false);
      setCurrentAgent(null);
    }
  };

  return (
    <div className="App">
      <header className="App-header">
        <h1>Trade Promotion Deduction Agent</h1>
        <p>Powered by Amazon Bedrock AgentCore</p>
      </header>

      <div className="container">
        <div className="input-section">
          <label>S3 Document Package URI:</label>
          <input
            type="text"
            value={s3Uri}
            onChange={(e) => setS3Uri(e.target.value)}
            disabled={processing}
          />
          <button onClick={processDeductions} disabled={processing || !s3Uri}>
            {processing ? 'Processing...' : 'Process Deductions'}
          </button>
        </div>

        <div className="agent-flow">
          <div className={`agent-card ${currentAgent === 'orchestrator' ? 'active' : ''}`}>
            <h3>🎯 Orchestrator</h3>
            <p>Workflow coordination</p>
          </div>
          <div className="arrow">→</div>
          <div className={`agent-card ${currentAgent === 'data' ? 'active' : ''}`}>
            <h3>📄 Data Agent</h3>
            <p>Document extraction</p>
          </div>
          <div className="arrow">→</div>
          <div className={`agent-card ${currentAgent === 'matching' ? 'active' : ''}`}>
            <h3>🔍 Matching Agent</h3>
            <p>Three-way validation</p>
          </div>
          <div className="arrow">→</div>
          <div className={`agent-card ${currentAgent === 'categorization' ? 'active' : ''}`}>
            <h3>🏷️ Categorization</h3>
            <p>Deduction classification</p>
          </div>
        </div>

        <div className="logs-section">
          <h3>Processing Logs</h3>
          <div className="logs">
            {logs.map((log, idx) => (
              <div key={idx} className={`log-entry ${log.type}`}>
                <span className="timestamp">{log.timestamp}</span>
                <span className="message">{log.message}</span>
              </div>
            ))}
            <div ref={logsEndRef} />
          </div>
        </div>

        {streamingText && (
          <div className="result-section">
            <h3>Agent Response</h3>
            <pre>{streamingText}</pre>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
