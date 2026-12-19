"""Recursive-descent Excel formula parser. Never evaluates."""
import re
from .lexer import tokenize
from .ast import Num, Str, BoolLit, ErrLit, RefNode, RangeNode, NameNode, Unary, Binary, Percent, FuncCall, UnsupportedNode
from ..errors import ParseError
from ..xlsx.refs import col_to_num

CELL_WORD_RE = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)(\d{1,7})$")
COL_WORD_RE = re.compile(r"^(\$?)([A-Za-z]{1,3})(\$?)$")
ROW_WORD_RE = re.compile(r"^(\$?)(\d{1,7})(\$?)$")

class FormulaParseError(ParseError):
    def __init__(self, message, pos=0):
        super().__init__(message, location=f"offset {pos}")
        self.pos = pos

def normalize_func_name(raw):
    n = raw.strip()
    # Strip _xlfn. / _xlfn._xlws. prefixes (case-insensitive)
    low = n.lower()
    for p in ("_xlfn._xlws.", "_xlfn.", "_xlws."):
        if low.startswith(p):
            n = n[len(p):]
            break
    return n.upper()

class Parser:
    def __init__(self, src):
        self.src = src
        try:
            self.toks = tokenize(src)
        except ValueError as e:
            raise FormulaParseError(str(e)) from e
        self.i = 0
        self.depth = 0

    def peek(self, k=0):
        j = min(self.i + k, len(self.toks) - 1)
        return self.toks[j]
    def next(self):
        t = self.toks[self.i]
        if self.i < len(self.toks) - 1:
            self.i += 1
        return t
    def accept(self, kind, text=None):
        t = self.peek()
        if t.kind == kind and (text is None or t.text == text):
            self.next(); return t
        return None
    def expect(self, kind, text=None):
        t = self.peek()
        if t.kind != kind or (text is not None and t.text != text):
            raise FormulaParseError(f"Expected {text or kind} at {t.pos}, found {t.text!r}", t.pos)
        return self.next()

    def parse(self):
        node = self.parse_compare()
        t = self.peek()
        if t.kind != "EOF":
            raise FormulaParseError(f"Unexpected token {t.text!r} at {t.pos}", t.pos)
        return node

    def parse_compare(self):
        left = self.parse_concat()
        while self.peek().kind == "OP" and self.peek().text in ("=", "<>", "<=", ">=", "<", ">"):
            op = self.next()
            right = self.parse_concat()
            left = Binary(op.text, left, right, op.pos)
        return left

    def parse_concat(self):
        left = self.parse_add()
        while self.peek().kind == "OP" and self.peek().text == "&":
            op = self.next()
            right = self.parse_add()
            left = Binary("&", left, right, op.pos)
        return left

    def parse_add(self):
        left = self.parse_mul()
        while self.peek().kind == "OP" and self.peek().text in ("+", "-"):
            op = self.next()
            right = self.parse_mul()
            left = Binary(op.text, left, right, op.pos)
        return left

    def parse_mul(self):
        left = self.parse_power()
        while self.peek().kind == "OP" and self.peek().text in ("*", "/"):
            op = self.next()
            right = self.parse_power()
            left = Binary(op.text, left, right, op.pos)
        return left

    def parse_power(self):
        # Excel: unary binds tighter than ^; ^ is left-associative.
        left = self.parse_unary()
        while self.peek().kind == "OP" and self.peek().text == "^":
            op = self.next()
            right = self.parse_unary()
            left = Binary("^", left, right, op.pos)
        return left

    def parse_unary(self):
        self.depth += 1
        if self.depth > 200:
            raise FormulaParseError("Formula nesting too deep", self.peek().pos)
        try:
            t = self.peek()
            if t.kind == "OP" and t.text in ("-", "+"):
                self.next()
                expr = self.parse_unary()
                return Unary(t.text, expr, t.pos)
            node = self.parse_postfix()
            return node
        finally:
            self.depth -= 1

    def parse_postfix(self):
        node = self.parse_primary()
        while self.peek().kind == "PERCENT":
            t = self.next()
            node = Percent(node, t.pos)
        return node

    def parse_primary(self):
        t = self.peek()
        if t.kind == "NUM":
            # Whole-row range 1:1 ?
            if self.peek(1).kind == "COLON" and self.peek(2).kind == "NUM":
                # Ensure rows look like row refs (integers)
                if re.fullmatch(r"\d+", t.text) and re.fullmatch(r"\d+", self.peek(2).text):
                    self.next(); self.next(); t2 = self.next()
                    return RangeNode(None, int(t.text), None, int(t2.text), None, whole_row=True, pos=t.pos)
            self.next()
            try:
                return Num(float(t.text), t.pos)
            except ValueError:
                raise FormulaParseError(f"Bad number {t.text!r}", t.pos)
        if t.kind == "STR":
            self.next(); return Str(t.text, t.pos)
        if t.kind == "ERR":
            self.next(); return ErrLit(t.text, t.pos)
        if t.kind == "LPAREN":
            self.next()
            node = self.parse_compare()
            self.expect("RPAREN")
            return node
        if t.kind == "LBRACE":
            # Array constant -> unsupported; consume to matching brace.
            start = t.pos
            depth = 0
            buf = []
            while True:
                tk = self.next()
                buf.append(tk.text)
                if tk.kind == "LBRACE": depth += 1
                elif tk.kind == "RBRACE":
                    depth -= 1
                    if depth == 0: break
                elif tk.kind == "EOF":
                    raise FormulaParseError("Unterminated array constant", start)
            return UnsupportedNode("array", start, "".join(buf))
        if t.kind == "QNAME":
            # Quoted sheet name must be followed by !
            name_tok = self.next()
            if self.peek().kind != "BANG":
                raise FormulaParseError(f"Quoted name {name_tok.text!r} not followed by '!'", name_tok.pos)
            self.next()  # BANG
            return self._parse_ref_after_sheet(name_tok.text, name_tok.pos)
        if t.kind == "WORD":
            word = t.text
            # Function call?
            if self.peek(1).kind == "LPAREN":
                self.next(); self.next()  # word, (
                args = []
                if self.peek().kind != "RPAREN":
                    while True:
                        if self.peek().kind in ("COMMA", "RPAREN"):
                            args.append(None)  # empty arg
                        else:
                            args.append(self.parse_compare())
                        if self.peek().kind == "COMMA":
                            self.next(); continue
                        break
                self.expect("RPAREN")
                return FuncCall(normalize_func_name(word), args, word, t.pos)
            # Sheet-qualified? WORD ! ...
            if self.peek(1).kind == "BANG":
                # 3-D ref? WORD COLON WORD BANG handled below (peek1 is COLON not BANG) so plain sheet here.
                self.next(); self.next()
                return self._parse_ref_after_sheet(word, t.pos)
            # 3-D ref: WORD COLON WORD BANG ref
            if self.peek(1).kind == "COLON" and self.peek(2).kind == "WORD" and self.peek(3).kind == "BANG":
                start = t.pos
                self.next(); self.next(); self.next(); self.next()
                # consume the trailing ref tokens roughly
                self._consume_refpart()
                return UnsupportedNode("3d-ref", start, "3D")
            # Range? WORD COLON (WORD|NUM)
            if self.peek(1).kind == "COLON":
                # Try range with current sheet None
                return self._parse_range_or_ref(None, t)
            # Boolean?
            up = word.upper()
            if up == "TRUE":
                self.next(); return BoolLit(True, t.pos)
            if up == "FALSE":
                self.next(); return BoolLit(False, t.pos)
            # Structured ref bracket token?
            if word.startswith("[") or word.startswith("Table"):
                self.next()
                # consume bracket following e.g. Table1[Col]
                if self.peek().kind == "WORD" and self.peek().text.startswith("["):
                    self.next()
                return UnsupportedNode("structured-ref", t.pos, word)
            # Cell ref?
            m = CELL_WORD_RE.match(word)
            if m:
                self.next()
                row = int(m.group(4)); col = col_to_num(m.group(2))
                return RefNode(None, row, col, bool(m.group(3)), bool(m.group(1)), t.pos)
            # Whole col/row single? Only valid as range; bare col is not a ref -> name
            # Defined name
            self.next()
            return NameNode(word, t.pos)
        raise FormulaParseError(f"Unexpected token {t.text!r} at {t.pos}", t.pos)

    def _consume_refpart(self):
        # Consume WORD (possibly with COLON WORD) after BANG.
        if self.peek().kind in ("WORD", "NUM"):
            self.next()
            if self.peek().kind == "COLON":
                self.next()
                if self.peek().kind in ("WORD", "NUM"):
                    self.next()

    def _parse_ref_after_sheet(self, sheet, pos):
        # Current token is refpart start (WORD or NUM for row ranges).
        return self._parse_range_or_ref(sheet, self.peek(), sheet_pos=pos)

    def _parse_range_or_ref(self, sheet, first_tok, sheet_pos=0):
        """Parse refpart starting at current token; first_tok already peeked (not consumed for sheet case handled by caller?)."""
        t = self.peek()
        # Whole-row range starting with NUM (only with sheet prefix, e.g. Sheet!1:1)
        if t.kind == "NUM" and re.fullmatch(r"\d+", t.text) and self.peek(1).kind == "COLON" and self.peek(2).kind == "NUM":
            self.next(); self.next(); t2 = self.next()
            return RangeNode(sheet, int(t.text), None, int(t2.text), None, whole_row=True, pos=t.pos)
        if t.kind != "WORD":
            raise FormulaParseError(f"Expected cell reference after sheet, found {t.text!r}", t.pos)
        word = t.text
        # Range?
        if self.peek(1).kind == "COLON":
            t2 = self.peek(2)
            # col:col, row:row (row words are NUM handled above; here WORD could be $1? lexed as WORD? $1 starts with $ -> WORD. Handle.)
            a_col = COL_WORD_RE.match(word)
            b_col = COL_WORD_RE.match(t2.text) if t2.kind == "WORD" else None
            if a_col and b_col and t2.kind == "WORD" and not CELL_WORD_RE.match(word):
                self.next(); self.next(); self.next()
                return RangeNode(sheet, None, col_to_num(a_col.group(2)), None, col_to_num(b_col.group(2)),
                                 abs_c1=bool(a_col.group(1)), abs_c2=bool(b_col.group(1)), whole_col=True, pos=t.pos)
            a_row = ROW_WORD_RE.match(word)
            b_row = ROW_WORD_RE.match(t2.text) if t2.kind == "WORD" else None
            if a_row and b_row and t2.kind == "WORD":
                self.next(); self.next(); self.next()
                return RangeNode(sheet, int(a_row.group(2)), None, int(b_row.group(2)), None,
                                 abs_r1=bool(a_row.group(1)), abs_r2=bool(b_row.group(1)), whole_row=True, pos=t.pos)
            # cell:cell
            ma = CELL_WORD_RE.match(word)
            mb = CELL_WORD_RE.match(t2.text) if t2.kind == "WORD" else None
            if ma and mb:
                self.next(); self.next(); self.next()
                return RangeNode(sheet, int(ma.group(4)), col_to_num(ma.group(2)), int(mb.group(4)), col_to_num(mb.group(2)), abs_r1=bool(ma.group(3)), abs_c1=bool(ma.group(1)), abs_r2=bool(mb.group(3)), abs_c2=bool(mb.group(1)), pos=t.pos)
            raise FormulaParseError("Invalid range reference", t.pos)
        m = CELL_WORD_RE.match(word)
        if m:
            self.next()
            return RefNode(sheet, int(m.group(4)), col_to_num(m.group(2)), bool(m.group(3)), bool(m.group(1)), t.pos)
        raise FormulaParseError(f"Invalid reference {word!r}", t.pos)

def parse_formula(src):
    """Parse formula text without leading '='. Returns AST node."""
    if src is None:
        raise FormulaParseError("Empty formula")
    s = src.strip()
    if s.startswith("="):
        s = s[1:]
    if not s:
        raise FormulaParseError("Empty formula")
    return Parser(s).parse()
