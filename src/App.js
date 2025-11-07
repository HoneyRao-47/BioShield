import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import Navbar from './components/Navbar';
import Footer from './components/Footer';
import Home from './pages/Home';
import Upload from './pages/Upload';
import Awareness from './pages/Awareness';
import Report from './pages/Report';
import './App.css';

function App() {
  return (
    <Router>
      <div className="App">
        <Navbar />
        <div className="main-content">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/upload" element={<Upload />} />
            <Route path="/awareness" element={<Awareness />} />
            <Route path="/report" element={<Report />} />
          </Routes>
        </div>
        <Footer />
      </div>
    </Router>
  );
}

export default App;
