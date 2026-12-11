import asyncio
import os
import pickle
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional, Tuple

import httpx
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pathlib import Path
from dotenv import load_dotenv
# =========================================================
# CONFIGURATION
# =========================================================

from pathlib import Path
from dotenv import load_dotenv
import os

BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from Backend/.env
load_dotenv(BASE_DIR / ".env")

# Model paths
MODEL_DIR = BASE_DIR / "models"

DF_PATH = MODEL_DIR / "df.pkl"
INDICES_PATH = MODEL_DIR / "indices.pkl"
TFIDF_MATRIX_PATH = MODEL_DIR / "tfidf_matrix.pkl"

# TMDB credentials
TMDB_API_KEY = os.getenv("TMDB_API_KEY", "").strip()
TMDB_ACCESS_TOKEN = os.getenv("TMDB_ACCESS_TOKEN", "").strip()

TMDB_BASE = "https://api.themoviedb.org/3"
TMDB_IMG_500 = "https://image.tmdb.org/t/p/w500"


# For production, set FRONTEND_ORIGINS to comma-separated trusted origins.
# Example: https://your-site.example,https://www.your-site.example
_origins = os.getenv("FRONTEND_ORIGINS", "*").strip()
ALLOWED_ORIGINS = ["*"] if _origins == "*" else [x.strip() for x in _origins.split(",") if x.strip()]

# =========================================================
# GLOBAL STATE
# =========================================================

df: Optional[pd.DataFrame] = None
indices_obj: Any = None
tfidf_matrix: Any = None
TITLE_TO_IDX: Optional[Dict[str, int]] = None
http_client: Optional[httpx.AsyncClient] = None
tmdb_semaphore = asyncio.Semaphore(5)

# =========================================================
# RESPONSE MODELS
# =========================================================

class TMDBMovieCard(BaseModel):
    tmdb_id: int
    title: str
    poster_url: Optional[str] = None
    release_date: Optional[str] = None
    vote_average: Optional[float] = None


class TMDBMovieDetails(BaseModel):
    tmdb_id: int
    title: str
    overview: Optional[str] = None
    release_date: Optional[str] = None
    poster_url: Optional[str] = None
    backdrop_url: Optional[str] = None
    genres: List[Dict[str, Any]] = Field(default_factory=list)


class TFIDFRecItem(BaseModel):
    title: str
    score: float
    tmdb: Optional[TMDBMovieCard] = None


class SearchBundleResponse(BaseModel):
    query: str
    movie_details: TMDBMovieDetails
    tfidf_recommendations: List[TFIDFRecItem]
    genre_recommendations: List[TMDBMovieCard]

# =========================================================
# APP LIFESPAN
# =========================================================

def load_local_data() -> None:
    global df, indices_obj, tfidf_matrix, TITLE_TO_IDX

    required = [DF_PATH, INDICES_PATH, TFIDF_MATRIX_PATH]
    missing = [path for path in required if not os.path.isfile(path)]
    if missing:
        names = ", ".join(os.path.basename(path) for path in missing)
        raise FileNotFoundError(f"Required model file(s) missing beside main.py: {names}")

    try:
        with open(DF_PATH, "rb") as file:
            loaded_df = pickle.load(file)
        with open(INDICES_PATH, "rb") as file:
            loaded_indices = pickle.load(file)
        with open(TFIDF_MATRIX_PATH, "rb") as file:
            loaded_matrix = pickle.load(file)

        if not isinstance(loaded_df, pd.DataFrame):
            raise TypeError("df.pkl must contain a pandas DataFrame.")
        if "title" not in loaded_df.columns:
            raise ValueError("df.pkl must contain a 'title' column.")
        if not hasattr(loaded_matrix, "shape") or len(loaded_matrix.shape) != 2:
            raise ValueError("tfidf_matrix.pkl must contain a 2D matrix.")
        if loaded_matrix.shape[0] != len(loaded_df):
            raise ValueError("TF-IDF matrix rows must match dataframe rows.")
        if not hasattr(loaded_indices, "items"):
            raise ValueError("indices.pkl must contain a dictionary or pandas Series.")

        title_map: Dict[str, int] = {}
        for title, index in loaded_indices.items():
            normalized = str(title).strip().lower()
            index = int(index)
            if normalized and 0 <= index < len(loaded_df):
                title_map[normalized] = index
        if not title_map:
            raise ValueError("No valid title-to-index entries were found in indices.pkl.")

        df = loaded_df
        indices_obj = loaded_indices
        tfidf_matrix = loaded_matrix
        TITLE_TO_IDX = title_map
        print(f"CineMatch data loaded: {len(df)} movies.")
    except Exception as exc:
        raise RuntimeError(f"Could not load local recommendation data: {exc}") from exc


@asynccontextmanager
async def lifespan(app: FastAPI):
    global http_client
    if not TMDB_API_KEY and not TMDB_ACCESS_TOKEN:
        raise RuntimeError(
            "TMDB credentials missing. Set TMDB_API_KEY (v3 key) or "
            "TMDB_ACCESS_TOKEN (v4 read access token) in your .env file."
        )
    http_client = httpx.AsyncClient(
        timeout=httpx.Timeout(25.0, connect=10.0),
        limits=httpx.Limits(
            max_connections=20,
            max_keepalive_connections=10
        ),
        headers={"Accept": "application/json"},
        trust_env=False
    )

    load_local_data()
    try:
        yield
    finally:
        await http_client.aclose()
        http_client = None


app = FastAPI(title="CineMatch Movie Recommender API", version="2.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["*"],
)

# =========================================================
# HELPERS
# =========================================================

def norm_title(title: str) -> str:
    return str(title).strip().lower()


def make_img_url(path: Optional[str]) -> Optional[str]:
    return f"{TMDB_IMG_500}{path}" if path else None


async def tmdb_get(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    if http_client is None:
        raise HTTPException(status_code=503, detail="TMDB client is not ready. Restart the API.")

    query_params = dict(params or {})
    headers: Dict[str, str] = {}
    if TMDB_ACCESS_TOKEN:
        headers["Authorization"] = f"Bearer {TMDB_ACCESS_TOKEN}"
    else:
        query_params["api_key"] = TMDB_API_KEY

    try:
        async with tmdb_semaphore:
            response = await http_client.get(
                f"{TMDB_BASE}{path}",
                params=query_params,
                headers=headers,
            )
        if response.status_code == 401:
            raise HTTPException(
                status_code=502,
                detail=(
                    "TMDB rejected the credentials (401). Check that your "
                    ".env contains a valid TMDB v3 API key or v4 Read Access Token."
                ),
            )
        if response.status_code == 429:
            raise HTTPException(status_code=502, detail="TMDB rate limit reached. Please try again shortly.")
        response.raise_for_status()
        return response.json()
    except HTTPException:
        raise
    except httpx.HTTPStatusError as exc:
        detail = exc.response.text[:500] if exc.response is not None else str(exc)
        raise HTTPException(status_code=502, detail=f"TMDB API error: {detail}") from exc
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail=f"Could not connect to TMDB: {type(exc).__name__}") from exc


async def tmdb_cards_from_results(results: List[Dict[str, Any]], limit: int = 20) -> List[TMDBMovieCard]:
    cards: List[TMDBMovieCard] = []
    for movie in (results or [])[:limit]:
        if not movie.get("id"):
            continue
        cards.append(TMDBMovieCard(
            tmdb_id=int(movie["id"]),
            title=movie.get("title") or movie.get("name") or "Unknown",
            poster_url=make_img_url(movie.get("poster_path")),
            release_date=movie.get("release_date") or movie.get("first_air_date"),
            vote_average=movie.get("vote_average"),
        ))
    return cards


async def tmdb_search_movies(query: str, page: int = 1) -> Dict[str, Any]:
    return await tmdb_get("/search/movie", {
        "query": query,
        "include_adult": "false",
        "language": "en-US",
        "page": page,
    })


async def tmdb_search_first(query: str) -> Optional[Dict[str, Any]]:
    data = await tmdb_search_movies(query=query, page=1)
    results = data.get("results") or []
    return results[0] if results else None


async def tmdb_movie_details(tmdb_id: int) -> TMDBMovieDetails:
    data = await tmdb_get(f"/movie/{tmdb_id}", {"language": "en-US"})
    return TMDBMovieDetails(
        tmdb_id=int(data["id"]),
        title=data.get("title") or "Unknown",
        overview=data.get("overview"),
        release_date=data.get("release_date"),
        poster_url=make_img_url(data.get("poster_path")),
        backdrop_url=make_img_url(data.get("backdrop_path")),
        genres=data.get("genres") or [],
    )


def build_title_map(indices: Any) -> Dict[str, int]:
    if not hasattr(indices, "items"):
        raise ValueError("indices.pkl must contain a dictionary or pandas Series.")
    mapping: Dict[str, int] = {}
    for title, index in indices.items():
        try:
            mapping[norm_title(title)] = int(index)
        except (TypeError, ValueError):
            continue
    return mapping


def local_index_for_title(title: str) -> int:
    if TITLE_TO_IDX is None:
        raise HTTPException(status_code=503, detail="Recommendation model is not loaded.")
    index = TITLE_TO_IDX.get(norm_title(title))
    if index is None:
        raise HTTPException(
            status_code=404,
            detail=f"'{title}' was not found in the local recommendation dataset. Try a title from the dataset.",
        )
    return index


def tfidf_recommend_title(query_title: str, top_n: int = 10) -> List[Tuple[str, float]]:
    if df is None or tfidf_matrix is None:
        raise HTTPException(status_code=503, detail="Recommendation model is not loaded.")

    index = local_index_for_title(query_title)
    if index < 0 or index >= len(df) or index >= tfidf_matrix.shape[0]:
        raise HTTPException(status_code=500, detail="The local movie index is inconsistent with the TF-IDF matrix.")

    similarities = tfidf_matrix[index].dot(tfidf_matrix.T)
    if hasattr(similarities, "toarray"):
        similarities = similarities.toarray()
    similarities = np.asarray(similarities).ravel()
    ordered = np.argsort(-similarities)
    ordered = ordered[ordered != index][:top_n]

    recommendations: List[Tuple[str, float]] = []
    for item_index in ordered:
        if 0 <= int(item_index) < len(df):
            recommendations.append((str(df.iloc[int(item_index)]["title"]), float(similarities[item_index])))
    return recommendations


async def attach_tmdb_card_by_title(title: str) -> Optional[TMDBMovieCard]:
    try:
        movie = await tmdb_search_first(title)
        if not movie or not movie.get("id"):
            return None
        return TMDBMovieCard(
            tmdb_id=int(movie["id"]),
            title=movie.get("title") or movie.get("name") or title,
            poster_url=make_img_url(movie.get("poster_path")),
            release_date=movie.get("release_date") or movie.get("first_air_date"),
            vote_average=movie.get("vote_average"),
        )
    except HTTPException as exc:
        # Keep the recommendation list usable if one title cannot be resolved.
        print(f"TMDB lookup skipped for {title!r}: {exc.detail}")
        return None


async def build_tfidf_items(recommendations: List[Tuple[str, float]]) -> List[TFIDFRecItem]:
    # Semaphore in tmdb_get bounds the concurrent requests.
    cards = await asyncio.gather(*(attach_tmdb_card_by_title(title) for title, _ in recommendations))
    return [
        TFIDFRecItem(title=title, score=score, tmdb=card)
        for (title, score), card in zip(recommendations, cards)
    ]


async def get_genre_recommendations(tmdb_id: int, limit: int) -> List[TMDBMovieCard]:
    details = await tmdb_movie_details(tmdb_id)
    genre_ids = [genre["id"] for genre in details.genres if "id" in genre]
    if not genre_ids:
        return []
    data = await tmdb_get("/discover/movie", {
        "with_genres": ",".join(map(str, genre_ids)),
        "sort_by": "popularity.desc",
        "language": "en-US",
        "page": 1,
    })
    return await tmdb_cards_from_results(data.get("results", []), limit=limit)

# =========================================================
# ROUTES
# =========================================================

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "message": "CineMatch API is running.",
        "model_loaded": df is not None and tfidf_matrix is not None,
    }


@app.get("/home", response_model=List[TMDBMovieCard])
async def home(
    category: str = Query("popular"),
    limit: int = Query(24, ge=1, le=50),
):
    allowed = {"popular", "top_rated", "upcoming", "now_playing"}
    if category == "trending":
        data = await tmdb_get("/trending/movie/day", {"language": "en-US"})
    elif category in allowed:
        data = await tmdb_get(f"/movie/{category}", {"language": "en-US", "page": 1})
    else:
        raise HTTPException(status_code=400, detail="Invalid category.")
    return await tmdb_cards_from_results(data.get("results", []), limit=limit)


@app.get("/tmdb/search")
async def search_movies(
    query: str = Query(..., min_length=2, max_length=120),
    page: int = Query(1, ge=1, le=10),
):
    return await tmdb_search_movies(query=query, page=page)


@app.get("/movie/id/{tmdb_id}", response_model=TMDBMovieDetails)
async def movie_details_route(tmdb_id: int):
    if tmdb_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid TMDB movie ID.")
    return await tmdb_movie_details(tmdb_id)


@app.get("/recommend/genre", response_model=List[TMDBMovieCard])
async def recommend_genre(
    tmdb_id: int = Query(..., gt=0),
    limit: int = Query(10, ge=1, le=50),
):
    return await get_genre_recommendations(tmdb_id, limit)


@app.get("/recommend/tfidf", response_model=List[TFIDFRecItem])
async def recommend_tfidf(
    title: str = Query(..., min_length=2, max_length=200),
    top_n: int = Query(10, ge=1, le=50),
):
    recommendations = tfidf_recommend_title(title, top_n=top_n)
    return await build_tfidf_items(recommendations)


@app.get("/search_bundle", response_model=SearchBundleResponse)
async def search_bundle(
    query: str = Query(..., min_length=2, max_length=120),
    top_n: int = Query(12, ge=1, le=50),
    genre_limit: int = Query(12, ge=1, le=50),
):
    selected = await tmdb_search_first(query)
    if not selected:
        raise HTTPException(status_code=404, detail=f"No TMDB movie found for '{query}'.")

    tmdb_id = int(selected["id"])
    details = await tmdb_movie_details(tmdb_id)

    try:
        local_recommendations = tfidf_recommend_title(details.title, top_n=top_n)
        tfidf_items = await build_tfidf_items(local_recommendations)
    except HTTPException as exc:
        # Search/details/genre results remain available if TMDB's title isn't in local data.
        if exc.status_code != 404:
            raise
        tfidf_items = []

    genre_items = await get_genre_recommendations(tmdb_id, genre_limit)
    return SearchBundleResponse(
        query=query,
        movie_details=details,
        tfidf_recommendations=tfidf_items,
        genre_recommendations=genre_items,
    )
