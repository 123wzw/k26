import os
import uuid
from typing import Dict, Any
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pydantic import BaseModel
from app.ocr import ocr_recognizer
from app.ner import ner_extractor
from app.database import db
from app.config import settings

router = APIRouter(prefix="/api", tags=["upload"])


class RecognitionResponse(BaseModel):
    success: bool
    message: str
    recognized_text: str = None
    document_id: str = None
    entities: Dict[str, Any] = None
    orientation: str = None
    lines_count: int = None
    lines: List[str] = None


@router.post("/upload", response_model=RecognitionResponse)
async def upload_and_recognize(file: UploadFile = File(...), enable_preprocessing: bool = True):
    try:
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="Only image files are allowed")
        
        image_data = await file.read()
        
        if not image_data:
            raise HTTPException(status_code=400, detail="Empty file received")
        
        try:
            ocr_result = ocr_recognizer.recognize(image_data, enable_preprocessing=enable_preprocessing)
            recognized_text = ocr_result.get("text", "")
            orientation = ocr_result.get("orientation", "unknown")
            lines_count = ocr_result.get("lines_count", 0)
            lines = ocr_result.get("lines", [])
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"OCR recognition failed: {str(e)}")
        
        if not recognized_text:
            return RecognitionResponse(
                success=False,
                message="No text was recognized from the image",
                orientation=orientation,
                lines_count=lines_count,
                lines=lines
            )
        
        file_extension = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(settings.UPLOAD_DIR, unique_filename)
        
        try:
            with open(file_path, "wb") as f:
                f.write(image_data)
        except Exception as e:
            pass
        
        doc_id = db.create_document(
            filename=file.filename,
            content=recognized_text,
            image_path=file_path
        )
        
        try:
            entities = ner_extractor.extract_entities(recognized_text)
        except Exception as e:
            return RecognitionResponse(
                success=True,
                message="OCR completed, but entity extraction failed",
                recognized_text=recognized_text,
                document_id=doc_id,
                entities={"error": str(e)}
            )
        
        persons = entities.get("persons", [])
        locations = entities.get("locations", [])
        official_titles = entities.get("official_titles", [])
        
        for person in persons:
            db.create_person(person["text"], person["context"])
            db.link_entity_to_document("PERSON", person["text"], doc_id, person["context"])
        
        for location in locations:
            db.create_location(location["text"], location["context"])
            db.link_entity_to_document("LOCATION", location["text"], doc_id, location["context"])
        
        for title in official_titles:
            db.create_official_title(title["text"], title["context"])
            db.link_entity_to_document("OFFICIAL_TITLE", title["text"], doc_id, title["context"])
        
        try:
            relationships = ner_extractor.extract_relationships(recognized_text)
            for rel in relationships:
                db.link_entities(
                    source_type=rel["source"]["type"],
                    source_name=rel["source"]["text"],
                    target_type=rel["target"]["type"],
                    target_name=rel["target"]["text"],
                    rel_type=rel["type"],
                    confidence=rel["confidence"],
                    context=recognized_text
                )
        except Exception as e:
            pass
        
        return RecognitionResponse(
            success=True,
            message="Recognition and storage completed successfully",
            recognized_text=recognized_text,
            document_id=doc_id,
            entities=entities,
            orientation=orientation,
            lines_count=lines_count,
            lines=lines
        )
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")


@router.post("/recognize-text", response_model=RecognitionResponse)
async def recognize_text_only(text: str):
    try:
        entities = ner_extractor.extract_entities(text)
        
        return RecognitionResponse(
            success=True,
            message="Text recognition completed",
            recognized_text=text,
            entities=entities
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Text recognition failed: {str(e)}")
