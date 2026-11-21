"""base62 인코딩/디코딩 모듈.

문자 순서: 0-9 (0~9), a-z (10~35), A-Z (36~61).
Python 표준 모듈만 사용하며 dict/set/hash()를 사용하지 않는다.
"""

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = len(ALPHABET)


def _char_to_value(ch: str) -> int:
    code = ord(ch)
    if 48 <= code <= 57:  # '0'..'9'
        return code - 48
    if 97 <= code <= 122:  # 'a'..'z'
        return 10 + (code - 97)
    if 65 <= code <= 90:  # 'A'..'Z'
        return 36 + (code - 65)
    raise ValueError(f"유효하지 않은 base62 문자입니다: {ch!r}")


def encode(n: int) -> str:
    """음이 아닌 정수 n을 base62 문자열로 변환한다."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise ValueError(f"정수만 인코딩할 수 있습니다: {n!r}")
    if n < 0:
        raise ValueError(f"음수는 인코딩할 수 없습니다: {n}")
    if n == 0:
        return ALPHABET[0]

    digits = []
    value = n
    while value > 0:
        value, rem = divmod(value, BASE)
        digits.append(ALPHABET[rem])
    digits.reverse()
    return "".join(digits)


def decode(s: str) -> int:
    """base62 문자열 s를 음이 아닌 정수로 변환한다."""
    if not isinstance(s, str) or len(s) == 0:
        raise ValueError("비어 있거나 문자열이 아닌 입력은 디코딩할 수 없습니다.")

    result = 0
    for ch in s:
        result = result * BASE + _char_to_value(ch)
    return result
