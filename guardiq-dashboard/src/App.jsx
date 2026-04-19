import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import NOCDashboard from './pages/NOCDashboard';
import SafeBankDashboard from './pages/SafeBankDashboard';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<NOCDashboard />} />
        <Route path="/safebank" element={<SafeBankDashboard />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
