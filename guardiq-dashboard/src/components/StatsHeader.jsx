import React from 'react';
import { Activity, AlertTriangle, Crosshair, BarChart2, ArrowUp, ArrowDown } from 'lucide-react';

const StatsHeader = ({ stats, accuracy }) => {
  return (
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
      <div className="bg-gray-800/50 backdrop-blur border border-gray-700 p-4 rounded-xl shadow-lg flex items-center justify-between">
        <div>
          <p className="text-gray-400 text-sm font-medium">Total Requests</p>
          <h3 className="text-2xl font-bold text-white mt-1">{stats?.total_requests || 0}</h3>
        </div>
        <div className="p-3 bg-blue-500/20 rounded-lg text-blue-400">
          <Activity size={24} />
        </div>
      </div>

      <div className="bg-gray-800/50 backdrop-blur border border-gray-700 p-4 rounded-xl shadow-lg flex items-center justify-between">
        <div>
          <p className="text-gray-400 text-sm font-medium">Fraud Rate</p>
          <h3 className="text-2xl font-bold text-red-500 mt-1">
             {((stats?.total_fraud / Math.max(1, stats?.total_requests)) * 100 || 0).toFixed(1)}%
          </h3>
        </div>
        <div className="p-3 bg-red-500/20 rounded-lg text-red-400">
          <AlertTriangle size={24} />
        </div>
      </div>

      <div className="bg-gray-800/50 backdrop-blur border border-gray-700 p-4 rounded-xl shadow-lg flex items-center justify-between">
        <div>
          <p className="text-gray-400 text-sm font-medium">Active Threshold</p>
          <div className="flex items-center gap-2 mt-1">
            <h3 className="text-2xl font-bold text-yellow-500">{stats?.active_threshold?.toFixed(2) || '0.85'}</h3>
            {stats?.threshold_adapted_up && <ArrowUp className="text-green-500" size={18} />}
            {stats?.threshold_adapted_down && <ArrowDown className="text-red-500" size={18} />}
          </div>
        </div>
        <div className="p-3 bg-yellow-500/20 rounded-lg text-yellow-400">
          <Crosshair size={24} />
        </div>
      </div>

      <div className="bg-gray-800/50 backdrop-blur border border-gray-700 p-4 rounded-xl shadow-lg flex items-center justify-between">
        <div>
          <p className="text-gray-400 text-sm font-medium">F1 Score</p>
          <h3 className="text-2xl font-bold text-green-500 mt-1">{accuracy?.f1_score?.toFixed(2) || '0.00'}</h3>
        </div>
        <div className="p-3 bg-green-500/20 rounded-lg text-green-400">
          <BarChart2 size={24} />
        </div>
      </div>
    </div>
  );
};

export default StatsHeader;
