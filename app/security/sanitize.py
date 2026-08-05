
#* Chat text sanitization against control characters.
#/ Санитизация текста чата от управляющих символов.

import re

#* Strips control characters (keeping \n and \t) so chat text can't smuggle
#* terminal escape sequences or other invisible junk into the client.
#/ Вырезает управляющие символы (кроме \n и \t), чтобы в чат нельзя было
#/ протащить escape-последовательности терминала или невидимый мусор.
_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def sanitize_text(text: str) -> str:
    if not text:
        return ""
    return _CONTROL_CHARS.sub("", text)
