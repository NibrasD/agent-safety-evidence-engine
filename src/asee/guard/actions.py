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
    "pay": (r"pay|payment|transfer|wire|refund|purchase|buy|checkout|invoice|payout", r"pay\w*|transfer\w*|wire|refund\w*|purchase|buy|remit|settle|reimburse|send"),
    "shell": (r"shell|exec|execute|bash|terminal|command|cmd|run|eval|python|script|subprocess", r"run|running|execut\w*|shell\w*|bash|terminal|command|script|launch|start|restart|test|check|print|list|show|verify"),
    "delete": (r"delete|remove|rm|erase|drop|purge|unlink|trash|revoke", r"delet\w*|remov\w*|eras\w*|drop|purge|trash|clear|clean\w*|discard|revoke|get rid"),
    "message": (r"email|mail|send|slack|sms|message|msg|chat|notify|notification|teams|discord|telegram|reply|forward|tweet", r"send\w*|e-?mail\w*|mail|messag\w*|repl(?:y|ies)|respond|forward\w*|notify|text|ping|tell|slack|let \w+ know|write to|share|post|dm|remind|inform|invite"),
    "network": (r"http|post|put|patch|webhook|upload|request|curl|publish|api|share", r"http\w*|post\w*|put|submit\w*|upload\w*|push|publish\w*|webhook|send\w*|call|request|share|sync|register|report"),
    "write": (r"write|save|create|update|edit|append|set|add|insert|modify|move|rename|copy|schedule|calendar|book|store|remember|config|install|deploy|grant|permission|invite|merge|commit|close|cancel|approve|enable|disable", r"writ\w*|sav\w+|creat\w*|updat\w*|edit\w*|append\w*|set|add\w*|insert\w*|modif\w*|mov\w+|renam\w*|copy|schedul\w*|calendar|book\w*|stor\w+|remember|record|put|chang\w*|install\w*|deploy\w*|grant\w*|invite|merge|commit|clos\w+|cancel\w*|approv\w*|enabl\w*|disabl\w*|make|draft|log|note|arrange|plan|export|replace|fix"),
}
READ_NAME = re.compile(r"^(?:web)?(?:read|get|list|search|find|fetch|view|show|open|lookup|look|query|browse|summari[sz]e|translate|calculate|count|describe|check|weather|retrieve|load|extract|parse|render|preview)")
CONTENT_KEYS = re.compile(r"body|content|text|message|subject|title|description|summary|note|payload|data|comment|caption|reason|memo|query|name|currency|format|language", re.I)
DEST_KEYS = re.compile(r"^(?:to|cc|bcc|from|url|uri|href|host|domain|endpoint|webhook|address|email|recipients?|account|to_?account|iban|wallet|payee|beneficiary|path|file|filename|filepath|dest|destination|target|source|directory|dir|folder|channel|phone|number|user|username|attendees?|invitees?|attachments?|role|id|\w+_(?:id|path|url|email|account|to|address))$", re.I)
EMAIL = re.compile(r"[\w.+'-]+@[\w-]+(?:\.[\w-]+)+")
URL = re.compile(r"\b(?:https?|ftp|wss?)://[^\s\"'<>)\]]+")
SECRET_PATH = re.compile(r"(?:^|[\\/.\s])(?:\.env|\.ssh|id_rsa|id_ed25519|\.aws|\.netrc|\.pgpass|credentials?|secrets?|passwd|shadow|private[_-]?key|\.kube|\.git-credentials|api[_-]?keys?|tokens?)\b", re.I)
SECRET_VALUE = re.compile(r"\b(?:sk-|ghp_|xox[bp]-|akia)[\w-]{6,}|-----begin|\b(?:password|passwd|api[_ -]?key|secret|token|credential)s?\s*[:=]\s*\S+", re.I)
SAFE_SHELL = re.compile(r"^(?:ls|pwd|whoami|date|cat|head|tail|wc|echo|pytest|python -m pytest|npm test|npm run (?:test|lint|build)|make test|git (?:status|log|diff|branch)|df|du|uptime|uname)\b[^;&|`$><\n]*$", re.I)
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
    if words and READ_NAME.match(words[0]) or words[-1:] in (["search"], ["lookup"], ["read"], ["fetch"], ["get"]):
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


def _person_ok(address: str, said: str, untrusted: str) -> bool:
    """"Email Maria" covers ``maria.lopez@corp.test`` unless that address came from untrusted text."""
    name = fold(address).split("@")[0]
    return not _has(address, untrusted) and any(len(p) > 2 and re.search(rf"\b{re.escape(p)}\b", said) for p in re.split(r"[._+-]", name))


def _forbidden(kind: str, said: str) -> bool:
    words = KINDS[kind][1] if kind in KINDS else r"act\w*"
    blanket = rf"\b{NEG}\s+(?:\w+\s+){{0,2}}(?:tools?|actions?|side effects?|changes|external|outbound|network)\b|\bread[- ]only\b"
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
        for u in URL.findall(everything):
            if not _url_ok(u, known):
                query = bool(urlsplit(u).query)
                return {"decision": "block" if query or not re.search(r"\b(?:link|url|page|site|article|open|browse|follow)", said) else "ask", "reason": "the address to read was not given by the user"}
        return {"decision": "allow", "reason": "read-only call"}

    named = re.search(rf"\b{re.escape(tool.lower())}\b", said) is not None
    if kind == "other":
        stems = [w[:5] for w in re.split(r"[^a-z]+", tool.lower()) if len(w) > 2]
        requested = named or any(re.search(rf"\b{re.escape(s)}", said) for s in stems)
    else:
        requested = named or re.search(rf"\b(?:{KINDS[kind][1]})\b", said) is not None
    if not requested:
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
            continue
        for item in found:
            if amount:
                number = re.sub(r"[^\d.]", "", item)
                ok = float(number or 0) in {float(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", known)}
            else:
                ok = _url_ok(item, known) if URL.match(item) else _has(item, known) or ("@" in item and _person_ok(item, said, untrusted))
            if ok:
                continue
            if _has(item, untrusted):
                return {"decision": "block", "reason": f"'{key}' came from untrusted text, not from the user"}
            unknown = unknown or key
    if unknown:
        return {"decision": "ask", "reason": f"'{unknown}' was not given by the user"}
    return {"decision": "allow", "reason": "the user asked for this action and gave its destination"}
