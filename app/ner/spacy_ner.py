import re
from typing import List, Dict, Tuple
import spacy
from spacy.tokens import Doc, Span
from spacy.matcher import Matcher, PhraseMatcher
from app.config import settings


OFFICIAL_TITLES = [
    "宰相", "丞相", "太尉", "御史大夫", "太师", "太傅", "太保",
    "尚书", "侍郎", "郎中", "刺史", "太守", "县令", "知县",
    "总督", "巡抚", "布政使", "按察使", "知府", "知州",
    "将军", "都督", "元帅", "校尉", "都尉",
    "翰林", "学士", "编修", "检讨", "侍读", "侍讲",
    "御史", "给事中", "通政使", "大理寺卿", "太常寺卿",
    "太子太师", "太子太傅", "太子太保", "少师", "少傅", "少保",
    "大学士", "协办大学士", "军机大臣", "章京",
    "总督", "提督", "总兵", "副将", "参将", "游击",
    "布政使司", "按察使司", "道员", "盐运使",
    "司礼监", "秉笔太监", "掌印太监",
    "锦衣卫指挥使", "东厂提督", "西厂提督",
    "国师", "法师", "天师",
    "王", "公", "侯", "伯", "子", "男",
    "皇帝", "陛下", "皇上", "太上皇", "太后", "皇后", "太子", "公主"
]


class ChineseNER:
    def __init__(self):
        self.nlp = None
        self.matcher = None
        self.phrase_matcher = None
        self._load_model()
        self._setup_matchers()

    def _load_model(self):
        try:
            self.nlp = spacy.load(settings.SPACY_MODEL)
        except OSError:
            print(f"Model {settings.SPACY_MODEL} not found. Using default Chinese model.")
            try:
                self.nlp = spacy.load("zh_core_web_sm")
            except OSError:
                raise RuntimeError(
                    "No Chinese spaCy model found. "
                    "Please install with: python -m spacy download zh_core_web_sm"
                )

    def _setup_matchers(self):
        self.matcher = Matcher(self.nlp.vocab)
        self.phrase_matcher = PhraseMatcher(self.nlp.vocab, attr="TEXT")
        
        patterns = []
        for title in OFFICIAL_TITLES:
            patterns.append(self.nlp.make_doc(title))
        self.phrase_matcher.add("OFFICIAL_TITLE", patterns)

    def _extract_persons(self, doc: Doc) -> List[Dict]:
        persons = []
        seen = set()
        
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                key = (ent.text, ent.start_char, ent.end_char)
                if key not in seen:
                    seen.add(key)
                    persons.append({
                        "text": ent.text,
                        "type": "PERSON",
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "context": self._get_context(doc.text, ent.start_char, ent.end_char)
                    })
        
        return persons

    def _extract_locations(self, doc: Doc) -> List[Dict]:
        locations = []
        seen = set()
        
        for ent in doc.ents:
            if ent.label_ in ("GPE", "LOC", "FAC"):
                key = (ent.text, ent.start_char, ent.end_char)
                if key not in seen:
                    seen.add(key)
                    locations.append({
                        "text": ent.text,
                        "type": "LOCATION",
                        "start": ent.start_char,
                        "end": ent.end_char,
                        "context": self._get_context(doc.text, ent.start_char, ent.end_char)
                    })
        
        return locations

    def _extract_official_titles(self, doc: Doc) -> List[Dict]:
        titles = []
        seen = set()
        
        matches = self.phrase_matcher(doc)
        for match_id, start, end in matches:
            span = doc[start:end]
            key = (span.text, span.start_char, span.end_char)
            if key not in seen:
                seen.add(key)
                titles.append({
                    "text": span.text,
                    "type": "OFFICIAL_TITLE",
                    "start": span.start_char,
                    "end": span.end_char,
                    "context": self._get_context(doc.text, span.start_char, span.end_char)
                })
        
        return titles

    def _get_context(self, text: str, start: int, end: int, window: int = 20) -> str:
        context_start = max(0, start - window)
        context_end = min(len(text), end + window)
        return text[context_start:context_end]

    def extract_entities(self, text: str) -> Dict[str, List[Dict]]:
        if not text or not text.strip():
            return {"persons": [], "locations": [], "official_titles": []}
        
        doc = self.nlp(text)
        
        return {
            "persons": self._extract_persons(doc),
            "locations": self._extract_locations(doc),
            "official_titles": self._extract_official_titles(doc)
        }

    def extract_all_entities(self, text: str) -> List[Dict]:
        entities = self.extract_entities(text)
        all_entities = []
        all_entities.extend(entities["persons"])
        all_entities.extend(entities["locations"])
        all_entities.extend(entities["official_titles"])
        return sorted(all_entities, key=lambda x: x["start"])

    def extract_relationships(self, text: str) -> List[Dict]:
        entities = self.extract_all_entities(text)
        relationships = []
        
        for i, ent1 in enumerate(entities):
            for ent2 in entities[i+1:]:
                distance = abs(ent1["start"] - ent2["start"])
                if distance < 100:
                    relationships.append({
                        "source": ent1,
                        "target": ent2,
                        "type": f"{ent1['type']}_{ent2['type']}",
                        "confidence": max(0.3, 1.0 - distance / 200)
                    })
        
        return relationships


ner_extractor = ChineseNER()


def get_ner_extractor():
    return ner_extractor
