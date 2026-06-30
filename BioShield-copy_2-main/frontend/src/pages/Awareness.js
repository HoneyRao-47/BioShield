import React, { useState, useEffect } from 'react';
import './Awareness.css';

// Plant images - Using placeholder.co for reliable image hosting
const waterHyacinthImg = ' https://cdn.mos.cms.futurecdn.net/amP5Y28YZC2pPUdgvhDe38.jpg';
const lantanaImg = 'https://www.housedigest.com/img/gallery/how-to-successfully-grow-and-take-care-of-lantana-plants/intro-1651584009.jpg';
const partheniumImg = 'https://bs.plantnet.org/image/o/f5f5b5277f13324455804aa2cfc3c3a0ba10d4a8';

// Helper function to generate inferred region based on content
const inferRegion = (title, content) => {
  const text = (title + ' ' + (content || '')).toLowerCase();
  if (text.includes('kerala') || text.includes('western ghats')) return 'Western Ghats region';
  if (text.includes('himalaya') || text.includes('north')) return 'Himalayan region';
  if (text.includes('northeast') || text.includes('assam')) return 'Northeast India';
  if (text.includes('deccan') || text.includes('karnataka') || text.includes('maharashtra')) return 'Deccan Plateau';
  if (text.includes('tamil nadu') || text.includes('south')) return 'Southern India';
  return 'Likely found in Western Ghats region';
};

// Helper function to generate impact statement based on species/content
const generateImpactStatement = (title, content) => {
  const text = (title + ' ' + (content || '')).toLowerCase();
  if (text.includes('lantana') || text.includes('camara')) {
    return 'This species forms dense thickets that displace native understory vegetation and disrupt pollinator networks.';
  }
  if (text.includes('water') || text.includes('hyacinth') || text.includes('aquatic')) {
    return 'This species blocks waterways, reduces oxygen levels, and hinders aquatic biodiversity.';
  }
  if (text.includes('parthenium') || text.includes('weed')) {
    return 'This species suppresses native vegetation through allelopathic effects and causes severe allergies.';
  }
  return 'This invasive species reduces native biodiversity, disrupts ecosystem balance, and can negatively impact local flora and fauna.';
};

// Helper function to extract summary from content
const extractSummary = (content, maxLength = 150) => {
  if (!content) return 'No description available.';
  // Remove HTML tags if present
  const text = content.replace(/<[^>]*>/g, '').trim();
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength) + '...';
};

const Awareness = () => {
  // Static fallback news to show when live fetch fails
  const STATIC_FALLBACK_NEWS = [
    {
      title: 'Conserving India\'s Biodiversity: Local Actions Matter',
      url: 'https://example.com/conserve-local-actions',
      source: 'BioShield',
      date: '2025-11-24',
      summary: 'Simple community-led efforts can make a measurable difference in protecting local species and habitats.'
    },
    {
      title: 'Restoration Projects Gain Momentum in Western Ghats',
      url: 'https://example.com/western-ghats-restoration',
      source: 'BioShield',
      date: '2025-11-20',
      summary: 'Restoration initiatives targeting invasive species removal are showing early success in recovering native plants.'
    },
    {
      title: 'Farmers Adopt Native Species to Support Pollinators',
      url: 'https://example.com/native-pollinators',
      source: 'BioShield',
      date: '2025-11-18',
      summary: 'Planting native hedgerows increases pollinator visits and improves crop resilience.'
    }
  ];
  const [newsArticles, setNewsArticles] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [debugInfo, setDebugInfo] = useState(null);

  useEffect(() => {
    const fetchNewsAll = async () => {
      const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:5000';
      setLoading(true);
      setError(null);
      const debug = { attempts: [] };

      // 1) Try backend biodiversity-news endpoint first
      try {
        const resp = await fetch(`${API_BASE_URL}/api/biodiversity-news`);
        if (resp.ok) {
          const payload = await resp.json();
          const articles = (payload && payload.news) || [];
          debug.attempts.push({ name: 'biodiversity-news', ok: true, status: resp.status, count: articles.length });
          if (articles.length > 0) {
            setNewsArticles(articles.slice(0, 9));
            setDebugInfo(debug);
            setLoading(false);
            return;
          }
        } else {
          debug.attempts.push({ name: 'biodiversity-news', ok: false, status: resp.status, statusText: resp.statusText });
        }
      } catch (e) {
        debug.attempts.push({ name: 'biodiversity-news', ok: false, error: String(e) });
        console.debug('biodiversity-news backend unavailable:', e.message || e);
      }

      // 2) Try existing IBP backend proxy (/api/ibp-news)
      try {
        const resp = await fetch(`${API_BASE_URL}/api/ibp-news`);
        if (resp.ok) {
          const data = await resp.json();
          let articles = [];
          if (Array.isArray(data)) articles = data;
          else if (data.news && Array.isArray(data.news)) articles = data.news;
          else if (data.data && Array.isArray(data.data)) articles = data.data;
          else if (data.results && Array.isArray(data.results)) articles = data.results;

          debug.attempts.push({ name: 'ibp-news', ok: true, status: resp.status, count: articles.length });
          if (articles.length > 0) {
            setNewsArticles(articles.slice(0, 9));
            setDebugInfo(debug);
            setLoading(false);
            return;
          }
        } else {
          debug.attempts.push({ name: 'ibp-news', ok: false, status: resp.status, statusText: resp.statusText });
        }
      } catch (e) {
        debug.attempts.push({ name: 'ibp-news', ok: false, error: String(e) });
        console.debug('/api/ibp-news proxy unavailable:', e.message || e);
      }

      // 3) Direct external fallback (may be blocked by CORS)
      try {
        const resp = await fetch('https://indiabiodiversity.org/api/news/list', { mode: 'cors', headers: { Accept: 'application/json' } });
        if (resp.ok) {
          const data = await resp.json();
          let articles = [];
          if (Array.isArray(data)) articles = data;
          else if (data.data && Array.isArray(data.data)) articles = data.data;
          else if (data.results && Array.isArray(data.results)) articles = data.results;
          else if (data.news && Array.isArray(data.news)) articles = data.news;

          debug.attempts.push({ name: 'direct-ibp', ok: true, status: resp.status, count: articles.length });
          if (articles.length > 0) {
            setNewsArticles(articles.slice(0, 9));
            setDebugInfo(debug);
            setLoading(false);
            return;
          }
        } else {
          debug.attempts.push({ name: 'direct-ibp', ok: false, status: resp.status, statusText: resp.statusText });
        }
      } catch (e) {
        debug.attempts.push({ name: 'direct-ibp', ok: false, error: String(e) });
        console.debug('Direct IBP fetch failed:', e.message || e);
      }

      // If all attempts failed
      setDebugInfo(debug);
      setError('Unable to load news articles. Failed to fetch — showing curated articles.');
      // Show static curated fallback articles so the UI remains useful
      setNewsArticles(STATIC_FALLBACK_NEWS.slice(0, 9));
      setLoading(false);
    };

    fetchNewsAll();
  }, []);

  // Safely load backend-served news script: fetch first and only evaluate if it's JS.
  // This avoids the browser trying to parse an HTML response (which causes "Unexpected token '<'" errors)
  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const resp = await fetch('/static/js/news.js', { cache: 'no-cache' });
        if (!resp.ok) return; // nothing to do
        const ct = resp.headers.get('content-type') || '';
        if (!ct.includes('javascript') && !ct.includes('text/plain')) {
          // Not a JS file served by backend (likely the frontend dev server returned HTML)
          return;
        }
        const code = await resp.text();
        if (cancelled) return;
        // Evaluate in global scope safely
        const script = document.createElement('script');
        script.type = 'text/javascript';
        script.text = code;
        document.body.appendChild(script);
      } catch (err) {
        // silent - avoid noisy errors in UI
        console.debug('News script not loaded:', err);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <div className="awareness-page">
      <div className="awareness-container">
        <div className="awareness-hero">
          <h1>Invasive Plant Awareness</h1>
          <p className="subtitle">Protect biodiversity — one leaf at a time 🌍</p>
        </div>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">🌿</div>
            <h2>What Are Invasive Plants?</h2>
          </div>
          <div className="section-content">
            <p>
              Plants that spread rapidly outside their native areas, harming native biodiversity. 
              These plants can aggressively take over ecosystems, competing with and displacing 
              native plant species, which disrupts the natural balance of habitats.
            </p>
          </div>
        </section>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">⚠️</div>
            <h2>Why Are They Dangerous?</h2>
          </div>
          <div className="section-content">
            <div className="danger-grid">
              <div className="danger-item">
                <span className="danger-icon">🌾</span>
                <h3>Reduced Crop Yields</h3>
                <p>Compete with agricultural crops for resources</p>
              </div>
              <div className="danger-item">
                <span className="danger-icon">🏔️</span>
                <h3>Damaged Soil Health</h3>
                <p>Alter soil composition and nutrient cycles</p>
              </div>
              <div className="danger-item">
                <span className="danger-icon">💧</span>
                <h3>Disturbed Water Systems</h3>
                <p>Block waterways and affect aquatic ecosystems</p>
              </div>
            </div>
          </div>
        </section>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">🇮🇳</div>
            <h2>Common Invasive Plants in India</h2>
          </div>
          <div className="section-content">
            <div className="plant-grid">
              <div className="plant-card">
                <div className="plant-image-wrapper">
                  <img src={waterHyacinthImg} alt="Water Hyacinth" className="plant-image" />
                </div>
                <h3>Water Hyacinth</h3>
                <p className="plant-latin">Eichhornia crassipes</p>
                <p className="plant-impact">
                  Blocks waterways, reduces oxygen levels, and hinders water transport. 
                  Spreads rapidly through floating mats.
                </p>
              </div>
              <div className="plant-card">
                <div className="plant-image-wrapper">
                  <img src={lantanaImg} alt="Lantana Camara" className="plant-image" />
                </div>
                <h3>Lantana Camara</h3>
                <p className="plant-latin">Lantana camara</p>
                <p className="plant-impact">
                  Forms dense thickets, displaces native plants, and reduces grazing land. 
                  Toxic to livestock if ingested.
                </p>
              </div>
              <div className="plant-card">
                <div className="plant-image-wrapper">
                  <img src={partheniumImg} alt="Parthenium" className="plant-image" />
                </div>
                <h3>Parthenium</h3>
                <p className="plant-latin">Parthenium hysterophorus</p>
                <p className="plant-impact">
                  Causes severe allergies in humans and dermatitis. Suppresses 
                  native vegetation through allelopathic effects.
                </p>
              </div>
            </div>
          </div>
        </section>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">🔍</div>
            <h2>How to Identify Them</h2>
          </div>
          <div className="section-content">
            <ul className="identify-list">
              <li>
                <span className="list-icon">🌸</span>
                <strong>Bright Flowers:</strong> Many invasive species have attractive, 
                showy flowers that aid in their spread
              </li>
              <li>
                <span className="list-icon">📈</span>
                <strong>Rapid Growth:</strong> Noticeably faster growth compared to 
                surrounding native plants
              </li>
              <li>
                <span className="list-icon">🌍</span>
                <strong>Unusual Spread:</strong> Aggressive colonization of new areas, 
                forming monocultures
              </li>
              <li>
                <span className="list-icon">🦎</span>
                <strong>Reduced Wildlife:</strong> Fewer birds, insects, and animals 
                in affected areas
              </li>
            </ul>
          </div>
        </section>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">🛡️</div>
            <h2>How to Prevent Spread</h2>
          </div>
          <div className="section-content">
            <div className="prevent-grid">
              <div className="prevent-item">
                <div className="prevent-number">1</div>
                <p>Avoid dumping garden waste in natural areas</p>
              </div>
              <div className="prevent-item">
                <div className="prevent-number">2</div>
                <p>Use native species for gardening and landscaping</p>
              </div>
              <div className="prevent-item">
                <div className="prevent-number">3</div>
                <p>Report sightings to local environmental authorities</p>
              </div>
              <div className="prevent-item">
                <div className="prevent-number">4</div>
                <p>Support local biodiversity conservation efforts</p>
              </div>
            </div>
          </div>
        </section>

        <section className="awareness-section highlight-section">
          <div className="section-header">
            <div className="section-icon">🤖</div>
            <h2>How AI Helps</h2>
          </div>
          <div className="section-content">
            <p className="ai-description">
              AI image analysis can identify invasive plants from photos and alert 
              authorities faster. By using machine learning algorithms trained on 
              thousands of plant images, AI can quickly distinguish between invasive 
              and native species, enabling rapid response and containment.
            </p>
            <div className="ai-benefits">
              <div className="ai-benefit">
                <span className="benefit-icon">⚡</span>
                <span>Instant Identification</span>
              </div>
              <div className="ai-benefit">
                <span className="benefit-icon">🌐</span>
                <span>Widespread Coverage</span>
              </div>
              <div className="ai-benefit">
                <span className="benefit-icon">📊</span>
                <span>Data Collection</span>
              </div>
            </div>
          </div>
        </section>

        <section className="awareness-section">
          <div className="section-header">
            <div className="section-icon">📰</div>
            <h2>Latest Biodiversity News from India</h2>
          </div>
          <div className="section-content">
            {loading && (
              <div className="news-loading">
                <div className="loading-spinner"></div>
                <p>Loading latest biodiversity news...</p>
              </div>
            )}
            
            {error && (
              <div className="news-error">
                <p>{error}</p>
              </div>
            )}
            
            {!loading && !error && newsArticles.length === 0 && (
              <div className="news-empty">
                <p>No news articles available at the moment.</p>
              </div>
            )}
            
            {!loading && !error && newsArticles.length > 0 && (
              <div className="news-grid">
                {newsArticles.map((article, index) => {
                  const title = article.title || article.name || 'Untitled Article';
                  const content = article.description || article.content || article.summary || '';
                  const region = article.region || article.location || article.place || inferRegion(title, content);
                  const impact = article.impact || generateImpactStatement(title, content);
                  const summary = extractSummary(content);
                  const articleUrl = article.url || article.link || `https://indiabiodiversity.org/news/${article.id || index}`;
                  
                  return (
                    <div key={article.id || index} className="news-card">
                      <div className="news-card-header">
                        <h3 className="news-title">{title}</h3>
                        <span className="news-region">📍 {region}</span>
                      </div>
                      
                      <div className="news-body">
                        <p className="news-summary">{summary}</p>
                        
                        <div className="news-impact">
                          <strong>Impact:</strong> {impact}
                        </div>
                      </div>
                      
                      <div className="news-card-footer">
                        <a 
                          href={articleUrl} 
                          target="_blank" 
                          rel="noopener noreferrer"
                          className="news-read-more"
                        >
                          Read More →
                        </a>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>

        {/* Placeholder for backend-served Biodiversity News script to render into */}
        <div id="news-section" style={{ marginTop: 18 }}></div>

        <div className="awareness-footer-quote">
          <p>"Protect biodiversity — one leaf at a time 🌍"</p>
        </div>
      </div>
    </div>
  );
};

export default Awareness;

