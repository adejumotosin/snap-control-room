from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from tools.utils import env, write_jsonl


class LocalVectorStore:
    def __init__(self, output_path: str | Path) -> None:
        self.output_path = Path(output_path)

    def upsert(self, records: Iterable[dict[str, Any]]) -> int:
        return write_jsonl(records, self.output_path)


class MilvusVectorStore:
    def __init__(self, collection_name: str, dimension: int) -> None:
        try:
            from pymilvus import DataType, MilvusClient
        except ImportError as exc:
            raise RuntimeError(
                "Install the database extra first: python -m pip install -e '.[databases]'"
            ) from exc
        self.client = MilvusClient(uri=f"http://{env('MILVUS_HOST', 'localhost')}:{env('MILVUS_PORT', '19530')}")
        self.collection_name = collection_name
        if not self.client.has_collection(collection_name=collection_name):
            schema = self.client.create_schema(auto_id=False, enable_dynamic_field=True)
            schema.add_field(field_name="id", datatype=DataType.VARCHAR, is_primary=True, max_length=96)
            schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=dimension)
            schema.add_field(field_name="text", datatype=DataType.VARCHAR, max_length=65535)
            self.client.create_collection(collection_name=collection_name, schema=schema)

    def upsert(self, records: Iterable[dict[str, Any]]) -> int:
        values = list(records)
        if values:
            self.client.upsert(collection_name=self.collection_name, data=values)
        return len(values)


class Neo4jEvidenceGraph:
    def __init__(self) -> None:
        try:
            from neo4j import GraphDatabase
        except ImportError as exc:
            raise RuntimeError(
                "Install the database extra first: python -m pip install -e '.[databases]'"
            ) from exc
        self.driver = GraphDatabase.driver(
            env("NEO4J_URI", "bolt://localhost:7687"),
            auth=(env("NEO4J_USER", "neo4j"), env("NEO4J_PASSWORD")),
        )

    def close(self) -> None:
        self.driver.close()

    def upsert_chunks(self, chunks: Iterable[dict[str, Any]]) -> int:
        values = list(chunks)
        query = """
        UNWIND $rows AS row
        MERGE (d:Document {id: row.document_id})
          ON CREATE SET d.title = row.title, d.source = row.source
        MERGE (c:Chunk {id: row.id})
          SET c.text = row.text, c.ordinal = row.ordinal
        MERGE (d)-[:HAS_CHUNK]->(c)
        FOREACH (tag IN row.tags |
          MERGE (t:Tag {name: tag})
          MERGE (c)-[:TAGGED_WITH]->(t))
        """
        with self.driver.session() as session:
            session.run(query, rows=values).consume()
        return len(values)

