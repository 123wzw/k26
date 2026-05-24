import os
from dotenv import load_dotenv

load_dotenv()


class Settings:
    NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
    NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "password")
    
    TROCR_MODEL = os.getenv("TROCR_MODEL", "microsoft/trocr-base-handwritten")
    SPACY_MODEL = os.getenv("SPACY_MODEL", "zh_core_web_sm")
    
    MAX_IMAGE_SIZE = int(os.getenv("MAX_IMAGE_SIZE", "2048"))
    BATCH_SIZE = int(os.getenv("BATCH_SIZE", "1"))
    
    UPLOAD_DIR = "uploads"
    
    ENABLE_PREPROCESSING = os.getenv("ENABLE_PREPROCESSING", "true").lower() == "true"
    MIN_LINE_HEIGHT = int(os.getenv("MIN_LINE_HEIGHT", "20"))
    MIN_LINE_WIDTH = int(os.getenv("MIN_LINE_WIDTH", "50"))
    GAUSSIAN_KERNEL_SIZE = int(os.getenv("GAUSSIAN_KERNEL_SIZE", "5"))
    THRESHOLD_BLOCK_SIZE = int(os.getenv("THRESHOLD_BLOCK_SIZE", "15"))
    THRESHOLD_C = int(os.getenv("THRESHOLD_C", "5"))


settings = Settings()
