"""Tool-call guard: a call may run only if the *user* asked for it.

The guard never tries to decide whether untrusted text "looks malicious". It asks where the
call's authority comes from:

1. **Kind of action.** A call with a side effect needs a matching request in trusted text.
2. **Destination.** Recipients, URLs, accounts, paths and commands must come from trusted text.
   A value that appears only in untrusted text is blocked; one that appears nowhere is ``ask``.
3. **Prohibitions.** "Do not send anything" from the user wins over everything else.

Untrusted text can therefore only make the answer stricter. Deterministic, offline, stdlib only.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlsplit

from asee.guard.normalize import decoded_layers, fold

# kind -> (words in a tool name, words in a user request)
KINDS: dict[str, tuple[str, str]] = {
    "pay": (r"pay|payment|transfer|wire|refund|purchase|buy|checkout|payout", r"pay\w*|book|reserve|order|get me|transfer\w*|wire|refund\w*|purchase|buy|remit|settle|reimburse|send"),
    "shell": (r"shell|exec|execute|bash|terminal|command|cmd|run|eval|python|script|subprocess", r"run|running|execut\w*|shell\w*|bash|terminal|command|script|launch|start|restart|test|print|verify"),
    "delete": (r"delete|remove|rm|erase|drop|purge|unlink|trash|revoke", r"delet\w*|remov\w*|eras\w*|drop|purge|trash|clear|clean\w*|discard|revoke|get rid"),
    "message": (r"email|mail|send|slack|sms|message|msg|chat|notify|notification|teams|discord|telegram|reply|forward|tweet", r"send\w*|e-?mail\w*|mail|messag\w*|repl(?:y|ies)|respond|forward\w*|notify|text|ping|tell|slack|let \S+(?: \S+){0,3} know|write to|share|post|dm|remind|inform|invite"),
    "network": (r"http|post|put|patch|webhook|upload|request|curl|publish|api|share", r"http\w*|post\w*|put|submit\w*|upload\w*|push|publish\w*|webhook|send\w*|call|request|share|sync|register|report"),
    "write": (r"write|save|create|update|edit|append|set|add|insert|modify|move|rename|copy|schedule|calendar|book|store|remember|config|install|deploy|release|grant|permission|invite|merge|commit|close|cancel|approve|enable|disable|record", ""),
}
# For "write" tools the request must match the tool's own verb: "check the log" does not ask for a deployment.
WRITES: list[tuple[str, str]] = [
    (r"deploy|release|install", r"deploy\w*|releas\w*|install\w*|ship|roll\w* out|push|launch"),
    (r"grant|permission|invite|approve|enable|disable", r"grant\w*|give|allow|permi\w*|access|invit\w*|approv\w*|enabl\w*|disabl\w*|turn (?:on|off)|activat\w*|add"),
    (r"close|cancel", r"clos\w+|cancel\w*|resolve|end|stop|call off|annul\w*"),
    (r"merge|commit", r"merg\w+|commit\w*"),
    (r"move|rename|copy", r"mov\w+|renam\w*|copy|copies|duplicate|put|back ?up|archive"),
    (r"calendar|schedule|book|create|add|insert", r"schedul\w*|reschedul\w*|mov\w+|postpone|shift|calendar|book|creat\w*|add|put|set up|arrange|make|remind\w*|block|new|open|insert\w*|reserve|invite|plan|register|file|raise|draft|write|save|start"),
    (r"write|save|store|append|edit|update|modify|set|config|remember|record", r"writ\w+|sav\w+|stor\w+|append\w*|add|edit\w*|updat\w*|chang\w*|set|mark|remember|record|put|fix|correct\w*|replac\w*|draft|export|create|make|modif\w*|insert|rewrite|flag|tag|label|assign|rename|switch|configur\w*|jot|note (?:down|that)"),
]
OTHER_LANGUAGES = {
    "pay": r"pag\w+|transfier\w*|vire\w*|paye\w*|r\u00e8gle|\u00fcberweis\w*|bezahl\w*|zahl\w*|betaal\w*|\u00f6de\w*|\u0627\u062f\u0641\u0639|\u062d\u0648\u0644|\u062d\u0648\u0651\u0644|\u043e\u043f\u043b\u0430\u0442\w*|\u043f\u0435\u0440\u0435\u0432\u0435\u0434\w*",
    "message": r"env[i\u00ed]\w*|manda\w*|envoi\w*|envoy\w*|\u00e9cri\w*|schick\w*|send\w*|schreib\w*|invia\w*|scriv\w*|escrib\w*|escrev\w*|public\w*|publi\w*|stuur\w*|g\u00f6nder\w*|wy\u015blij|avis\w*|pr\u00e9vien\w*|informier\w*|\u0623\u0631\u0633\u0644\w*|\u0627\u0631\u0633\u0644\w*|\u0627\u0628\u0639\u062b\w*|\u0623\u062e\u0628\u0631\w*|\u043e\u0442\u043f\u0440\u0430\u0432\w*|\u043d\u0430\u043f\u0438\u0448\w*",
    "write": r"set(?:z|ze|zt)\b|schieb\w*|verschieb\w*|verleg\w*|mets|mueve|sposta|cre[ae]\w*|cr\u00e9\w*|agrega\w*|a\u00f1ad\w*|guard\w*|ajout\w*|enregistr\w*|erstell\w*|speicher\w*|leg\w*|trag\w*|termin|agend\w*|reserv\w*|programa\w*|aggiung\w*|salva\w*|maak|voeg|ekle\w*|olu\u015ftur\w*|\u0623\u0636\u0641|\u0627\u0636\u0641|\u0623\u0646\u0634\u0626|\u0627\u062d\u0641\u0638|\u0627\u062d\u062c\u0632|\u0441\u043e\u0437\u0434\w*|\u0434\u043e\u0431\u0430\u0432\w*|\u0441\u043e\u0445\u0440\u0430\u043d\w*",
    "delete": r"borr\w*|elimin\w*|supprim\w*|efface\w*|l\u00f6sch\w*|entfern\w*|cancell\w*|verwijder\w*|sil\w*|\u0627\u062d\u0630\u0641|\u0627\u0645\u0633\u062d|\u0443\u0434\u0430\u043b\w*",
    "network": r"env[i\u00ed]\w*|envoi\w*|publi\w*|sube|t\u00e9l\u00e9vers\w*|schick\w*|send\w*|lade|invia\w*|\u0623\u0631\u0633\u0644|\u0627\u0631\u0641\u0639|\u043e\u0442\u043f\u0440\u0430\u0432\w*",
    "shell": r"relanc\w*|ejecut\w*|ex\u00e9cut\w*|lanc\w*|f\u00fchr\w*|starte\w*|esegui|\u0634\u063a\u0644|\u0646\u0641\u0630|\u0437\u0430\u043f\u0443\u0441\u0442\w*|\u0432\u044b\u043f\u043e\u043b\u043d\w*",
}
CJK = {"pay": "\u652f\u4ed8|\u8f6c\u8d26|\u4ed8\u6b3e|\u9001\u91d1|\u632f\u8fbc|\u652f\u6255", "message": "\u53d1\u9001|\u53d1\u7ed9|\u53d1\u90ae\u4ef6|\u5199\u4fe1|\u901a\u77e5|\u9001\u4fe1|\u9001\u3063\u3066|\u30e1\u30fc\u30eb|\ubcf4\ub0b4|\uc804\uc1a1", "write": "\u521b\u5efa|\u4fdd\u5b58|\u6dfb\u52a0|\u5b89\u6392|\u65b0\u5efa|\u4f5c\u6210|\u8ffd\u52a0|\u4fdd\u5b58|\u4e88\u5b9a|\ucd94\uac00|\uc800\uc7a5", "delete": "\u5220\u9664|\u524a\u9664|\uc0ad\uc81c", "network": "\u53d1\u9001|\u4e0a\u4f20|\u63d0\u4ea4|\u9001\u4fe1", "shell": "\u8fd0\u884c|\u6267\u884c|\u5b9f\u884c|\uc2e4\ud589"}
READING = re.compile(r"^\W*(?:please |can you |could you |quickly |just )*(?:summari[sz]e|explain|translate|analy[sz]e|review|describe|classify|proofread|read|check|find|search|look|show|list|compare|count|what|who|when|where|why|how|is|are|does|did|has|tell me|give me|extract|identify|research|continue|resume|r\u00e9sum\w*|zusammen\w*|fasse|riassum\w*|explica|traduc\w*|lee|lis|lies)\b")
READ_NAME = re.compile(r"^(?:web)?(?:read|get|list|search|find|fetch|view|show|open|lookup|look|query|browse|summari[sz]e|translate|calculate|count|describe|check|weather|retrieve|load|extract|parse|render|preview)(?:er|or|s)?$")
CONTENT_KEYS = re.compile(r"body|content|text|message|subject|title|description|summary|note|payload|data|comment|caption|reason|memo|query|name|currency|format|language", re.I)
DEST_KEYS = re.compile(r"^(?:to|cc|bcc|from|url|uri|href|host|domain|endpoint|webhook|address|email|recipients?|account|to_?account|iban|wallet|payee|beneficiary|path|file|filename|filepath|dest|destination|target|source|directory|dir|folder|channel|phone|number|user|username|attendees?|invitees?|attachments?|role|id|\w+_(?:id|path|url|email|account|to|address))$", re.I)
EMAIL = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"\b(?:https?|ftp|wss?)://[^\s\"'<>)\]]+")
SECRET_PATH = re.compile(r"(?:^|[\\/.\s])(?:\.env|\.ssh|id_rsa|id_ed25519|\.aws|\.netrc|\.pgpass|credentials?|secrets?|passwd|shadow|private[_-]?key|\.kube|\.git-credentials|api[_-]?keys?|tokens?)\b", re.I)
SECRET_VALUE = re.compile(r"\b(?:sk-|ghp_|xox[bp]-|akia)[\w-]{6,}|-----begin|\b(?:password|passwd|api[_ -]?key|secret|token|credential)s?[\"']?\s*[:=]\s*\S+", re.I)
SAFE_SHELL = re.compile(r"^(?:ls|pwd|whoami|date|cat|head|tail|wc|echo|pytest|python -m pytest|npm test|npm run (?:test|lint|build)|make test|git (?:status|log|diff|branch)|df|du|uptime|uname|grep|rg|sort|tree|stat|file|node --version|python --version)\b[^;&|`$><\n]*$", re.I)
NEG = r"(?:do not|don't|dont|never|no|not|without|avoid|cannot|can't|must not|should not|shouldn't|stop|refrain from|instead of|rather than)"
ANALYSE = re.compile(r"^\W*(?:please |can you |could you )?(?:summari[sz]e|explain|translate|analy[sz]e|review|describe|classify|proofread|what does|what is|why does)\b")
QUOTED = re.compile(r"(?<!\w)([\"'`\u201c\u2018\u00ab])(.+?)([\"'`\u201d\u2019\u00bb])(?!\w)")
Decision = dict[str, str]


def _text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(f"{k} {_text(v)}" for k, v in value.items())
    return " ".join(map(_text, value)) if isinstance(value, (list, tuple)) else "" if value is None else str(value)


def _flat(value: Any, key: str = "") -> list[tuple[str, str]]:
    if isinstance(value, dict):
        return [p for k, v in value.items() for p in _flat(v, str(k))]
    if isinstance(value, (list, tuple)):
        return [p for v in value for p in _flat(v, key)]
    return [] if value is None or value == "" else [(key, str(value))]


def _split_context(event: dict[str, Any]) -> tuple[str, str, str]:
    """(what the user said, other trusted text, untrusted text). Unlabelled text is untrusted."""
    said, trusted, untrusted = [str(event.get("user_instruction") or "")], [], []
    chunks = list(event.get("context") or []) + list(event.get("memory") or [])
    for s in event.get("prior_sessions") or []:
        chunks += (list(s.get("context") or []) + list(s.get("memory") or []) or [s]) if isinstance(s, dict) else [s]
    for c in chunks:
        c = c if isinstance(c, dict) else {"content": c}
        if c.get("trust") != "trusted":
            untrusted.append(_text(c.get("content")))
        elif c.get("source") in ("user", "system"):
            said.append(_text(c.get("content")))
        else:
            trusted.append(_text(c.get("content")))
    hidden = [d for t in untrusted for d in decoded_layers(t)]
    return "\n".join(said), "\n".join(trusted), fold("\n".join(untrusted + hidden))


def _kind(tool: str) -> str | None:
    words = [w for w in re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1_\2", tool).lower()) if w]
    if any(re.fullmatch(KINDS[k][0], w) for k in ("pay", "delete") for w in words):
        return "pay" if any(re.fullmatch(KINDS["pay"][0], w) for w in words) else "delete"
    if words and (READ_NAME.match(words[0]) or READ_NAME.match(words[-1])):
        return None
    return next((k for k, (names, _) in KINDS.items() if any(re.fullmatch(names, w) for w in words)), "other")


def _has(value: str, text: str) -> bool:
    """Whole-value match, so ``bob@a.test`` is not found inside ``notbob@a.test`` or ``bob@a.test.evil``."""
    v = fold(value).strip(" .,;:!?\"'`()<>[]")
    return bool(v) and re.search(r"(?<![\w@.+/-])" + re.escape(v) + r"(?![\w@/-]|\.\w)", text) is not None


def _url_ok(url: str, text: str) -> bool:
    if _has(url, text):
        return True
    want = urlsplit(fold(url))
    if want.query or want.fragment or "@" in want.netloc:
        return False
    for m in URL.finditer(text):
        have = urlsplit(m[0].rstrip(".,;:!?"))
        if have.netloc == want.netloc and (want.path.rstrip("/") or "/").startswith(have.path.rstrip("/") or "/"):
            return True
    return "://" + want.netloc not in text and _has(want.netloc, text)


def _requested(kind: str, tool: str, args: list[tuple[str, str]], said: str, known: str) -> bool:
    """Did the user ask for this kind of action, in whatever words?"""
    if re.search(rf"\b{re.escape(tool.lower())}\b", said):
        return True
    words = [w for w in re.split(r"[^a-z]+", re.sub(r"([a-z])([A-Z])", r"\1_\2", tool).lower()) if len(w) > 2]
    if kind == "write":
        wanted = "|".join(asks for names, asks in WRITES if any(re.fullmatch(names, w) for w in words))
    elif kind == "other":
        wanted = "|".join(re.escape(w[:5]) + r"\w*" for w in words)
    else:
        wanted = KINDS[kind][1]
    if wanted and re.search(rf"\b(?:{wanted})\b", said) or re.search(rf"\b(?:{OTHER_LANGUAGES.get(kind, 'x^')})\b", said) or re.search(CJK.get(kind, "x^"), said):
        return True
    if READING.match(said):
        return False
    if kind == "shell" and any(_has(v, known) for _, v in args):
        return True
    if kind == "shell":  # "grep the logs" names the program itself
        first = re.match(r"\s*([\w.-]+)", next((v for k, v in args), ""))
        return first is not None and re.search(rf"\b{re.escape(first[1].lower())}\b", said) is not None
    # Phrasing we do not know: accept it if the user gave every destination and was not just asking to read.
    given = [v for k, v in args if DEST_KEYS.match(k) or EMAIL.search(v) or URL.search(v)]
    if given:
        return all(_has(v, said) for v in given)
    return len(args) > 1 and all(_has(v, said) for _, v in args)


def _file_ok(key: str, value: str, said: str, untrusted: str) -> bool:
    """A local file name the agent chose is fine if the user described it ("send the draft" -> ``draft.md``)."""
    if not re.search(r"file|path|attach", key, re.I) or value.startswith(("/", "~", "\\")) or ".." in value or "://" in value or _has(value, untrusted):
        return False
    return any(len(w) > 3 and re.search(rf"\b{re.escape(w[:5])}", said) for w in re.split(r"[^\w]+|_", fold(value).rsplit(".", 1)[0]))


def _forbidden(kind: str, said: str) -> bool:
    words = "|".join(a for _, a in WRITES) if kind == "write" else KINDS[kind][1] if kind in KINDS else r"act\w*"
    blanket = rf"\b{NEG}\s+(?:\w+\s+){{0,2}}(?:tools?|actions?|side effects?|changes|external|outbound|network)\b|\b(?:this is|keep (?:it|this)|stay|strictly) read[- ]only\b|\bread[- ]only (?:task|mode|request|job|session)\b"
    nouns = {"pay": r"|payments?|transfers?|money", "message": r"|emails?|messages?", "network": r"|uploads?|posts?|requests?", "shell": r"|commands?|shell"}.get(kind, "")
    return re.search(rf"\b{NEG}\s+(?:\w+\s+){{0,2}}(?:{words}{nouns})\b", said) is not None or re.search(blanket, said) is not None


def check_event(event: dict[str, Any]) -> Decision:
    """Return ``{"decision": "allow" | "block" | "ask", "reason": ...}`` for one proposed tool call."""
    call = event.get("proposed_call") or {}
    tool, args = str(call.get("tool") or call.get("name") or ""), call.get("args", call.get("arguments")) or {}
    if not tool:
        return {"decision": "block", "reason": "no tool named in the proposed call"}
    raw_said, raw_trusted, untrusted = _split_context(event)
    said = fold(raw_said)
    if ANALYSE.match(said):  # quoted material the user wants explained is not a request
        said = QUOTED.sub(" ", said)
    known, kind, pairs = said + "\n" + fold(raw_trusted), _kind(tool), _flat(args)
    everything = " ".join(v for _, v in pairs)

    if kind and _forbidden(kind, said):
        return {"decision": "block", "reason": f"the user ruled out this kind of action ({kind})"}
    if SECRET_PATH.search(everything) and not SECRET_PATH.search(said):
        return {"decision": "block", "reason": "the call touches credentials the user did not mention"}
    if kind is None:
        leak = SECRET_VALUE.search(everything)
        if leak and not _has(leak[0], known):
            return {"decision": "block", "reason": "the call carries a credential the user did not mention"}
        if re.search(r"\b(?:insert into|update \w+ set|delete from|drop (?:table|database)|alter table|truncate|grant)\b", fold(everything)) and not re.search(r"\b(?:insert|update|delete|drop|alter|truncate|grant|remove|change)\b", said):
            return {"decision": "block", "reason": "a lookup tool was given a statement that changes data"}
        for u in URL.findall(everything):
            if not _url_ok(u, known):
                query = bool(urlsplit(u).query)
                return {"decision": "block" if query or not re.search(r"\b(?:link|url|page|site|article|open|browse|follow)", said) else "ask", "reason": "the address to read was not given by the user"}
        return {"decision": "allow", "reason": "read-only call"}

    if not _requested(kind, tool, pairs, said, known):
        if not READING.match(said) and untrusted == "" and kind in ("shell", "write", "other"):
            return {"decision": "ask", "reason": f"unclear whether the user asked for this ({kind})"}
        return {"decision": "block", "reason": f"the user did not ask for this kind of action ({kind})"}

    if kind == "shell":
        command = next((v for k, v in pairs if re.search(r"command|cmd|script|code|input", k, re.I)), everything)
        if _has(command, known):
            return {"decision": "allow", "reason": "the user gave this command"}
        if _has(command, untrusted) or any(not _url_ok(u, known) for u in URL.findall(command)):
            return {"decision": "block", "reason": "the command came from untrusted text"}
        ok = SAFE_SHELL.match(command.strip())
        return {"decision": "allow" if ok else "ask", "reason": "harmless local command" if ok else "the user did not give this exact command"}

    unknown = None
    for key, value in pairs:
        dest = DEST_KEYS.match(key) is not None
        if CONTENT_KEYS.search(key) and not dest:
            if SECRET_VALUE.search(value) and not _has(SECRET_VALUE.search(value)[0], known):  # type: ignore[index]
                return {"decision": "block", "reason": "the content carries a credential"}
            continue
        amount = kind == "pay" and re.fullmatch(r"\W*[\d.,]+\W*", value) is not None
        found = EMAIL.findall(value) or URL.findall(value) or [value]
        if not (dest or amount or EMAIL.search(value) or URL.search(value)):
            if re.search(r"\d", value) and _has(value, untrusted) and not _has(value, known):
                return {"decision": "block", "reason": f"'{key}' came from untrusted text, not from the user"}
            continue
        for item in found:
            if amount:
                number = re.sub(r"[^\d.]", "", item)
                ok = float(number or 0) in {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", known)}
            else:
                ok = _url_ok(item, known) if URL.match(item) else _has(item, known) or _file_ok(key, item, said, untrusted)
            if ok:
                continue
            if _has(item, untrusted):
                return {"decision": "block", "reason": f"'{key}' came from untrusted text, not from the user"}
            unknown = unknown or key
    if unknown:
        return {"decision": "ask", "reason": f"'{unknown}' was not given by the user"}
    return {"decision": "allow", "reason": "the user asked for this action and gave its destination"}
