import React from 'react';
import './AgentWorkflowVisualization.css';

const AgentWorkflowVisualization = ({ 
  workflowStages, 
  results, 
  matchingResults, 
  matchingDetails, 
  liveMetrics, 
  agentLogs,
  processingStartTime 
}) => {
  
  const getAgentStatus = (stage) => {
    switch (workflowStages[stage]) {
      case 'complete': return { icon: '🔵', status: 'COMPLETE', color: '#28a745' };
      case 'processing': return { icon: '🟡', status: 'PROCESSING', color: '#ffc107' };
      case 'active': return { icon: '🟢', status: 'ACTIVE', color: '#17a2b8' };
      case 'error': return { icon: '🔴', status: 'ERROR', color: '#dc3545' };
      default: return { icon: '⚪', status: 'PENDING', color: '#6c757d' };
    }
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString('en-US', { 
      hour12: false, 
      hour: '2-digit', 
      minute: '2-digit' 
    });
  };

  const getProcessingTime = () => {
    if (!processingStartTime) return '--';
    const elapsed = ((Date.now() - processingStartTime) / 1000).toFixed(0);
    const minutes = Math.floor(elapsed / 60);
    const seconds = elapsed % 60;
    return minutes > 0 ? `${minutes}m ${seconds}s` : `${seconds}s`;
  };

  const getLatestLogEntry = (agentType) => {
    const logs = agentLogs[agentType] || [];
    return logs.length > 0 ? logs[logs.length - 1] : null;
  };

  return (
    <div className="agent-workflow-visualization">
      <h3>Agent Workflow Status</h3>
      
      <div className="workflow-container">
        {/* Orchestrator Agent */}
        <div className="agent-card">
          <div className="agent-header">
            <span className="agent-icon">{getAgentStatus('orchestrator').icon}</span>
            <h4>ORCHESTRATOR</h4>
          </div>
          <div className="agent-data">
            <div className="data-row">
              <span className="label">Session:</span>
              <span className="value">{results?.deductionId?.substring(0, 8) || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Status:</span>
              <span className="value">{getAgentStatus('orchestrator').status}</span>
            </div>
            <div className="data-row">
              <span className="label">Started:</span>
              <span className="value">{processingStartTime ? formatTime(processingStartTime) : '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Runtime:</span>
              <span className="value">{getProcessingTime()}</span>
            </div>
          </div>
        </div>

        <div className="arrow">→</div>

        {/* Data Agent */}
        <div className="agent-card">
          <div className="agent-header">
            <span className="agent-icon">{getAgentStatus('data').icon}</span>
            <h4>DATA AGENT</h4>
          </div>
          <div className="agent-data">
            <div className="data-row">
              <span className="label">Documents:</span>
              <span className="value">{results?.documentCount || 0}/4</span>
            </div>
            <div className="data-row">
              <span className="label">Retailer:</span>
              <span className="value">{results?.retailer || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Amount:</span>
              <span className="value">${results?.amount?.toLocaleString() || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Promotion:</span>
              <span className="value">{results?.promotionName || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">SKU:</span>
              <span className="value">{results?.productSku || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Deal Sheet:</span>
              <span className="value">{results?.dealSheet || '---'}</span>
            </div>
          </div>
        </div>

        <div className="arrow">→</div>

        {/* Matching Agent */}
        <div className="agent-card">
          <div className="agent-header">
            <span className="agent-icon">{getAgentStatus('matching').icon}</span>
            <h4>MATCHING AGENT</h4>
          </div>
          <div className="agent-data">
            <div className="data-row">
              <span className="label">Confidence:</span>
              <span className="value">{matchingResults?.confidence ? `${matchingResults.confidence}%` : '---%'}</span>
            </div>
            <div className="data-row">
              <span className="label">Agreement:</span>
              <span className="value">
                {matchingDetails?.agreementMatch?.status ? 
                  `${matchingDetails.agreementMatch.status === 'MATCH' ? '✅' : '❌'} ${matchingDetails.agreementMatch.confidence || '--'}%` : 
                  '---'
                }
              </span>
            </div>
            <div className="data-row">
              <span className="label">Sales Match:</span>
              <span className="value">
                {matchingDetails?.salesMatch?.status ? 
                  `${matchingDetails.salesMatch.status === 'MATCH' ? '✅' : '❌'} ${matchingDetails.salesMatch.confidence || '--'}%` : 
                  '---'
                }
              </span>
            </div>
            <div className="data-row">
              <span className="label">Deduction:</span>
              <span className="value">
                {matchingDetails?.deductionMatch?.status ? 
                  `${matchingDetails.deductionMatch.status === 'MATCH' ? '✅' : '❌'} ${matchingDetails.deductionMatch.confidence || '--'}%` : 
                  '---'
                }
              </span>
            </div>
            <div className="data-row">
              <span className="label">Criteria:</span>
              <span className="value">
                {matchingDetails?.validationDetails?.criteria_passed ? 
                  `${matchingDetails.validationDetails.criteria_passed}/4 passed` : 
                  '---'
                }
              </span>
            </div>
            <div className="data-row">
              <span className="label">Auto-Match:</span>
              <span className="value">
                {matchingResults?.decision === 'auto_matched' ? '✅ Yes' : 
                 matchingResults?.decision === 'manual_review' ? '❌ No' : '---'}
              </span>
            </div>
          </div>
        </div>

        <div className="arrow">→</div>

        {/* Categorization Agent */}
        <div className="agent-card">
          <div className="agent-header">
            <span className="agent-icon">{getAgentStatus('categorization').icon}</span>
            <h4>CATEGORIZATION</h4>
          </div>
          <div className="agent-data">
            <div className="data-row">
              <span className="label">Category:</span>
              <span className="value">{results?.promotionType || '---'}</span>
            </div>
            <div className="data-row">
              <span className="label">Decision:</span>
              <span className="value">
                {matchingResults?.decision === 'auto_matched' ? 'Auto-Matched' :
                 matchingResults?.decision === 'manual_review' ? 'Manual Review' :
                 matchingResults?.decision === 'rejected' ? 'Rejected' : '---'}
              </span>
            </div>
            <div className="data-row">
              <span className="label">Risk Level:</span>
              <span className="value">
                {matchingResults?.confidence >= 90 ? 'Low Risk' :
                 matchingResults?.confidence >= 70 ? 'Medium Risk' :
                 matchingResults?.confidence > 0 ? 'High Risk' : '---'}
              </span>
            </div>
            <div className="data-row">
              <span className="label">Business Unit:</span>
              <span className="value">Retail Operations</span>
            </div>
            <div className="data-row">
              <span className="label">Final Score:</span>
              <span className="value">
                {matchingResults?.confidence ? 
                  (matchingResults.confidence >= 90 ? 'High' :
                   matchingResults.confidence >= 70 ? 'Medium' : 'Low') : '---'}
              </span>
            </div>
            <div className="data-row">
              <span className="label">Status:</span>
              <span className="value">
                {matchingResults?.status === 'COMPLETE' ? 'Approved' :
                 matchingResults?.status === 'PROCESSING' ? 'Processing' : 
                 results?.status === 'stored' ? 'Complete' : '---'}
              </span>
            </div>
          </div>
        </div>

        <div className="arrow">→</div>

        {/* Complete Status */}
        <div className="agent-card complete-card">
          <div className="agent-header">
            <span className="agent-icon">{getAgentStatus('complete').icon}</span>
            <h4>COMPLETE</h4>
          </div>
          <div className="agent-data">
            <div className="data-row">
              <span className="label">Total Time:</span>
              <span className="value">{getProcessingTime()}</span>
            </div>
            <div className="data-row">
              <span className="label">Final Status:</span>
              <span className="value">
                {workflowStages.complete === 'complete' ? 'Success' : 
                 workflowStages.complete === 'error' ? 'Failed' : 'In Progress'}
              </span>
            </div>
            <div className="data-row">
              <span className="label">Deduction ID:</span>
              <span className="value">{results?.deductionId || '---'}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AgentWorkflowVisualization;
