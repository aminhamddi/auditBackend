"""Point d'entrée de l'application FastAPI."""

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.routers import auth, audits, questions, reponses, admin, services, upload
from app.routers import websocket_router
from app.routers import dashboard

try:
    from app.routers import nlp_actions

    NLP_AVAILABLE = True
except ImportError:
    NLP_AVAILABLE = False
    print("Router NLP non disponible")

try:
    from app.routers import yolo

    YOLO_AVAILABLE = True
except ImportError:
    YOLO_AVAILABLE = False
    print("Router YOLO non disponible")

app = FastAPI(
    title=settings.APP_NAME,
    description="API Backend pour Digitalisation Audit OEE",
    version="1.0.0",
)

# CORS middleware — allows all origins for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static uploads
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Include API routers
app.include_router(auth.router)
app.include_router(audits.router)
app.include_router(questions.router)
app.include_router(reponses.router)
app.include_router(upload.router)
if NLP_AVAILABLE:
    app.include_router(nlp_actions.router)
    print("Router NLP chargé")

if YOLO_AVAILABLE:
    app.include_router(yolo.router)
    print("Router YOLO chargé")

app.include_router(websocket_router.router)
app.include_router(dashboard.router)
app.include_router(admin.router)
app.include_router(services.router)


@app.get("/")
def root():
    """Route racine."""
    return {"message": "OEE Audit API", "version": "1.0.0", "status": "running"}
    

@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}
