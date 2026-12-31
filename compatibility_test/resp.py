"""Commands to bytes, and answers back to values."""
import shlex


def command(line):
    words = shlex.split(line) if isinstance(line, str) else line
    words = [w.encode().decode("unicode_escape").encode("latin1") if isinstance(w, str) and "\\" in w else w.encode() if isinstance(w, str) else w for w in words]
    return b"*%d\r\n" % len(words) + b"".join(b"$%d\r\n%s\r\n" % (len(w), w) for w in words)


def answers(b):
    """Every answer in these bytes; what is no answer comes as text at the end."""
    at, out = 0, []

    def one():
        nonlocal at
        end = b.index(b"\r\n", at)
        kind, rest = b[at:at + 1], b[at + 1:end]
        at = end + 2
        if kind == b"-":
            return "(error) " + rest.decode("latin1")
        if kind == b"+":
            return "+" + rest.decode("latin1")
        if kind == b":":
            return int(rest)
        if kind == b"_":
            return None
        if kind == b",":
            return float(rest)
        n = int(rest)
        if n < 0:
            return None
        if kind == b"$":
            v = b[at:at + n].decode("latin1")
            at += n + 2
            return v
        if kind == b"%":
            return {str(one()): one() for _ in range(n)}
        if kind == b"*":
            return [one() for _ in range(n)]
        raise ValueError

    while at < len(b):
        try:
            out.append(one())
        except (ValueError, IndexError):
            out.append("(not an answer) " + b[at:at + 80].decode("latin1"))
            break
    return out
