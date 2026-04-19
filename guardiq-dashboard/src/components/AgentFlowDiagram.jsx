import React from 'react';
import { Activity, BrainCircuit, ShieldAlert, ShieldCheck, Shield } from 'lucide-react';

const AgentFlowDiagram = ({ request }) => {
  if (!request) return null;
  const isFreeze = request.action === 'FREEZE';
  const isHold = request.action === 'HOLD';
  
  const decisionColor = isFreeze ? 'text-red-400 border-red-500 shadow-red-500/20' : (isHold ? 'text-yellow-400 border-yellow-500 shadow-yellow-500/20' : 'text-green-400 border-green-500 shadow-green-500/20');
  const bgNode = 'bg-gray-800 border-gray-600 text-blue-400';

  const ActionIcon = isFreeze ? ShieldAlert : (isHold ? Shield : ShieldCheck);

  return (
    <div className="w-full bg-gray-900/50 rounded-xl p-6 border border-gray-700/50 flex flex-col relative overflow-hidden">
        <h3 className="text-gray-300 font-semibold mb-6 text-sm tracking-wider uppercase text-center">LangGraph Agent Flow</h3>
        
        {/* Connection wrapper */}
        <div className="flex items-center justify-between relative mt-4">
            {/* Animated Paths */}
            <div className="absolute top-1/2 left-10 right-10 h-1 bg-gray-700 -translate-y-1/2 z-0 hidden sm:block">
               {/* Animated Datapackets */}
               <div className="absolute left-0 top-0 h-full w-4 bg-blue-500 rounded-full animate-[pulse-right_2s_linear_infinite] shadow-[0_0_8px_2px_rgba(59,130,246,0.8)] opacity-70"></div>
               <div className="absolute left-1/3 top-0 h-full w-4 bg-purple-500 rounded-full animate-[pulse-right_2s_linear_infinite_0.6s] shadow-[0_0_8px_2px_rgba(168,85,247,0.8)] opacity-70"></div>
               <div className="absolute left-2/3 top-0 h-full w-4 bg-red-500 rounded-full animate-[pulse-right_2s_linear_infinite_1.2s] shadow-[0_0_8px_2px_rgba(239,68,68,0.8)] opacity-70"></div>
            </div>

            {/* Signal Node */}
            <div className="relative z-10 flex flex-col items-center gap-2 w-20">
                <div className={`w-14 h-14 rounded-full border-2 ${bgNode} flex items-center justify-center animate-pulse shadow-lg bg-gray-800`}>
                    <Activity size={24} />
                </div>
                <span className="text-xs text-gray-400 font-medium text-center">Signal Agent</span>
            </div>

            {/* Reasoning Node */}
            <div className="relative z-10 flex flex-col items-center gap-2 w-20">
                <div className={`w-14 h-14 rounded-full border-2 bg-gray-800 border-purple-500 text-purple-400 flex items-center justify-center animate-pulse shadow-lg shadow-purple-500/20`}>
                    <BrainCircuit size={24} />
                </div>
                <span className="text-xs text-purple-300 font-medium text-center">Reasoning Agent</span>
            </div>

            {/* Action Node */}
            <div className="relative z-10 flex flex-col items-center gap-2 w-20">
                <div className={`w-16 h-16 rounded-full border-2 bg-gray-800 flex items-center justify-center animate-pulse shadow-xl ${decisionColor} ${isFreeze ? 'shadow-red-500/40' : ''}`}>
                    <ActionIcon size={28} />
                </div>
                <span className="text-xs text-gray-200 font-bold text-center">{request.action}</span>
            </div>
        </div>
        
        {/* Keyframes for inline styles */}
        <style dangerouslySetInnerHTML={{__html: `
            @keyframes pulse-right {
                0% { left: 0%; opacity: 0; }
                10% { opacity: 1; }
                90% { opacity: 1; }
                100% { left: 100%; opacity: 0; }
            }
        `}} />
    </div>
  );
};

export default AgentFlowDiagram;
