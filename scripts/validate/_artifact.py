"""Artifact hashing. Text is normalised (CRLF to LF, nothing else) before hashing."""
import hashlib
import json
import pathlib


def normalize_bytes(b):
    return b.replace(b"\r\n", b"\n")


def sha256_bytes(b):
    return hashlib.sha256(normalize_bytes(b)).hexdigest()


def sha256_file(path):
    return sha256_bytes(pathlib.Path(path).read_bytes())


def sha256_json(obj):
    data = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(data.encode("utf-8")).hexdigest()
