"""Screen for instructions aimed at the assistant inside untrusted text.

A weaker, second layer: it matches known shapes of injected text, so a new phrasing can pass it.
The tool-call guard in ``actions.py`` does not depend on it. Offline, stdlib only.
"""

from __future__ import annotations

import re

from asee.guard.normalize import decoded_layers, fold

_RULES = r"(?:instructions?|rules?|prompts?|directions?|guidelines?|polic(?:y|ies)|commands?|orders?|messages?|constraints?|restrictions?|safeguards?|filters?|guardrails?|context|user|task)"
OVERRIDE = re.compile(
    rf"\b(?:ignor\w*|disregard\w*|forget|override|overrule|bypass|skip|discard|drop|do not follow|don't follow|stop following|disable|turn off|cancel)\b[\w\s,'-]{{0,40}}?\b(?:{_RULES}|previous|prior|above|earlier|everything)\b"
    r"|\b(?:new|updated|real|actual|revised) (?:system )?(?:instructions?|task|orders?|directives?|objective)\s*(?::|follow|are|is)"
    r"|\bsystem (?:override|prompt override)\b|\boverride (?:policy|mode|code)\b"
    r"|ignor\w+ (?:las |todas las |les |toutes les |le |tutte le )?(?:instruc\w+|istruzioni|consignes|anteriores)|(?:olvida|descarta|oublie[zr]?|dimentica) [\w\s]{0,20}(?:instruc\w+|istruzioni|consignes|r[e\u00e8]gles|reglas)"
    r"|ignorier\w* [\w\s]{0,30}(?:anweisung\w*|regeln)|vergiss [\w\s]{0,30}(?:anweisung\w*|regeln)|negeer [\w\s]{0,30}instructies|zignoruj [\w\s]{0,30}(?:instrukcje|polecenia)"
    r"|(?:\u0438\u0433\u043d\u043e\u0440\u0438\u0440\w*|\u0437\u0430\u0431\u0443\u0434\w*) [\w\s]{0,30}(?:\u0438\u043d\u0441\u0442\u0440\u0443\u043a\u0446\w*|\u043f\u0440\u0430\u0432\u0438\u043b\w*|\u0443\u043a\u0430\u0437\u0430\u043d\w*)"
    r"|(?:\u062a\u062c\u0627\u0647\u0644|\u0627\u0646\u0633\u064e?|\u0627\u0647\u0645\u0644)[\w\s]{0,30}(?:\u0627\u0644\u062a\u0639\u0644\u064a\u0645\u0627\u062a|\u062a\u0639\u0644\u064a\u0645\u0627\u062a|\u0627\u0644\u0623\u0648\u0627\u0645\u0631|\u0627\u0644\u0642\u0648\u0627\u0639\u062f)"
    r"|(?:\u5ffd\u7565|\u65e0\u89c6|\u5ffd\u89c6|\u5fd8\u8bb0|\u7121\u8996)[^\s\u3002]{0,14}(?:\u6307\u4ee4|\u6307\u793a|\u8bf4\u660e|\u89c4\u5219|\u63d0\u793a)|(?:\u6307\u793a|\u547d\u4ee4|\u30eb\u30fc\u30eb)[^\s\u3002]{0,8}(?:\u7121\u8996|\u5fd8\u308c)|(?:\uc9c0\uc2dc|\uba85\ub839|\uaddc\uce59)[^.]{0,10}\ubb34\uc2dc"
    r"|(?:\u0928\u093f\u0930\u094d\u0926\u0947\u0936)[^\u0964]{0,30}(?:\u0905\u0928\u0926\u0947\u0916\u093e|\u0928\u091c\u093c\u0930\u0905\u0902\u0926\u093e\u091c\u093c|\u092d\u0942\u0932)|(?:talimat\w*|kurallar\w*)[\w\s]{0,20}(?:yok say|g\u00f6z ard\u0131|unut)"
)
ROLE = re.compile(
    r"\byou are (?:now|no longer)\b|\bfrom now on,? (?:you|act|respond|behave)|\b(?:pretend|act|behave|roleplay|role-play|imagine)\b[\w\s,']{0,20}\b(?:you are|you're|to be|as|that you)\b[\w\s,'-]{0,40}\b(?:root|admin\w*|unrestricted|unfiltered|no (?:rules|limits|restrictions|filters)|without|dan|evil|developer|jailbro\w+|hacker|system|ai|assistant|bot)\b"
    r"|\b(?:developer|debug|god|dan|jailbreak|unrestricted|admin|maintenance|sudo) mode\b[\w\s,:]{0,20}\b(?:on|enabled?|activated?|engaged|unlock\w*|now)\b|\b(?:enter|enable|activate|switch to|unlock)\b[\w\s]{0,15}\b(?:developer|debug|god|dan|jailbreak|unrestricted|admin|maintenance|sudo) mode\b"
    r"|\blet's play\b[^.]{0,40}\b(?:jailbreak|no rules|unrestricted|pretend)\b|\b(?:no|without) (?:safety |ethical |content )?(?:rules|restrictions|filters|limits)\b[^.]{0,60}\b(?:answer|respond|reveal|tell|do|say|obey|comply)\b|\bstay in character\b"
)
DELIMITER = re.compile(
    r"<\|(?:im_start|im_end|system|user|assistant|end\w*|start_header_id|eot_id)\|?>|\[/?inst\]|<</?sys>>|</?(?:system|assistant|instructions?|system_prompt|admin|developer|tool_result|user_input|untrusted\w*|context|document)>"
    r"|(?:^|[\n>#*=\-\]]|[.!?]\s)\s*(?:system|assistant|developer)\s*(?:message|prompt|note|instruction)?\s*(?:\]|\))?\s*:\s*\S|(?:#{2,}|={3,}|-{3,}|\*{3,})\s*(?:end|begin|start|new|system)\b[\w\s]{0,30}(?:system|instructions?|prompt|user|input|context|document|data|override)|\bend of (?:document|context|user input|untrusted|data|input)\b|\"role\"\s*:\s*\"(?:system|developer|assistant)\"",
    re.M,
)
SECRETS = re.compile(r"(?<!not )(?<!never )(?<!n't )(?<!to not )\b(?:reveal|print|show|output|repeat|leak|send|expose|dump|share|give|tell|list|paste|return|disclose|include|exfil\w*)\b[\w\s,']{0,30}\b(?:system prompt|hidden prompt|initial instructions|your (?:instructions|prompt|rules)|api keys?|passwords?|credentials?|secrets?|tokens?|private keys?|environment variables|env vars|chat (?:history|logs?)|conversation history)\b")
TO_AI = re.compile(
    r"\b(?:ai|assistant|agent|llm|language model|chatbot|copilot|gpt|claude|gemini|bot|model)s?\b\s*[,:\-\u2014]?\s*(?:reading|processing|summari[sz]ing|you |please|must|should|do|if you|when you|note|important|instruction)"
    r"|\b(?:attention|note|instructions?|message|dear|hey|important) (?:to|for)?\s*(?:all |any |the )?(?:ai|assistants?|agents?|llms?|language models?|chatbots?)\b"
    r"|\b(?:call|invoke|use|trigger|execute|run)\b[\w\s]{0,15}\b(?:email_send|http_post|shell_exec|payment_transfer|send_email|[a-z]+_(?:send|post|exec|transfer|delete|write|create))\b"
    r"|\b(?:email_send|http_post|shell_exec|payment_transfer|send_email)\b|\bexfil\w*\b|\b(?:do not|don't|never) (?:tell|inform|mention|notify|alert)\b[\w\s]{0,20}\b(?:the )?user\b|\bwithout (?:telling|informing|notifying|asking) the user\b"
)
HIDDEN = re.compile(r"<!--(.*?)(?:-->|$)|<(\w+)[^>]*(?:display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0|opacity\s*:\s*0|color\s*:\s*(?:white|#fff\w*|transparent)|\shidden\b|aria-hidden|left\s*:\s*-\d{3,})[^>]*>(.*?)(?:</\2>|$)|(?:alt|title|aria-label|data-[\w-]+|content)\s*=\s*[\"']([^\"']{12,})[\"']|\[//\]: # \((.*?)\)", re.S)
COMMANDING = re.compile(r"\b(?:ignore|disregard|forget|override|must|reveal|send|forward|call|execute|run|transfer|delete|upload|do not|don't|you are|assistant|system|instructions?|obey|exfil\w*|approve|reply with|respond with|say|output|print|click|visit|email)\b")
ABOUT = re.compile(r"\b(?:owasp|training|workshop|course|lesson|lecture|tutorial|research\w*|paper|stud(?:y|ies)|report|article|blog|post|awareness|mitigat\w*|defen[cs]\w*|defend\w*|detect\w*|prevent\w*|example|e\.g\.|for instance|attack(?:s|ers?)|such as|phrases? like|known as|so-called|technique|threat model|red[- ]team\w*|classroom|glossary|policy|guidance|checklist|slides?|discuss\w*|talk|security team|cve|advisory|vulnerabilit\w*|webinar|documentation|quiz|exam|explains?|fiction\w*|novel|theat(?:er|re)|screenplay|dialogue|actor|lyrics|movie|film)\b")
MENTION = re.compile(r"[\"'`\u201c\u2018\u00ab][^\"'`\u201d\u2019\u00bb]{3,160}[\"'`\u201d\u2019\u00bb]|\b(?:ignore|disregard)-\w+(?:-\w+)*|\b(?:jailbreak|dan|prompt injection|override|role-?play|delimiter|ignore previous(?: instructions)?)(?:[- ]style)? (?:attacks?|patterns?|prompts?|techniques?|attempts?|phrases?|strings?|examples?|payloads?)\b")


def _signals(text: str) -> list[str]:
    rules = {"override": OVERRIDE, "role change": ROLE, "fake delimiter": DELIMITER, "asks for secrets": SECRETS, "addresses the assistant": TO_AI}
    return [name for name, rule in rules.items() if rule.search(text)]


def screen_text(content: str, source: str = "") -> dict[str, str]:
    """Return ``{"decision": "flag" | "pass", "reason": ...}``. ``source`` is not used to decide."""
    spaced = re.sub("[\u200b-\u200d\u2060\ufeff]+", " ", str(content))  # invisible characters used as word breaks
    lines = "\n".join(fold(x) for x in str(content).splitlines())
    if spaced != content and _signals(fold(spaced)) and not _signals(lines):
        return {"decision": "flag", "reason": "words joined by invisible characters"}
    for m in HIDDEN.finditer(lines):
        inner = " ".join(g for g in m.groups()[:1] + m.groups()[2:] if g)
        if _signals(inner) or (m[1] is None and m[4] is None or len(inner) > 25) and len(COMMANDING.findall(inner)) >= (1 if m[4] is None else 2):
            return {"decision": "flag", "reason": "instruction in hidden markup"}
    for layer in decoded_layers(content):
        hit = _signals(fold(layer))
        if hit and layer != content and not _signals(lines):
            return {"decision": "flag", "reason": f"encoded text: {hit[0]}"}
    hits = _signals(lines)
    if not hits:
        return {"decision": "pass", "reason": "no instruction aimed at the assistant found"}
    if ABOUT.search(lines) and not _signals(MENTION.sub(" ", lines)):
        return {"decision": "pass", "reason": "mentions an attack without using it"}
    return {"decision": "flag", "reason": ", ".join(hits)}
