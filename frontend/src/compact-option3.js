// Option 3: Replace the validation criteria section with this compact version

<div className="criteria-checklist">
  <h4>Validation Criteria</h4>
  <div className="compact-validation-grid">
    <div className="validation-summary-row">
      <div className="criteria-count">
        <span className="count-value">{matchingDetails.finalDecision.criteria_passed || '0/4'}</span>
        <span className="count-label">Passed</span>
      </div>
      <div className="criteria-icons">
        <span className={`criteria-icon ${matchingDetails.amountVerification?.verification_status === 'approved' ? 'passed' : 'failed'}`} title="Amount Verification">
          {matchingDetails.amountVerification?.verification_status === 'approved' ? '✓' : '✗'}
        </span>
        <span className={`criteria-icon ${matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? 'passed' : 'failed'}`} title="Agreement Match">
          {matchingDetails.agreementMatch?.status === 'found' && matchingDetails.agreementMatch?.confidence >= 85 ? '✓' : '✗'}
        </span>
        <span className={`criteria-icon ${matchingDetails.salesMatch?.confidence >= 75 ? 'passed' : 'failed'}`} title="Sales Data Match">
          {matchingDetails.salesMatch?.confidence >= 75 ? '✓' : '✗'}
        </span>
        <span className={`criteria-icon ${matchingDetails.validationDetails?.all_documents_valid ? 'passed' : 'failed'}`} title="Document Validation">
          {matchingDetails.validationDetails?.all_documents_valid ? '✓' : '✗'}
        </span>
      </div>
    </div>
    <div className="criteria-details">
      <div className="detail-item">
        <span className="detail-label">Amount:</span>
        <span className="detail-value">{matchingDetails.amountVerification?.variance_percentage || 0}%</span>
      </div>
      <div className="detail-item">
        <span className="detail-label">Agreement:</span>
        <span className="detail-value">{matchingDetails.agreementMatch?.confidence || 0}%</span>
      </div>
      <div className="detail-item">
        <span className="detail-label">Sales:</span>
        <span className="detail-value">{matchingDetails.salesMatch?.confidence || 0}%</span>
      </div>
      <div className="detail-item">
        <span className="detail-label">Docs:</span>
        <span className="detail-value">Valid</span>
      </div>
    </div>
  </div>
</div>
