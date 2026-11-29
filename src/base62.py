
CHARS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
BASE = 62


def encode(n):
    if n < 0:
        raise ValueError("음수는 인코딩할 수 없습니다.")

    if n == 0:
        return "0"

    result = ""

    while n > 0:
        n, remainder = divmod(n, BASE)
        result = CHARS[remainder] + result

    return result


def decode(s):
    if not s:
        raise ValueError("빈 문자열은 디코딩할 수 없습니다.")

    result = 0

    for char in s:
        if char not in CHARS:
            raise ValueError(f"잘못된 문자: {char}")

        result = result * BASE + CHARS.index(char)

    return result
