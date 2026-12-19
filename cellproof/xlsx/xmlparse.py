"""Safe XML parsing: reject DTD/ENTITY, no external resolution."""
import xml.etree.ElementTree as ET
from ..errors import InputError

def safe_parse(data: bytes, what="XML part"):
    low = data[:4096].lower()
    if b"<!doctype" in low or b"<!entity" in low:
        raise InputError(f"{what} uses DTD/ENTITY declarations (rejected for safety)")
    try:
        return ET.fromstring(data)
    except ET.ParseError as e:
        raise InputError(f"Malformed XML in {what}: {e}") from e

def local(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag

def children(el, name):
    return [c for c in list(el) if local(c.tag) == name]

def child(el, name):
    for c in list(el):
        if local(c.tag) == name:
            return c
    return None

def attr(el, name):
    if el is None:
        return None
    if name in el.attrib:
        return el.attrib[name]
    for k, v in el.attrib.items():
        if local(k) == name:
            return v
    return None
