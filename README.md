
## Environment Variables

CineMatch uses the TMDB API to fetch movie details and posters.

1. Navigate to the `Website/Backend` directory.
2. Create a copy of `.env.example` and rename it to `.env`.
3. Add your TMDB credentials to the `.env` file:

```env
TMDB_API_KEY=your_actual_tmdb_api_key
TMDB_ACCESS_TOKEN=your_actual_tmdb_access_token
```

Get your API credentials from [The Movie Database (TMDB)](https://www.themoviedb.org/settings/api).

**Important:** Never upload your `.env` file or expose your API credentials publicly.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.