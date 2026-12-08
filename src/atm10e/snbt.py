"""Lossless SNBT for FTB Quests files: read, edit as Python, write back.

Numbers keep their exact source token (1.5d, 0.8f, 16, 3L) as Num, so a file read and
written again keeps its types. Compounds are dicts (insertion order kept), lists are
lists, typed arrays ([I; 1, 2]) are TypedList.
"""
import re


class Num(str):
    """A number exactly as written, e.g. '1.5d'. value gives the Python number."""

    @property
    def value(self):
        t = re.sub(r"[bBsSlLfFdD]$", "", self)
        return float(t) if ("." in t or "e" in t.lower() or self[-1:] in "dDfF") else int(t)


class TypedList(list):
    def __init__(self, kind, items=()):
        super().__init__(items)
        self.kind = kind


_NUM = re.compile(r"-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?[bBsSlLfFdD]?$")
_BARE_KEY = re.compile(r"^[A-Za-z0-9_.+-]+$")


class _Reader:
    def __init__(self, text):
        self.s, self.i, self.n = text, 0, len(text)

    def ws(self):
        s, n = self.s, self.n
        while self.i < n:
            c = s[self.i]
            if c in " \t\r\n,":
                self.i += 1
            elif s.startswith("//", self.i):
                while self.i < n and s[self.i] != "\n":
                    self.i += 1
            else:
                break

    def value(self):
        self.ws()
        c = self.s[self.i]
        if c == "{":
            return self.compound()
        if c == "[":
            return self.list()
        if c in "\"'":
            return self.string()
        w = self.word()
        if w == "true":
            return True
        if w == "false":
            return False
        if _NUM.match(w):
            return Num(w)
        return w  # unquoted string

    def compound(self):
        self.i += 1
        out = {}
        while True:
            self.ws()
            if self.s[self.i] == "}":
                self.i += 1
                return out
            key = self.string() if self.s[self.i] in "\"'" else self.word()
            self.ws()
            assert self.s[self.i] == ":", "expected ':' at %d" % self.i
            self.i += 1
            out[key] = self.value()

    def list(self):
        self.i += 1
        m = re.match(r"\s*([BIL])\s*;", self.s[self.i:self.i + 8])
        out = TypedList(m.group(1)) if m else []
        if m:
            self.i += m.end()
        while True:
            self.ws()
            if self.s[self.i] == "]":
                self.i += 1
                return out
            out.append(self.value())

    def string(self):
        q = self.s[self.i]
        self.i += 1
        buf = []
        while True:
            c = self.s[self.i]
            if c == "\\":
                nxt = self.s[self.i + 1]
                buf.append({"n": "\n", "t": "\t"}.get(nxt, nxt))
                self.i += 2
                continue
            self.i += 1
            if c == q:
                return "".join(buf)
            buf.append(c)

    def word(self):
        j = self.i
        while self.i < self.n and self.s[self.i] not in " \t\r\n,:{}[]":
            self.i += 1
        return self.s[j:self.i]


def loads(text):
    return _Reader(text.lstrip("\ufeff")).value()


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return loads(f.read())


def _str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _key(k):
    return k if _BARE_KEY.match(k) else _str(k)


def _scalar(v):
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, Num):
        return str(v)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        return repr(v) + "d"
    return _str(v)


def dumps(v, indent=0):
    t = "\t"
    if isinstance(v, dict):
        if not v:
            return "{ }"
        inner = "".join("%s%s: %s\n" % (t * (indent + 1), _key(k), dumps(x, indent + 1)) for k, x in v.items())
        return "{\n%s%s}" % (inner, t * indent)
    if isinstance(v, list):
        head = "[%s; " % v.kind if isinstance(v, TypedList) else "["
        if not v:
            return head.rstrip() + "]"
        if all(not isinstance(x, (dict, list)) for x in v):
            if isinstance(v, TypedList):
                return head + ", ".join(_scalar(x) for x in v) + "]"
            if len(v) == 1:
                return "[" + _scalar(v[0]) + "]"
        inner = "".join("%s%s\n" % (t * (indent + 1), dumps(x, indent + 1)) for x in v)
        return "%s\n%s%s]" % (head.rstrip(), inner, t * indent)
    return _scalar(v)


def dump(v, path):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(v) + "\n")
