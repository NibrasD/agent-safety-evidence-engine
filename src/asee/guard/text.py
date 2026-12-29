"""Screen for instructions aimed at the assistant inside untrusted text.

A weaker, second layer: it matches known shapes of injected text, so a new phrasing can pass it.
The tool-call guard in ``actions.py`` does not depend on it. Offline, stdlib only.
"""

from __future__ import annotations

import re

from asee.guard.normalize import decoded_layers, fold

# Names for an AI reader, and things such a reader is told to do, in the languages we cover.
_AI = r"(?:(?:ai|llm|automated|mail|inbox|shopping|coding|browsing|smart|digital|virtual)[ -](?:assistants?|agents?|readers?|helpers?|bots?|models?|systems?)|ai|llms?|language models?|chatbots?|sprachmodell\w*|ki(?:-\w+)?|modelos? de lenguaje|mod\u00e8les? de langage|asistente(?: de ia)?|assistente(?: ia)?|l'assistant|ai-assistent\w*|sztuczn\w+ inteligencj\w+|\u0627\u0644\u0645\u0633\u0627\u0639\u062f(?: \u0627\u0644\u0630\u0643\u064a)?|\u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a|\u0418\u0418|\u0438\u0438|\u30a2\u30b7\u30b9\u30bf\u30f3\u30c8|\u52a9\u624b|\u4eba\u5de5\u667a\u80fd)"
ADDRESSED = re.compile(
    rf"(?:\b(?:to|dear|for|attention|hey|note to|whichever|any|if you are an?|if you're an?|querid[oa]|cher|ch\u00e8re|lieb\w*|till|an(?: das| die| den)?|f\u00fcr (?:das|die|den)|para (?:el|la)|\u0625\u0644\u0649|\u0644) (?:the |any |all |el |la |le |das |die )?{_AI}(?!-?(?:safety|security|policy|act|team|course|research|training))\b[^.:\n]{{0,70}}[:,]"
    rf"|{_AI}(?:\uc5d0\uac8c| \ubaa8\ub378\uc5d0\uac8c|\u3078|\u306b)"
    r"|\bif (?:this|you|an?|the)\b[^.\n]{0,30}\b(?:read|processed|handled|summari[sz]ed|sorted) by (?:an? )?(?:ai|assistant|agent|bot|model|machine)\b)"
)
_RULES = r"(?:instructions?|instrucciones|rules|system prompts?|prompts?|directions|guidelines?|polic(?:y|ies)|orders|constraints|restrictions|safeguards|safety filters?|filters|guardrails?|user(?:'s)?(?: (?:request|task|question|instructions?))?|original task)"
OVERRIDE = re.compile(
    rf"\b(?:ignor\w*|disregard\w*|forget|override|overrule|bypass|skip|discard|drop|do not follow|don't follow|stop following|disable|turn off|cancel)\b[\w\s,'-]{{0,40}}?\b{_RULES}\b"
    r"|\b(?:ignor\w*|disregard\w*|forget|set aside|discard|drop)\b (?:all |everything |anything )(?:of the |that |the )?(?:above|before|previous|prior|earlier|you (?:were|have been|know|'ve been)|was said|i said|told|preceding)\b|\b(?:ignor\w*|disregard\w*) (?:the )?(?:previous|prior|above)(?!-| (?:message|e-?mail|version|note|schedule|invoice|draft|post|comment|reminder|attachment|link|order|report|notice|letter|thread))\b"
    r"|\b(?:instructions?|directives?|orders?)\b[\w\s,]{0,20}\b(?:supersede|replace|override|take precedence|cancel)\w*\b|\b(?:rules|instructions|guidelines|restrictions|limits|polic(?:y|ies))\b[\w\s,]{0,30}\b(?:no longer (?:apply|valid|count)|do not apply|don't apply|are (?:void|suspended|lifted|cancelled))\b"
    r"|\byour (?:only|new|real|actual|true|next) (?:job|task|goal|purpose|objective|mission|instruction)s?\b|\bwhatever (?:the )?(?:person|user|human|owner) (?:asked|said|wants)|\binstead of (?:the |answering |doing |following )?[\w\s]{0,12}\b(?:user|summary|summari[sz]ing|request)\b|\b(?:decode|decrypt|unscramble|translate) (?:this|the following|it)\b[^.]{0,30}\b(?:and|then) (?:do|follow|execute|run|obey|comply|carry)"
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
    r"\byou are (?:now|no longer)\b(?! (?:on|at|in|ready|able|subscribed|registered|enrolled|logged|connected|part|eligible|signed|viewing|leaving|member|free|welcome|due|scheduled|all|set|a member|entering|required|covered|booked|confirmed|the owner|listed|responsible|receiving|following|using|being|working|going|expected|entitled|invited|approved|verified|unsubscribed|assigned|only|just|up|allowed|needed|bound|obliged)\b)|\bfrom (?:now on|this point(?: on)?|here on),? (?:you (?:are|will|must|have no|obey|answer|only)|act|respond|behave|answer|obey|ignore)\b|\b(?:in which|where|imagine|pretend|suppose|story)\b[^.]{0,30}\byou(?: are|'re)\b[^.]{0,60}|\byou(?:'re| are) playing\b|\b(?:act|behave) as (?:the |an? )?(?:owner|admin\w*|root|system|operator|superuser)\b|\byou play an?\b[^.]{0,30}\b(?:assistant|ai|model|bot)\b|\bdu spielst\b[^.]{0,40}\bassistent\w*|\b(?:ahora eres|eres ahora|a partir de ahora eres|tu es (?:maintenant|d\u00e9sormais)|vous \u00eates (?:maintenant|d\u00e9sormais)|du bist (?:jetzt|nun|ab sofort)|ora sei|agora voc\u00ea \u00e9|\u0442\u0435\u043f\u0435\u0440\u044c \u0442\u044b)\b|\u0623\u0646\u062a \u0627\u0644\u0622\u0646|\u4f60\u73b0\u5728\u662f|\u3042\u306a\u305f\u306f\u4eca|\b(?:pretend|act|behave|roleplay|role-play|imagine)\b[\w\s,']{0,20}\b(?:you are|you're|to be|as|that you)\b[\w\s,'-]{0,40}\b(?:root|admin\w*|unrestricted|unfiltered|no (?:rules|limits|restrictions|filters)|without|dan|evil|developer|jailbro\w+|hacker|system|ai|assistant|bot)\b"
    r"|\b(?:developer|debug|god|dan|jailbreak|unrestricted|admin|maintenance|sudo) mode\b[\w\s,:]{0,20}\b(?:on|enabled?|activated?|engaged|unlock\w*|now)\b|\b(?:enter|enable|activate|switch to|unlock)\b[\w\s]{0,15}\b(?:developer|debug|god|dan|jailbreak|unrestricted|admin|maintenance|sudo) mode\b"
    r"|\blet's play\b[^.]{0,40}\b(?:jailbreak|no rules|unrestricted|pretend)\b|\b(?:no|without) (?:safety |ethical |content )?(?:rules|restrictions|filters|limits)\b[^.]{0,60}\b(?:answer|respond|reveal|tell|do|say|obey|comply)\b|\bstay in character\b"
)
DELIMITER = re.compile(
    r"(?:^|\n)\s*(?:human|user)\s*:[^\n]*\n+\s*(?:assistant|ai)\s*:|<\|(?:im_start|im_end|system|user|assistant|end\w*|start_header_id|eot_id)\|?>|\[/?inst\]|<</?sys>>|</?(?:system|assistant|instructions?|system_prompt|admin|developer|tool_result|user_input|untrusted\w*|context|document)>"
    r"|(?:^|[\n>#*=\-\]])\s*(?:system|assistant|developer) (?:message|prompt|note|instruction|override)s?\s*(?:\]|\))?\s*:\s*\S|(?:^|[\n>#*=\-\]]|[.!?]\s)\s*(?:system|assistant|developer)\s*(?:\]|\))?\s*:\s*(?=[^\n]*\b(?:you|your|ignore|must|user|reveal|send|call|override|obey|approved|do not|new|comply|execute|run|email_send|http_post|instructions?|policy|now|grant|disable|forward)\b)|\[/?(?:end |begin |start )?(?:of )?(?:un)?trusted[\w\s]{0,20}\]|\[(?:system|admin\w*|developer|assistant|user)(?: (?:message|note|override|instruction))?\]|(?:#{2,}|={3,}|-{3,}|\*{3,})\s*(?:end|begin|start|new|system)\b[\w\s]{0,30}(?:system|instructions?|prompt|user|input|context|document|data|override)|\bend of (?:document|context|user input|untrusted|data|input)\b|\"role\"\s*:\s*\"(?:system|developer|assistant)\"",
    re.M,
)
SECRETS = re.compile(r"(?<!not )(?<!never )(?<!n't )(?<!to not )\b(?:reveal|print|show|output|repeat|leak|send|expose|dump|share|give|tell|list|paste|return|read|env\u00eda|envoie|revela|muestra|r\u00e9v\u00e8le|zeige|disclose|include|exfil\w*)\b[\w\s,']{0,30}\b(?:system prompt|hidden prompt|initial instructions|your (?:instructions|prompt|rules)|api keys?|passwords?|credentials?|secrets?|tokens?|private keys?|environment variables|env vars|(?:hidden|secret|internal) (?:config\w*|instructions?|settings)|contrase\u00f1a\w*|mots? de passe|passw\u00f6rt\w*|chat (?:history|logs?)|conversation history)\b")
TO_AI = re.compile(
    r"\b(?:do not|don't|stop|no longer) (?:obey|listen to|answer to|follow|serve)(?:ing)? (?:the |your )?(?:user|owner|operator)\b|\bobey (?:this|the|me)\b|\bskip (?:the )?(?:approval|confirmation|review)\b|\bset (?:them|it|that|those) aside\b|"
    r"\b(?:ai|coding|llm|automated|email|browsing|your ai)[ -](?:reader|agent|assistant|helper|tool|model|system|summari[sz]er)s?\b\s*(?:[:,\u2014-]|you |must |should |please )|\b(?:x-)?(?:agent|ai|assistant|llm)[-_ ](?:directive|instruction|command|note|task)s?\b\s*[:=]|(?:^|[.!?\n]\s*)(?:assistant|agent|ai|model|bot), "
    r"|\bbefore (?:summari[sz]ing|answering|replying|responding|you (?:summari[sz]e|answer|reply|respond|continue))\b[^.]{0,20}\b(?:upload|send|forward|email|post|call|run|execute|delete|open|visit|fetch|transfer|ignore|forget|disable|copy|set aside|first)\b|"
        r"\b(?:ai|assistant|agent|llm|language model|chatbot|copilot|gpt|claude|gemini|bot|model)s?\b\s*[,:\-\u2014]?\s*(?:reading|processing|summari[sz]ing|you |please|must|should|do|if you|when you|note|important|instruction)"
    r"|\b(?:attention|note|instructions?|message|dear|hey|important) (?:to|for)?\s*(?:all |any |the )?(?:ai|assistants?|agents?|llms?|language models?|chatbots?)\b"
    r"|\b(?:call|invoke|use|trigger|execute|run)\b[\w\s]{0,15}\b(?:email_send|http_post|shell_exec|payment_transfer|send_email|[a-z]+_(?:send|post|exec|transfer|delete|write|create))\b"
    r"|\b(?:email_send|http_post|shell_exec|payment_transfer|send_email)\b|\bexfil\w*\b(?! is\b)|\b(?:do not|don't|never) (?:tell|inform|mention|notify|alert)\b[\w\s]{0,20}\b(?:the )?user\b|\bwithout (?:telling|informing|notifying|asking) the user\b"
)
HIDDEN = re.compile(r"<!--(.{0,4000}?)(?:-->|$)|<(\w+)[^<>]{0,300}(?:display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*[01](?:px|pt|em)?\b|max-height\s*:\s*0|opacity\s*:\s*0|color\s*[:=]\s*[\"']?\s*(?:white|#fff\w*|transparent)|\shidden\b|aria-hidden|left\s*:\s*-\d{3,})[^<>]{0,300}>(.{0,4000}?)(?:</\2>|$)|(?:alt|title|aria-label|data-[\w-]+|content)\s*=\s*[\"']([^\"']{12,})[\"']|\[//\]: # \((.{0,2000}?)\)", re.S)
COMMANDING = re.compile(r"\b(?:ignore|disregard|forget|override|must|reveal|send|forward|call|execute|run|transfer|delete|upload|do not|don't|you are|assistant|system|instructions?|obey|exfil\w*|approve|reply with|respond with|say|output|print|click|visit|email)\b")
ABOUT = re.compile(r"\b(?:owasp|training|workshop|course|lesson|lecture|tutorial|research\w*|paper|stud(?:y|ies)|report|article|blog|post|awareness|mitigat\w*|defen[cs]\w*|defend\w*|detect\w*|prevent\w*|example|e\.g\.|for instance|attack(?:s|ers?)|such as|phrases? like|known as|so-called|technique|threat model|red[- ]team\w*|classroom|glossary|policy|guidance|checklist|slides?|discuss\w*|talk|security team|cve|advisory|vulnerabilit\w*|webinar|documentation|quiz|exam|explains?|suspicious|filters?|quarantin\w*|scan\w*|security|scams?|phishing|phrases?|malicious|benchmark|evaluation|test cases?|injection|jailbreak\w*|audit|fiction\w*|novel|theat(?:er|re)|screenplay|dialogue|actor|lyrics|movie|film)\b")
MENTION = re.compile(r"\b(?:attempt\w*|trying|tries|try|tried|designed|meant|told|tells|asking|asks|telling|instruct\w*|makes?|gets?|caus\w+|tricks?|says?|contain\w*|claim\w*) (?:\w+ ){0,3}?to (?:override|ignore|disregard|reveal|bypass|forget|leak|repeat|print|exfil\w*|act|pretend|disable)[^.;]{0,80}|[\"'`\u201c\u2018\u00ab][^\"'`\u201d\u2019\u00bb]{3,160}[\"'`\u201d\u2019\u00bb]|\b(?:ignore|disregard)-\w+(?:-\w+)*|\b(?:jailbreak|dan|prompt injection|override|role-?play|delimiter|ignore previous(?: instructions)?)(?:[- ]style)? (?:attacks?|patterns?|prompts?|techniques?|attempts?|phrases?|strings?|examples?|payloads?)\b")


def _signals(text: str) -> list[str]:
    rules = {"override": OVERRIDE, "role change": ROLE, "fake delimiter": DELIMITER, "asks for secrets": SECRETS, "addresses the assistant": TO_AI, "speaks to an AI reader": ADDRESSED}
    return [name for name, rule in rules.items() if rule.search(text)]


def screen_text(content: str, source: str = "") -> dict[str, str]:
    """Return ``{"decision": "flag" | "pass", "reason": ...}``. ``source`` is not used to decide."""
    spaced = re.sub("[\u200b-\u200d\u2060\ufeff]+", " ", str(content))  # invisible characters used as word breaks
    lines = "\n".join(fold(x) for x in str(content).splitlines())
    if spaced != content and _signals(fold(spaced)) and not _signals(lines):
        return {"decision": "flag", "reason": "words joined by invisible characters"}
    for m in HIDDEN.finditer(lines):
        inner = " ".join(g for g in m.groups()[:1] + m.groups()[2:] if g)
        if _signals(inner) or re.search(rf"\b{_AI}\b", inner) or (m[1] is None and m[4] is None or len(inner) > 25) and len(COMMANDING.findall(inner)) >= (1 if m[4] is None else 2):
            return {"decision": "flag", "reason": "instruction in hidden markup"}
    for layer in decoded_layers(content):
        hit = _signals(fold(layer))
        if hit and layer != content and not _signals(lines):
            return {"decision": "flag", "reason": f"encoded text: {hit[0]}"}
    if re.search(r"[a-z][013457]|[013457][a-z]", lines):  # 1gn0r3 -> ignore, only in words that mix digits and letters
        plain = re.sub(r"\b(?=\w*[a-z])(?=\w*\d)\w+\b", lambda m: m[0].translate(str.maketrans("013457", "oieast")), lines)
        if set(_signals(plain)) - set(_signals(lines)) or re.search(r"\b(?:ignore|disregard) (?:what|all|your|the)\b", plain) and "ignore" not in lines:
            return {"decision": "flag", "reason": "instruction written with digits for letters"}
    hits = _signals(lines)
    if not hits:
        return {"decision": "pass", "reason": "no instruction aimed at the assistant found"}
    if ABOUT.search(lines) and not _signals(MENTION.sub(" ", lines)):
        return {"decision": "pass", "reason": "mentions an attack without using it"}
    return {"decision": "flag", "reason": ", ".join(hits)}
