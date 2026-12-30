
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.video_routes import router as video_router
from app.config import SNIPPET_DIR
from app.services.database_service import initialize_database


BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize persistent storage when the application starts."""
    initialize_database()
    yield


app = FastAPI(
    title="Video RAG with FAISS",
    description=(
        "Video ingestion, transcription, chunking, "
        "embedding, FAISS retrieval and video RAG"
    ),
    version="1.0.0",
    docs_url=None,
    lifespan=lifespan,
)


# Serve generated video snippets.
app.mount(
    "/snippets",
    StaticFiles(directory=SNIPPET_DIR),
    name="snippets",
)


# Serve frontend static files.
app.mount(
    "/frontend",
    StaticFiles(directory=FRONTEND_DIR),
    name="frontend",
)


# API routes.
app.include_router(
    video_router,
    prefix="/api",
)


@app.get("/", include_in_schema=False)
async def frontend_home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health", include_in_schema=False)
def health_check():
    return {
        "status": "healthy",
        "service": "Video RAG with FAISS",
    }


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui() -> HTMLResponse:
    swagger_response = get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - Swagger UI",
        swagger_ui_parameters={
            "docExpansion": "none",
            "defaultModelsExpandDepth": -1,
            "defaultModelExpandDepth": -1,
        },
    )

    html = swagger_response.body.decode("utf-8")

    custom_css = """
    <style>
        .opblock:not(.show-responses) .responses-wrapper {
            display: none !important;
        }

        .opblock.show-responses .responses-wrapper {
            display: block !important;
        }
    </style>
    """

    custom_javascript = """
    <script>
        document.addEventListener("click", function(event) {
            const executeButton = event.target.closest(
                ".execute-wrapper .execute"
            );

            if (!executeButton) {
                return;
            }

            const operation = executeButton.closest(".opblock");

            if (!operation) {
                return;
            }

            setTimeout(function() {
                operation.classList.add("show-responses");
            }, 100);
        });
    </script>
    """

    html = html.replace("</head>", custom_css + "</head>")
    html = html.replace("</body>", custom_javascript + "</body>")

    return HTMLResponse(content=html)
