import React from 'react';
import { Radar, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, ResponsiveContainer } from 'recharts';

const SignalRadarChart = ({ request }) => {
  const isFreeze = request?.action === 'FREEZE';
  const color = isFreeze ? '#ef4444' : (request?.action === 'HOLD' ? '#eab308' : '#22c55e');

  // fallback mock data if signal_contributions is missing
  const data = [
    { subject: 'Geo Anomaly', A: request?.signal_contributions?.geo_anomaly || (isFreeze ? 85 : 20), fullMark: 100 },
    { subject: 'Velocity', A: request?.signal_contributions?.velocity || (isFreeze ? 75 : 30), fullMark: 100 },
    { subject: 'Behaviour', A: request?.signal_contributions?.behaviour || (isFreeze ? 90 : 15), fullMark: 100 },
    { subject: 'Device Intel', A: request?.signal_contributions?.device_intel || (isFreeze ? 80 : 25), fullMark: 100 },
  ];

  return (
    <div className="w-full h-64 bg-gray-900/50 rounded-xl p-4 border border-gray-700/50 flex flex-col items-center">
      <h3 className="text-gray-300 font-semibold mb-2 text-sm tracking-wider uppercase">Explainability Radar</h3>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart cx="50%" cy="50%" outerRadius="70%" data={data}>
          <PolarGrid stroke="#374151" />
          <PolarAngleAxis dataKey="subject" tick={{ fill: '#9ca3af', fontSize: 10 }} />
          <PolarRadiusAxis angle={30} domain={[0, 100]} tick={false} axisLine={false} />
          <Radar
            name="Risk Signal"
            dataKey="A"
            stroke={color}
            fill={color}
            fillOpacity={0.5}
            animationDuration={1500}
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
};

export default SignalRadarChart;
