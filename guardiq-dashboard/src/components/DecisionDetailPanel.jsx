import React from 'react';
import AgentFlowDiagram from './AgentFlowDiagram';
import SignalRadarChart from './SignalRadarChart';
import { Shield, Unlock } from 'lucide-react';
import { overrideDecision } from '../services/api';

const DecisionDetailPanel = ({ request, onUpdate }) => {
  if (!request) {
    return (
      <div className="bg-gray-800/30 border border-gray-700/50 rounded-xl p-6 flex flex-col items-center justify-center text-center h-full">
        <div className="w-16 h-16 rounded-full bg-gray-800 border border-gray-700 flex items-center justify-center mb-4 text-gray-500 shadow-inner">
            <Shield size={32} />
        </div>
        <h3 className="text-lg font-medium text-gray-300">Decision Detail Panel</h3>
        <p className="text-sm text-gray-500 mt-2">
          Select a request from the table to view the LangGraph execution trace and reasoning.
        </p>
      </div>
    );
  }

  const handleOverride = async () => {
    try {
        await overrideDecision(request.id, { action: 'APPROVE', reason: 'Manual Override' });
        if (onUpdate) onUpdate();
    } catch (e) {
        console.error("Override failed", e);
    }
  };

  const decision = request.decision || request.auto_decision || request.status;
  const isFreeze = decision === 'FREEZE' || decision === 'BLOCKED' || decision === 'HOLD';
  const riskScore = request.risk_score || 0;

  return (
    <div className="bg-gray-800/30 border border-gray-700/50 rounded-xl p-4 flex flex-col gap-4 h-full overflow-y-auto w-full max-h-full scrollbar-thin scrollbar-thumb-gray-700 scrollbar-track-transparent">
      <div className="flex justify-between items-center pb-2 border-b border-gray-700/50 shrink-0">
          <div>
            <h2 className="text-xl font-bold text-gray-100">{request.msisdn}</h2>
            <p className="text-xs text-gray-400">Score: {riskScore.toFixed(1)} | IP: {request.request_ip || 'N/A'}</p>
          </div>
          {isFreeze && (
              <button 
                  onClick={handleOverride}
                  className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 text-white px-3 py-1.5 rounded text-sm font-medium transition-colors border border-gray-600 hover:border-gray-500"
              >
                  <Unlock size={14} /> Override
              </button>
          )}
      </div>

      <div className="shrink-0">
         <AgentFlowDiagram request={request} />
      </div>
      
      <div className="shrink-0">
         <SignalRadarChart request={request} />
      </div>

      <div className="bg-black/40 rounded-lg p-4 border border-gray-700/50 flex-1 min-h-[150px]">
          <h4 className="text-gray-400 text-xs uppercase tracking-wider mb-2 font-semibold">LLM Reasoning Trace</h4>
          <pre className="text-xs text-green-400 font-mono whitespace-pre-wrap leading-relaxed overflow-x-auto">
{request.auto_decision_reason || request.llm_reasoning || JSON.stringify({
    detected_anomalies: [
        "Anomaly detection engine score high",
        "Geo-coords mismatch with home circle"
    ],
    confidence: riskScore > 80 ? 0.95 : 0.6,
    recommendation: decision,
    agent_thoughts: "Signals indicate high-risk profile. Initiating mitigation steps."
}, null, 2)}
          </pre>
      </div>
    </div>
  );
};

export default DecisionDetailPanel;
