// Fetch /api/biodiversity-news and render simple cards into #news-section
(function () {
  const targetId = "news-section";
  const container = document.getElementById(targetId);
  if (!container) return;

  container.innerHTML = "<div style=\"color:#2e7d32;margin-bottom:8px\">Loading latest biodiversity news...</div>";

  function createCard(item) {
    const card = document.createElement('div');
    card.className = 'bs-news-card';
    card.style.border = '1px solid #e6e6e6';
    card.style.borderRadius = '8px';
    card.style.padding = '12px';
    card.style.marginBottom = '12px';
    card.style.background = '#fff';
    card.style.boxShadow = '0 4px 10px rgba(0,0,0,0.04)';

    const title = document.createElement('a');
    title.href = item.url || '#';
    title.target = '_blank';
    title.rel = 'noopener noreferrer';
    title.textContent = item.title || 'Untitled';
    title.style.display = 'block';
    title.style.fontWeight = '700';
    title.style.color = '#1b5e20';
    title.style.marginBottom = '6px';
    title.style.textDecoration = 'none';

    const meta = document.createElement('div');
    meta.style.fontSize = '0.85rem';
    meta.style.color = '#555';
    meta.style.marginBottom = '8px';
    meta.textContent = `${item.source || 'Unknown'} · ${item.date || ''}`;

    const summary = document.createElement('p');
    summary.style.margin = 0;
    summary.style.color = '#333';
    summary.style.lineHeight = '1.4';
    summary.style.maxHeight = '3.0em';
    summary.style.overflow = 'hidden';
    summary.style.textOverflow = 'ellipsis';
    summary.textContent = item.summary || '';

    card.appendChild(title);
    card.appendChild(meta);
    card.appendChild(summary);
    return card;
  }

  // Fetch news and handle non-JSON responses gracefully to avoid runtime JSON parsing errors
  (function fetchNews() {
    fetch('/api/biodiversity-news')
      .then(function (resp) {
        if (!resp.ok) throw new Error('Failed to load');
        const ct = resp.headers.get('content-type') || '';
        if (ct.includes('application/json') || ct.includes('application/')) {
          return resp.json();
        }
        // If server returned HTML (e.g., dev server), read as text and try to parse JSON safely
        return resp.text().then(function (text) {
          try {
            return JSON.parse(text);
          } catch (e) {
            throw new Error('Non-JSON response received');
          }
        });
      })
      .then(function (payload) {
        container.innerHTML = '';
        const news = (payload && payload.news) || [];
        if (!news || news.length === 0) {
          container.textContent = 'No news available at the moment.';
          container.style.color = '#666';
          return;
        }
        const grid = document.createElement('div');
        grid.style.display = 'grid';
        grid.style.gridTemplateColumns = 'repeat(auto-fit, minmax(260px, 1fr))';
        grid.style.gap = '12px';

        news.forEach(function (n) {
          grid.appendChild(createCard(n));
        });

        container.appendChild(grid);
      })
      .catch(function (err) {
        container.innerHTML = '';
        const errEl = document.createElement('div');
        errEl.textContent = 'Unable to load news.';
        errEl.style.color = '#d32f2f';
        container.appendChild(errEl);
        console.error('News fetch error:', err);
      });
  })();
})();
