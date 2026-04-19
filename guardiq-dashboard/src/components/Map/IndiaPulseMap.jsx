import React from 'react';
import { MapContainer, TileLayer, Marker, Popup, Polyline } from 'react-leaflet';
import 'leaflet/dist/leaflet.css';
import L from 'leaflet';

// Fix for default Leaflet icon issues in React
delete L.Icon.Default.prototype._getIconUrl;

L.Icon.Default.mergeOptions({
    iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
    iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
    shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png'
});

// A small custom pulsing icon approach
const createPulseIcon = (action) => {
    let pingColor, coreColor;
    if (action === 'FREEZE') {
        pingColor = 'bg-red-400';
        coreColor = 'bg-red-500';
    } else if (action === 'HOLD') {
        pingColor = 'bg-yellow-400';
        coreColor = 'bg-yellow-500';
    } else {
        pingColor = 'bg-green-400';
        coreColor = 'bg-green-500';
    }

    return L.divIcon({
        className: 'custom-pulse-icon',
        html: `<div class="relative flex h-4 w-4">
                  <span class="animate-ping absolute inline-flex h-full w-full rounded-full ${pingColor} opacity-75"></span>
                  <span class="relative inline-flex rounded-full h-4 w-4 ${coreColor}"></span>
               </div>`,
        iconSize: [16, 16],
        iconAnchor: [8, 8]
    });
};

const IndiaPulseMap = ({ requests }) => {
  // Approximate coordinate mapping for demo purposes
  const getCoordinates = (cityOrCircle) => {
    const coordsMap = {
      'Mumbai': [19.0760, 72.8777],
      'Delhi': [28.7041, 77.1025],
      'Bangalore': [12.9716, 77.5946],
      'Chennai': [13.0827, 80.2707],
      'Kolkata': [22.5726, 88.3639],
      'Hyderabad': [17.3850, 78.4867],
      'Kerala': [10.8505, 76.2711],
      'Gujarat': [22.2587, 71.1924],
      'Punjab': [31.1471, 75.3412],
    };
    return coordsMap[cityOrCircle] || [20.5937, 78.9629];
  };

  return (
    <div className="bg-gray-800/50 backdrop-blur border border-gray-700 rounded-xl overflow-hidden shadow-lg h-96 relative z-0">
      <MapContainer 
        center={[20.5937, 78.9629]} 
        zoom={5} 
        scrollWheelZoom={false}
        className="h-full w-full z-0"
        style={{ background: '#111827' }} // subtle dark bg behind map
      >
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png"
        />
        
        {requests.map((req, idx) => {
          const reqCoords = getCoordinates(req.request_city);
          const homeCoords = getCoordinates(req.home_circle);
          const mismatch = req.request_city !== req.home_circle && req.home_circle;

          return (
            <React.Fragment key={req.id || idx}>
              <Marker position={reqCoords} icon={createPulseIcon(req.action)}>
                <Popup className="text-gray-800 font-sans">
                  <strong>{req.msisdn}</strong><br/>
                  Action: {req.action}<br/>
                  City: {req.request_city}
                </Popup>
              </Marker>
              
              {mismatch && (
                <Polyline 
                  positions={[reqCoords, homeCoords]} 
                  color="#ef4444" 
                  weight={2} 
                  dashArray="4"
                  className="animate-pulse opacity-70"
                />
              )}
            </React.Fragment>
          );
        })}
      </MapContainer>
    </div>
  );
};

export default IndiaPulseMap;
