import React, { useState } from 'react';
import './Upload.css';

const Upload = () => {
  const [selectedImage, setSelectedImage] = useState(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [results, setResults] = useState(null);

  const handleImageChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onloadend = () => {
        setSelectedImage(reader.result);
      };
      reader.readAsDataURL(file);
    }
  };

  const handleAnalyze = () => {
    setIsAnalyzing(true);
    // Simulate AI analysis
    setTimeout(() => {
      setResults({
        species: 'Giant Hogweed',
        confidence: '87%',
        status: 'Invasive',
        recommendation: 'Avoid touching and report immediately. This plant can cause severe skin irritation.'
      });
      setIsAnalyzing(false);
    }, 2000);
  };

  const handleUploadAnother = () => {
    setSelectedImage(null);
    setResults(null);
  };

  return (
    <div className="upload-page">
      <div className="upload-container">
        <div className="upload-header">
          <h1>Upload & Analyze</h1>
          <p className="demo-notice">
            
          </p>
        </div>

        <div className="upload-section">
          {!results && (
            <>
              <div className="upload-area">
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleImageChange}
                  className="file-input"
                  id="file-input"
                />
                <label htmlFor="file-input" className="upload-label">
                  {selectedImage ? (
                    <img src={selectedImage} alt="Selected" className="preview-image" />
                  ) : (
                    <>
                      <div className="upload-icon">📷</div>
                      <p>Click to upload an image</p>
                      <p className="upload-hint">or drag and drop</p>
                    </>
                  )}
                </label>
              </div>

              <div className="action-buttons">
                <button
                  onClick={handleAnalyze}
                  disabled={!selectedImage || isAnalyzing}
                  className={`btn-analyze ${isAnalyzing ? 'analyzing' : ''}`}
                >
                  {isAnalyzing ? (
                    <>
                      <span className="spinner"></span>
                      Analyzing...
                    </>
                  ) : (
                    <>
                      <span>🔍</span>
                      Analyze
                    </>
                  )}
                </button>
              </div>
            </>
          )}

          {results && (
            <div className="results-container">
              <div className="results-header">
                <h2>Analysis Results</h2>
                <span className="results-status invasive">🌿 Invasive</span>
              </div>

              <div className="result-item">
                <div className="result-label">Detected Species:</div>
                <div className="result-value">{results.species}</div>
              </div>

              <div className="result-item">
                <div className="result-label">Match Confidence:</div>
                <div className="result-value confidence">{results.confidence}</div>
              </div>

              <div className="result-item">
                <div className="result-label">Status:</div>
                <div className="result-value status-badge">{results.status}</div>
              </div>

              <div className="result-item full-width">
                <div className="result-label">Recommendation:</div>
                <div className="result-value recommendation">
                  {results.recommendation}
                </div>
              </div>

              <button onClick={handleUploadAnother} className="btn-upload-another">
                <span>📤</span>
                Upload Another
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default Upload;

