from pathlib import Path

import chromadb

from .config import CHROMA_PATH


# Validated empirically across two query difficulties: an easy case (0.66 relevant
# vs 1.43 irrelevant) and a harder, vaguer-phrasing case (1.32 relevant vs 1.44
# irrelevant). 1.35 sits just above the harder case's relevant cluster — tight
# enough to filter clearly irrelevant queries, loose enough to keep legitimate
# matches with softer phrasing.
RELEVANCE_THRESHOLD = 1.35


class RAGEngine:

    def __init__(self):

        Path(CHROMA_PATH).mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(path=CHROMA_PATH)

        # No embedding_function specified — Chroma uses its default
        # (ONNX MiniLM) semantic embedding model, not a hash-based
        # bag-of-words approximation.
        self.knowledge_collection = self.client.get_or_create_collection(
            name="weathergpt_knowledge"
        )
        self.historical_collection = self.client.get_or_create_collection(
            name="hyderabad_weather"
        )
        self.forecast_collection = self.client.get_or_create_collection(
            name="hyderabad_forecast"
        )

        self._seed_documents()

    def _seed_documents(self):

        documents = [
            {
                "id": "rainfall_bands",
                "text": (
                    "IMD rainfall classification includes heavy rainfall "
                    "at 64.5 mm or more, very heavy rainfall at 115.6 mm "
                    "or more, and extremely heavy rainfall at 204.5 mm "
                    "or more in a 24-hour period."
                ),
                "source": "IMD rainfall classification",
                "type": "knowledge",
            },
            {
                "id": "heatwave",
                "text": (
                    "A heatwave can create risks to human health, livestock, "
                    "agriculture, and water availability. During severe heat, "
                    "people should reduce exposure, stay hydrated, and follow "
                    "official local advisories."
                ),
                "source": "WeatherGPT heatwave guidance",
                "type": "knowledge",
            },
            {
                "id": "flood_protocol",
                "text": (
                    "During flooding or severe rainfall, avoid flood-prone "
                    "areas, move to safer elevated locations when necessary, "
                    "protect livestock and equipment, and follow official "
                    "emergency instructions."
                ),
                "source": "WeatherGPT disaster protocol",
                "type": "knowledge",
            },
            {
                "id": "cyclone_protocol",
                "text": (
                    "During cyclone or damaging wind conditions, secure loose "
                    "objects, protect crops and equipment, avoid exposed "
                    "areas, and follow official warnings."
                ),
                "source": "WeatherGPT disaster protocol",
                "type": "knowledge",
            },
            {
                "id": "agronomy",
                "text": (
                    "Farmers should consider rainfall, temperature, humidity, "
                    "wind, soil moisture, crop growth stage, and drainage when "
                    "making weather-sensitive agricultural decisions."
                ),
                "source": "General agronomy guidance",
                "type": "knowledge",
            },
        ]

        existing = self.knowledge_collection.get()
        existing_ids = set(existing.get("ids", []))
        new_documents = [d for d in documents if d["id"] not in existing_ids]

        if not new_documents:
            return

        self.knowledge_collection.add(
            ids=[d["id"] for d in new_documents],
            documents=[d["text"] for d in new_documents],
            metadatas=[{"source": d["source"], "type": d["type"]} for d in new_documents],
        )

    def add_documents(
        self,
        documents,
        collection_name="knowledge",
        source="Historical weather dataset",
        document_type="historical_weather",
    ):
        """
        Add multiple documents to a named collection: "knowledge",
        "historical", or "forecast".

        Each document must contain:
            {"id": "...", "text": "..."}
        """

        if not documents:
            return

        collection = {
            "knowledge": self.knowledge_collection,
            "historical": self.historical_collection,
            "forecast": self.forecast_collection,
        }[collection_name]

        existing = collection.get()
        existing_ids = set(existing.get("ids", []))
        new_documents = [d for d in documents if d["id"] not in existing_ids]

        if not new_documents:
            return

        collection.add(
            ids=[d["id"] for d in new_documents],
            documents=[d["text"] for d in new_documents],
            metadatas=[
                {
                    "source": d.get("source", source),
                    "type": d.get("type", document_type),
                }
                for d in new_documents
            ],
        )

    def replace_collection(self, collection_name, documents, metadatas):
        """
        Wipe and rebuild a collection fresh — used for forecast data,
        which goes stale daily and should always reflect the latest pull.
        """

        name_map = {
            "historical": "hyderabad_weather",
            "forecast": "hyderabad_forecast",
        }
        chroma_name = name_map[collection_name]

        try:
            self.client.delete_collection(chroma_name)
        except Exception:
            pass

        collection = self.client.get_or_create_collection(name=chroma_name)

        if collection_name == "historical":
            self.historical_collection = collection
        else:
            self.forecast_collection = collection

        if documents:
            collection.add(
                ids=[d["id"] for d in documents],
                documents=[d["text"] for d in documents],
                metadatas=metadatas,
            )

    def _query_one(self, collection, query, n_results):
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )
        documents = results.get("documents", [[]])[0] or []
        metadatas = results.get("metadatas", [[]])[0] or []
        distances = results.get("distances", [[]])[0] or []

        contexts = []
        for document, metadata, distance in zip(documents, metadatas, distances):
            if distance <= RELEVANCE_THRESHOLD:
                metadata = metadata or {}
                contexts.append(
                    {
                        "text": document,
                        "source": metadata.get("source")
                        or metadata.get("date")
                        or metadata.get("period", "knowledge base"),
                        "type": metadata.get("type", "knowledge"),
                        "distance": distance,
                    }
                )
        return contexts

    def retrieve_context(self, query, n_results=3):
        """
        Query across all three collections (general knowledge, historical
        weather, live forecast) and return only chunks that pass the
        relevance threshold, so irrelevant queries don't get padded with
        noise just because Chroma always returns top-k regardless of quality.
        """

        contexts = (
            self._query_one(self.knowledge_collection, query, n_results)
            + self._query_one(self.historical_collection, query, n_results)
            + self._query_one(self.forecast_collection, query, n_results)
        )
        return contexts

    def count_documents(self):
        return (
            len(self.knowledge_collection.get().get("ids", []))
            + len(self.historical_collection.get().get("ids", []))
            + len(self.forecast_collection.get().get("ids", []))
        )


rag_engine = RAGEngine()


def retrieve_context(query, n_results=3):
    return rag_engine.retrieve_context(query, n_results)