# 🎬 CineMatch – AI Movie Recommendation System

**Discover. Explore. Watch.**

CineMatch is an intelligent movie discovery and recommendation platform that helps users find movies based on their interests. It combines content-based recommendations using TF-IDF, genre-based recommendations, and live movie information from the TMDB API.

🌐 **Live Website:** [CineMatch](https://cinematch-dun-sigma.vercel.app/)

⚙️ **Backend API:** [CineMatch API](https://cinematch-api-xfxz.onrender.com/)

---

## ✨ Features

- 🔍 **Movie Search:** Search for movies using live TMDB data.
- 🎯 **TF-IDF Recommendations:** Discover movies with similar content using TF-IDF-based similarity.
- 🎭 **Genre-Based Recommendations:** Find movies based on your preferred genres.
- 🔥 **Trending Movies:** Explore popular movies.
- 🎬 **Movie Details:** View movie information and posters.
- ⚡ **Live API Integration:** Fetch movie information through the TMDB API.
- 📱 **Responsive Interface:** Clean and user-friendly movie discovery experience.

---

## 🧠 Recommendation Algorithms

### 1. TF-IDF Content-Based Recommendation

CineMatch uses TF-IDF (Term Frequency–Inverse Document Frequency) to convert movie content into numerical representations.

These representations are used to calculate similarities between movies and recommend titles with related content.

### 2. Genre-Based Recommendation

Users can discover movies based on selected genres, making it easier to find movies that match their interests.

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python, JavaScript |
| Machine Learning | Scikit-learn, TF-IDF |
| Data Processing | Pandas, NumPy |
| Backend | FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Movie Data | TMDB API |
| HTTP Client | HTTPX |
| Model Serialization | Pickle |
| Frontend Deployment | Vercel |
| Backend Deployment | Render |
| Version Control | Git & GitHub |

---

## 📂 Project Structure

```text
CineMatch/
│
├── ModelCreation/
│   └── notebooks/
│       └── ML.ipynb
│
├── Website/
│   │
│   ├── Backend/
│   │   ├── app/
│   │   │   ├── __init__.py
│   │   │   └── main.py
│   │   │
│   │   ├── models/
│   │   │   ├── df.pkl
│   │   │   ├── indices.pkl
│   │   │   ├── tfidf.pkl
│   │   │   └── tfidf_matrix.pkl
│   │   │
│   │   ├── .env.example
│   │   └── requirements.txt
│   │
│   └── Frontend/
│       ├── index.html
│       ├── CSS/
│       │   └── style.css
│       └── js/
│           └── app.js
│
├── .gitignore
├── LICENSE
└── README.md
```

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/jaiminp1616-svg/CineMatch.git
```

```bash
cd CineMatch
```

### 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Backend Dependencies

Navigate to the backend directory:

```powershell
cd Website/Backend
```

Install the required packages:

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a copy of `.env.example` and rename it to `.env` inside the `Website/Backend` directory.

Add your TMDB credentials:

```env
TMDB_API_KEY=your_tmdb_api_key
TMDB_ACCESS_TOKEN=your_tmdb_access_token
```

Get your API credentials from [TMDB API Settings](https://www.themoviedb.org/settings/api).

**Important:**
- Never upload your `.env` file to GitHub.
- Never expose your actual API credentials publicly.
- Keep your credentials in environment variables when deploying.

### 5. Run the Backend

From the `Website/Backend` directory, execute:

```bash
uvicorn app.main:app --reload
```

Backend URL:

```text
http://127.0.0.1:8000
```

API Health Check:

```text
http://127.0.0.1:8000/health
```

### 6. Run the Frontend

Open another terminal and navigate to the frontend directory:

```powershell
cd Website/Frontend
```

Start a local development server:

```bash
python -m http.server 5500
```

Open the application:

```text
http://localhost:5500
```

For local development, configure the frontend API base URL to `http://127.0.0.1:8000`.

---

## 🌐 Deployment

CineMatch is deployed using the following platforms:

| Component | Platform | URL |
|---|---|---|
| Frontend | Vercel | [Open Website](https://cinematch-dun-sigma.vercel.app/) |
| Backend | Render | [Open API](https://cinematch-api-xfxz.onrender.com/) |

### Backend Health Check

Check whether the backend is running:

[https://cinematch-api-xfxz.onrender.com/health](https://cinematch-api-xfxz.onrender.com/health)

---

## 🔑 API Integration

CineMatch uses the TMDB API to retrieve movie information, posters, and other movie details.

- TMDB Website: https://www.themoviedb.org/
- TMDB API Documentation: https://developer.themoviedb.org/docs

This product uses the TMDB API but is not endorsed or certified by TMDB.

---

## 🚀 Future Improvements

- Improve recommendation quality.
- Add personalized movie recommendations.
- Introduce user accounts and watchlists.
- Add advanced movie filtering and sorting.
- Explore additional machine learning techniques.
- Improve recommendation performance.

---

## 📜 License

This project is licensed under the MIT License.

See the [LICENSE](LICENSE) file for details.

---

## 👨‍💻 Author

**Jaimin Patel**

Computer Science & Engineering Student | Aspiring Data Analyst & ML Engineer

- **GitHub:** [jaiminp1616-svg](https://github.com/jaiminp1616-svg)
- **Kaggle:** [pateljaimin1616](https://www.kaggle.com/pateljaimin1616)
- **Portfolio:** [Personal Portfolio](https://jaiminp1616-svg.github.io/jaimin-portfolio/)

---

⭐ If you find CineMatch interesting, consider giving this repository a star!

**CineMatch – Discover your next favourite movie.**