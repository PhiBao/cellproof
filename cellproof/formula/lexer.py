"""Formula tokenizer."""
import re
from dataclasses import dataclass

@dataclass
class Token:
    kind: str  # NUM STR ERR WORD QNAME OP LPAREN RPAREN COMMA COLON BANG PERCENT EOF LBRACE RBRACE SEMI
    text: str
    pos: int

ERR_RE = re.compile(r"#(DIV/0!|VALUE!|REF!|NAME\?|NUM!|N/A|NULL!)", re.I)
NUM_RE = re.compile(r"(?:\d+\.\d*|\.\d+|\d+)(?:[eE][+-]?\d+)?")
WORD_RE = re.compile(r"[A-Za-z_$\\][A-Za-z0-9_.$\\]*")

def tokenize(src):
    toks = []
    i, n = 0, len(src)
    while i < n:
        ch = src[i]
        if ch in " \t\r\n":
            i += 1
            continue
        if ch == '"':
            j = i + 1
            buf = []
            while j < n:
                if src[j] == '"':
                    if j + 1 < n and src[j + 1] == '"':
                        buf.append('"'); j += 2; continue
                    j += 1; break
                buf.append(src[j]); j += 1
            else:
                raise ValueError(f"Unterminated string at {i}")
            toks.append(Token("STR", "".join(buf), i)); i = j; continue
        if ch == "'":
            j = i + 1
            buf = []
            closed = False
            while j < n:
                if src[j] == "'":
                    if j + 1 < n and src[j + 1] == "'":
                        buf.append("'"); j += 2; continue
                    closed = True; j += 1; break
                buf.append(src[j]); j += 1
            if not closed:
                raise ValueError(f"Unterminated quoted name at {i}")
            # Must be followed by ! to be a sheet name; caller (parser) checks. Emit QNAME.
            toks.append(Token("QNAME", "".join(buf), i)); i = j; continue
        if ch == "#":
            m = ERR_RE.match(src, i)
            if m:
                toks.append(Token("ERR", m.group(0).upper().replace("DIV/0!", "#DIV/0!") if False else m.group(0), i))
                # Normalize: keep as written uppercase except #N/A etc.
                toks[-1].text = _norm_err(m.group(0))
                i = m.end(); continue
            raise ValueError(f"Unexpected '#' at {i}")
        if ch.isdigit() or (ch == "." and i + 1 < n and src[i + 1].isdigit()):
            m = NUM_RE.match(src, i)
            toks.append(Token("NUM", m.group(0), i)); i = m.end(); continue
        two = src[i:i + 2]
        if two in ("<=", ">=", "<>"):
            toks.append(Token("OP", two, i)); i += 2; continue
        if ch in "+-*/^&=<>":
            toks.append(Token("OP", ch, i)); i += 1; continue
        if ch == "(":
            toks.append(Token("LPAREN", ch, i)); i += 1; continue
        if ch == ")":
            toks.append(Token("RPAREN", ch, i)); i += 1; continue
        if ch == ",":
            toks.append(Token("COMMA", ch, i)); i += 1; continue
        if ch == ":":
            toks.append(Token("COLON", ch, i)); i += 1; continue
        if ch == "!":
            toks.append(Token("BANG", ch, i)); i += 1; continue
        if ch == "%":
            toks.append(Token("PERCENT", ch, i)); i += 1; continue
        if ch == "{":
            toks.append(Token("LBRACE", ch, i)); i += 1; continue
        if ch == "}":
            toks.append(Token("RBRACE", ch, i)); i += 1; continue
        if ch == ";":
            toks.append(Token("SEMI", ch, i)); i += 1; continue
        if ch == "[":
            # structured ref start: consume bracketed [...] as one WORD-ish token for parser to mark unsupported
            j = src.find("]", i)
            if j == -1:
                raise ValueError(f"Unterminated '[' at {i}")
            toks.append(Token("WORD", src[i:j + 1], i)); i = j + 1; continue
        m = WORD_RE.match(src, i)
        if m:
            toks.append(Token("WORD", m.group(0), i)); i = m.end(); continue
        raise ValueError(f"Unexpected character {ch!r} at {i}")
    toks.append(Token("EOF", "", n))
    return toks

def _norm_err(s):
    u = s.upper()
    return "#" + u[1:] if not u.startswith("#") else u
