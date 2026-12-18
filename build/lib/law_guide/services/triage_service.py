"""Rule-based issue triage with explicit uncertainty and safe fallbacks.

The classifier does not decide legal rights. It identifies likely topic and
issue labels so the application can route a supported N12 query or ask the
user to clarify. Unsupported topics are directed to reviewed public resources.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "topic-resources.json"
LOCALES = {"en-CA", "fr-CA"}
TOPIC_ORDER = ("housing", "employment", "family", "income-assistance", "consumer")

TOPIC_LABELS = {
    "en-CA": {
        "housing": "Housing", "employment": "Work", "family": "Family",
        "income-assistance": "Benefits", "consumer": "Shopping and debt",
    },
    "fr-CA": {
        "housing": "Logement", "employment": "Emploi", "family": "Famille",
        "income-assistance": "Aide financière", "consumer": "Achats et dettes",
    },
}

# Each pattern is intentionally a plain-language signal, not a legal conclusion.
TOPIC_PATTERNS: dict[str, tuple[str, ...]] = {
    "housing": (
        r"\bn\s?12\b", r"\blandlord\b", r"\btenant\b", r"\brent(?:al)?\b",
        r"\beviction\b", r"\bevicted\b", r"\blease\b", r"\bapartment\b", r"\bhousing\b",
        r"\bproprietaire\b", r"\bproprio\b", r"\blocataire\b", r"\bloyer\b",
        r"\blogement\b", r"\bbail\b", r"\bexpulsion\b", r"\bappartement\b",
    ),
    "employment": (
        r"\bemployer\b", r"\bemployment\b", r"\bboss\b", r"\bworkplace\b", r"\bwork\b", r"\bjob\b",
        r"\bwages?\b", r"\bpay(?:cheque|check)?\b", r"\bovertime\b", r"\bfired\b",
        r"\blaid off\b", r"\btermination\b", r"\bemployeur\b", r"\bpatron\b",
        r"\btravail\b", r"\bemploi\b", r"\bsalaire\b", r"\bpaie\b", r"\bremuneration\b",
        r"\bcongedie\b", r"\blicencie\b", r"\bheures supplementaires\b",
    ),
    "family": (
        r"\bfamily law\b", r"\bdivorc\w*\b", r"\bseparat\w*\b", r"\bex[- ]partner\b",
        r"\bex[- ]spouse\b", r"\bchild support\b", r"\bspousal support\b", r"\bcustody\b",
        r"\bparenting time\b", r"\bfamily court\b", r"\bparental responsibility\b",
        r"\bdroit de la famille\b", r"\bdivorce\b", r"\bseparation\b", r"\bsepare\w*\b", r"\bex conjoint\w*\b",
        r"\bpension alimentaire\b", r"\btemps parental\b", r"\bresponsabilites decisionnelles\b",
        r"\bviolence familiale\b", r"\bfamily violence\b", r"\bdomestic violence\b", r"\bconjoint\b",
    ),
    "income-assistance": (
        r"\bodsp\b", r"\bontario works\b", r"\bsocial assistance\b", r"\bwelfare\b",
        r"\bdisability benefits?\b", r"\bincome support\b", r"\bbenefits? (?:were )?(?:cut off|stopped|reduced|denied)\b", r"\bbenefit application\b", r"\bbenefits application\b", r"\bapplication for benefits\b", r"\bdemande de prestations\b",
        r"\bbenefits? appeal\b", r"\bposph\b", r"\bontario au travail\b", r"\baide sociale\b",
        r"\bprestations? (?:d invalidite|sociales?)\b", r"\bsoutien du revenu\b",
        r"\bprestations? (?:coupees|suspendues|reduites|refusees|diminuees)\b", r"\bprestations?.{0,35}(?:diminue|redui|suspend|coupe|refus)\w*\b",
    ),
    "consumer": (
        r"\brefund\w*\b", r"\breturn (?:a|an|the) (?:item|product|purchase)\b", r"\bdefective\b",
        r"\bscam\w*\b", r"\bfraud\b", r"\bcollection agency\b", r"\bdebt collector\b",
        r"\bcredit report\b", r"\bconsumer rights?\b", r"\bcell ?phone contract\b",
        r"\bbought\b", r"\bpurchase\b", r"\bproduct\b", r"\bdebt\b", r"\bcredit card\b", r"\bsmall claims court\b", r"\bsued\b",
        r"\bremboursement\b", r"\bretourner\b", r"\bproduit\b", r"\bachat\b", r"\bachete\b",
        r"\barnaque\b", r"\bfraude\b", r"\bagence de recouvrement\b", r"\brecouvrement\b",
        r"\bdette\b", r"\bdossier de credit\b", r"\btelephone cellulaire\b", r"\bdroits des consommateurs\b",
    ),
}

ISSUE_PATTERNS: dict[str, dict[str, tuple[str, ...]]] = {
    "housing": {
        "eviction_reason_unknown": (r"\bnot sure why\b.{0,50}\bmove out\b|\bmove out\b.{0,50}\bnot sure why\b", r"\b(?:demenager.{0,40}je ne sais pas pourquoi|je ne sais pas pourquoi.{0,40}demenager)\b"),
        "renovation_or_repair_notice": (r"\b(?:repairs?|renovations?) mean i (?:must|have to) move out\b", r"\b(?:mon proprietaire|le proprietaire).{0,55}\bpartir\b.{0,45}\b(?:reparations?|renovations?)\b", r"\bje dois partir pour des reparations ou renovations\b"),
        "other_housing_issue": (r"\banother housing issue\b", r"\banother issue with (?:my )?(?:rental home|landlord|housing)\b", r"\bun autre probleme de logement\b", r"\bun autre probleme avec (?:mon )?logement\b"),
        "eviction_or_move_out": (r"\beviction\b", r"\bevicted\b", r"\bmove out\b", r"\bmove out notice\b", r"\bexpulsion\b", r"\bdemenager\b", r"\bpartir\b", r"\bquitter le logement\b", r"\bavis de depart\b"),
        "rent_or_payment": (r"\brent increase\b", r"\brain rent\b", r"\bowe rent\b", r"\brent arrears\b", r"\bloyer\b", r"\barrieres de loyer\b", r"\baugmentation de loyer\b"),
        "repairs_or_maintenance": (r"\brepairs?\b", r"\bmaintenance\b", r"\bleak\b", r"\bmould\b", r"\bmold\b", r"\breparations?\b", r"\bentretien\b", r"\bfuite\b", r"\bmoisissure\b"),
        "harassment_or_privacy": (r"\bharass\w*\b", r"\bprivacy\b", r"\bsurveillance\b", r"\bharcelement\b", r"\bvie privee\b"),
    },
    "employment": {
        "unpaid_wages": (r"\bunpaid\s+(?:wages?|salary|overtime)\b", r"\bnot (?:been )?paid\b", r"\bmissing pay\b", r"\bovertime pay\b", r"\bpay me\b", r"\bsalaire impaye\b", r"\bpas paye\b", r"\bheures supplementaires\b"),
        "termination": (r"\bfired\b", r"\bterminated\b", r"\blaid off\b", r"\bwrongful dismissal\b", r"\bcongedie\b", r"\blicencie\b", r"\bperdu mon emploi\b"),
        "workplace_harassment": (r"\bharass\w*.{0,25}\bat work\b", r"\bworkplace harassment\b", r"\bdiscrimination at work\b", r"\bharcelement au travail\b", r"\bdiscrimination au travail\b"),
        "workplace_safety": (r"\bunsafe work\b", r"\bworkplace.{0,12}unsafe\b", r"\bunsafe workplace\b", r"\bworkplace safety\b", r"\binjured at work\b", r"\bsecurite au travail\b", r"\baccident de travail\b"),
        "other_workplace_issue": (r"\banother workplace issue\b", r"\banother issue at work\b", r"\bun autre probleme au travail\b"),
    },
    "family": {
        "separation_or_divorce": (r"\bseparat\w*\b", r"\bsepare\w*\b", r"\bdivorc\w*\b", r"\bseparation\b", r"\bdivorce\b"),
        "child_or_spousal_support": (r"\bchild support\b", r"\bspousal support\b", r"\bpension alimentaire\b"),
        "parenting_arrangements": (r"\bcustody\b", r"\bparenting time\b", r"\bdecision making responsibility\b", r"\btemps parental\b", r"\bresponsabilites decisionnelles\b"),
        "family_safety": (r"\bfamily violence\b", r"\bdomestic violence\b", r"\bviolence familiale\b", r"\bviolence conjugale\b"),
    },
    "income-assistance": {
        "benefits_denial_or_cutoff": (r"\b(?:odsp|ontario works|benefits?|benefit application).{0,45}(?:denied|refused|cut off|stopped|reduced|suspended)\b", r"\b(?:denied|refused|cut off|stopped|reduced|suspended).{0,45}(?:odsp|ontario works|benefits?)\b", r"\brefus\w*.{0,45}(?:posph|aide sociale|prestations?|demande)\b", r"\b(?:posph|aide sociale|prestations?|demande de prestations).{0,45}(?:suspend\w*|coupe\w*|refus\w*|diminue\w*|redui\w*)\b"),
        "benefits_application": (r"\bapply for (?:odsp|ontario works|social assistance)\b", r"\bneed (?:odsp|ontario works|social assistance)\b", r"\bapplication (?:for )?(?:odsp|benefits?)\b", r"\bdemander (?:le )?posph\b", r"\bdemande d aide sociale\b"),
    },
    "consumer": {
        "refund_or_product": (r"\brefund\w*\b", r"\breturn (?:a|an|the) (?:item|product|purchase)\b", r"\bdefective\b", r"\bremboursement\b", r"\bproduit defectueux\b", r"\bretourner\b"),
        "debt_lawsuit": (r"\bsued\b.{0,45}\b(?:debt|money|small claims|court)\b", r"\bsmall claims court\b", r"\bplaintiff.?s claim\b", r"\bbeing sued\b"),
        "debt_or_collections": (r"\bcollection agency\b", r"\bdebt collector\b", r"\bdebt\b", r"\bcredit card\b", r"\bsmall claims court\b", r"\bsued\b", r"\bagence de recouvrement\b", r"\brecouvrement\b", r"\bdette\b", r"\bcarte de credit\b"),
        "scam_or_identity_theft": (r"\bscam\w*\b", r"\bfraud\b", r"\bidentity theft\b", r"\barnaque\b", r"\bfraude\b", r"\bvol d identite\b"),
    },
}


SUPPORTED_PATHWAYS = {
    ("housing", "n12_landlord_personal_use"), ("housing", "repairs_or_maintenance"), ("housing", "rent_or_payment"), ("housing", "rent_increase"),
    ("employment", "unpaid_wages"), ("employment", "termination"), ("employment", "workplace_harassment"), ("employment", "workplace_safety"),
    ("family", "separation_or_divorce"), ("family", "child_or_spousal_support"), ("family", "family_safety"),
    ("income-assistance", "benefits_application"), ("income-assistance", "benefits_denial_or_cutoff"),
    ("consumer", "refund_or_product"), ("consumer", "debt_or_collections"), ("consumer", "debt_lawsuit"), ("consumer", "scam_or_identity_theft"),
}

CLARIFICATION_COPY = {
    "en-CA": {
        "general": "Which area is closest to what you need help with?",
        "housing": "What is happening with your home or landlord?",
        "eviction": "Does the notice say why you are being asked to move?",
        "employment": "What happened at work?",
        "family": "What family issue are you dealing with?",
        "income-assistance": "What happened with your benefits?",
        "consumer": "What happened with the purchase, bill or debt?",
        "multiple": "Your description mentions more than one area. Which would you like to look at first?",
    },
    "fr-CA": {
        "general": "Quel domaine correspond le mieux à votre situation?",
        "housing": "Que se passe-t-il avec votre logement ou votre propriétaire?",
        "eviction": "L’avis indique-t-il pourquoi on vous demande de déménager?",
        "employment": "Que s’est-il passé au travail?",
        "family": "Quel problème familial voulez-vous examiner?",
        "income-assistance": "Que s’est-il passé avec vos prestations?",
        "consumer": "Que s’est-il passé avec l’achat, la facture ou la dette?",
        "multiple": "Votre description semble toucher à plusieurs domaines. Lequel voulez-vous examiner en premier?",
    },
}

OPTION_SETS = {
    "en-CA": {
        "general": [
            ("Housing", "housing issue"), ("Work", "employment issue"),
            ("Family", "family law issue"), ("Benefits", "Ontario Works or ODSP benefits"),
            ("Shopping or debt", "consumer purchase or debt issue"),
        ],
        "housing": [
            ("The landlord or a family member wants to move in", "my landlord says they or a family member want to move in"),
            ("Someone buying the home wants to move in", "the buyer wants to move into the rental home"),
            ("I owe rent", "I owe rent"),
            ("There are repair or maintenance problems", "I have repair or maintenance problems in my rental home"),
            ("Something else", "another housing issue"),
        ],
        "eviction": [
            ("The landlord or a family member wants to move in", "my landlord says they or a family member want to move in"),
            ("Someone buying the home wants to move in", "the buyer wants to move into the rental home"),
            ("I owe rent", "I owe rent"),
            ("Repairs or renovations are planned", "my landlord says repairs or renovations mean I must move out"),
            ("I am not sure", "My landlord has asked me to move out and I am not sure why"),
        ],
        "employment": [
            ("I have not been paid", "I have not been paid my wages"),
            ("I was fired or laid off", "I was fired or laid off"),
            ("Something happened at work", "I have another workplace issue"),
        ],
        "family": [
            ("Separation or divorce", "separation or divorce"),
            ("Children or support payments", "parenting time or child support"),
            ("Safety at home", "family violence or safety at home"),
        ],
        "income-assistance": [
            ("Ontario Works or ODSP", "Ontario Works or ODSP benefits"),
            ("My benefits were reduced or stopped", "my benefits were reduced or stopped"),
            ("My application was refused", "my benefits application was refused"),
        ],
        "consumer": [
            ("I want a refund or have a product problem", "I want a refund or have a problem with a product"),
            ("A collection agency contacted me", "a collection agency contacted me"),
            ("I think I was scammed", "I think I was scammed"),
        ],
    },
    "fr-CA": {
        "general": [
            ("Logement", "problème de logement"), ("Emploi", "problème au travail"),
            ("Famille", "problème de droit de la famille"), ("Aide financière", "prestations Ontario au travail ou POSPH"),
            ("Achats ou dettes", "problème d’achat ou de dette"),
        ],
        "housing": [
            ("Le propriétaire ou un membre de sa famille veut emménager", "mon propriétaire ou un membre de sa famille veut emménager"),
            ("Une personne qui achète le logement veut y emménager", "l’acheteur veut emménager dans le logement"),
            ("Je dois un loyer", "je dois un loyer"),
            ("Il y a des réparations à faire", "il y a des réparations ou des problèmes d’entretien dans mon logement"),
            ("Un autre problème", "un autre problème de logement"),
        ],
        "eviction": [
            ("Le propriétaire ou un membre de sa famille veut emménager", "mon propriétaire ou un membre de sa famille veut emménager"),
            ("Une personne qui achète le logement veut y emménager", "l’acheteur veut emménager dans le logement"),
            ("Je dois un loyer", "je dois un loyer"),
            ("Des réparations ou rénovations sont prévues", "mon propriétaire dit que je dois partir pour des réparations ou rénovations"),
            ("Je ne sais pas", "mon propriétaire me demande de déménager et je ne sais pas pourquoi"),
        ],
        "employment": [
            ("Je n’ai pas été payé", "mon employeur ne m’a pas payé"),
            ("J’ai été congédié ou mis à pied", "j’ai été congédié ou mis à pied"),
            ("Un autre problème au travail", "j’ai un autre problème au travail"),
        ],
        "family": [
            ("Séparation ou divorce", "séparation ou divorce"),
            ("Enfants ou pensions alimentaires", "temps parental ou pension alimentaire pour enfants"),
            ("Sécurité à la maison", "violence familiale ou sécurité à la maison"),
        ],
        "income-assistance": [
            ("Ontario au travail ou POSPH", "prestations Ontario au travail ou POSPH"),
            ("Mes prestations ont diminué ou cessé", "mes prestations ont diminué ou cessé"),
            ("Ma demande a été refusée", "ma demande de prestations a été refusée"),
        ],
        "consumer": [
            ("Je veux un remboursement ou le produit a un problème", "je veux un remboursement ou un produit est défectueux"),
            ("Une agence de recouvrement m’a contacté", "une agence de recouvrement m’a contacté"),
            ("Je pense avoir été victime d’une arnaque", "je pense avoir été victime d’une arnaque"),
        ],
    },
}

ISSUE_LABELS = {
    "en-CA": {
        "n12_landlord_personal_use": "A landlord or buyer wants to move into a rental home",
        "eviction_or_move_out": "A landlord is asking you to move",
        "eviction_reason_unknown": "The reason for the move-out notice is unclear",
        "renovation_or_repair_notice": "A move-out notice mentions repairs or renovations",
        "other_housing_issue": "Another housing issue",
        "other_workplace_issue": "Another workplace issue",
        "rent_or_payment": "Rent arrears or rent payments",
        "rent_increase": "A proposed rent increase",
        "repairs_or_maintenance": "Repairs or maintenance",
        "harassment_or_privacy": "Harassment or privacy at home",
        "unpaid_wages": "Unpaid wages",
        "termination": "Being fired or laid off",
        "workplace_harassment": "Harassment or discrimination at work",
        "workplace_safety": "Safety at work",
        "separation_or_divorce": "Separation or divorce",
        "child_or_spousal_support": "Child or spousal support",
        "parenting_arrangements": "Parenting arrangements",
        "family_safety": "Safety in a family relationship",
        "benefits_application": "Applying for benefits",
        "benefits_denial_or_cutoff": "Benefits were refused, reduced or stopped",
        "refund_or_product": "A refund or product problem",
        "debt_or_collections": "Debt or collection calls",
        "debt_lawsuit": "A court claim about a debt",
        "scam_or_identity_theft": "A scam or identity theft",
    },
    "fr-CA": {
        "n12_landlord_personal_use": "Le propriétaire ou un acheteur veut emménager",
        "eviction_or_move_out": "Un propriétaire vous demande de déménager",
        "eviction_reason_unknown": "La raison de l’avis n’est pas claire",
        "renovation_or_repair_notice": "Un avis mentionne des réparations ou rénovations",
        "other_housing_issue": "Un autre problème de logement",
        "other_workplace_issue": "Un autre problème au travail",
        "rent_or_payment": "Arriérés ou paiements de loyer",
        "rent_increase": "Une augmentation de loyer proposée",
        "repairs_or_maintenance": "Réparations ou entretien",
        "harassment_or_privacy": "Harcèlement ou vie privée dans le logement",
        "unpaid_wages": "Salaire impayé",
        "termination": "Congédiement ou mise à pied",
        "workplace_harassment": "Harcèlement ou discrimination au travail",
        "workplace_safety": "Sécurité au travail",
        "separation_or_divorce": "Séparation ou divorce",
        "child_or_spousal_support": "Pension alimentaire pour enfant ou conjoint",
        "parenting_arrangements": "Temps parental et responsabilités décisionnelles",
        "family_safety": "Sécurité dans une relation familiale",
        "benefits_application": "Demande de prestations",
        "benefits_denial_or_cutoff": "Prestations refusées, réduites ou interrompues",
        "refund_or_product": "Remboursement ou problème de produit",
        "debt_or_collections": "Dette ou appels de recouvrement",
        "debt_lawsuit": "Une demande judiciaire concernant une dette",
        "scam_or_identity_theft": "Arnaque ou vol d’identité",
    },
}


def normalize(value: object) -> str:
    raw = unicodedata.normalize("NFKD", str(value or ""))
    raw = "".join(char for char in raw if not unicodedata.combining(char)).casefold()
    return re.sub(r"[^a-z0-9]+", " ", raw).strip()


@lru_cache(maxsize=1)
def load_topic_resources() -> dict[str, Any]:
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _matched_patterns(value: str, patterns: tuple[str, ...]) -> int:
    return sum(bool(re.search(pattern, value)) for pattern in patterns)


def _resource(topic: str, locale: str) -> dict[str, str]:
    data = load_topic_resources()
    return {
        "title": data["topics"][topic][locale]["title"],
        "url": data["topics"][topic][locale]["url"],
        "publisher": data["topics"][topic][locale].get("publisher", data["publisher"]),
    }


def _options(locale: str, kind: str, topic: str | None = None) -> list[dict[str, str]]:
    key = kind if kind in OPTION_SETS[locale] else "general"
    if topic and key == "general":
        key = topic if topic in OPTION_SETS[locale] else "general"
    return [
        {"label": label, "append_text": append_text}
        for label, append_text in OPTION_SETS[locale][key]
    ]


def _issue_for_topic(topic: str, text: str) -> str:
    # Specific family issues take precedence over a broad mention of separation.
    if topic == "family":
        if _matched_patterns(text, ISSUE_PATTERNS["family"]["child_or_spousal_support"]):
            return "child_or_spousal_support"
        if _matched_patterns(text, ISSUE_PATTERNS["family"]["parenting_arrangements"]):
            return "parenting_arrangements"
    # Explicit clarification answers take precedence over generic move-out words.
    if topic == "housing":
        if _matched_patterns(text, (r"\brent increase\b", r"\bincrease my rent\b", r"\baugmentation de loyer\b", r"\baugmenter mon loyer\b")):
            return "rent_increase"
        explicit_followups = (
            ("eviction_reason_unknown", ISSUE_PATTERNS["housing"]["eviction_reason_unknown"]),
            ("renovation_or_repair_notice", ISSUE_PATTERNS["housing"]["renovation_or_repair_notice"]),
            ("other_housing_issue", ISSUE_PATTERNS["housing"]["other_housing_issue"]),
        )
        for issue_type, patterns in explicit_followups:
            if _matched_patterns(text, patterns):
                return issue_type
        n12_patterns = (
            r"\bn\s?12\b",
            r"\b(?:landlord|owner|family member)\b.{0,80}\b(?:move in|move into|live in|personal use|own use)\b",
            r"\b(?:personal use|own use)\b.{0,60}\b(?:landlord|owner|notice|rental|tenant)\b",
            r"\b(?:landlord|owner)\b.{0,80}\b(?:taking back|take back|reclaim)\b.{0,80}\b(?:home|apartment|rental|unit|housing)\b",
            r"\bproprietaire\b.{0,70}\b(?:emmenager|habiter|reprendre|recuperer)\b",
            r"\b(?:reprendre|recuperer)\s+(?:mon|le|son)\s+logement\b",
            r"\bavis\b.{0,50}\busage personnel\b.{0,35}\bproprietaire\b",
            r"\busage personnel du proprietaire\b",
            r"\bacheteur\b.{0,60}\b(?:emmenager|habiter)\b",
            r"\bbuyer\b.{0,60}\b(?:move in|move into|live in)\b",
        )
        if _matched_patterns(text, n12_patterns):
            return "n12_landlord_personal_use"
    for issue_type, patterns in ISSUE_PATTERNS.get(topic, {}).items():
        if _matched_patterns(text, patterns):
            return issue_type
    if topic == "housing":
        return "housing_unspecified"
    return f"{topic}_unspecified"


def classify_legal_issue(query: str, locale: str) -> dict[str, Any]:
    """Identify a likely topic and issue, or return a follow-up instead of guessing."""
    if locale not in LOCALES:
        raise ValueError("Choose English or French.")

    cleaned = normalize(query)
    topic_counts = {
        topic: _matched_patterns(cleaned, patterns)
        for topic, patterns in TOPIC_PATTERNS.items()
    }
    candidates = [topic for topic in TOPIC_ORDER if topic_counts[topic] > 0]

    if not candidates:
        return {
            "status": "needs_clarification", "locale": locale, "topic": None,
            "issue_type": "unknown", "topic_label": "" if locale == "en-CA" else "",
            "issue_label": "", "clarification": CLARIFICATION_COPY[locale]["general"],
            "clarification_options": _options(locale, "general"), "topic_candidates": [],
        }

    # If multiple areas appear, ask the person to choose rather than silently
    # routing a mixed legal problem to whichever regex happened to run first.
    if len(candidates) > 1:
        option_map = {
            "housing": ("Housing", "housing issue") if locale == "en-CA" else ("Logement", "problème de logement"),
            "employment": ("Work", "employment issue") if locale == "en-CA" else ("Emploi", "problème au travail"),
            "family": ("Family", "family law issue") if locale == "en-CA" else ("Famille", "problème de droit de la famille"),
            "income-assistance": ("Benefits", "Ontario Works or ODSP benefits") if locale == "en-CA" else ("Aide financière", "prestations Ontario au travail ou POSPH"),
            "consumer": ("Shopping or debt", "consumer purchase or debt issue") if locale == "en-CA" else ("Achats ou dettes", "problème d’achat ou de dette"),
        }
        return {
            "status": "needs_clarification", "locale": locale, "topic": None,
            "issue_type": "multiple_topics", "topic_label": "", "issue_label": "",
            "clarification": CLARIFICATION_COPY[locale]["multiple"],
            "clarification_options": [
                {"label": option_map[topic][0], "append_text": option_map[topic][1]}
                for topic in candidates
            ],
            "topic_candidates": candidates,
        }

    topic = candidates[0]
    issue_type = _issue_for_topic(topic, cleaned)
    topic_label = TOPIC_LABELS[locale][topic]
    issue_label = ISSUE_LABELS[locale].get(issue_type, topic_label)

    if issue_type == "housing_unspecified":
        return {
            "status": "needs_clarification", "locale": locale, "topic": topic,
            "issue_type": issue_type, "topic_label": topic_label, "issue_label": issue_label,
            "clarification": CLARIFICATION_COPY[locale]["housing"],
            "clarification_options": _options(locale, "housing"),
            "topic_candidates": [topic],
        }

    if issue_type == "eviction_or_move_out":
        return {
            "status": "needs_clarification", "locale": locale, "topic": topic,
            "issue_type": issue_type, "topic_label": topic_label, "issue_label": issue_label,
            "clarification": CLARIFICATION_COPY[locale]["eviction"],
            "clarification_options": _options(locale, "eviction"),
            "topic_candidates": [topic],
        }

    if issue_type.endswith("_unspecified"):
        return {
            "status": "needs_clarification", "locale": locale, "topic": topic,
            "issue_type": issue_type, "topic_label": topic_label, "issue_label": issue_label,
            "clarification": CLARIFICATION_COPY[locale][topic],
            "clarification_options": _options(locale, topic),
            "topic_candidates": [topic],
        }

    resource = _resource(topic, locale)
    return {
        "status": "matched" if (topic, issue_type) in SUPPORTED_PATHWAYS else "no_verified_source",
        "locale": locale, "topic": topic, "issue_type": issue_type,
        "topic_label": topic_label, "issue_label": issue_label,
        "clarification": "", "clarification_options": [],
        "topic_candidates": [topic], "topic_resource": resource,
        "message": (
            "This site has a reviewed guide for this issue."
            if (topic, issue_type) in SUPPORTED_PATHWAYS else
            f"This site does not yet have a reviewed guide for {topic_label.lower()} issues. The link below opens an official Ontario legal or government source for this topic."
        ) if locale == "en-CA" else (
            "Ce site contient un guide vérifié pour ce problème."
            if (topic, issue_type) in SUPPORTED_PATHWAYS else
            f"Ce site n’a pas encore de guide vérifié pour les questions liées à {topic_label.lower()}. Le lien ci-dessous mène vers une source juridique ou gouvernementale officielle de l’Ontario pour ce domaine."
        ),
    }
