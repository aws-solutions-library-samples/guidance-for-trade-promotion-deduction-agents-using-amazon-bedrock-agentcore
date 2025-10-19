import React, { useState, useEffect, useRef } from 'react';
import { CognitoUserPool, CognitoUser, AuthenticationDetails } from 'amazon-cognito-identity-js';
import './App.css';
import { invokeAgent } from './services/agentcore';
import { getLatestDeduction } from './services/dynamodb';

const userPool = new CognitoUserPool({
  UserPoolId: 'us-east-1_91mGa0Heo',
  ClientId: '5kuhhmaa8q16t5g6as4lda0qjk'
});

function App() {
  const [user, setUser] = useState(null);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [selectedScenario, setSelectedScenario] = useState('anyretailer');
  const scenarios = {
    anyretailer: {
      name: 'AnyRetailer Inc (Original)',
      path: 's3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/anyretailer_inc/',
      description: 'Original test case with moderate variance'
    },
    scenario1: {
      name: 'Scenario 1: Perfect Match',
      path: 's3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/scenario1_perfect_match/',
      description: 'Auto-approval path - all criteria met, 88% confidence'
    },
    scenario2: {
      name: 'Scenario 2: High Variance',
      path: 's3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/scenario2_high_variance/',
      description: 'Manual review required - 25% sales variance'
    },
    scenario3: {
      name: 'Scenario 3: Missing Agreement',
      path: 's3://trade-promotion-deductions-782267171941-us-east-1/deduction_document_packages/scenario3_missing_agreement/',
      description: 'Rejection path - no promotion agreement found'
    }
  };
  const [s3Uri, setS3Uri] = useState(scenarios.anyretailer.path);
  const [processing, setProcessing] = useState(false);
  const [logs, setLogs] = useState([]);
  const [currentAgent, setCurrentAgent] = useState(null);
  const [streamingText, setStreamingText] = useState('');
  const [results, setResults] = useState(null);
  const [matchingResults, setMatchingResults] = useState({
    status: 'PENDING',
    confidence: 0,
    decision: 'PENDING'
  });
  const [matchingDetails, setMatchingDetails] = useState(null);
  const [showMatchingDetails, setShowMatchingDetails] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [workflowStages, setWorkflowStages] = useState({
    data: 'pending',
    matching: 'pending',
    categorization: 'pending',
    complete: 'pending'
  });
  const [stageProgress, setStageProgress] = useState({
    data: 0,
    matching: 0,
    categorization: 0,
    complete: 0
  });
  const [liveMetrics, setLiveMetrics] = useState({
    documentsProcessed: 0,
    totalDocuments: 0,
    currentConfidence: 0,
    processingTime: 0
  });
  const [agentLogs, setAgentLogs] = useState({
    orchestrator: [],
    data: [],
    matching: [],
    categorization: []
  });
  const [activeTab, setActiveTab] = useState('orchestrator');
  const [activePage, setActivePage] = useState(1);
  const [expandedAgents, setExpandedAgents] = useState({
    orchestrator: true,
    data: true,
    matching: true,
    categorization: true
  });
  const logsEndRef = useRef(null);
  const startTimeRef = useRef(null);

  useEffect(() => {
    const currentUser = userPool.getCurrentUser();
    if (currentUser) {
      currentUser.getSession((err, session) => {
        if (!err && session.isValid()) {
          setUser(currentUser);
          // Load latest deduction on page load
          loadLatestDeduction();
        }
      });
    }
  }, []);

  const signIn = () => {
    const authDetails = new AuthenticationDetails({ Username: email, Password: password });
    const cognitoUser = new CognitoUser({ Username: email, Pool: userPool });
    
    cognitoUser.authenticateUser(authDetails, {
      onSuccess: () => setUser(cognitoUser),
      onFailure: (err) => alert(err.message)
    });
  };

  const signOut = () => {
    user?.signOut();
    setUser(null);
  };

  const loadLatestDeduction = async () => {
    if (!user) return;
    try {
      console.log('Loading latest deduction...');
      const data = await getLatestDeduction(user);
      console.log('Loaded data:', data);
      if (data) {
        setResults({
          deductionId: data.deduction_id || 'N/A',
          amount: data.total_deduction_amount || 0,
          retailer: data.retailer_name || 'N/A',
          manufacturer: data.manufacturer_name || 'N/A',
          units: data.units_sold || 0,
          promotionName: data.promotion_name || 'N/A',
          promotionType: data.promotion_type || 'N/A',
          promotionPeriod: data.promotion_period || 'N/A',
          productSku: data.product_sku || 'N/A',
          dealSheet: data.deal_sheet_reference || 'N/A',
          deductionRef: data.deduction_reference || 'N/A',
          status: data.status || 'stored',
          documentCount: data.supporting_documents?.length || 0
        });
        
        if (data.matching_results) {
          const mr = data.matching_results;
          const threeWay = mr.three_way_match?.overall_match || {};
          const finalDecision = mr.final_decision || {};
          
          setMatchingResults({
            status: threeWay.status || 'UNKNOWN',
            confidence: parseFloat(threeWay.confidence) || 0,
            decision: finalDecision.status || 'PENDING'
          });
          
          setMatchingDetails({
            agreementMatch: mr.three_way_match?.agreement_match || {},
            salesMatch: mr.three_way_match?.sales_match || {},
            deductionMatch: mr.three_way_match?.deduction_match || {},
            validationDetails: mr.three_way_match?.validation_details || {},
            amountVerification: mr.amount_verification || {},
            finalDecision: finalDecision
          });
        }
      }
    } catch (error) {
      console.error('Error loading latest deduction:', error);
    }
  };

  const processDeductions = async () => {
    setProcessing(true);
    setLogs([]);
    setStreamingText('');
    setCurrentAgent('orchestrator');
    setRecommendations([]);
    setWorkflowStages({ data: 'pending', matching: 'pending', categorization: 'pending', complete: 'pending' });
    setStageProgress({ data: 0, matching: 0, categorization: 0, complete: 0 });
    setLiveMetrics({ documentsProcessed: 0, totalDocuments: 0, currentConfidence: 0, processingTime: 0 });
    setAgentLogs({ orchestrator: [], data: [], matching: [], categorization: [] });
    startTimeRef.current = Date.now();
    
    // Timer for processing time
    const timerInterval = setInterval(() => {
      if (startTimeRef.current) {
        const elapsed = ((Date.now() - startTimeRef.current) / 1000).toFixed(1);
        setLiveMetrics(prev => ({ ...prev, processingTime: parseFloat(elapsed) }));
      }
    }, 100);
    
    // Show empty results card immediately
    setResults({
      deductionId: 'Processing...',
      amount: 0,
      retailer: 'Processing...',
      manufacturer: 'Processing...',
      units: 0,
      promotionName: 'Processing...',
      promotionType: 'Processing...',
      promotionPeriod: 'Processing...',
      productSku: 'Processing...',
      dealSheet: 'Processing...',
      deductionRef: 'Processing...',
      status: 'processing',
      documentCount: 0
    });

    try {
      setLogs([{ message: '🚀 Invoking AgentCore orchestrator...', type: 'orchestrator', timestamp: new Date().toLocaleTimeString() }]);
      
      // Poll DynamoDB every 3 seconds
      const pollInterval = setInterval(async () => {
        try {
          const deduction = await getLatestDeduction(user);
          if (deduction && deduction.status === 'stored') {
            console.log('Updated from DynamoDB:', deduction);
            setResults({
              deductionId: deduction.deduction_id || 'N/A',
              amount: deduction.total_deduction_amount || 0,
              retailer: deduction.retailer_name || 'N/A',
              manufacturer: deduction.manufacturer_name || 'N/A',
              units: deduction.units_sold || 0,
              promotionName: deduction.promotion_name || 'N/A',
              promotionType: deduction.promotion_type || 'N/A',
              promotionPeriod: deduction.promotion_period || 'N/A',
              productSku: deduction.product_sku || 'N/A',
              dealSheet: deduction.deal_sheet_reference || 'N/A',
              deductionRef: deduction.deduction_reference || 'N/A',
              status: deduction.status || 'stored',
              documentCount: deduction.supporting_documents?.length || 0
            });
            clearInterval(pollInterval);
          }
        } catch (error) {
          console.error('Error polling DynamoDB:', error);
        }
      }, 3000);
      
      await invokeAgent(
        s3Uri, 
        user, 
        (chunk) => {
          console.log('Received response chunk');
          setStreamingText(chunk);
          setLogs(prev => [...prev, { message: '✅ Final response received', type: 'success', timestamp: new Date().toLocaleTimeString() }]);
          
          // Parse comprehensive results from response
          setTimeout(() => {
            try {
              console.log('Parsing chunk:', chunk.substring(0, 200));
              
              const deductionId = chunk.match(/deduction_id['":\s]+["']?([A-Z0-9-]+)["']?/i)?.[1];
              const amount = chunk.match(/total_deduction_amount['":\s]+([\d.]+)/i)?.[1];
              const retailer = chunk.match(/retailer_name['":\s]+["']([^"']+)["']/i)?.[1];
              const manufacturer = chunk.match(/manufacturer_name['":\s]+["']([^"']+)["']/i)?.[1];
              const units = chunk.match(/units_sold['":\s]+([\d]+)/i)?.[1];
              const promotionName = chunk.match(/promotion_name['":\s]+["']([^"']+)["']/i)?.[1];
              const promotionType = chunk.match(/promotion_type['":\s]+["']([^"']+)["']/i)?.[1];
              const promotionPeriod = chunk.match(/promotion_period['":\s]+["']([^"']+)["']/i)?.[1];
              const productSku = chunk.match(/product_sku['":\s]+["']([^"']+)["']/i)?.[1];
              const dealSheet = chunk.match(/deal_sheet_reference['":\s]+["']([^"']+)["']/i)?.[1];
              const deductionRef = chunk.match(/deduction_reference['":\s]+["']([^"']+)["']/i)?.[1];
              const status = chunk.match(/status['":\s]+["']([^"']+)["']/i)?.[1];
              
              // Count supporting documents
              const docMatches = chunk.match(/"type":\s*"([^"]+)"/g);
              const documentCount = docMatches ? docMatches.length : 0;
              
              console.log('Parsed values:', { deductionId, amount, retailer, manufacturer, units });
              
              if (deductionId || amount) {
                const resultsData = {
                  deductionId: deductionId || 'N/A',
                  amount: amount ? parseFloat(amount) : 0,
                  retailer: retailer || 'N/A',
                  manufacturer: manufacturer || 'N/A',
                  units: units ? parseInt(units) : 0,
                  promotionName: promotionName || 'N/A',
                  promotionType: promotionType || 'N/A',
                  promotionPeriod: promotionPeriod || 'N/A',
                  productSku: productSku || 'N/A',
                  dealSheet: dealSheet || 'N/A',
                  deductionRef: deductionRef || 'N/A',
                  status: status || 'processed',
                  documentCount: documentCount
                };
                console.log('Setting results:', resultsData);
                setResults(resultsData);
                
                // Extract matching results from DynamoDB data
                if (data.matching_results) {
                  const mr = data.matching_results;
                  const threeWay = mr.three_way_match?.overall_match || {};
                  const finalDecision = mr.final_decision || {};
                  
                  setMatchingResults({
                    status: threeWay.status || 'UNKNOWN',
                    confidence: parseFloat(threeWay.confidence) || 0,
                    decision: finalDecision.status || 'PENDING'
                  });
                  
                  setMatchingDetails({
                    agreementMatch: mr.three_way_match?.agreement_match || {},
                    salesMatch: mr.three_way_match?.sales_match || {},
                    deductionMatch: mr.three_way_match?.deduction_match || {},
                    validationDetails: mr.three_way_match?.validation_details || {},
                    amountVerification: mr.amount_verification || {},
                    finalDecision: finalDecision
                  });
                }
              } else {
                console.log('No deductionId or amount found, not setting results');
              }
            } catch (e) {
              console.error('Error parsing results:', e);
            }
          }, 100);
        },
        (logMessage, timestamp) => {
          // Skip JSON, timestamps, empty/short messages
          if (logMessage.startsWith('{') || logMessage.startsWith('2025-') || !logMessage || logMessage.length < 10) return;
          
          // Filter out verbose reasoning and tool outputs
          if (logMessage.includes('Tool #') || 
              logMessage.includes('tool_use') ||
              logMessage.includes('"type":') ||
              logMessage.includes('thinking') ||
              logMessage.match(/^(Let me|I will|I am|Now I|First|Next|Then)/i) ||
              logMessage.match(/^\{.*\}$/) ||
              logMessage.startsWith('Step ') ||
              logMessage.includes('```')) {
            return;
          }
          
          // Extract recommendations
          if (logMessage.includes('Recommendation:')) {
            const recMatch = logMessage.match(/Recommendation:\s*(.+?)(?:\[|$)/);
            if (recMatch) {
              setRecommendations(prev => [...prev, {
                text: recMatch[1].trim(),
                timestamp: new Date(timestamp).toLocaleTimeString(),
                type: logMessage.includes('manual') ? 'warning' : 'info'
              }]);
            }
          }
          
          let agentType = null;
          let displayMessage = logMessage;
          
          // Detect agent by prefix
          if (logMessage.includes('[DATA_AGENT]')) {
            agentType = 'data';
            setCurrentAgent('data');
            setActiveTab('data');
            setWorkflowStages(prev => ({ ...prev, data: 'in-progress' }));
            setStageProgress(prev => ({ ...prev, data: Math.min(prev.data + 15, 90) }));
            displayMessage = logMessage.replace('[DATA_AGENT]', '').trim();
            
            const docMatch = logMessage.match(/(\d+)\s+document/i);
            if (docMatch) {
              setLiveMetrics(prev => ({ ...prev, totalDocuments: parseInt(docMatch[1]) }));
            }
          } else if (logMessage.includes('[MATCHING_AGENT]')) {
            agentType = 'matching';
            setCurrentAgent('matching');
            setActiveTab('matching');
            setWorkflowStages(prev => ({ ...prev, data: 'completed', matching: 'in-progress' }));
            setStageProgress(prev => ({ ...prev, data: 100, matching: Math.min(prev.matching + 20, 90) }));
            displayMessage = logMessage.replace('[MATCHING_AGENT]', '').trim();
            
            const confMatch = logMessage.match(/(\d+\.?\d*)%/);
            if (confMatch) {
              setLiveMetrics(prev => ({ ...prev, currentConfidence: parseFloat(confMatch[1]) }));
            }
          } else if (logMessage.includes('[CATEGORIZATION_AGENT]')) {
            agentType = 'categorization';
            setCurrentAgent('categorization');
            setActiveTab('categorization');
            setWorkflowStages(prev => ({ ...prev, matching: 'completed', categorization: 'in-progress' }));
            setStageProgress(prev => ({ ...prev, matching: 100, categorization: Math.min(prev.categorization + 25, 90) }));
            displayMessage = logMessage.replace('[CATEGORIZATION_AGENT]', '').trim();
          } else if (logMessage.includes('[ORCHESTRATOR]')) {
            agentType = 'orchestrator';
            displayMessage = logMessage.replace('[ORCHESTRATOR]', '').trim();
          } else {
            return; // Skip untagged messages
          }
          
          if (!agentType) return;
          
          const logEntry = { 
            message: displayMessage, 
            type: agentType, 
            timestamp: new Date(timestamp).toLocaleTimeString() 
          };
          
          setLogs(prev => [...prev, logEntry]);
          setAgentLogs(prev => ({
            ...prev,
            [agentType]: [...prev[agentType], logEntry]
          }));
        }
      );

      setLogs(prev => [...prev, { message: '✅ Processing complete', type: 'success', timestamp: new Date().toLocaleTimeString() }]);
      
      // Complete categorization first
      setWorkflowStages(prev => ({ ...prev, categorization: 'completed' }));
      setStageProgress(prev => ({ ...prev, categorization: 100 }));
      
      // Use requestAnimationFrame to ensure categorization renders before complete starts
      requestAnimationFrame(() => {
        requestAnimationFrame(() => {
          setWorkflowStages(prev => ({ ...prev, complete: 'in-progress' }));
          setStageProgress(prev => ({ ...prev, complete: 0 }));
          
          // Animate complete to 100%
          requestAnimationFrame(() => {
            requestAnimationFrame(() => {
              setWorkflowStages(prev => ({ ...prev, complete: 'completed' }));
              setStageProgress(prev => ({ ...prev, complete: 100 }));
            });
          });
        });
      });
      
      clearInterval(timerInterval);
      
      // Reload from DynamoDB to get matching results
      await loadLatestDeduction();
      
    } catch (error) {
      setLogs(prev => [...prev, { message: `❌ Error: ${error.message}`, type: 'error', timestamp: new Date().toLocaleTimeString() }]);
      clearInterval(timerInterval);
    } finally {
      setProcessing(false);
      setCurrentAgent(null);
    }
  };

  if (!user) {
    return (
      <div className="App">
        <header className="App-header">
          <h1>Trade Promotion Deduction Agent <span style={{fontSize: '0.5em', fontWeight: 'normal', color: '#888'}}>Powered by Amazon Bedrock AgentCore</span></h1>
        </header>
        <div className="container" style={{maxWidth: '400px', margin: '50px auto'}}>
          <h2>Sign In</h2>
          <input 
            type="email" 
            placeholder="Email" 
            value={email} 
            onChange={(e) => setEmail(e.target.value)} 
            style={{width: '100%', padding: '10px', marginBottom: '10px', boxSizing: 'border-box'}} 
          />
          <input 
            type="password" 
            placeholder="Password" 
            value={password} 
            onChange={(e) => setPassword(e.target.value)} 
            style={{width: '100%', padding: '10px', marginBottom: '10px', boxSizing: 'border-box'}} 
          />
          <button onClick={signIn} style={{width: '100%', padding: '10px'}}>Sign In</button>
          <p style={{marginTop: '20px', fontSize: '12px', color: '#666'}}>
            Test credentials: test@example.com / TestPass123!
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      <header className="App-header">
        <h1>Trade Promotion Deduction Agent <span style={{fontSize: '0.5em', fontWeight: 'normal', color: '#888'}}>Powered by Amazon Bedrock AgentCore</span></h1>
        <button onClick={signOut} style={{position: 'absolute', right: '20px', top: '20px'}}>Sign Out</button>
      </header>

      <div className="container">
        <div className="page-navigation">
          <button 
            className={`page-tab ${activePage === 1 ? 'active' : ''}`}
            onClick={() => setActivePage(1)}
          >
            <span className="page-icon">📊</span>
            <span className="page-label">Overview</span>
          </button>
          <button 
            className={`page-tab ${activePage === 2 ? 'active' : ''}`}
            onClick={() => setActivePage(2)}
          >
            <span className="page-icon">📝</span>
            <span className="page-label">Processing Logs</span>
          </button>
          <button 
            className={`page-tab ${activePage === 3 ? 'active' : ''}`}
            onClick={() => setActivePage(3)}
          >
            <span className="page-icon">📋</span>
            <span className="page-label">Results & Analysis</span>
          </button>
          <button 
            className={`page-tab ${activePage === 4 ? 'active' : ''}`}
            onClick={() => setActivePage(4)}
          >
            <span className="page-icon">🎯</span>
            <span className="page-label">Final Decision</span>
          </button>
        </div>

        {activePage === 1 && (
        <>
        <div className="input-section">
          <label>Select Test Scenario:</label>
          <div className="scenario-selector">
            {Object.entries(scenarios).map(([key, scenario]) => (
              <div 
                key={key}
                className={`scenario-card ${selectedScenario === key ? 'selected' : ''}`}
                onClick={() => {
                  setSelectedScenario(key);
                  setS3Uri(scenario.path);
                }}
              >
                <div className="scenario-name">{scenario.name}</div>
                <div className="scenario-description">{scenario.description}</div>
              </div>
            ))}
          </div>
          <button onClick={processDeductions} disabled={processing || !s3Uri}>
            {processing ? 'Processing...' : 'Process Deductions'}
          </button>
        </div>

        <div className="progress-timeline">
          <div className={`timeline-stage ${workflowStages.data}`}>
            <div className="stage-icon">
              {workflowStages.data === 'completed' ? '✓' : workflowStages.data === 'in-progress' ? '⏳' : '⏸'}
            </div>
            <div className="stage-label">Data Extraction</div>
            {workflowStages.data === 'in-progress' && liveMetrics.totalDocuments > 0 && (
              <div className="stage-metric">Processing {liveMetrics.totalDocuments} docs</div>
            )}
            <div className="stage-progress">
              <div className="progress-bar">
                <div className="progress-fill" style={{width: `${stageProgress.data}%`}}></div>
              </div>
              <div className="progress-text">{stageProgress.data}%</div>
            </div>
          </div>
          <div className="timeline-arrow">
            <div className={`flow-line ${workflowStages.data === 'completed' ? 'active' : ''}`}></div>
          </div>
          <div className={`timeline-stage ${workflowStages.matching}`}>
            <div className="stage-icon">
              {workflowStages.matching === 'completed' ? '✓' : workflowStages.matching === 'in-progress' ? '⏳' : '⏸'}
            </div>
            <div className="stage-label">Matching Analysis</div>
            {workflowStages.matching === 'in-progress' && liveMetrics.currentConfidence > 0 && (
              <div className="stage-metric">{liveMetrics.currentConfidence}% confidence</div>
            )}
            <div className="stage-progress">
              <div className="progress-bar">
                <div className="progress-fill" style={{width: `${stageProgress.matching}%`}}></div>
              </div>
              <div className="progress-text">{stageProgress.matching}%</div>
            </div>
          </div>
          <div className="timeline-arrow">
            <div className={`flow-line ${workflowStages.matching === 'completed' ? 'active' : ''}`}></div>
          </div>
          <div className={`timeline-stage ${workflowStages.categorization}`}>
            <div className="stage-icon">
              {workflowStages.categorization === 'completed' ? '✓' : workflowStages.categorization === 'in-progress' ? '⏳' : '⏸'}
            </div>
            <div className="stage-label">Categorization</div>
            <div className="stage-progress">
              <div className="progress-bar">
                <div className="progress-fill" style={{width: `${stageProgress.categorization}%`}}></div>
              </div>
              <div className="progress-text">{stageProgress.categorization}%</div>
            </div>
          </div>
          <div className="timeline-arrow">
            <div className={`flow-line ${workflowStages.categorization === 'completed' ? 'active' : ''}`}></div>
          </div>
          <div className={`timeline-stage ${workflowStages.complete}`}>
            <div className="stage-icon">
              {workflowStages.complete === 'completed' ? '✓' : workflowStages.complete === 'in-progress' ? '⏳' : '⏸'}
            </div>
            <div className="stage-label">Complete</div>
            {workflowStages.complete === 'completed' && liveMetrics.processingTime > 0 && (
              <div className="stage-metric">✓ {liveMetrics.processingTime}s</div>
            )}
            <div className="stage-progress">
              <div className="progress-bar">
                <div className="progress-fill" style={{width: `${stageProgress.complete}%`}}></div>
              </div>
              <div className="progress-text">{stageProgress.complete}%</div>
            </div>
          </div>
        </div>

        {processing && (
          <div className="live-metrics-banner">
            <div className="metric-item">
              <span className="metric-icon">⏱️</span>
              <span className="metric-label">Processing Time</span>
              <span className="metric-value">{liveMetrics.processingTime}s</span>
            </div>
            {liveMetrics.totalDocuments > 0 && (
              <div className="metric-item">
                <span className="metric-icon">📄</span>
                <span className="metric-label">Documents</span>
                <span className="metric-value">{liveMetrics.totalDocuments}</span>
              </div>
            )}
            {liveMetrics.currentConfidence > 0 && (
              <div className="metric-item">
                <span className="metric-icon">🎯</span>
                <span className="metric-label">Confidence</span>
                <span className="metric-value">{liveMetrics.currentConfidence}%</span>
              </div>
            )}
          </div>
        )}
        </>
        )}

        {activePage === 2 && (
        <div className="logs-section">
          <h3>Processing Logs</h3>
          
          <div className="log-tabs">
            {['orchestrator', 'data', 'matching', 'categorization'].map(agent => {
              const agentConfig = {
                orchestrator: { icon: '🤖', label: 'Orchestrator', subtitle: 'Workflow coordinator', color: 'blue' },
                data: { icon: '📊', label: 'Data Agent', subtitle: 'Document extraction', color: 'green' },
                matching: { icon: '🔍', label: 'Matching Agent', subtitle: 'Three-way validation', color: 'purple' },
                categorization: { icon: '🏷️', label: 'Categorization Agent', subtitle: 'Deduction classification', color: 'orange' }
              }[agent];
              
              const logs = agentLogs[agent];
              const isActive = activeTab === agent;
              
              return (
                <div 
                  key={agent}
                  className={`log-tab ${agentConfig.color} ${isActive ? 'active' : ''}`}
                  onClick={() => setActiveTab(agent)}
                >
                  <span className="tab-icon">{agentConfig.icon}</span>
                  <div className="tab-text">
                    <span className="tab-label">{agentConfig.label}</span>
                    <span className="tab-subtitle">{agentConfig.subtitle}</span>
                  </div>
                  <span className="tab-badge">{logs.length}</span>
                </div>
              );
            })}
          </div>
          
          <div className="log-content">
            {agentLogs[activeTab].length === 0 ? (
              <div className="log-empty">No logs yet for {activeTab} agent</div>
            ) : (
              <div className="agent-logs">
                {agentLogs[activeTab].map((log, idx) => (
                  <div key={idx} className="log-entry">
                    <span className="timestamp">{log.timestamp}</span>
                    <span className="message">{log.message}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div ref={logsEndRef} />
        </div>
        )}

        {activePage === 3 && results && (
          <div className="results-section">
            <h3>📊 Processing Results</h3>
            
            <div className="results-summary">
              <div className="summary-card primary">
                <div className="summary-icon">💰</div>
                <div className="summary-content">
                  <div className="summary-label">Total Deduction Amount</div>
                  <div className="summary-value">${results.amount?.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) || '0.00'}</div>
                </div>
              </div>
              
              <div className="summary-card">
                <div className="summary-icon">📦</div>
                <div className="summary-content">
                  <div className="summary-label">Units Sold</div>
                  <div className="summary-value">{results.units?.toLocaleString() || '0'}</div>
                </div>
              </div>
              
              <div className="summary-card">
                <div className="summary-icon">📄</div>
                <div className="summary-content">
                  <div className="summary-label">Documents Processed</div>
                  <div className="summary-value">{results.documentCount || '0'}</div>
                </div>
              </div>
              
              <div className="summary-card">
                <div className="summary-icon">✅</div>
                <div className="summary-content">
                  <div className="summary-label">Status</div>
                  <div className="summary-value status-badge">{results.status || 'processed'}</div>
                </div>
              </div>
            </div>
            
            <div className="results-details">
              <div className="details-section">
                <h4>Deduction Information</h4>
                <div className="details-grid">
                  <div className="detail-item">
                    <span className="detail-label">Deduction ID</span>
                    <span className="detail-value">{results.deductionId}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Deduction Reference</span>
                    <span className="detail-value">{results.deductionRef}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Deal Sheet Reference</span>
                    <span className="detail-value">{results.dealSheet}</span>
                  </div>
                </div>
              </div>
              
              <div className="details-section">
                <h4>Business Partners</h4>
                <div className="details-grid">
                  <div className="detail-item">
                    <span className="detail-label">Retailer</span>
                    <span className="detail-value">{results.retailer}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Manufacturer</span>
                    <span className="detail-value">{results.manufacturer}</span>
                  </div>
                </div>
              </div>
              
              <div className="details-section">
                <h4>Promotion Details</h4>
                <div className="details-grid">
                  <div className="detail-item">
                    <span className="detail-label">Promotion Name</span>
                    <span className="detail-value">{results.promotionName}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Promotion Type</span>
                    <span className="detail-value">{results.promotionType}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Promotion Period</span>
                    <span className="detail-value">{results.promotionPeriod}</span>
                  </div>
                  <div className="detail-item">
                    <span className="detail-label">Product SKU</span>
                    <span className="detail-value">{results.productSku}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activePage === 3 && matchingResults && (
          <div className="results-section">
            <h3>🔍 Matching Analysis</h3>
            <div className="results-summary">
              <div className={`summary-card ${matchingResults.decision === 'REJECTED' ? 'warning' : 'primary'}`}>
                <div className="summary-icon">{matchingResults.decision === 'REJECTED' ? '⚠️' : '✅'}</div>
                <div className="summary-content">
                  <div className="summary-label">Match Decision</div>
                  <div className="summary-value">{matchingResults.decision}</div>
                </div>
              </div>
              
              <div className="summary-card">
                <div className="summary-icon">📊</div>
                <div className="summary-content">
                  <div className="summary-label">Match Status</div>
                  <div className="summary-value">{matchingResults.status.replace(/_/g, ' ')}</div>
                </div>
              </div>
              
              <div className="summary-card">
                <div className="summary-icon">🎯</div>
                <div className="summary-content">
                  <div className="summary-label">Confidence Score</div>
                  <div className="summary-value">{matchingResults.confidence}%</div>
                </div>
              </div>
            </div>

            {matchingDetails && (
              <div className="matching-details-panel">
                <div 
                  className="details-header"
                  onClick={() => setShowMatchingDetails(!showMatchingDetails)}
                >
                  <span className="expand-icon">{showMatchingDetails ? '▼' : '▶'}</span>
                  <span>Detailed Breakdown</span>
                </div>
                
                {showMatchingDetails && (
                  <div className="details-content">
                    <div className="match-breakdown">
                      <div className="match-item">
                        <div className="match-header">
                          <span className="match-icon">📋</span>
                          <span className="match-title">Agreement Match</span>
                          <span className={`match-badge ${matchingDetails.agreementMatch.status}`}>
                            {matchingDetails.agreementMatch.status}
                          </span>
                        </div>
                        <div className="match-confidence">
                          Confidence: {matchingDetails.agreementMatch.confidence}%
                        </div>
                      </div>

                      <div className="match-item">
                        <div className="match-header">
                          <span className="match-icon">💰</span>
                          <span className="match-title">Sales Match</span>
                          <span className={`match-badge ${matchingDetails.salesMatch.status}`}>
                            {matchingDetails.salesMatch.status}
                          </span>
                        </div>
                        <div className="match-confidence">
                          Confidence: {matchingDetails.salesMatch.confidence}%
                        </div>
                      </div>

                      <div className="match-item">
                        <div className="match-header">
                          <span className="match-icon">🧾</span>
                          <span className="match-title">Deduction Match</span>
                          <span className={`match-badge ${matchingDetails.deductionMatch.status}`}>
                            {matchingDetails.deductionMatch.status}
                          </span>
                        </div>
                        <div className="match-confidence">
                          Confidence: {matchingDetails.deductionMatch.confidence}%
                        </div>
                      </div>
                    </div>

                    <div className="confidence-breakdown">
                      <h4>Confidence Score Breakdown</h4>
                      <div className="confidence-bars">
                        <div className="confidence-bar-item">
                          <div className="bar-label">
                            <span>Agreement Match</span>
                            <span className="bar-value">{matchingDetails.agreementMatch.confidence}%</span>
                          </div>
                          <div className="bar-container">
                            <div 
                              className={`bar-fill ${matchingDetails.agreementMatch.confidence >= 85 ? 'high' : matchingDetails.agreementMatch.confidence >= 70 ? 'medium' : 'low'}`}
                              style={{width: `${matchingDetails.agreementMatch.confidence}%`}}
                            ></div>
                          </div>
                        </div>
                        <div className="confidence-bar-item">
                          <div className="bar-label">
                            <span>Sales Match</span>
                            <span className="bar-value">{matchingDetails.salesMatch.confidence}%</span>
                          </div>
                          <div className="bar-container">
                            <div 
                              className={`bar-fill ${matchingDetails.salesMatch.confidence >= 75 ? 'high' : matchingDetails.salesMatch.confidence >= 60 ? 'medium' : 'low'}`}
                              style={{width: `${matchingDetails.salesMatch.confidence}%`}}
                            ></div>
                          </div>
                        </div>
                        <div className="confidence-bar-item">
                          <div className="bar-label">
                            <span>Amount Verification</span>
                            <span className="bar-value">
                              {matchingDetails.amountVerification?.verification_status === 'approved' ? '100' : '0'}%
                            </span>
                          </div>
                          <div className="bar-container">
                            <div 
                              className={`bar-fill ${matchingDetails.amountVerification?.verification_status === 'approved' ? 'high' : 'low'}`}
                              style={{width: matchingDetails.amountVerification?.verification_status === 'approved' ? '100%' : '0%'}}
                            ></div>
                          </div>
                        </div>
                      </div>
                    </div>

                    {matchingDetails.agreementMatch.matched_agreement && (
                      <div className="comparison-view">
                        <h4>Data Comparison</h4>
                        <div className="comparison-grid">
                          <div className="comparison-column">
                            <div className="column-header">Deduction Claim</div>
                            <div className="comparison-item">
                              <span className="item-label">Amount</span>
                              <span className="item-value">${results.amount?.toLocaleString()}</span>
                            </div>
                            <div className="comparison-item">
                              <span className="item-label">Customer</span>
                              <span className="item-value">{results.retailer}</span>
                            </div>
                            <div className="comparison-item">
                              <span className="item-label">Period</span>
                              <span className="item-value">{results.promotionPeriod}</span>
                            </div>
                          </div>
                          <div className="comparison-divider">
                            <div className="match-indicator">
                              {matchingDetails.agreementMatch.confidence >= 85 ? '✓' : '⚠'}
                            </div>
                          </div>
                          <div className="comparison-column">
                            <div className="column-header">Agreement Record</div>
                            <div className="comparison-item">
                              <span className="item-label">Amount</span>
                              <span className="item-value">${matchingDetails.agreementMatch.matched_agreement?.amount?.toLocaleString() || 'N/A'}</span>
                            </div>
                            <div className="comparison-item">
                              <span className="item-label">Customer</span>
                              <span className="item-value">{matchingDetails.agreementMatch.matched_agreement?.customer || 'N/A'}</span>
                            </div>
                            <div className="comparison-item">
                              <span className="item-label">Period</span>
                              <span className="item-value">{matchingDetails.agreementMatch.matched_agreement?.period || 'N/A'}</span>
                            </div>
                          </div>
                        </div>
                      </div>
                    )}

                    <div className="validation-summary">
                      <h4>Final Decision</h4>
                      <div className="validation-grid">
                        <div className="validation-item">
                          <span className="validation-label">Criteria Passed</span>
                          <span className="validation-value">{matchingDetails.finalDecision.criteria_passed}</span>
                        </div>
                        <div className="validation-item">
                          <span className="validation-label">Requires Review</span>
                          <span className="validation-value">{matchingDetails.finalDecision.requires_review ? 'Yes' : 'No'}</span>
                        </div>
                        <div className="validation-item">
                          <span className="validation-label">Confidence Level</span>
                          <span className="validation-value">{matchingDetails.finalDecision.confidence_level}</span>
                        </div>
                      </div>
                      {matchingDetails.finalDecision.reason && (
                        <div className="validation-reason">
                          <strong>Reason:</strong> {matchingDetails.finalDecision.reason}
                        </div>
                      )}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        )}

        {activePage === 4 && matchingDetails && matchingDetails.finalDecision && (
          <div className="results-section final-decision-section">
            <h3>🎯 Final Decision</h3>
            
            <div className={`decision-banner ${matchingDetails.finalDecision.status === 'auto_matched' ? 'success' : matchingDetails.finalDecision.status === 'rejected' ? 'error' : 'warning'}`}>
              <div className="decision-icon">
                {matchingDetails.finalDecision.status === 'auto_matched' ? '✅' : 
                 matchingDetails.finalDecision.status === 'rejected' ? '❌' : '⚠️'}
              </div>
              <div className="decision-content">
                <div className="decision-status">
                  {matchingDetails.finalDecision.status === 'auto_matched' ? 'APPROVED FOR PAYMENT' :
                   matchingDetails.finalDecision.status === 'rejected' ? 'REJECTED' : 'REQUIRES SUPERVISOR REVIEW'}
                </div>
                <div className="decision-subtitle">
                  {matchingDetails.finalDecision.status === 'auto_matched' ? 'All validation criteria passed - ready for automatic processing' :
                   matchingDetails.finalDecision.status === 'rejected' ? 'Deduction does not meet minimum requirements' : 
                   'Manual review required before payment approval'}
                </div>
              </div>
            </div>

            <div className="criteria-checklist">
              <h4>Validation Criteria</h4>
              <div className="checklist-items">
                <div className={`checklist-item ${matchingDetails.amountVerification?.verification_status === 'approved' ? 'passed' : 'failed'}`}>
                  <span className="check-icon">
                    {matchingDetails.amountVerification?.verification_status === 'approved' ? '✓' : '✗'}
                  </span>
                  <div className="check-content">
                    <div className="check-title">Amount Verification</div>
                    <div className="check-detail">
                      Variance: {matchingDetails.amountVerification?.variance_percentage || 0}% 
                      (Threshold: ≤5%)
                    </div>
                  </div>
                </div>
                <div className={`checklist-item ${matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? 'passed' : 'failed'}`}>
                  <span className="check-icon">
                    {matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? '✓' : '✗'}
                  </span>
                  <div className="check-content">
                    <div className="check-title">Agreement Match</div>
                    <div className="check-detail">
                      Confidence: {matchingDetails.agreementMatch?.confidence || 0}% 
                      (Threshold: ≥85%)
                    </div>
                  </div>
                </div>
                <div className={`checklist-item ${matchingDetails.salesMatch?.confidence >= 75 ? 'passed' : 'failed'}`}>
                  <span className="check-icon">
                    {matchingDetails.salesMatch?.confidence >= 75 ? '✓' : '✗'}
                  </span>
                  <div className="check-content">
                    <div className="check-title">Sales Data Match</div>
                    <div className="check-detail">
                      Confidence: {matchingDetails.salesMatch?.confidence || 0}% 
                      (Threshold: ≥75%)
                    </div>
                  </div>
                </div>
                <div className={`checklist-item ${matchingDetails.validationDetails?.all_documents_valid ? 'passed' : 'failed'}`}>
                  <span className="check-icon">
                    {matchingDetails.validationDetails?.all_documents_valid ? '✓' : '✗'}
                  </span>
                  <div className="check-content">
                    <div className="check-title">Document Validation</div>
                    <div className="check-detail">
                      All supporting documents verified and complete
                    </div>
                  </div>
                </div>
              </div>
            </div>

            <div className="decision-metrics">
              <div className="metric-card">
                <div className="metric-label">Criteria Passed</div>
                <div className="metric-value">{matchingDetails.finalDecision.criteria_passed || '0/4'}</div>
                <div className="metric-bar">
                  <div 
                    className="metric-fill" 
                    style={{width: `${(parseInt(matchingDetails.finalDecision.criteria_passed?.split('/')[0] || 0) / 4) * 100}%`}}
                  ></div>
                </div>
              </div>

              <div className="metric-card">
                <div className="metric-label">Match Confidence</div>
                <div className="metric-value">{matchingResults?.confidence || 0}%</div>
                <div className="metric-bar">
                  <div className="metric-fill" style={{width: `${matchingResults?.confidence || 0}%`}}></div>
                </div>
              </div>

              <div className="metric-card">
                <div className="metric-label">Auto-Match Eligible</div>
                <div className="metric-value">{matchingDetails.finalDecision.auto_match ? 'YES' : 'NO'}</div>
              </div>
            </div>

            <div className="decision-details">
              <h4>Validation Summary</h4>
              <div className="validation-checks">
                <div className={`check-item ${matchingResults?.status === 'auto_matched' ? 'passed' : 'failed'}`}>
                  <span className="check-icon">{matchingResults?.status === 'auto_matched' ? '✓' : '✗'}</span>
                  <span className="check-label">Three-Way Match</span>
                  <span className="check-status">{matchingResults?.status?.replace(/_/g, ' ') || 'N/A'}</span>
                </div>
                
                <div className={`check-item ${matchingDetails.amountVerification?.verification_status === 'approved' ? 'passed' : 'failed'}`}>
                  <span className="check-icon">{matchingDetails.amountVerification?.verification_status === 'approved' ? '✓' : '✗'}</span>
                  <span className="check-label">Amount Verification</span>
                  <span className="check-status">{matchingDetails.amountVerification?.verification_status || 'N/A'}</span>
                </div>
                
                <div className={`check-item ${matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? 'passed' : 'failed'}`}>
                  <span className="check-icon">{matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? '✓' : '✗'}</span>
                  <span className="check-label">Agreement Match</span>
                  <span className="check-status">{matchingDetails.agreementMatch?.confidence || 0}% confidence</span>
                </div>
                
                <div className={`check-item ${matchingDetails.salesMatch?.confidence >= 75 ? 'passed' : 'failed'}`}>
                  <span className="check-icon">{matchingDetails.salesMatch?.confidence >= 75 ? '✓' : '✗'}</span>
                  <span className="check-label">Sales Match</span>
                  <span className="check-status">{matchingDetails.salesMatch?.confidence || 0}% confidence</span>
                </div>
              </div>

              {matchingDetails.finalDecision.reason && (
                <div className="decision-reason">
                  <strong>Decision Reason:</strong> {matchingDetails.finalDecision.reason}
                </div>
              )}

              {/* Variance Breakdown */}
              {matchingDetails.amountVerification && (
                <div className="variance-breakdown">
                  <h4>Amount Verification Details</h4>
                  <div className="calculation-flow">
                    <div className="calc-step">
                      <span className="calc-label">Units Sold</span>
                      <span className="calc-value">{matchingDetails.amountVerification.actual_volume?.toLocaleString()}</span>
                    </div>
                    <span className="calc-operator">×</span>
                    <div className="calc-step">
                      <span className="calc-label">Unit Cost</span>
                      <span className="calc-value">${(matchingDetails.amountVerification.estimated_amount / matchingDetails.amountVerification.actual_volume / 0.2).toFixed(2)}</span>
                    </div>
                    <span className="calc-operator">×</span>
                    <div className="calc-step">
                      <span className="calc-label">Discount</span>
                      <span className="calc-value">20%</span>
                    </div>
                    <span className="calc-operator">=</span>
                    <div className="calc-result">
                      <span className="calc-label">Expected</span>
                      <span className="calc-value">${matchingDetails.amountVerification.estimated_amount?.toLocaleString()}</span>
                    </div>
                  </div>
                  <div className="variance-details">
                    <div className="variance-row">
                      <span>Actual Deduction:</span>
                      <span className="amount">${matchingDetails.amountVerification.requested_amount?.toLocaleString()}</span>
                    </div>
                    <div className="variance-row">
                      <span>Expected Deduction:</span>
                      <span className="amount">${matchingDetails.amountVerification.estimated_amount?.toLocaleString()}</span>
                    </div>
                    <div className={`variance-indicator ${Math.abs(matchingDetails.amountVerification.deduction_variance_pct || 0) < 5 ? 'good' : Math.abs(matchingDetails.amountVerification.deduction_variance_pct || 0) < 10 ? 'warning' : 'error'}`}>
                      <span>Variance:</span>
                      <span className="variance-value">{matchingDetails.amountVerification.deduction_variance_pct?.toFixed(1)}%</span>
                    </div>
                    <div className="threshold-info">
                      <span>Threshold:</span>
                      <span>{matchingDetails.amountVerification.variance_threshold}%</span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            <div className="next-steps">
              <h4>Next Steps</h4>
              <div className="steps-content">
                {matchingDetails.finalDecision.status === 'auto_matched' ? (
                  <>
                    <p>✓ Deduction will be automatically processed for payment</p>
                    <p>✓ Payment scheduled according to standard terms</p>
                    <p>✓ Confirmation notification will be sent to retailer</p>
                  </>
                ) : matchingDetails.finalDecision.status === 'rejected' ? (
                  <>
                    <p>✗ Deduction has been rejected</p>
                    <p>→ Retailer will be notified with rejection reason</p>
                    <p>→ Retailer may resubmit with corrected documentation</p>
                  </>
                ) : (
                  <>
                    <p>⚠ Deduction routed to supervisor queue</p>
                    <p>→ Manual review required before payment approval</p>
                    <p>→ Supervisor will validate and make final decision</p>
                    <p>→ Expected review time: 24-48 hours</p>
                  </>
                )}
              </div>
            </div>
          </div>
        )}

        {recommendations.length > 0 && (
          <div className="results-section">
            <h3>💡 Recommendations</h3>
            <div className="recommendations-list">
              {recommendations.map((rec, idx) => (
                <div key={idx} className={`recommendation-card ${rec.type}`}>
                  <div className="recommendation-icon">
                    {rec.type === 'warning' ? '⚠️' : 'ℹ️'}
                  </div>
                  <div className="recommendation-content">
                    <div className="recommendation-text">{rec.text}</div>
                    <div className="recommendation-time">{rec.timestamp}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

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
