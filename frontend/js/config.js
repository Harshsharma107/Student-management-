/**
 * Frontend runtime configuration.
 * Keep API_BASE_URL empty ("") when served by FastAPI/Nginx/Vercel same-origin.
 * When hosting frontend separately (e.g., Vercel static + Render/Railway/EC2 backend),
 * set API_BASE_URL to your deployed backend origin without a trailing slash:
 *   API_BASE_URL: "https://your-fastapi-backend.onrender.com"
 */
window.APP_CONFIG = {
  API_BASE_URL: "",
};
