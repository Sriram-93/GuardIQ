import React, { useState, useEffect } from 'react';
import StatsHeader from '../components/StatsHeader';
import LiveRequestTable from '../components/LiveRequestTable';
import IndiaPulseMap from '../components/Map/IndiaPulseMap';
import DecisionDetailPanel from '../components/DecisionDetailPanel';
import { fetchDecisions, fetchStats, fetchAccuracy, simulateAttack } from '../services/api';
import { Shield, Zap } from 'lucide-react';

function NOCDashboard() {
  const [requests, setRequests] = useState([]);
  const [stats, setStats] = useState({});
  const [accuracy, setAccuracy] = useState({});
  const [loading, setLoading] = useState(false);
  const [selectedRequest, setSelectedRequest] = useState(null);

  const loadData = async () => {
    try {
      const [reqRes, statRes, accRes] = await Promise.all([
        fetchDecisions(),
        fetchStats(),
        fetchAccuracy()
      ]);
      const newRequests = reqRes.data.decisions || [];
      setRequests(newRequests);
      setStats(statRes.data || {});
      setAccuracy(accRes.data || {});
      
      // Update selectedRequest tracking if it was updated
      if (selectedRequest) {
         const updatedStr = newRequests.find(r => r.id === selectedRequest.id);
         if (updatedStr && updatedStr.action !== selectedRequest.action) {
             setSelectedRequest(updatedStr);
         }
      }
    } catch (error) {
      console.error("Error fetching dashboard data:", error);
    }
  };

  useEffect(() => {
    loadData();
    // const interval = setInterval(loadData, 5000);
    // return () => clearInterval(interval);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleSimulate = async () => {
    setLoading(true);
    try {
      await simulateAttack();
      await loadData();
    } catch (error) {
      console.error("Simulation failed:", error);
    }
    setLoading(false);
  };

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 font-sans">
      <header className="bg-gray-800 border-b border-gray-700 py-4 px-6 flex justify-between items-center sticky top-0 z-10 transition-colors">
        <div className="flex items-center gap-3">
          <Shield className="text-blue-500" size={28} />
          <h1 className="text-xl font-bold bg-gradient-to-r from-blue-400 to-blue-200 bg-clip-text text-transparent">GuardIQ NOC Dashboard</h1>
        </div>
        <div>
          <button 
            onClick={handleSimulate}
            disabled={loading}
            className="flex items-center gap-2 bg-gradient-to-r from-red-600 to-red-500 hover:from-red-500 hover:to-red-400 text-white px-4 py-2 rounded-lg font-semibold shadow-lg shadow-red-500/20 transition-all hover:-translate-y-0.5 disabled:opacity-50 disabled:hover:translate-y-0"
          >
            <Zap size={18} />
            {loading ? 'Simulating...' : 'Simulate Attack'}
          </button>
        </div>
      </header>

      <main className="p-6 max-w-[1600px] mx-auto">
        <StatsHeader stats={stats} accuracy={accuracy} />

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 h-[calc(100vh-220px)] mt-4">
          <div className="lg:col-span-3 flex flex-col gap-6">
            <IndiaPulseMap requests={requests} />
            <div className="flex-1 overflow-hidden h-96 lg:h-auto min-h-[300px]">
                <LiveRequestTable 
                    requests={requests} 
                    onSelectRequest={setSelectedRequest}
                    selectedRequestId={selectedRequest?.id}
                />
            </div>
          </div>
          
          <div className="h-full overflow-hidden">
             <DecisionDetailPanel 
                 request={selectedRequest} 
                 onUpdate={loadData} 
             />
          </div>
        </div>
      </main>
    </div>
  );
}

export default NOCDashboard;
