import React, { useState } from 'react';
import { checkBankBridge } from '../services/api';
import { Building2, AlertTriangle, CheckCircle, ShieldCheck, CreditCard, Lock } from 'lucide-react';

const SafeBankDashboard = () => {
    const [msisdn, setMsisdn] = useState('+27821234567');
    const [status, setStatus] = useState(null);
    const [loading, setLoading] = useState(false);

    const verifyTransaction = async () => {
        setLoading(true);
        setStatus(null);
        try {
            const res = await checkBankBridge(msisdn);
            setStatus(res.data);
        } catch (e) {
            console.error(e);
            setStatus({ risk_level: "ERROR", swap_frozen: false, reason: "API Error" });
        }
        setLoading(false);
    };

    return (
        <div className="min-h-screen bg-[#0a0a0a] text-gray-300 font-sans p-8 flex items-center justify-center">
            <div className="max-w-4xl w-full">
                
                {/* Bank Header */}
                <header className="flex items-center gap-4 mb-10 border-b border-[#222] pb-6">
                    <div className="w-12 h-12 bg-gradient-to-br from-yellow-600 to-yellow-800 rounded-lg flex items-center justify-center shadow-lg shadow-yellow-900/20">
                        <Building2 size={28} className="text-white" />
                    </div>
                    <div>
                        <h1 className="text-3xl font-serif font-bold text-white tracking-wide">SafeBank <span className="text-yellow-600">Enterprise</span></h1>
                        <p className="text-sm text-gray-500 uppercase tracking-widest mt-1">High-Value Transaction Portal</p>
                    </div>
                </header>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                    
                    {/* Transaction Details */}
                    <div className="bg-[#121212] border border-[#222] rounded-2xl p-8 relative overflow-hidden">
                        <div className="absolute top-0 right-0 w-32 h-32 bg-yellow-600/5 rounded-full -translate-y-16 translate-x-16 blur-2xl"></div>
                        
                        <h2 className="text-xl font-bold text-white mb-6 flex items-center gap-2 relative z-10">
                            <CreditCard className="text-yellow-600" /> Pending Transfer
                        </h2>
                        
                        <div className="space-y-4 relative z-10">
                            <div className="flex justify-between items-end border-b border-[#222] pb-4">
                                <span className="text-gray-500 text-sm">Amount</span>
                                <span className="text-3xl font-mono text-white">₹2,85,000</span>
                            </div>
                            <div className="flex justify-between items-center py-2">
                                <span className="text-gray-500 text-sm">Beneficiary</span>
                                <span className="text-gray-200">Unknown Account</span>
                            </div>
                            <div className="flex justify-between items-center py-2">
                                <span className="text-gray-500 text-sm">Target Number</span>
                                <input 
                                    className="bg-transparent text-right outline-none text-white font-mono border-b border-gray-700 focus:border-yellow-600 w-36 transition-colors"
                                    value={msisdn}
                                    onChange={(e) => setMsisdn(e.target.value)}
                                />
                            </div>
                        </div>

                        <button 
                            onClick={verifyTransaction}
                            disabled={loading || !msisdn}
                            className={`relative z-10 w-full mt-8 flex items-center justify-center gap-2 py-3 rounded-xl font-bold shadow-lg transition-all
                                ${loading || !msisdn ? 'bg-[#222] text-gray-500' : 'bg-gradient-to-r from-yellow-700 to-yellow-600 text-white hover:from-yellow-600 hover:to-yellow-500 shadow-yellow-900/30'}`}
                        >
                            <ShieldCheck size={20} />
                            {loading ? 'Querying GuardIQ...' : 'Verify Security Status'}
                        </button>
                    </div>

                    {/* Result Panel */}
                    <div className="flex flex-col gap-4">
                        {status ? (
                            <div className={`bg-[#121212] border rounded-2xl p-8 h-full flex flex-col justify-center transition-all duration-500
                                ${status.swap_frozen || status.risk_level === 'HIGH' || status.risk_level === 'ERROR' ? 'border-red-900/50 shadow-[0_0_30px_rgba(220,38,38,0.1)]' : 'border-green-900/50 shadow-[0_0_30px_rgba(34,197,94,0.1)]'}`}
                            >
                                {status.swap_frozen || status.risk_level === 'HIGH' || status.risk_level === 'ERROR' ? (
                                    <div className="text-center animate-[fade-in_0.5s_ease-out]">
                                        <div className="inline-flex w-20 h-20 bg-red-900/30 rounded-full items-center justify-center mb-6 border border-red-500/20">
                                            <AlertTriangle size={40} className="text-red-500" />
                                        </div>
                                        <h3 className="text-2xl font-bold text-red-500 mb-2">Transfer Blocked</h3>
                                        <p className="text-gray-400 mb-6">GuardIQ nodestack has flagged a high probability of SIM Swap fraud for this MSISDN.</p>
                                        
                                        <div className="bg-[#0a0a0a] rounded-lg p-4 text-left border border-red-900/30">
                                            <span className="text-xs uppercase text-red-500/70 font-semibold mb-1 block tracking-wider">GuardIQ Details</span>
                                            <pre className="font-mono text-red-400/80 text-[10px] whitespace-pre-wrap overflow-x-auto">
{JSON.stringify(status, null, 2)}
                                            </pre>
                                        </div>
                                    </div>
                                ) : (
                                    <div className="text-center animate-[fade-in_0.5s_ease-out]">
                                        <div className="inline-flex w-20 h-20 bg-green-900/30 rounded-full items-center justify-center mb-6 border border-green-500/20">
                                            <CheckCircle size={40} className="text-green-500" />
                                        </div>
                                        <h3 className="text-2xl font-bold text-green-500 mb-2">Transfer Approved</h3>
                                        <p className="text-gray-400">GuardIQ node verifies no recent irregular swap activity for this user.</p>
                                        
                                        <div className="bg-[#0a0a0a] rounded-lg p-4 text-left border border-green-900/30 mt-6">
                                            <span className="text-xs uppercase text-green-500/70 font-semibold mb-1 block tracking-wider">GuardIQ Details</span>
                                            <pre className="font-mono text-green-400/80 text-[10px] whitespace-pre-wrap overflow-x-auto">
{JSON.stringify(status, null, 2)}
                                            </pre>
                                        </div>
                                    </div>
                                )}
                            </div>
                        ) : (
                            <div className="bg-[#121212] border border-[#222] rounded-2xl p-8 h-full flex flex-col items-center justify-center text-center opacity-70">
                                <div className="w-20 h-20 bg-gray-800/50 rounded-full flex items-center justify-center mb-4 border border-gray-700/30">
                                    <Lock size={32} className="text-gray-600" />
                                </div>
                                <h3 className="text-lg text-gray-400 font-semibold">Security Gateway</h3>
                                <p className="text-sm text-gray-500 mt-2 max-w-xs leading-relaxed">Run a realtime verification against the telecom network before executing large transfers.</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
            
            <style dangerouslySetInnerHTML={{__html: `
                @keyframes fade-in {
                    from { opacity: 0; transform: translateY(10px); }
                    to { opacity: 1; transform: translateY(0); }
                }
            `}}/>
        </div>
    );
};

export default SafeBankDashboard;
