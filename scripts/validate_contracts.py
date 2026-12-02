"""Dependency-free validator for the explicitly supported local schema subset."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def validate(value, schema, path="$"):
    supported = {"$schema", "$id", "title", "type", "const", "required", "properties", "additionalProperties", "pattern", "minLength", "minItems", "uniqueItems", "items"}
    if set(schema) - supported:
        raise ValueError(f"{path}: unsupported schema keywords")
    def require(ok, reason):
        if not ok:
            raise ValueError(f"{path}: {reason}")
    types = {"object": dict, "array": list, "string": str}
    if "type" in schema:
        require(schema["type"] in types and isinstance(value, types[schema["type"]]), "incorrect type")
    if "const" in schema:
        require(value == schema["const"], "incorrect constant")
    if isinstance(value, str):
        require(len(value) >= schema.get("minLength", 0), "string too short")
        if "pattern" in schema:
            require(re.search(schema["pattern"], value) is not None, "pattern mismatch")
    if isinstance(value, dict):
        require(set(schema.get("required", [])) <= value.keys(), "missing required fields")
        for key, item in value.items():
            rule = schema.get("properties", {}).get(key, schema.get("additionalProperties", True))
            require(rule is not False, "unexpected field: " + key)
            if isinstance(rule, dict):
                validate(item, rule, path + "." + key)
    if isinstance(value, list):
        require(len(value) >= schema.get("minItems", 0), "array too short")
        if schema.get("uniqueItems"):
            require(all(item not in value[:i] for i, item in enumerate(value)), "duplicate item")
        if "items" in schema:
            for i, item in enumerate(value):
                validate(item, schema["items"], f"{path}[{i}]")

def load_schema(name):
    if name not in ("publication-v1", "federation-config"):
        raise ValueError("unknown schema")
    return json.loads((ROOT / "schemas" / (name + ".schema.json")).read_text(encoding="utf-8"))

if __name__ == "__main__":
    validate(json.loads((ROOT / "federation.config.json").read_text(encoding="utf-8")), load_schema("federation-config"))
    print("Federation configuration validated")
