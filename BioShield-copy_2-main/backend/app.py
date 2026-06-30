import os
import json
from datetime import datetime

import numpy as np
from flask import Flask, request, jsonify
from flask_cors import CORS
from werkzeug.utils import secure_filename
from PIL import Image
import tensorflow as tf
from tensorflow.keras.applications.efficientnet import preprocess_input

app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Ensure reports directory exists
REPORTS_DIR = os.path.join(os.path.dirname(__file__), 'reports')
os.makedirs(REPORTS_DIR, exist_ok=True)
REPORTS_FILE = os.path.join(REPORTS_DIR, 'reports.json')
if not os.path.exists(REPORTS_FILE):
    try:
        with open(REPORTS_FILE, 'w', encoding='utf-8') as _f:
            json.dump([], _f, ensure_ascii=False)
    except Exception:
        print('Failed to create reports file', Exception)

# Configuration
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}
MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB
IMG_SIZE = (224, 224)

# Ensure uploads directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load invasive plants data
INVASIVE_PLANTS_PATH = "invasive_plants.json"
try:
    with open(INVASIVE_PLANTS_PATH, "r", encoding="utf-8") as f:
        INVASIVE_PLANTS = json.load(f)
except FileNotFoundError:
    INVASIVE_PLANTS = {}
    print(f"Warning: {INVASIVE_PLANTS_PATH} not found. Species info will be limited.")

# Load class names
CLASSES_PATH = os.path.join("model", "classes.txt")
try:
    with open(CLASSES_PATH, "r", encoding="utf-8") as f:
        CLASS_NAMES = [line.strip() for line in f.readlines() if line.strip()]
except FileNotFoundError:
    CLASS_NAMES = []
    print(f"Error: {CLASSES_PATH} not found. Predictions will be unavailable.")

# Load TensorFlow model once at startup
MODEL_PATH = os.path.join("model", "invasives_final_model2.keras")
try:
    MODEL = tf.keras.models.load_model(MODEL_PATH)
    print(f"Model loaded successfully from {MODEL_PATH}")
except Exception as e:
    MODEL = None
    print(f"Failed to load model: {e}")

def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def is_invasive_species(species_name):
    """Check if species is invasive based on invasive_plants.json"""
    # Try exact match first
    if species_name in INVASIVE_PLANTS:
        return True
    
    # Try matching with underscores replaced by spaces
    species_name_spaces = species_name.replace('_', ' ')
    if species_name_spaces in INVASIVE_PLANTS:
        return True
    
    # Check if any key contains the species name
    for key in INVASIVE_PLANTS.keys():
        if species_name in key or species_name_spaces in key:
            return True
    
    return False

def get_species_info(species_name):
    """Get detailed information about a species"""
    # Try exact match
    if species_name in INVASIVE_PLANTS:
        return INVASIVE_PLANTS[species_name]
    
    # Try with spaces
    species_name_spaces = species_name.replace('_', ' ')
    if species_name_spaces in INVASIVE_PLANTS:
        return INVASIVE_PLANTS[species_name_spaces]
    
    # Try partial match
    for key, value in INVASIVE_PLANTS.items():
        if species_name in key or species_name_spaces in key:
            return value
    
    return None

def validate_request(file):
    if MODEL is None or not CLASS_NAMES:
        return False, "Model or class labels not ready"

    if file.filename == "":
        return False, "No file selected"

    if not allowed_file(file.filename):
        return False, f"File type not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"

    content_length = request.content_length or 0
    if content_length > MAX_FILE_SIZE:
        return False, "File too large. Maximum size is 16MB"

    return True, None

def preprocess_image(file_storage):
    file_storage.stream.seek(0)
    image = Image.open(file_storage).convert("RGB")
    image = image.resize(IMG_SIZE)
    image_array = np.array(image, dtype=np.float32)
    image_array = np.expand_dims(image_array, axis=0)
    image_array = preprocess_input(image_array)
    return image_array

def run_inference(image_array):
    predictions = MODEL.predict(image_array, verbose=0)
    predictions = predictions[0]
    class_index = int(np.argmax(predictions))
    confidence = float(predictions[class_index])
    top_indices = predictions.argsort()[-3:][::-1]
    debug_top = [
        {
            "species": CLASS_NAMES[idx] if idx < len(CLASS_NAMES) else f"class_{idx}",
            "confidence": float(predictions[idx]),
        }
        for idx in top_indices
    ]
    print(f"Top predictions: {debug_top}")
    species = CLASS_NAMES[class_index] if class_index < len(CLASS_NAMES) else "Unknown"
    return species, confidence

def generate_recommendation(species, confidence, is_invasive):
    if not is_invasive:
        return "This plant is not identified as invasive. No immediate action required."

    if confidence < 0.5:
        return "Low confidence result. Please verify with an expert before taking action."

    species_info = get_species_info(species)
    removal_methods = species_info.get("removal_methods") if species_info else None

    if removal_methods:
        joined_methods = "; ".join(removal_methods)
        return f"Invasive species detected. Recommended actions: {joined_methods}"

    if confidence < 0.75:
        return f"Potential invasive species detected ({species}). Consult local authorities for confirmation."

    return f"High confidence invasive species detected ({species}). Report to authorities and follow local eradication guidelines."

def analyze_image(file):
    is_valid, error_message = validate_request(file)
    if not is_valid:
        return jsonify({"error": error_message}), 400

    try:
        # Preprocess and run inference
        image_array = preprocess_image(file)
        species, confidence = run_inference(image_array)

        THRESHOLD = 0.90
        if confidence < THRESHOLD:
            # Save the uploaded file for auditing
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            original_filename = secure_filename(file.filename)
            name, ext = os.path.splitext(original_filename)
            filename = f"{timestamp}_{name}{ext}"
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.stream.seek(0)
            file.save(filepath)

            return jsonify({
                "species": "Unknown / Not Invasive",
                "confidence": round(confidence, 4),
                "is_invasive": False,
                "status": "Not Invasive",
                "recommendation": "This plant does not match any invasive species in the BioShield database."
            }), 200

        is_invasive = is_invasive_species(species)
        status = "Invasive" if is_invasive else "Not Invasive"
        recommendation = generate_recommendation(species, confidence, is_invasive)
        species_info = get_species_info(species)

        # Save uploaded image for audit/logging
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        original_filename = secure_filename(file.filename)
        name, ext = os.path.splitext(original_filename)
        filename = f"{timestamp}_{name}{ext}"
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.stream.seek(0)
        file.save(filepath)

        response = {
            "species": species,
            "is_invasive": is_invasive,
            "status": status,
            "recommendation": recommendation,
        }

        # Include full plant information in "info" field
        if species_info:
            response["info"] = species_info

        return jsonify(response), 200
    except Exception as e:
        print(f"Analysis error: {e}")
        return jsonify({"error": f"Analysis failed: {e}"}), 500

@app.route("/", methods=["GET"])
def home():
    return jsonify(
        {
            "message": "BioShield Backend is Running Successfully",
            "status": "ok",
            "endpoints": {
                "/analyze": "POST - Upload image for prediction",
                "/species-info/<species>": "GET - Detailed species info",
            },
        }
    )

@app.route("/analyze", methods=["POST"])
def analyze():
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400
    file = request.files["image"]
    return analyze_image(file)

@app.route("/upload", methods=["POST"])
def upload():
    """Deprecated alias for /analyze to preserve backward compatibility."""
    if "image" not in request.files:
        return jsonify({"error": "No image file provided"}), 400
    file = request.files["image"]
    return analyze_image(file)

@app.route("/species-info/<species_name>", methods=["GET"])
def get_species_info_endpoint(species_name):
    """Get detailed information about a species"""
    species_name_decoded = species_name.replace('_', ' ')
    info = get_species_info(species_name)
    
    if info:
        return jsonify(info), 200
    else:
        return jsonify({
            "error": f"Information not found for species: {species_name_decoded}"
        }), 404

@app.route("/api/ibp-news", methods=["GET"])
def get_ibp_news():
    import re
    import requests

    IBP_URL = "https://indiabiodiversity.org/api/news/list"

    def clean_text(text):
        if not isinstance(text, str):
            return ""
        # Remove basic HTML tags if present
        text = re.sub(r"<[^>]*>", "", text)
        return text.strip()

    def get_first(item, keys, default=""):
        for k in keys:
            if isinstance(item, dict) and k in item and item[k]:
                return item[k]
        return default

    try:
        headers = {
            "User-Agent": "BioShieldInvasivePlants/1.0 (+https://example.com)",
            "Accept": "application/json",
        }
        resp = requests.get(IBP_URL, headers=headers, timeout=10)

        if resp.status_code != 200:
            print(f"[IBP] Non-200 status from IBP: {resp.status_code}")
            # Return empty list rather than a 500 so frontend can continue with fallbacks
            return jsonify({"news": []}), 200

        try:
            raw_data = resp.json()
        except Exception as e:
            print(f"[IBP] Failed to parse JSON from IBP: {e}")
            # Return empty list to allow frontend fallbacks instead of erroring
            return jsonify({"news": []}), 200

        items = []
        # IBP may wrap list in different keys; handle flexibly
        if isinstance(raw_data, list):
            items = raw_data
        elif isinstance(raw_data, dict):
            for key in ["news", "newsList", "list", "results", "data", "content"]:
                if isinstance(raw_data.get(key), list):
                    items = raw_data[key]
                    break

        if not isinstance(items, list):
            print("[IBP] No list of news items found in IBP response.")
            items = []

        cleaned = []
        for idx, item in enumerate(items[:10]):
            if not isinstance(item, dict):
                continue

            title = clean_text(
                get_first(item, ["title", "name", "headline"], "Untitled Article")
            )
            url = get_first(item, ["url", "link", "sourceUrl", "pageUrl"], "")
            description = clean_text(
                get_first(item, ["description", "summary", "content", "body"], "")
            )
            author = clean_text(
                get_first(item, ["author", "createdBy", "user", "userName"], "Unknown")
            )
            date = clean_text(
                get_first(
                    item,
                    ["date", "createdOn", "created_at", "createdAt", "publishDate"],
                    "",
                )
            )

            cleaned.append(
                {
                    "title": title,
                    "url": url,
                    "description": description,
                    "author": author,
                    "date": date,
                }
            )

        return jsonify({"news": cleaned}), 200

    except Exception as e:
        print(f"[IBP] Unexpected error while fetching news: {e}")
        return (
            jsonify(
                {
                    "error": "Unable to load news from India Biodiversity Portal.",
                    "details": str(e),
                }
            ),
            500,
        )


# ------------------------- Biodiversity News API (Awareness) -------------------------
import time
import traceback

def _ensure_news_cache():
    cache_dir = os.path.join(os.path.dirname(__file__), "cache")
    os.makedirs(cache_dir, exist_ok=True)
    cache_path = os.path.join(cache_dir, "news_cache.json")
    if not os.path.exists(cache_path):
        try:
            with open(cache_path, "w", encoding="utf-8") as f:
                json.dump({"timestamp": 0, "data": []}, f, ensure_ascii=False)
        except Exception:
            print("Failed to create news cache file:", traceback.format_exc())
    return cache_path


def _read_news_cache():
    try:
        cache_path = _ensure_news_cache()
        mtime = os.path.getmtime(cache_path)
        # If cache file modified within 24 hours, return cached data
        if time.time() - mtime < 24 * 60 * 60:
            with open(cache_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            data = payload.get("data", [])
            # If cache exists but contains no items, treat it as stale so we attempt a fresh fetch
            if isinstance(data, list) and len(data) == 0:
                return None
            return data
    except Exception:
        print("News cache read error:", traceback.format_exc())
    return None


def _write_news_cache(data):
    try:
        cache_path = _ensure_news_cache()
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump({"timestamp": int(time.time()), "data": data}, f, ensure_ascii=False)
    except Exception:
        print("News cache write error:", traceback.format_exc())


def _normalize_article(title, url, source, date=None, summary=""):
    return {
        "title": title or "Untitled",
        "url": url or "",
        "source": source or "",
        "date": date or "",
        "summary": summary or "",
    }


def _fetch_from_newsapi(api_key, page_size=20):
    try:
        import requests as _requests

        url = "https://newsapi.org/v2/top-headlines"
        q = "biodiversity OR environment OR ecology OR conservation OR wildlife"
        params = {
            "q": q,
            "language": "en",
            "pageSize": page_size,
            "country": "in",
        }
        headers = {"Authorization": api_key}
        resp = _requests.get(url, params=params, headers=headers, timeout=10)
        if resp.status_code != 200:
            return None
        data = resp.json()
        articles = []
        for a in data.get("articles", []):
            title = a.get("title")
            link = a.get("url")
            source = (a.get("source") or {}).get("name", "NewsAPI")
            date = a.get("publishedAt")
            summary = a.get("description") or a.get("content") or ""
            articles.append(_normalize_article(title, link, source, date, summary))
        return articles
    except Exception:
        print("NewsAPI fetch error:", traceback.format_exc())
        return None


def _scrape_listing_for_links(listing_url, domain_filter=None, max_links=12):
    try:
        import requests as _requests
        from bs4 import BeautifulSoup as _BS

        resp = _requests.get(listing_url, timeout=10, headers={"User-Agent": "BioShieldBot/1.0"})
        if resp.status_code != 200:
            return []
        soup = _BS(resp.text, "html.parser")
        links = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if href.startswith("/"):
                href = _requests.compat.urljoin(listing_url, href)
            if domain_filter and domain_filter not in href:
                continue
            if href and href not in links and href.startswith("http"):
                links.append(href)
            if len(links) >= max_links:
                break
        return links
    except Exception:
        print("Listing scrape error:", traceback.format_exc())
        return []


def _fetch_article_metadata(url):
    try:
        import requests as _requests
        from bs4 import BeautifulSoup as _BS

        resp = _requests.get(url, timeout=10, headers={"User-Agent": "BioShieldBot/1.0"})
        if resp.status_code != 200:
            return None
        soup = _BS(resp.text, "html.parser")
        title = ""
        summary = ""
        date = ""
        og_title = soup.find("meta", property="og:title")
        if og_title and og_title.get("content"):
            title = og_title["content"].strip()
        if not title and soup.title:
            title = soup.title.string.strip()
        og_desc = soup.find("meta", property="og:description") or soup.find("meta", attrs={"name": "description"})
        if og_desc and og_desc.get("content"):
            summary = og_desc["content"].strip()
        if not summary:
            p = soup.find("p")
            if p and p.get_text(strip=True):
                summary = p.get_text(strip=True)
        pub = soup.find("meta", property="article:published_time") or soup.find("time")
        if pub:
            date = pub.get("content") or pub.get_text(strip=True) or ""
        return {"title": title, "summary": summary, "date": date}
    except Exception:
        print("Article fetch error:", traceback.format_exc())
        return None


def _scrape_fallback():
    collected = []
    seen = set()
    listing_sites = [
        ("DownToEarth", "https://www.downtoearth.org.in/news/environment", "downtoearth.org.in"),
        ("TheHindu", "https://www.thehindu.com/sci-tech/energy-and-environment/", "thehindu.com"),
        ("MongabayIndia", "https://india.mongabay.com/", "india.mongabay.com"),
    ]
    for source_name, listing_url, domain in listing_sites:
        try:
            links = _scrape_listing_for_links(listing_url, domain_filter=domain, max_links=8)
            for link in links:
                if link in seen:
                    continue
                seen.add(link)
                meta = _fetch_article_metadata(link)
                if not meta:
                    continue
                article = _normalize_article(meta.get("title"), link, source_name, meta.get("date"), meta.get("summary"))
                collected.append(article)
                if len(collected) >= 20:
                    break
        except Exception:
            print("Fallback site error:", traceback.format_exc())
        if len(collected) >= 20:
            break
    return collected


@app.route("/api/biodiversity-news", methods=["GET"])
def get_biodiversity_news():
    """
    Returns latest biodiversity/environment news (India).
    Priority:
      1) NewsAPI.org (if NEWSAPI_KEY env var set)
      2) Fallback web-scraping of selected Indian sites
    Caches results in backend/cache/news_cache.json for 24 hours.
    """
    try:
        cached = _read_news_cache()
        if cached is not None:
            return jsonify({"news": cached}), 200

        api_key = os.environ.get("NEWSAPI_KEY", "").strip()
        articles = None
        if api_key:
            articles = _fetch_from_newsapi(api_key)
        if not articles:
            articles = _scrape_fallback()

        if not isinstance(articles, list):
            articles = []
        articles = articles[:20]

        for a in articles:
            if a.get("summary") and len(a["summary"]) > 220:
                a["summary"] = a["summary"][:217].rstrip() + "..."

        _write_news_cache(articles)
        return jsonify({"news": articles}), 200
    except Exception:
        print("Unexpected error in /api/biodiversity-news:", traceback.format_exc())
        return jsonify({"error": "Unable to fetch biodiversity news at this time."}), 500


@app.route('/api/report', methods=['POST'])
def submit_report():
    """Accepts report form submissions and stores them in reports/reports.json.
    Accepts multipart/form-data with optional 'image' file and fields: name, location, description.
    Returns the stored report JSON on success.
    """
    try:
        name = request.form.get('name', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()

        if not name or not location or not description:
            return jsonify({'error': 'Missing required fields'}), 400

        image_filename = None
        if 'image' in request.files:
            img = request.files['image']
            if img and img.filename:
                safe_name = secure_filename(img.filename)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                image_filename = f"report_{timestamp}_{safe_name}"
                save_path = os.path.join(UPLOAD_FOLDER, image_filename)
                try:
                    img.save(save_path)
                except Exception as e:
                    print('Failed to save report image:', e)
                    image_filename = None

        report_entry = {
            'id': int(time.time() * 1000),
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            'name': name,
            'location': location,
            'description': description,
            'image': image_filename,
        }

        # Append to reports file
        try:
            # read-modify-write
            with open(REPORTS_FILE, 'r', encoding='utf-8') as rf:
                existing = json.load(rf)
                if not isinstance(existing, list):
                    existing = []
        except Exception:
            existing = []

        existing.append(report_entry)
        try:
            with open(REPORTS_FILE, 'w', encoding='utf-8') as wf:
                json.dump(existing, wf, ensure_ascii=False, indent=2)
        except Exception as e:
            print('Failed to write report file:', e)
            return jsonify({'error': 'Failed to save report'}), 500

        return jsonify({'status': 'ok', 'report': report_entry}), 200
    except Exception as e:
        print('Unexpected error in /api/report:', e)
        return jsonify({'error': 'Unexpected server error'}), 500


if __name__ == "__main__":
    # Run on all interfaces, port 5000
    app.run(host='0.0.0.0', port=5000, debug=True)
