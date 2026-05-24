import uuid
from datetime import datetime
from typing import List, Dict, Optional
from neo4j import GraphDatabase, Driver, Session
from app.config import settings


class Neo4jDatabase:
    def __init__(self):
        self.driver: Optional[Driver] = None
        self._connect()

    def _connect(self):
        try:
            self.driver = GraphDatabase.driver(
                settings.NEO4J_URI,
                auth=(settings.NEO4J_USER, settings.NEO4J_PASSWORD)
            )
            self.driver.verify_connectivity()
        except Exception as e:
            print(f"Warning: Could not connect to Neo4j: {str(e)}")
            print("Please ensure Neo4j is running and credentials are correct")

    def close(self):
        if self.driver:
            self.driver.close()

    def _get_session(self) -> Optional[Session]:
        if self.driver:
            return self.driver.session()
        return None

    def create_document(self, filename: str, content: str, image_path: str = None) -> str:
        doc_id = str(uuid.uuid4())
        session = self._get_session()
        if not session:
            return doc_id

        try:
            session.execute_write(
                self._create_document_tx,
                doc_id, filename, content, image_path
            )
        finally:
            session.close()
        
        return doc_id

    @staticmethod
    def _create_document_tx(tx, doc_id: str, filename: str, content: str, image_path: str):
        query = """
        CREATE (d:Document {
            id: $doc_id,
            filename: $filename,
            content: $content,
            image_path: $image_path,
            created_at: $created_at
        })
        """
        tx.run(
            query,
            doc_id=doc_id,
            filename=filename,
            content=content,
            image_path=image_path,
            created_at=datetime.utcnow().isoformat()
        )

    def create_person(self, name: str, context: str = None) -> str:
        person_id = str(uuid.uuid4())
        session = self._get_session()
        if not session:
            return person_id

        try:
            session.execute_write(
                self._create_person_tx,
                person_id, name, context
            )
        finally:
            session.close()
        
        return person_id

    @staticmethod
    def _create_person_tx(tx, person_id: str, name: str, context: str):
        query = """
        MERGE (p:Person {name: $name})
        ON CREATE SET p.id = $person_id, p.context = $context, p.created_at = $created_at
        ON MATCH SET p.context = COALESCE(p.context, $context)
        RETURN p.id as id
        """
        result = tx.run(
            query,
            person_id=person_id,
            name=name,
            context=context,
            created_at=datetime.utcnow().isoformat()
        )
        record = result.single()
        return record["id"] if record else person_id

    def create_location(self, name: str, context: str = None) -> str:
        location_id = str(uuid.uuid4())
        session = self._get_session()
        if not session:
            return location_id

        try:
            session.execute_write(
                self._create_location_tx,
                location_id, name, context
            )
        finally:
            session.close()
        
        return location_id

    @staticmethod
    def _create_location_tx(tx, location_id: str, name: str, context: str):
        query = """
        MERGE (l:Location {name: $name})
        ON CREATE SET l.id = $location_id, l.context = $context, l.created_at = $created_at
        ON MATCH SET l.context = COALESCE(l.context, $context)
        RETURN l.id as id
        """
        result = tx.run(
            query,
            location_id=location_id,
            name=name,
            context=context,
            created_at=datetime.utcnow().isoformat()
        )
        record = result.single()
        return record["id"] if record else location_id

    def create_official_title(self, title: str, context: str = None) -> str:
        title_id = str(uuid.uuid4())
        session = self._get_session()
        if not session:
            return title_id

        try:
            session.execute_write(
                self._create_official_title_tx,
                title_id, title, context
            )
        finally:
            session.close()
        
        return title_id

    @staticmethod
    def _create_official_title_tx(tx, title_id: str, title: str, context: str):
        query = """
        MERGE (o:OfficialTitle {title: $title})
        ON CREATE SET o.id = $title_id, o.context = $context, o.created_at = $created_at
        ON MATCH SET o.context = COALESCE(o.context, $context)
        RETURN o.id as id
        """
        result = tx.run(
            query,
            title_id=title_id,
            title=title,
            context=context,
            created_at=datetime.utcnow().isoformat()
        )
        record = result.single()
        return record["id"] if record else title_id

    def link_entity_to_document(self, entity_type: str, entity_name: str, doc_id: str, context: str = None):
        session = self._get_session()
        if not session:
            return

        try:
            session.execute_write(
                self._link_entity_to_document_tx,
                entity_type, entity_name, doc_id, context
            )
        finally:
            session.close()

    @staticmethod
    def _link_entity_to_document_tx(tx, entity_type: str, entity_name: str, doc_id: str, context: str):
        label_map = {
            "PERSON": "Person",
            "LOCATION": "Location",
            "OFFICIAL_TITLE": "OfficialTitle"
        }
        label = label_map.get(entity_type, "Entity")
        name_prop = "title" if entity_type == "OFFICIAL_TITLE" else "name"
        
        query = f"""
        MATCH (d:Document {{id: $doc_id}})
        MATCH (e:{label} {{{name_prop}: $entity_name}})
        MERGE (e)-[r:MENTIONED_IN]->(d)
        ON CREATE SET r.context = $context, r.created_at = $created_at
        """
        tx.run(
            query,
            doc_id=doc_id,
            entity_name=entity_name,
            context=context,
            created_at=datetime.utcnow().isoformat()
        )

    def link_entities(self, source_type: str, source_name: str, 
                      target_type: str, target_name: str, 
                      rel_type: str, confidence: float = 1.0, context: str = None):
        session = self._get_session()
        if not session:
            return

        try:
            session.execute_write(
                self._link_entities_tx,
                source_type, source_name,
                target_type, target_name,
                rel_type, confidence, context
            )
        finally:
            session.close()

    @staticmethod
    def _link_entities_tx(tx, source_type: str, source_name: str,
                           target_type: str, target_name: str,
                           rel_type: str, confidence: float, context: str):
        label_map = {
            "PERSON": "Person",
            "LOCATION": "Location",
            "OFFICIAL_TITLE": "OfficialTitle"
        }
        
        source_label = label_map.get(source_type, "Entity")
        target_label = label_map.get(target_type, "Entity")
        
        source_name_prop = "title" if source_type == "OFFICIAL_TITLE" else "name"
        target_name_prop = "title" if target_type == "OFFICIAL_TITLE" else "name"

        query = f"""
        MATCH (s:{source_label} {{{source_name_prop}: $source_name}})
        MATCH (t:{target_label} {{{target_name_prop}: $target_name}})
        MERGE (s)-[r:{rel_type}]->(t)
        ON CREATE SET r.confidence = $confidence, r.context = $context, r.created_at = $created_at
        ON MATCH SET r.confidence = GREATEST(r.confidence, $confidence)
        """
        tx.run(
            query,
            source_name=source_name,
            target_name=target_name,
            confidence=confidence,
            context=context,
            created_at=datetime.utcnow().isoformat()
        )

    def get_document(self, doc_id: str) -> Optional[Dict]:
        session = self._get_session()
        if not session:
            return None

        try:
            return session.execute_read(self._get_document_tx, doc_id)
        finally:
            session.close()

    @staticmethod
    def _get_document_tx(tx, doc_id: str) -> Optional[Dict]:
        query = """
        MATCH (d:Document {id: $doc_id})
        RETURN d {
            id: d.id,
            filename: d.filename,
            content: d.content,
            image_path: d.image_path,
            created_at: d.created_at
        } as doc
        """
        result = tx.run(query, doc_id=doc_id)
        record = result.single()
        return dict(record["doc"]) if record else None

    def get_all_documents(self, limit: int = 100) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_all_documents_tx, limit)
        finally:
            session.close()

    @staticmethod
    def _get_all_documents_tx(tx, limit: int) -> List[Dict]:
        query = """
        MATCH (d:Document)
        RETURN d {
            id: d.id,
            filename: d.filename,
            content: d.content,
            image_path: d.image_path,
            created_at: d.created_at
        } as doc
        ORDER BY d.created_at DESC
        LIMIT $limit
        """
        result = tx.run(query, limit=limit)
        return [dict(record["doc"]) for record in result]

    def get_persons(self, limit: int = 100) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_persons_tx, limit)
        finally:
            session.close()

    @staticmethod
    def _get_persons_tx(tx, limit: int) -> List[Dict]:
        query = """
        MATCH (p:Person)
        OPTIONAL MATCH (p)-[r:MENTIONED_IN]->(d:Document)
        RETURN p {
            id: p.id,
            name: p.name,
            context: p.context,
            document_count: COUNT(DISTINCT d),
            created_at: p.created_at
        } as person
        ORDER BY person.document_count DESC
        LIMIT $limit
        """
        result = tx.run(query, limit=limit)
        return [dict(record["person"]) for record in result]

    def get_locations(self, limit: int = 100) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_locations_tx, limit)
        finally:
            session.close()

    @staticmethod
    def _get_locations_tx(tx, limit: int) -> List[Dict]:
        query = """
        MATCH (l:Location)
        OPTIONAL MATCH (l)-[r:MENTIONED_IN]->(d:Document)
        RETURN l {
            id: l.id,
            name: l.name,
            context: l.context,
            document_count: COUNT(DISTINCT d),
            created_at: l.created_at
        } as location
        ORDER BY location.document_count DESC
        LIMIT $limit
        """
        result = tx.run(query, limit=limit)
        return [dict(record["location"]) for record in result]

    def get_official_titles(self, limit: int = 100) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_official_titles_tx, limit)
        finally:
            session.close()

    @staticmethod
    def _get_official_titles_tx(tx, limit: int) -> List[Dict]:
        query = """
        MATCH (o:OfficialTitle)
        OPTIONAL MATCH (o)-[r:MENTIONED_IN]->(d:Document)
        RETURN o {
            id: o.id,
            title: o.title,
            context: o.context,
            document_count: COUNT(DISTINCT d),
            created_at: o.created_at
        } as title
        ORDER BY title.document_count DESC
        LIMIT $limit
        """
        result = tx.run(query, limit=limit)
        return [dict(record["title"]) for record in result]

    def get_entity_documents(self, entity_type: str, entity_name: str) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(
                self._get_entity_documents_tx,
                entity_type, entity_name
            )
        finally:
            session.close()

    @staticmethod
    def _get_entity_documents_tx(tx, entity_type: str, entity_name: str) -> List[Dict]:
        label_map = {
            "PERSON": "Person",
            "LOCATION": "Location",
            "OFFICIAL_TITLE": "OfficialTitle"
        }
        label = label_map.get(entity_type, "Entity")
        name_prop = "title" if entity_type == "OFFICIAL_TITLE" else "name"

        query = f"""
        MATCH (e:{label} {{{name_prop}: $entity_name}})-[r:MENTIONED_IN]->(d:Document)
        RETURN d {{
            id: d.id,
            filename: d.filename,
            content: d.content,
            image_path: d.image_path,
            created_at: d.created_at,
            context: r.context
        }} as doc
        ORDER BY d.created_at DESC
        """
        result = tx.run(query, entity_name=entity_name)
        return [dict(record["doc"]) for record in result]

    def get_related_entities(self, entity_type: str, entity_name: str) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(
                self._get_related_entities_tx,
                entity_type, entity_name
            )
        finally:
            session.close()

    @staticmethod
    def _get_related_entities_tx(tx, entity_type: str, entity_name: str) -> List[Dict]:
        label_map = {
            "PERSON": "Person",
            "LOCATION": "Location",
            "OFFICIAL_TITLE": "OfficialTitle"
        }
        label = label_map.get(entity_type, "Entity")
        name_prop = "title" if entity_type == "OFFICIAL_TITLE" else "name"

        query = f"""
        MATCH (e:{label} {{{name_prop}: $entity_name}})-[r]-(related)
        WHERE related:Person OR related:Location OR related:OfficialTitle
        RETURN DISTINCT related, type(r) as rel_type, r.confidence as confidence
        """
        result = tx.run(query, entity_name=entity_name)
        
        entities = []
        for record in result:
            node = record["related"]
            entity_data = dict(node)
            entity_data["type"] = list(node.labels)[0]
            entity_data["relationship"] = record["rel_type"]
            entity_data["confidence"] = record["confidence"]
            entities.append(entity_data)
        
        return entities

    def search_entities(self, search_term: str, entity_types: List[str] = None) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(
                self._search_entities_tx,
                search_term,
                entity_types or ["PERSON", "LOCATION", "OFFICIAL_TITLE"]
            )
        finally:
            session.close()

    @staticmethod
    def _search_entities_tx(tx, search_term: str, entity_types: List[str]) -> List[Dict]:
        results = []
        
        if "PERSON" in entity_types:
            query = """
            MATCH (p:Person)
            WHERE p.name CONTAINS $search_term
            RETURN p {
                id: p.id,
                name: p.name,
                type: 'PERSON',
                context: p.context
            } as entity
            LIMIT 20
            """
            for record in tx.run(query, search_term=search_term):
                results.append(dict(record["entity"]))
        
        if "LOCATION" in entity_types:
            query = """
            MATCH (l:Location)
            WHERE l.name CONTAINS $search_term
            RETURN l {
                id: l.id,
                name: l.name,
                type: 'LOCATION',
                context: l.context
            } as entity
            LIMIT 20
            """
            for record in tx.run(query, search_term=search_term):
                results.append(dict(record["entity"]))
        
        if "OFFICIAL_TITLE" in entity_types:
            query = """
            MATCH (o:OfficialTitle)
            WHERE o.title CONTAINS $search_term
            RETURN o {
                id: o.id,
                title: o.title,
                type: 'OFFICIAL_TITLE',
                context: o.context
            } as entity
            LIMIT 20
            """
            for record in tx.run(query, search_term=search_term):
                results.append(dict(record["entity"]))
        
        return results

    def create_event(self, title: str, description: str = None, event_date: str = None, 
                     event_type: str = "life_event", location: str = None, source_doc_id: str = None) -> str:
        event_id = str(uuid.uuid4())
        session = self._get_session()
        if not session:
            return event_id

        try:
            session.execute_write(
                self._create_event_tx,
                event_id, title, description, event_date, event_type, location, source_doc_id
            )
        finally:
            session.close()
        
        return event_id

    @staticmethod
    def _create_event_tx(tx, event_id: str, title: str, description: str, event_date: str, 
                         event_type: str, location: str, source_doc_id: str):
        query = """
        CREATE (e:Event {
            id: $event_id,
            title: $title,
            description: $description,
            event_date: $event_date,
            event_type: $event_type,
            location: $location,
            source_doc_id: $source_doc_id,
            created_at: $created_at
        })
        """
        tx.run(
            query,
            event_id=event_id,
            title=title,
            description=description,
            event_date=event_date,
            event_type=event_type,
            location=location,
            source_doc_id=source_doc_id,
            created_at=datetime.utcnow().isoformat()
        )

    def link_person_to_event(self, person_name: str, event_id: str, role: str = "participant"):
        session = self._get_session()
        if not session:
            return

        try:
            session.execute_write(
                self._link_person_to_event_tx,
                person_name, event_id, role
            )
        finally:
            session.close()

    @staticmethod
    def _link_person_to_event_tx(tx, person_name: str, event_id: str, role: str):
        query = """
        MATCH (p:Person {name: $person_name})
        MATCH (e:Event {id: $event_id})
        MERGE (p)-[r:PARTICIPATED_IN]->(e)
        SET r.role = $role, r.created_at = $created_at
        """
        tx.run(
            query,
            person_name=person_name,
            event_id=event_id,
            role=role,
            created_at=datetime.utcnow().isoformat()
        )

    def get_person_events(self, person_name: str) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_person_events_tx, person_name)
        finally:
            session.close()

    @staticmethod
    def _get_person_events_tx(tx, person_name: str) -> List[Dict]:
        query = """
        MATCH (p:Person {name: $person_name})-[r:PARTICIPATED_IN]->(e:Event)
        OPTIONAL MATCH (e)-[:MENTIONED_IN]->(d:Document)
        RETURN e {
            id: e.id,
            title: e.title,
            description: e.description,
            event_date: e.event_date,
            event_type: e.event_type,
            location: e.location,
            source_doc_id: e.source_doc_id,
            role: r.role,
            document_filename: d.filename
        } as event
        ORDER BY e.event_date ASC
        """
        result = tx.run(query, person_name=person_name)
        events = []
        for record in result:
            event = dict(record["event"])
            event["related_entities"] = []
            events.append(event)
        return events

    def get_all_events(self, limit: int = 100) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_all_events_tx, limit)
        finally:
            session.close()

    @staticmethod
    def _get_all_events_tx(tx, limit: int) -> List[Dict]:
        query = """
        MATCH (e:Event)
        OPTIONAL MATCH (p:Person)-[r:PARTICIPATED_IN]->(e)
        RETURN e {
            id: e.id,
            title: e.title,
            description: e.description,
            event_date: e.event_date,
            event_type: e.event_type,
            location: e.location,
            participants: collect(DISTINCT p.name)
        } as event
        ORDER BY e.event_date ASC
        LIMIT $limit
        """
        result = tx.run(query, limit=limit)
        return [dict(record["event"]) for record in result]

    def get_event_related_entities(self, event_id: str) -> List[Dict]:
        session = self._get_session()
        if not session:
            return []

        try:
            return session.execute_read(self._get_event_related_entities_tx, event_id)
        finally:
            session.close()

    @staticmethod
    def _get_event_related_entities_tx(tx, event_id: str) -> List[Dict]:
        entities = []
        
        query = """
        MATCH (e:Event {id: $event_id})
        MATCH (p:Person)-[r:PARTICIPATED_IN]->(e)
        RETURN p {
            id: p.id,
            name: p.name,
            type: 'PERSON',
            role: r.role
        } as entity
        """
        result = tx.run(query, event_id=event_id)
        for record in result:
            entities.append(dict(record["entity"]))
        
        return entities

    def get_graph_stats(self) -> Dict:
        session = self._get_session()
        if not session:
            return {}

        try:
            return session.execute_read(self._get_graph_stats_tx)
        finally:
            session.close()

    @staticmethod
    def _get_graph_stats_tx(tx) -> Dict:
        result = tx.run("""
            MATCH (n)
            RETURN count(n) as total_nodes
        """)
        total_nodes = result.single()["total_nodes"]

        result = tx.run("""
            MATCH ()-[r]->()
            RETURN count(r) as total_relationships
        """)
        total_relationships = result.single()["total_relationships"]

        result = tx.run("""
            MATCH (d:Document)
            RETURN count(d) as document_count
        """)
        document_count = result.single()["document_count"]

        result = tx.run("""
            MATCH (p:Person)
            RETURN count(p) as person_count
        """)
        person_count = result.single()["person_count"]

        result = tx.run("""
            MATCH (l:Location)
            RETURN count(l) as location_count
        """)
        location_count = result.single()["location_count"]

        result = tx.run("""
            MATCH (o:OfficialTitle)
            RETURN count(o) as title_count
        """)
        title_count = result.single()["title_count"]

        result = tx.run("""
            MATCH (e:Event)
            RETURN count(e) as event_count
        """)
        event_count = result.single()["event_count"]

        return {
            "total_nodes": total_nodes,
            "total_relationships": total_relationships,
            "document_count": document_count,
            "person_count": person_count,
            "location_count": location_count,
            "official_title_count": title_count,
            "event_count": event_count
        }


db = Neo4jDatabase()


def get_database():
    return db
