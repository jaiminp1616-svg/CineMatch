// ========================================
// CINEMATCH - FRONTEND APPLICATION
// ========================================

// Local development default. For a deployed frontend, set
// window.CINEMATCH_API_BASE to your deployed FastAPI URL before app.js loads.
const API_BASE = (window.CINEMATCH_API_BASE || "http://127.0.0.1:8000").replace(/\/+$/, "");
const POSTER_FALLBACK = "https://placehold.co/300x450/191c27/ffffff?text=No+Poster";

const $ = (id) => document.getElementById(id);

const movieContainer = $("movieContainer");
const searchResults = $("searchResults");
const searchInput = $("movieSearch");
const searchButton = $("searchButton");
const genreInput = $("genreInput");
const genreButton = $("genreButton");
const genreResults = $("genreResults");
const similarInput = $("similarMovieInput");
const similarButton = $("similarButton");
const similarResults = $("similarResults");
const movieModal = $("movieModal");

async function apiRequest(endpoint) {
    let response;
    try {
        response = await fetch(`${API_BASE}${endpoint}`, {
            headers: { "Accept": "application/json" }
        });
    } catch (error) {
        throw new Error(`Cannot reach the CineMatch API at ${API_BASE}. Check that the backend is running and the API URL is correct.`);
    }

    if (!response.ok) {
        let message = `API request failed (${response.status}).`;
        try {
            const payload = await response.json();
            if (payload.detail) message = typeof payload.detail === "string" ? payload.detail : JSON.stringify(payload.detail);
        } catch (_) {}
        throw new Error(message);
    }

    return response.json();
}

function showMessage(container, message, className = "loading") {
    if (!container) return;
    container.replaceChildren();
    const element = document.createElement("p");
    element.className = className;
    element.textContent = message;
    container.appendChild(element);
}

function formatYear(date) {
    if (!date) return "Release date unavailable";
    const year = String(date).slice(0, 4);
    return /^\d{4}$/.test(year) ? year : "Release date unavailable";
}

function posterUrl(movie) {
    return movie?.poster_url || POSTER_FALLBACK;
}

function createMovieCard(movie) {
    const card = document.createElement("article");
    card.className = "movie-card";
    card.tabIndex = 0;
    card.setAttribute("role", "button");
    card.setAttribute("aria-label", `View details for ${movie.title || "movie"}`);

    const image = document.createElement("img");
    image.src = posterUrl(movie);
    image.alt = `${movie.title || "Movie"} poster`;
    image.loading = "lazy";
    image.addEventListener("error", () => { image.src = POSTER_FALLBACK; }, { once: true });

    const info = document.createElement("div");
    info.className = "movie-info";

    const title = document.createElement("h3");
    title.textContent = movie.title || "Untitled Movie";
    title.title = movie.title || "Untitled Movie";

    const year = document.createElement("p");
    year.textContent = formatYear(movie.release_date);

    const rating = document.createElement("p");
    rating.className = "movie-rating";
    const score = Number(movie.vote_average);
    rating.textContent = `★ ${Number.isFinite(score) && score > 0 ? score.toFixed(1) : "Not rated"}`;

    info.append(title, year, rating);
    card.append(image, info);

    const open = () => {
        if (movie.tmdb_id) showMovieDetails(movie.tmdb_id);
    };
    card.addEventListener("click", open);
    card.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            open();
        }
    });
    return card;
}

function renderMovies(container, movies) {
    if (!container) return;
    container.replaceChildren();

    if (!Array.isArray(movies) || movies.length === 0) {
        showMessage(container, "No movies found.", "empty-state");
        return;
    }

    const fragment = document.createDocumentFragment();
    movies.forEach(movie => fragment.appendChild(createMovieCard(movie)));
    container.appendChild(fragment);
}

async function showMovieDetails(tmdbId) {
    if (!movieModal) return;

    try {
        const movie = await apiRequest(`/movie/id/${encodeURIComponent(tmdbId)}`);
        $("modalTitle").textContent = movie.title || "Unknown";
        $("modalOverview").textContent = movie.overview || "No overview available.";
        $("modalPoster").src = movie.poster_url || POSTER_FALLBACK;
        $("modalPoster").onerror = () => { $("modalPoster").src = POSTER_FALLBACK; };
        $("modalRelease").textContent = movie.release_date || "Unknown";
        $("modalGenres").textContent = (movie.genres || []).map(g => g.name).filter(Boolean).join(", ") || "Not available";

        movieModal.classList.add("is-open");
        movieModal.setAttribute("aria-hidden", "false");
        document.body.classList.add("modal-open");
        $("closeMovieModal")?.focus();
    } catch (error) {
        console.error("Movie details error:", error);
        alert(`Unable to load movie details: ${error.message}`);
    }
}

function closeMovieModal() {
    if (!movieModal) return;
    movieModal.classList.remove("is-open");
    movieModal.setAttribute("aria-hidden", "true");
    document.body.classList.remove("modal-open");
}

async function loadHomeMovies() {
    showMessage(movieContainer, "Loading movies...");
    try {
        const movies = await apiRequest("/home?category=popular&limit=24");
        renderMovies(movieContainer, movies);
    } catch (error) {
        showMessage(movieContainer, error.message, "error-message");
        console.error("Home movies error:", error);
    }
}

async function searchMovies() {
    const query = searchInput?.value.trim() || "";
    if (query.length < 2) {
        showMessage(searchResults, "Enter at least 2 characters.", "error-message");
        return;
    }

    showMessage(searchResults, "Searching movies...");
    $("searchResultsSection")?.scrollIntoView({ behavior: "smooth", block: "start" });

    try {
        const data = await apiRequest(`/search_bundle?query=${encodeURIComponent(query)}&top_n=12&genre_limit=12`);
        if (!data.movie_details) {
            showMessage(searchResults, "Movie not found.", "empty-state");
            return;
        }

        searchResults.replaceChildren();
        const selectedHeading = document.createElement("h3");
        selectedHeading.className = "result-heading";
        selectedHeading.textContent = "Selected Movie";
        searchResults.appendChild(selectedHeading);
        searchResults.appendChild(createMovieCard(data.movie_details));

        const tfidfMovies = (data.tfidf_recommendations || []).map(item => item.tmdb).filter(Boolean);
        if (tfidfMovies.length) {
            const heading = document.createElement("h3");
            heading.className = "result-heading";
            heading.textContent = "Similar Movies";
            searchResults.appendChild(heading);
            tfidfMovies.forEach(movie => searchResults.appendChild(createMovieCard(movie)));
        }

        const genreMovies = data.genre_recommendations || [];
        if (genreMovies.length) {
            const heading = document.createElement("h3");
            heading.className = "result-heading";
            heading.textContent = "Movies From Similar Genres";
            searchResults.appendChild(heading);
            genreMovies.forEach(movie => searchResults.appendChild(createMovieCard(movie)));
        }
    } catch (error) {
        showMessage(searchResults, error.message, "error-message");
        console.error("Search error:", error);
    }
}

async function loadGenreRecommendations() {
    const query = genreInput?.value.trim() || "";
    if (query.length < 2) {
        showMessage(genreResults, "Enter a movie title first.", "error-message");
        return;
    }
    showMessage(genreResults, "Finding recommendations...");

    try {
        const searchData = await apiRequest(`/tmdb/search?query=${encodeURIComponent(query)}&page=1`);
        const movie = searchData.results?.[0];
        if (!movie) {
            showMessage(genreResults, "Movie not found.", "empty-state");
            return;
        }
        const movies = await apiRequest(`/recommend/genre?tmdb_id=${encodeURIComponent(movie.id)}&limit=12`);
        renderMovies(genreResults, movies);
    } catch (error) {
        showMessage(genreResults, error.message, "error-message");
        console.error("Genre recommendation error:", error);
    }
}

async function loadSimilarMovies() {
    const title = similarInput?.value.trim() || "";
    if (title.length < 2) {
        showMessage(similarResults, "Enter at least 2 characters.", "error-message");
        return;
    }
    showMessage(similarResults, "Finding similar movies...");

    try {
        const recommendations = await apiRequest(`/recommend/tfidf?title=${encodeURIComponent(title)}&top_n=12`);
        const movies = (recommendations || []).map(item => item.tmdb).filter(Boolean);
        renderMovies(similarResults, movies);
        if (!movies.length) {
            showMessage(similarResults, "Recommendations were found, but no matching movie posters were available.", "empty-state");
        }
    } catch (error) {
        showMessage(similarResults, error.message, "error-message");
        console.error("TF-IDF error:", error);
    }
}

function bindEnter(input, callback) {
    input?.addEventListener("keydown", event => {
        if (event.key === "Enter") callback();
    });
}

searchButton?.addEventListener("click", searchMovies);
bindEnter(searchInput, searchMovies);
genreButton?.addEventListener("click", loadGenreRecommendations);
bindEnter(genreInput, loadGenreRecommendations);
similarButton?.addEventListener("click", loadSimilarMovies);
bindEnter(similarInput, loadSimilarMovies);
$("navSearchButton")?.addEventListener("click", () => {
    searchInput?.focus();
    $("home")?.scrollIntoView({ behavior: "smooth" });
});
$("closeMovieModal")?.addEventListener("click", closeMovieModal);
movieModal?.addEventListener("click", event => {
    if (event.target === movieModal) closeMovieModal();
});
document.addEventListener("keydown", event => {
    if (event.key === "Escape" && movieModal?.classList.contains("is-open")) closeMovieModal();
});

async function initializeApp() {
    try {
        const health = await apiRequest("/health");
        console.info("CineMatch API connected:", health);
        await loadHomeMovies();
    } catch (error) {
        console.error("Backend connection failed:", error);
        showMessage(movieContainer, `${error.message} Start the FastAPI server and check API_BASE.`, "error-message");
    }
}

initializeApp();
