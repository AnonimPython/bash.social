
#* Structured output builders. The terminal client renders these dicts.
#/ Строители структурированного вывода. Клиент терминала рендерит эти словари.


def line(style: str, text: str) -> dict:
    return {"style": style, "text": text}


def plain(text: str) -> dict:
    return {"style": "plain", "text": text}


def ok(text: str) -> dict:
    return {"style": "ok", "text": text}


def err(text: str) -> dict:
    return {"style": "err", "text": text}


def warn(text: str) -> dict:
    return {"style": "warn", "text": text}


def accent(text: str) -> dict:
    return {"style": "accent", "text": text}


def dim(text: str) -> dict:
    return {"style": "dim", "text": text}


def head(text: str) -> dict:
    return {"style": "head", "text": text}


def banner(text: str) -> dict:
    return {"style": "banner", "text": text}


def clear_line() -> dict:
    return {"style": "clear", "text": ""}


#* One span inside a mixed line (colored nick + normal text).
#/ Один отрезок внутри смешанной строки (цветной ник + обычный текст).
def seg(style: str, text: str, raw: bool = False) -> dict:
    #* raw=True marks user content that the i18n sink must not translate.
    #/ raw=True помечает пользовательский контент, который sink не переводит.
    item = {"style": style, "text": text}
    if raw:
        item["i18n"] = False
    return item


def mixed(*segs) -> dict:
    #* Accept both mixed(seg_a, seg_b) and mixed([seg_a, seg_b]).
    #? Принимаем и mixed(seg_a, seg_b), и mixed([seg_a, seg_b]).
    if len(segs) == 1 and isinstance(segs[0], list):
        segs = segs[0]
    return {"seg": list(segs)}
