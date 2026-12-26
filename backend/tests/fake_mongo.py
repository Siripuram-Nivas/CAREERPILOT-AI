"""Minimal in-memory fakes for isolated tests.

These fakes are ONLY for unit tests. They support the small subset of
MongoDB operations used by CareerPilot AI endpoints and the seed script,
including unique-index enforcement, so tests can run without a MongoDB
server. They do NOT claim to test real MongoDB behavior.
"""

from copy import deepcopy
from typing import Any, Dict, List, Optional, Tuple

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

_MISSING = object()


def _get_field(doc: Dict[str, Any], field: str) -> Any:
    if "." not in field:
        return doc.get(field, _MISSING)
    current: Any = doc
    for part in field.split("."):
        if not isinstance(current, dict) or part not in current:
            return _MISSING
        current = current[part]
    return current


def _as_key_value(value: Any) -> Any:
    return None if value is _MISSING else value


def _match_condition(actual: Any, condition: Any) -> bool:
    if isinstance(condition, dict) and any(str(k).startswith("$") for k in condition):
        for op, expected in condition.items():
            if op == "$ne":
                if actual is not _MISSING and actual == expected:
                    return False
            elif op == "$in":
                if actual is _MISSING or actual not in expected:
                    return False
            elif op == "$exists":
                if (actual is not _MISSING) != bool(expected):
                    return False
            elif op == "$gt":
                if actual is _MISSING or not (actual > expected):
                    return False
            elif op == "$gte":
                if actual is _MISSING or not (actual >= expected):
                    return False
            elif op == "$lt":
                if actual is _MISSING or not (actual < expected):
                    return False
            elif op == "$lte":
                if actual is _MISSING or not (actual <= expected):
                    return False
            else:
                raise NotImplementedError(f"FakeMongo does not support operator {op}")
        return True
    if actual is _MISSING:
        return condition is None
    return actual == condition


def _matches(doc: Dict[str, Any], query: Optional[Dict[str, Any]]) -> bool:
    query = query or {}
    for field, condition in query.items():
        if field == "$and":
            if not all(_matches(doc, part) for part in condition):
                return False
            continue
        if field == "$or":
            if not any(_matches(doc, part) for part in condition):
                return False
            continue
        if not _match_condition(_get_field(doc, field), condition):
            return False
    return True


def _unique_fields(indexes: Dict[str, Dict[str, Any]], unique: bool) -> List[List[str]]:
    return [
        spec["fields"]
        for spec in indexes.values()
        if bool(spec.get("unique")) == unique
    ]


def _check_unique(docs: List[Dict[str, Any]], candidate: Dict[str, Any], indexes, skip_idx: Optional[int] = None):
    for spec in indexes.values():
        if not spec.get("unique"):
            continue
        key = tuple(_as_key_value(_get_field(candidate, f)) for f in spec["fields"])
        if all(v is None for v in key):
            continue
        for idx, existing in enumerate(docs):
            if skip_idx is not None and idx == skip_idx:
                continue
            other = tuple(_as_key_value(_get_field(existing, f)) for f in spec["fields"])
            if other == key:
                raise DuplicateKeyError("E11000 duplicate key error", 11000)


def _set_path(doc: Dict[str, Any], path: str, value: Any) -> None:
    """Set a (possibly dotted / array-indexed) field like MongoDB $set."""
    parts = path.split(".")
    current: Any = doc
    for part in parts[:-1]:
        if isinstance(current, list):
            current = current[int(part)]
        else:
            nxt = current.get(part)
            if not isinstance(nxt, (dict, list)):
                nxt = {}
                current[part] = nxt
            current = nxt
    last = parts[-1]
    if isinstance(current, list):
        current[int(last)] = deepcopy(value)
    else:
        current[last] = deepcopy(value)


def _apply_update_fields(doc: Dict[str, Any], update: Dict[str, Any], *, inserting: bool):
    for op, fields in update.items():
        if op == "$set":
            for key, value in fields.items():
                if "." in key:
                    _set_path(doc, key, value)
                else:
                    doc[key] = deepcopy(value)
        elif op == "$setOnInsert":
            if inserting:
                doc.update(deepcopy(fields))
        elif op == "$inc":
            for key, amount in fields.items():
                doc[key] = doc.get(key, 0) + amount
        elif op == "$push":
            for key, value in fields.items():
                doc.setdefault(key, []).append(deepcopy(value))
        elif op == "$unset":
            for key in fields:
                doc.pop(key, None)
        else:
            raise NotImplementedError(f"FakeMongo does not support update operator {op}")


def _upsert_document(docs: List[Dict[str, Any]], query: Dict[str, Any], update: Dict[str, Any], indexes) -> Dict[str, Any]:
    new_doc: Dict[str, Any] = {}
    for field, value in query.items():
        if field.startswith("$"):
            continue
        if isinstance(value, dict) and any(str(k).startswith("$") for k in value):
            continue
        new_doc[field] = deepcopy(value)
    if "_id" not in new_doc:
        new_doc["_id"] = ObjectId()
    _apply_update_fields(new_doc, update, inserting=True)
    _check_unique(docs, new_doc, indexes)
    docs.append(new_doc)
    return new_doc


# ---------------------------------------------------------------------------
# Async fake (FastAPI endpoints, Motor API subset)
# ---------------------------------------------------------------------------

class FakeInsertOneResult:
    def __init__(self, inserted_id):
        self.inserted_id = inserted_id
        self.acknowledged = True


class FakeUpdateResult:
    def __init__(self, matched_count=0, modified_count=0, upserted_id=None):
        self.matched_count = matched_count
        self.modified_count = modified_count
        self.upserted_id = upserted_id
        self.upserted_count = 1 if upserted_id is not None else 0
        self.acknowledged = True


class FakeDeleteResult:
    def __init__(self, deleted_count=0):
        self.deleted_count = deleted_count
        self.acknowledged = True


class FakeCursor:
    def __init__(self, docs: List[Dict[str, Any]]):
        self._docs = docs
        self._index = 0

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._index >= len(self._docs):
            raise StopAsyncIteration
        doc = deepcopy(self._docs[self._index])
        self._index += 1
        return doc

    def __iter__(self):
        return iter(deepcopy(self._docs))

    def sort(self, key_or_list, direction=None):
        if isinstance(key_or_list, str):
            keys = [(key_or_list, direction if direction is not None else 1)]
        else:
            keys = list(key_or_list)
        for key, order in reversed(keys):
            self._docs.sort(
                key=lambda d: (d.get(key) is None, d.get(key)),
                reverse=order == -1,
            )
        return self

    def limit(self, count: int):
        self._docs = self._docs[:count]
        return self


class FakeCollection:
    def __init__(self, name: str):
        self.name = name
        self.docs: List[Dict[str, Any]] = []
        self.indexes: Dict[str, Dict[str, Any]] = {}

    async def create_index(self, keys, **options):
        if isinstance(keys, str):
            keys = [(keys, 1)]
        fields = [k if isinstance(k, str) else k[0] for k in keys]
        name = options.get("name") or "_".join(f"{f}_{1}" for f in fields)
        self.indexes[name] = {"fields": fields, "unique": bool(options.get("unique", False))}
        return name

    async def insert_one(self, document: Dict[str, Any]):
        doc = deepcopy(document)
        doc.setdefault("_id", ObjectId())
        _check_unique(self.docs, doc, self.indexes)
        self.docs.append(doc)
        return FakeInsertOneResult(doc["_id"])

    async def find_one(self, query: Optional[Dict[str, Any]] = None):
        for doc in self.docs:
            if _matches(doc, query):
                return deepcopy(doc)
        return None

    def find(self, query: Optional[Dict[str, Any]] = None):
        return FakeCursor([deepcopy(d) for d in self.docs if _matches(d, query)])

    async def update_one(self, query, update, upsert=False):
        for idx, doc in enumerate(self.docs):
            if _matches(doc, query):
                updated = deepcopy(doc)
                _apply_update_fields(updated, update, inserting=False)
                _check_unique(self.docs, updated, self.indexes, skip_idx=idx)
                self.docs[idx] = updated
                return FakeUpdateResult(matched_count=1, modified_count=1)
        if upsert:
            new_doc = _upsert_document(self.docs, query, update, self.indexes)
            return FakeUpdateResult(matched_count=0, modified_count=0, upserted_id=new_doc["_id"])
        return FakeUpdateResult()

    async def delete_one(self, query):
        for idx, doc in enumerate(self.docs):
            if _matches(doc, query):
                del self.docs[idx]
                return FakeDeleteResult(1)
        return FakeDeleteResult(0)

    async def count_documents(self, query=None):
        return sum(1 for d in self.docs if _matches(d, query))


class FakeDatabase:
    """Async fake database: attribute or item access creates collections."""

    def __init__(self, collection_names=None):
        object.__setattr__(self, "_collections", {})
        for name in collection_names or []:
            self.collection(name)

    def collection(self, name: str) -> FakeCollection:
        collections = object.__getattribute__(self, "_collections")
        if name not in collections:
            collections[name] = FakeCollection(name)
        return collections[name]

    def __getattr__(self, name: str) -> FakeCollection:
        if name.startswith("_"):
            raise AttributeError(name)
        return self.collection(name)

    def __getitem__(self, name: str) -> FakeCollection:
        return self.collection(name)

    def drop_database(self):
        for collection in self._collections.values():
            collection.docs.clear()


# ---------------------------------------------------------------------------
# Sync fake (seed script using PyMongo bulk_write subset)
# ---------------------------------------------------------------------------

class FakeBulkWriteResult:
    def __init__(self):
        self.upserted_count = 0
        self.matched_count = 0
        self.modified_count = 0
        self.upserted_ids = {}


class FakeSyncCollection:
    def __init__(self, name: str):
        self.name = name
        self.docs: List[Dict[str, Any]] = []
        self.indexes: Dict[str, Dict[str, Any]] = {}

    def create_index(self, keys, **options):
        if isinstance(keys, str):
            keys = [(keys, 1)]
        fields = [k if isinstance(k, str) else k[0] for k in keys]
        name = options.get("name") or "_".join(f"{f}_1" for f in fields)
        self.indexes[name] = {"fields": fields, "unique": bool(options.get("unique", False))}
        # Check existing duplicates like a real unique index build would.
        if self.indexes[name]["unique"]:
            seen = set()
            for doc in self.docs:
                key = tuple(_as_key_value(_get_field(doc, f)) for f in fields)
                if key in seen:
                    raise DuplicateKeyError("E11000 duplicate key error", 11000)
                seen.add(key)
        return name

    def create_indexes(self, models):
        return [self.create_index(m.document["key"].items() if hasattr(m, "document") else m, **{}) for m in models]

    def insert_one(self, document: Dict[str, Any]):
        doc = deepcopy(document)
        doc.setdefault("_id", ObjectId())
        _check_unique(self.docs, doc, self.indexes)
        self.docs.append(doc)
        return FakeInsertOneResult(doc["_id"])

    def find_one(self, query=None):
        for doc in self.docs:
            if _matches(doc, query):
                return deepcopy(doc)
        return None

    def count_documents(self, query=None):
        return sum(1 for d in self.docs if _matches(d, query))

    def bulk_write(self, operations, ordered=True):
        result = FakeBulkWriteResult()
        for op_index, op in enumerate(operations):
            query = op._filter
            update = op._doc
            upsert = bool(getattr(op, "_upsert", False))
            matched_idx = next(
                (idx for idx, doc in enumerate(self.docs) if _matches(doc, query)),
                None,
            )
            if matched_idx is not None:
                result.matched_count += 1
                updated = deepcopy(self.docs[matched_idx])
                _apply_update_fields(updated, update, inserting=False)
                _check_unique(self.docs, updated, self.indexes, skip_idx=matched_idx)
                self.docs[matched_idx] = updated
                result.modified_count += 1
            elif upsert:
                new_doc = _upsert_document(self.docs, query, update, self.indexes)
                result.upserted_count += 1
                result.upserted_ids[op_index] = new_doc["_id"]
            else:
                continue
        return result


class FakeSyncDatabase:
    def __init__(self, collection_names=None):
        object.__setattr__(self, "_collections", {})
        for name in collection_names or []:
            self.collection(name)

    def collection(self, name: str) -> FakeSyncCollection:
        collections = object.__getattribute__(self, "_collections")
        if name not in collections:
            collections[name] = FakeSyncCollection(name)
        return collections[name]

    def __getattr__(self, name: str) -> FakeSyncCollection:
        if name.startswith("_"):
            raise AttributeError(name)
        return self.collection(name)

    def __getitem__(self, name: str) -> FakeSyncCollection:
        return self.collection(name)
