import asyncio
from typing import List, Optional
import strawberry
from strawberry.types import Info
from app.database import db
from app.ocr import ocr_recognizer
from app.ner import ner_extractor


@strawberry.type
class Document:
    id: str
    filename: str
    content: Optional[str]
    image_path: Optional[str]
    created_at: Optional[str]
    context: Optional[str] = None


@strawberry.type
class Person:
    id: str
    name: str
    context: Optional[str]
    document_count: Optional[int]
    created_at: Optional[str]


@strawberry.type
class Location:
    id: str
    name: str
    context: Optional[str]
    document_count: Optional[int]
    created_at: Optional[str]


@strawberry.type
class OfficialTitle:
    id: str
    title: str
    context: Optional[str]
    document_count: Optional[int]
    created_at: Optional[str]


@strawberry.type
class RelatedEntity:
    id: str
    type: str
    name: Optional[str]
    title: Optional[str]
    context: Optional[str]
    relationship: str
    confidence: Optional[float]


@strawberry.type
class GraphStats:
    total_nodes: int
    total_relationships: int
    document_count: int
    person_count: int
    location_count: int
    official_title_count: int
    event_count: int


@strawberry.type
class Event:
    id: str
    title: str
    description: Optional[str]
    event_date: Optional[str]
    event_type: Optional[str]
    location: Optional[str]
    source_doc_id: Optional[str]
    role: Optional[str]
    document_filename: Optional[str]
    participants: Optional[List[str]]


@strawberry.type
class Entity:
    id: str
    type: str
    name: Optional[str]
    title: Optional[str]
    context: Optional[str]


@strawberry.type
class NEREntity:
    text: str
    type: str
    start: int
    end: int
    context: str


@strawberry.type
class RecognitionResult:
    success: bool
    message: str
    recognized_text: Optional[str] = None
    document_id: Optional[str] = None
    orientation: Optional[str] = None
    lines_count: Optional[int] = None
    lines: Optional[List[str]] = None
    persons: Optional[List[NEREntity]] = None
    locations: Optional[List[NEREntity]] = None
    official_titles: Optional[List[NEREntity]] = None


@strawberry.type
class Query:
    @strawberry.field
    def document(self, id: str) -> Optional[Document]:
        doc = db.get_document(id)
        if doc:
            return Document(
                id=doc.get("id", ""),
                filename=doc.get("filename", ""),
                content=doc.get("content"),
                image_path=doc.get("image_path"),
                created_at=doc.get("created_at")
            )
        return None

    @strawberry.field
    def documents(self, limit: int = 100) -> List[Document]:
        docs = db.get_all_documents(limit)
        return [
            Document(
                id=doc.get("id", ""),
                filename=doc.get("filename", ""),
                content=doc.get("content"),
                image_path=doc.get("image_path"),
                created_at=doc.get("created_at")
            )
            for doc in docs
        ]

    @strawberry.field
    def persons(self, limit: int = 100) -> List[Person]:
        persons = db.get_persons(limit)
        return [
            Person(
                id=p.get("id", ""),
                name=p.get("name", ""),
                context=p.get("context"),
                document_count=p.get("document_count", 0),
                created_at=p.get("created_at")
            )
            for p in persons
        ]

    @strawberry.field
    def locations(self, limit: int = 100) -> List[Location]:
        locations = db.get_locations(limit)
        return [
            Location(
                id=l.get("id", ""),
                name=l.get("name", ""),
                context=l.get("context"),
                document_count=l.get("document_count", 0),
                created_at=l.get("created_at")
            )
            for l in locations
        ]

    @strawberry.field
    def official_titles(self, limit: int = 100) -> List[OfficialTitle]:
        titles = db.get_official_titles(limit)
        return [
            OfficialTitle(
                id=t.get("id", ""),
                title=t.get("title", ""),
                context=t.get("context"),
                document_count=t.get("document_count", 0),
                created_at=t.get("created_at")
            )
            for t in titles
        ]

    @strawberry.field
    def entity_documents(self, entity_type: str, entity_name: str) -> List[Document]:
        docs = db.get_entity_documents(entity_type, entity_name)
        return [
            Document(
                id=doc.get("id", ""),
                filename=doc.get("filename", ""),
                content=doc.get("content"),
                image_path=doc.get("image_path"),
                created_at=doc.get("created_at"),
                context=doc.get("context")
            )
            for doc in docs
        ]

    @strawberry.field
    def related_entities(self, entity_type: str, entity_name: str) -> List[RelatedEntity]:
        entities = db.get_related_entities(entity_type, entity_name)
        return [
            RelatedEntity(
                id=e.get("id", ""),
                type=e.get("type", ""),
                name=e.get("name"),
                title=e.get("title"),
                context=e.get("context"),
                relationship=e.get("relationship", ""),
                confidence=e.get("confidence")
            )
            for e in entities
        ]

    @strawberry.field
    def search_entities(self, search_term: str, entity_types: Optional[List[str]] = None) -> List[Entity]:
        types = entity_types if entity_types else ["PERSON", "LOCATION", "OFFICIAL_TITLE"]
        entities = db.search_entities(search_term, types)
        return [
            Entity(
                id=e.get("id", ""),
                type=e.get("type", ""),
                name=e.get("name"),
                title=e.get("title"),
                context=e.get("context")
            )
            for e in entities
        ]

    @strawberry.field
    def graph_stats(self) -> Optional[GraphStats]:
        stats = db.get_graph_stats()
        if stats:
            return GraphStats(
                total_nodes=stats.get("total_nodes", 0),
                total_relationships=stats.get("total_relationships", 0),
                document_count=stats.get("document_count", 0),
                person_count=stats.get("person_count", 0),
                location_count=stats.get("location_count", 0),
                official_title_count=stats.get("official_title_count", 0),
                event_count=stats.get("event_count", 0)
            )
        return None

    @strawberry.field
    def person_events(self, person_name: str) -> List[Event]:
        events = db.get_person_events(person_name)
        return [
            Event(
                id=e.get("id", ""),
                title=e.get("title", ""),
                description=e.get("description"),
                event_date=e.get("event_date"),
                event_type=e.get("event_type"),
                location=e.get("location"),
                source_doc_id=e.get("source_doc_id"),
                role=e.get("role"),
                document_filename=e.get("document_filename"),
                participants=e.get("participants")
            )
            for e in events
        ]

    @strawberry.field
    def all_events(self, limit: int = 100) -> List[Event]:
        events = db.get_all_events(limit)
        return [
            Event(
                id=e.get("id", ""),
                title=e.get("title", ""),
                description=e.get("description"),
                event_date=e.get("event_date"),
                event_type=e.get("event_type"),
                location=e.get("location"),
                source_doc_id=e.get("source_doc_id"),
                role=None,
                document_filename=None,
                participants=e.get("participants")
            )
            for e in events
        ]

    @strawberry.field
    def event_related_entities(self, event_id: str) -> List[Entity]:
        entities = db.get_event_related_entities(event_id)
        return [
            Entity(
                id=ent.get("id", ""),
                type=ent.get("type", ""),
                name=ent.get("name"),
                title=None,
                context=ent.get("role")
            )
            for ent in entities
        ]


@strawberry.type
class Mutation:
    @strawberry.mutation
    async def recognize_and_store_image(
        self,
        filename: str,
        image_data: str,
        info: Info,
        enable_preprocessing: bool = True
    ) -> RecognitionResult:
        try:
            import base64
            
            image_bytes = base64.b64decode(image_data)
            
            try:
                ocr_result = await asyncio.to_thread(
                    ocr_recognizer.recognize,
                    image_bytes,
                    enable_preprocessing
                )
                recognized_text = ocr_result.get("text", "")
                orientation = ocr_result.get("orientation", "unknown")
                lines_count = ocr_result.get("lines_count", 0)
                lines = ocr_result.get("lines", [])
            except Exception as e:
                return RecognitionResult(
                    success=False,
                    message=f"OCR recognition failed: {str(e)}"
                )
            
            if not recognized_text:
                return RecognitionResult(
                    success=False,
                    message="No text was recognized from the image",
                    orientation=orientation,
                    lines_count=lines_count,
                    lines=lines
                )
            
            doc_id = db.create_document(
                filename=filename,
                content=recognized_text,
                image_path=f"uploads/{filename}"
            )
            
            try:
                entities = ner_extractor.extract_entities(recognized_text)
            except Exception as e:
                return RecognitionResult(
                    success=False,
                    message=f"NER extraction failed: {str(e)}",
                    recognized_text=recognized_text,
                    document_id=doc_id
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
            
            return RecognitionResult(
                success=True,
                message="Recognition and storage completed successfully",
                recognized_text=recognized_text,
                document_id=doc_id,
                orientation=orientation,
                lines_count=lines_count,
                lines=lines,
                persons=[
                    NEREntity(
                        text=p["text"],
                        type=p["type"],
                        start=p["start"],
                        end=p["end"],
                        context=p["context"]
                    )
                    for p in persons
                ],
                locations=[
                    NEREntity(
                        text=l["text"],
                        type=l["type"],
                        start=l["start"],
                        end=l["end"],
                        context=l["context"]
                    )
                    for l in locations
                ],
                official_titles=[
                    NEREntity(
                        text=t["text"],
                        type=t["type"],
                        start=t["start"],
                        end=t["end"],
                        context=t["context"]
                    )
                    for t in official_titles
                ]
            )
            
        except Exception as e:
            return RecognitionResult(
                success=False,
                message=f"An error occurred: {str(e)}"
            )

    @strawberry.mutation
    def recognize_text(self, text: str) -> RecognitionResult:
        try:
            entities = ner_extractor.extract_entities(text)
            
            persons = entities.get("persons", [])
            locations = entities.get("locations", [])
            official_titles = entities.get("official_titles", [])
            
            return RecognitionResult(
                success=True,
                message="Text recognition completed",
                recognized_text=text,
                persons=[
                    NEREntity(
                        text=p["text"],
                        type=p["type"],
                        start=p["start"],
                        end=p["end"],
                        context=p["context"]
                    )
                    for p in persons
                ],
                locations=[
                    NEREntity(
                        text=l["text"],
                        type=l["type"],
                        start=l["start"],
                        end=l["end"],
                        context=l["context"]
                    )
                    for l in locations
                ],
                official_titles=[
                    NEREntity(
                        text=t["text"],
                        type=t["type"],
                        start=t["start"],
                        end=t["end"],
                        context=t["context"]
                    )
                    for t in official_titles
                ]
            )
        except Exception as e:
            return RecognitionResult(
                success=False,
                message=f"Text recognition failed: {str(e)}"
            )

    @strawberry.mutation
    def store_text_document(self, filename: str, content: str) -> RecognitionResult:
        try:
            doc_id = db.create_document(
                filename=filename,
                content=content
            )
            
            entities = ner_extractor.extract_entities(content)
            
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
            
            relationships = ner_extractor.extract_relationships(content)
            for rel in relationships:
                db.link_entities(
                    source_type=rel["source"]["type"],
                    source_name=rel["source"]["text"],
                    target_type=rel["target"]["type"],
                    target_name=rel["target"]["text"],
                    rel_type=rel["type"],
                    confidence=rel["confidence"],
                    context=content
                )
            
            return RecognitionResult(
                success=True,
                message="Document stored successfully",
                recognized_text=content,
                document_id=doc_id,
                persons=[
                    NEREntity(
                        text=p["text"],
                        type=p["type"],
                        start=p["start"],
                        end=p["end"],
                        context=p["context"]
                    )
                    for p in persons
                ],
                locations=[
                    NEREntity(
                        text=l["text"],
                        type=l["type"],
                        start=l["start"],
                        end=l["end"],
                        context=l["context"]
                    )
                    for l in locations
                ],
                official_titles=[
                    NEREntity(
                        text=t["text"],
                        type=t["type"],
                        start=t["start"],
                        end=t["end"],
                        context=t["context"]
                    )
                    for t in official_titles
                ]
            )
        except Exception as e:
            return RecognitionResult(
                success=False,
                message=f"Failed to store document: {str(e)}"
            )

    @strawberry.mutation
    def create_event(self, title: str, description: Optional[str] = None, 
                     event_date: Optional[str] = None, event_type: Optional[str] = "life_event",
                     location: Optional[str] = None, source_doc_id: Optional[str] = None) -> Event:
        try:
            event_id = db.create_event(
                title=title,
                description=description,
                event_date=event_date,
                event_type=event_type,
                location=location,
                source_doc_id=source_doc_id
            )
            
            return Event(
                id=event_id,
                title=title,
                description=description,
                event_date=event_date,
                event_type=event_type,
                location=location,
                source_doc_id=source_doc_id,
                role=None,
                document_filename=None,
                participants=[]
            )
        except Exception as e:
            raise Exception(f"Failed to create event: {str(e)}")

    @strawberry.mutation
    def link_person_to_event(self, person_name: str, event_id: str, role: Optional[str] = "participant") -> bool:
        try:
            db.link_person_to_event(person_name, event_id, role)
            return True
        except Exception as e:
            print(f"Error linking person to event: {str(e)}")
            return False


schema = strawberry.Schema(query=Query, mutation=Mutation)
