import React from 'react';
import { ShieldAlert, ShieldCheck, Shield } from 'lucide-react';

const ActionBadge = ({ action }) => {
  switch (action) {
    case 'FREEZE':
      return <span className="px-2 py-1 bg-red-500/20 text-red-400 border border-red-500/30 rounded-md text-xs font-semibold flex items-center gap-1"><ShieldAlert size={12}/> FREEZE</span>;
    case 'HOLD':
      return <span className="px-2 py-1 bg-yellow-500/20 text-yellow-400 border border-yellow-500/30 rounded-md text-xs font-semibold flex items-center gap-1"><Shield size={12}/> HOLD</span>;
    case 'APPROVE':
    default:
      return <span className="px-2 py-1 bg-green-500/20 text-green-400 border border-green-500/30 rounded-md text-xs font-semibold flex items-center gap-1"><ShieldCheck size={12}/> APPROVE</span>;
  }
};

const LiveRequestTable = ({ requests, onSelectRequest, selectedRequestId }) => {
  return (
    <div className="bg-gray-800/50 backdrop-blur border border-gray-700 rounded-xl overflow-hidden shadow-lg mt-4 h-full flex flex-col">
      <div className="p-4 border-b border-gray-700 flex justify-between items-center bg-gray-800/80">
        <h2 className="text-lg font-semibold text-white">Live Decisions Feed</h2>
        <span className="flex h-3 w-3 relative">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
          <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
        </span>
      </div>
      <div className="overflow-auto flex-1 p-2">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="text-gray-400 text-xs uppercase border-b border-gray-700/50">
              <th className="p-3 font-medium">Time</th>
              <th className="p-3 font-medium">MSISDN</th>
              <th className="p-3 font-medium">City</th>
              <th className="p-3 font-medium">Circle</th>
              <th className="p-3 font-medium">Source</th>
              <th className="p-3 font-medium">Risk Score</th>
              <th className="p-3 font-medium">Action</th>
            </tr>
          </thead>
          <tbody className="text-sm">
            {requests.map((req, idx) => {
              const isSelected = req.id === selectedRequestId;
              return (
              <tr 
                key={req.id || idx} 
                onClick={() => onSelectRequest && onSelectRequest(req)}
                className={`border-b border-gray-700/30 cursor-pointer transition-colors ${isSelected ? 'bg-blue-900/40 border-blue-500/50' : 'hover:bg-gray-700/50'} ${idx === 0 && !isSelected ? 'animate-pulse-once bg-gray-700/30' : ''}`}
              >
                <td className="p-3 text-gray-300 font-mono text-xs">{new Date(req.created_at || req.timestamp).toLocaleTimeString()}</td>
                <td className="p-3 text-gray-100 font-mono">{req.msisdn}</td>
                <td className="p-3 text-gray-300">{req.request_city}</td>
                <td className="p-3 text-gray-300">{req.request_circle}</td>
                <td className="p-3 text-gray-400 text-xs">{req.request_channel || req.request_source}</td>
                <td className="p-3">
                  <span className={`font-mono ${req.risk_score > 80 ? 'text-red-400' : req.risk_score > 50 ? 'text-yellow-400' : 'text-green-400'}`}>
                    {(req.risk_score || 0).toFixed(1)}
                  </span>
                </td>
                <td className="p-3">
                  <ActionBadge action={req.decision || req.auto_decision || req.status} />
                </td>
              </tr>
            )})}
            {requests.length === 0 && (
              <tr>
                <td colSpan="7" className="p-8 text-center text-gray-500">No active requests found. Waiting for stream...</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
};

export default LiveRequestTable;
