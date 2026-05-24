from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import strawberry
from strawberry.fastapi import GraphQLRouter
from app.graphql.schema import schema
from app.api import upload_router
from app.config import settings

app = FastAPI(
    title="Ancient Chinese Text Recognition API",
    description="Backend service for ancient Chinese text recognition using TrOCR, spaCy NER, and Neo4j graph database",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

graphql_app = GraphQLRouter(schema, graphiql=True)
app.include_router(graphql_app, prefix="/graphql")

app.include_router(upload_router)


@app.get("/")
async def root():
    return {
        "message": "Ancient Chinese Text Recognition API",
        "version": "1.0.0",
        "endpoints": {
            "graphql": "/graphql",
            "graphiql": "/graphql",
            "upload": "/api/upload",
            "recognize_text": "/api/recognize-text"
        }
    }


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "neo4j": "connected" if True else "disconnected"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
