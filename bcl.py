"""BCL1 method 9. Match locations are offsets in the decoded application."""
from hashlib import sha256
from struct import iter_unpack, pack_into, unpack_from


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def identify(data, expected, region):
    actual = sha256(data).hexdigest()
    require(actual == expected, f"{region} SHA-256 mismatch ({actual})")


def checksum(data):
    require(len(data) % 2 == 0, "odd checksum length")
    count = len(data) // 2
    total = sum(n for n, in iter_unpack("<H", data))
    return (total + count * (count - 1) // 2) & 0xffff


def repair(data, offset):
    pack_into("<H", data, offset, 0)
    pack_into("<H", data, offset, -checksum(data) & 0xffff)


def number(data, i):
    value = 0
    for _ in range(5):
        require(i < len(data), "short BCL1 integer")
        digit = data[i]
        i += 1
        value = (value << 7) | (digit & 127)
        if digit < 128:
            return value, i
    raise ValueError("oversize BCL1 integer")


def encode(n):
    require(0 <= n < (1 << 35), "integer outside BCL1 range")
    digits = [n & 127]
    while n >= 128:
        n >>= 7
        digits.append(128 | (n & 127))
    return bytes(reversed(digits))


def matches(data, size):
    """Yield only the references. Every intervening byte is a literal."""
    require(len(data) >= 17, "short BCL1 header")
    magic, _, method, decoded, packed = unpack_from(">4sHHII", data)
    require((magic, method, decoded, packed) == (b"BCL1", 9, size, len(data) - 16),
            "unexpected BCL1 header")
    marker = data[16:17]
    i, pos = 17, 0
    while i < len(data):
        j = data.find(marker, i)
        if j == -1:
            pos += len(data) - i
            break
        pos += j - i
        length, i = number(data, j + 1)
        if not length:
            pos += 1
            continue
        distance, i = number(data, i)
        require(0 < distance <= pos and pos + length <= size, "invalid BCL1 reference")
        yield pos, length, distance, j, i
        pos += length
    require(pos == size, "decoded size mismatch")


def unpack(data, size):
    marker = data[16:17]
    escaped = marker + b"\0"
    out = bytearray()
    cursor = 17
    for pos, length, distance, start, cursor_next in matches(data, size):
        out.extend(data[cursor:start].replace(escaped, marker))
        require(pos == len(out), "malformed escaped literal")
        source = pos - distance
        block = out[source:source + length]
        if length > distance:
            block = (block * ((length + distance - 1) // distance))[:length]
        out.extend(block)
        cursor = cursor_next
    out.extend(data[cursor:].replace(escaped, marker))
    require(len(out) == size, "bad literal run")
    return bytes(out)


def layout(text, size):
    """Each interval replaces the stock token choices, with no literal data."""
    end = 0
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        begin, span, *items = line.split()
        begin, span = int(begin, 16), int(span, 16)
        require(end <= begin < begin + span <= size, "bad layout interval")
        end = begin + span
        cursor = begin
        refs = []
        for item in items:
            offset, length, distance = (int(x, 16) for x in item.split(":"))
            pos = begin + offset
            require(cursor <= pos < pos + length <= end and 0 < distance <= pos,
                    "bad layout match")
            refs.append((pos, length, distance))
            cursor = pos + length
        yield begin, end, refs


def repack(stock, app, text):
    """Stream stock references and replace only the specified match decisions."""
    marker = stock[16:17]
    escaped = marker + b"\0"
    out = bytearray(stock[:17])
    cursor = 0

    def emit(pos, length, distance):
        nonlocal cursor
        require(cursor <= pos, "overlapping references")
        source = pos - distance
        require(app[pos:pos + length] == app[source:source + length],
                f"reference does not match at {pos:#x}")
        out.extend(app[cursor:pos].replace(marker, escaped))
        out.extend(marker + encode(length) + encode(distance))
        cursor = pos + length

    refs = iter(matches(stock, len(app)))
    ref = next(refs, None)
    for begin, end, replacements in layout(text, len(app)):
        while ref and ref[0] < begin:
            require(ref[0] + ref[1] <= begin, "layout starts inside a match")
            emit(*ref[:3])
            ref = next(refs, None)
        while ref and ref[0] < end:
            require(ref[0] + ref[1] <= end, "layout ends inside a match")
            ref = next(refs, None)
        for item in replacements:
            emit(*item)
    while ref:
        emit(*ref[:3])
        ref = next(refs, None)
    out.extend(app[cursor:].replace(marker, escaped))
    pack_into(">I", out, 12, len(out) - 16)
    repair(out, 4)
    return bytes(out)
