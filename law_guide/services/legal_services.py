"""Source-backed legal search, guided pathways and deterministic date checks."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path
from typing import Any

from law_guide.services.triage_service import classify_legal_issue, normalize

DATA_FILE = Path(__file__).resolve().parents[1] / "data" / "legal-sources.json"
LOCALES = {"en-CA", "fr-CA"}
TOPICS = {"housing", "employment", "family", "income-assistance", "consumer"}
TOPIC_GUIDES: dict[str, dict[str, dict[str, Any]]] = {
    "housing": {},
    "employment": {
        "unpaid_wages": {
            "en-CA": {"title":"You have not been paid","steps":[{"title":"Gather your pay records","summary":"Collect pay stubs, schedules, time records, your employment agreement and messages about the missing pay.","sourceId":"employment-esa"},{"title":"Check the time limit","summary":"An Employment Standards Act claim generally must be filed within two years of the alleged violation. Other legal routes can have different rules.","sourceId":"employment-esa"},{"title":"Decide where to get help","summary":"You can review the Ministry’s claim process. If you are unionized, have a contract dispute, or may have a claim outside the ESA, get advice before choosing a route.","sourceId":"employment-claim"}],"documents":["Pay stubs and bank records","Work schedules and hours worked","Employment agreement and workplace policies","Messages about the missing wages"]},
        },
        "fr-CA": {"title":"Vous n’avez pas reçu votre salaire","steps":[{"title":"Rassemblez vos documents de paie","summary":"Rassemblez vos talons de paie, horaires, relevés d’heures, contrat de travail et messages au sujet du salaire manquant.","sourceId":"employment-esa"},{"title":"Vérifiez le délai","summary":"En règle générale, une réclamation fondée sur la Loi sur les normes d’emploi doit être déposée dans les deux ans suivant la violation alléguée. D’autres recours peuvent avoir des règles différentes.","sourceId":"employment-esa"},{"title":"Choisissez où demander de l’aide","summary":"Consultez la procédure du ministère. Si vous êtes syndiqué, si le différend concerne votre contrat ou si un autre recours pourrait s’appliquer, demandez conseil avant de choisir.","sourceId":"employment-claim"}],"documents":["Talons de paie et relevés bancaires","Horaires et heures travaillées","Contrat de travail et politiques","Messages au sujet du salaire manquant"]}
    },
    "income-assistance": {
        "benefits_denial_or_cutoff": {
            "en-CA": {"title":"Your Ontario Works or ODSP benefits were refused, reduced or stopped","steps":[{"title":"Find the written decision","summary":"Keep the decision letter. It should explain what changed, why, when it takes effect and whether you can ask for an internal review.","sourceId":"benefits-review"},{"title":"Ask for an internal review promptly","summary":"The usual deadline is 30 days after you receive the decision. Send the request in writing to the office or unit named on the letter. If you are late, explain why and ask whether an extension is possible.","sourceId":"benefits-review"},{"title":"Check the appeal route","summary":"If the decision is upheld, or the review is not completed within 30 days, you may be able to appeal to the Social Benefits Tribunal. The appeal deadline is generally 30 days; check the decision letter and current tribunal instructions.","sourceId":"benefits-review"}],"documents":["Decision letter and envelope, if available","Internal review request and proof it was sent","Documents supporting your situation","Internal review decision, if received"]},
        },
        "fr-CA": {"title":"Vos prestations d’Ontario au travail ou du POSPH ont été refusées, réduites ou arrêtées","steps":[{"title":"Trouvez la décision écrite","summary":"Conservez la lettre. Elle devrait expliquer la décision, ses raisons, sa date d’entrée en vigueur et votre droit de demander une révision interne.","sourceId":"benefits-review"},{"title":"Demandez rapidement une révision interne","summary":"Le délai habituel est de 30 jours après la réception de la décision. Envoyez votre demande par écrit au bureau ou à l’unité indiqué dans la lettre. Si le délai est dépassé, expliquez pourquoi et demandez si une prolongation est possible.","sourceId":"benefits-review"},{"title":"Vérifiez la possibilité d’appel","summary":"Si la décision est maintenue ou si la révision n’est pas terminée dans les 30 jours, vous pourriez pouvoir faire appel au Tribunal de l’aide sociale. Le délai d’appel est généralement de 30 jours; vérifiez la lettre et les directives actuelles du Tribunal.","sourceId":"benefits-review"}],"documents":["Lettre de décision et enveloppe, si disponible","Demande de révision et preuve d’envoi","Documents à l’appui de votre situation","Décision de révision interne, si reçue"]}
    },
    "consumer": {
        "refund_or_product": {
            "en-CA": {"title":"A business will not resolve a product or refund problem","steps":[{"title":"Contact the business first","summary":"Explain what happened and what would resolve it. Keep a copy of your email or letter and note the date of any phone call.","sourceId":"consumer-complaint"},{"title":"Collect your records","summary":"Keep the contract, receipt, invoices, payment records, product details and the business’s response.","sourceId":"consumer-complaint"},{"title":"Consider a complaint to Ontario","summary":"If the business does not resolve the issue, you can submit a complaint to the Ministry. The Ministry reviews complaints case by case and may refer you elsewhere.","sourceId":"consumer-complaint"}],"documents":["Receipt, contract or order confirmation","Proof of payment","Photos or product details, if relevant","Your message to the business and its response"]},
        },
        "fr-CA": {"title":"Une entreprise ne règle pas un problème de produit ou de remboursement","steps":[{"title":"Communiquez d’abord avec l’entreprise","summary":"Expliquez le problème et la solution souhaitée. Gardez une copie de votre courriel ou lettre et notez la date des appels.","sourceId":"consumer-complaint"},{"title":"Rassemblez vos documents","summary":"Conservez le contrat, le reçu, les factures, les preuves de paiement, les détails du produit et la réponse de l’entreprise.","sourceId":"consumer-complaint"},{"title":"Envisagez une plainte auprès de l’Ontario","summary":"Si l’entreprise ne règle pas le problème, vous pouvez déposer une plainte auprès du ministère. Chaque plainte est examinée individuellement et peut être dirigée vers un autre organisme.","sourceId":"consumer-complaint"}],"documents":["Reçu, contrat ou confirmation de commande","Preuve de paiement","Photos ou détails du produit, au besoin","Votre message à l’entreprise et sa réponse"]}
    },
    "family": {
        "separation_or_divorce": {
            "en-CA": {"title":"You are separating or considering divorce","steps":[{"title":"List the issues you need to resolve","summary":"Common issues include parenting arrangements, child or spousal support, property, debts and who will live in the family home. Not every issue applies to every family.","sourceId":"family-guide"},{"title":"Consider whether you can agree safely","summary":"If it is safe and appropriate, you may be able to work out some issues through discussion, mediation or a written separation agreement. Do not use mediation where it would put you at risk.","sourceId":"family-steps"},{"title":"Understand the court process before filing","summary":"Ontario’s family court guide explains the steps and documents. Family cases can have important deadlines and consequences; get legal advice where possible, especially before signing an agreement or filing documents.","sourceId":"family-guide"}],"documents":["Marriage certificate, if applicable","Financial information and records of assets and debts","Existing court orders or agreements","Information relevant to parenting and support"]},
        },
        "fr-CA": {"title":"Vous vous séparez ou envisagez un divorce","steps":[{"title":"Dressez la liste des questions à régler","summary":"Les questions courantes comprennent les arrangements parentaux, les pensions alimentaires, les biens, les dettes et le logement familial. Elles ne s’appliquent pas toutes à chaque famille.","sourceId":"family-guide"},{"title":"Voyez si une entente est possible et sécuritaire","summary":"Si la situation est sécuritaire et appropriée, vous pourriez régler certaines questions par discussion, médiation ou entente de séparation écrite. Évitez la médiation si elle vous met en danger.","sourceId":"family-steps"},{"title":"Comprenez la procédure judiciaire avant de déposer des documents","summary":"Le guide des tribunaux de la famille de l’Ontario explique les étapes et les documents. Les dossiers familiaux peuvent comporter des délais et conséquences importants; demandez conseil si possible avant de signer une entente ou de déposer des documents.","sourceId":"family-guide"}],"documents":["Certificat de mariage, s’il y a lieu","Renseignements financiers et dossiers des biens et dettes","Ordonnances ou ententes existantes","Renseignements utiles sur les enfants et les pensions"]}
    }
}

# Further source-backed paths for benefits applications and collection calls.
TOPIC_GUIDES["income-assistance"]["benefits_application"] = {
    "en-CA": {"title":"You want to apply for Ontario Works or ODSP","steps":[{"title":"Check which program may fit your situation","summary":"Ontario Works and ODSP have different eligibility rules. The steps here explain how to prepare, but do not decide whether you qualify.","sourceId":"income-apply"},{"title":"Gather household and financial information","summary":"You may be asked for identity, income, assets, housing costs and information about other household members. Gather records before starting where possible.","sourceId":"income-apply"},{"title":"Start the application or contact an office","summary":"Use the official application route or contact your local office. If you are already receiving Ontario Works and want to apply for ODSP, tell your worker.","sourceId":"income-apply"}],"documents":["Identity documents","Recent income records and tax information","Bank and asset records","Rent or housing-cost records"]},
    "fr-CA": {"title":"Vous voulez demander Ontario au travail ou le POSPH","steps":[{"title":"Vérifiez quel programme pourrait correspondre à votre situation","summary":"Ontario au travail et le POSPH ont des critères différents. Ces étapes vous aident à vous préparer, mais ne déterminent pas votre admissibilité.","sourceId":"income-apply"},{"title":"Rassemblez les renseignements sur votre ménage et vos finances","summary":"On pourrait vous demander des pièces d’identité, des renseignements sur vos revenus, vos biens, vos frais de logement et les autres membres du ménage.","sourceId":"income-apply"},{"title":"Commencez la demande ou communiquez avec un bureau","summary":"Utilisez la méthode officielle de demande ou communiquez avec votre bureau local. Si vous recevez déjà Ontario au travail et voulez demander le POSPH, dites-le à votre agent.","sourceId":"income-apply"}],"documents":["Pièces d’identité","Renseignements récents sur les revenus et les impôts","Relevés bancaires et renseignements sur les biens","Documents sur le loyer ou les frais de logement"]}
}
TOPIC_GUIDES["consumer"]["debt_or_collections"] = {
    "en-CA": {"title":"A collection agency is contacting you","steps":[{"title":"Check that the agency is real","summary":"Do not give money or personal information to an unexpected caller until you have checked that the agency is legitimate. Ontario requires collection agencies to be registered.","sourceId":"consumer-collections"},{"title":"Check the debt information","summary":"Ask what debt they are collecting and compare it with your records. If you do not owe it or the amount is wrong, explain the problem and keep copies of what you send.","sourceId":"consumer-collections"},{"title":"Keep records and get help if needed","summary":"Keep notices, letters and call details. A non-profit credit counsellor may help. If the agency is breaking contact rules, you can review the complaint process.","sourceId":"consumer-collections"}],"documents":["Written notice from the collection agency","Your payment records and creditor statements","Letters or emails disputing the debt","Notes of calls and contact dates"]},
    "fr-CA": {"title":"Une agence de recouvrement communique avec vous","steps":[{"title":"Vérifiez que l’agence est légitime","summary":"Ne donnez pas d’argent ni de renseignements personnels à un appelant inattendu avant d’avoir vérifié son identité. Les agences de recouvrement doivent être inscrites en Ontario.","sourceId":"consumer-collections"},{"title":"Vérifiez les renseignements sur la dette","summary":"Demandez quelle dette est réclamée et comparez avec vos dossiers. Si vous ne devez pas cette somme ou si le montant est erroné, expliquez le problème et gardez une copie de vos communications.","sourceId":"consumer-collections"},{"title":"Conservez les preuves et demandez de l’aide au besoin","summary":"Gardez les avis, lettres et notes sur les appels. Un organisme sans but lucratif de conseil en crédit pourrait vous aider. Consultez la procédure de plainte si l’agence ne respecte pas les règles.","sourceId":"consumer-collections"}],"documents":["Avis écrit de l’agence de recouvrement","Preuves de paiement et relevés du créancier","Lettres ou courriels contestant la dette","Notes des appels et dates de contact"]}
}

# Additional reviewed pathways for common work and housing problems.
TOPIC_GUIDES["employment"]["termination"] = {
    "en-CA": {"title":"You were fired or laid off","steps":[{"title":"Keep the termination documents","summary":"Save the termination letter, employment agreement, recent pay records and any messages about why your work ended.","sourceId":"employment-termination"},{"title":"Check the minimum employment standards","summary":"In many cases, employees with at least three months of service are entitled to written notice, termination pay or a combination. Exemptions and special rules apply.","sourceId":"employment-termination"},{"title":"Get advice before choosing a claim route","summary":"The Employment Standards Act sets minimum standards. A contract, collective agreement or common law may provide other rights. Some routes cannot be pursued at the same time, so get advice before filing.","sourceId":"employment-termination"}],"documents":["Termination letter and employment agreement","Start date and last day worked","Recent pay stubs and benefit information","Messages about the termination"]},
    "fr-CA": {"title":"Vous avez été congédié ou mis à pied","steps":[{"title":"Conservez les documents de fin d’emploi","summary":"Gardez la lettre de congédiement, le contrat de travail, les talons de paie récents et les messages concernant la fin de votre emploi.","sourceId":"employment-termination"},{"title":"Vérifiez les normes minimales d’emploi","summary":"Dans de nombreux cas, les employés ayant au moins trois mois de service ont droit à un préavis écrit, à une indemnité de licenciement ou à une combinaison des deux. Des exemptions et règles particulières s’appliquent.","sourceId":"employment-termination"},{"title":"Obtenez des conseils avant de choisir un recours","summary":"La Loi sur les normes d’emploi établit des normes minimales. Un contrat, une convention collective ou la common law peut prévoir d’autres droits. Certains recours ne peuvent pas être exercés en même temps; demandez conseil avant de déposer une réclamation.","sourceId":"employment-termination"}],"documents":["Lettre de congédiement et contrat de travail","Date de début et dernier jour travaillé","Talons de paie récents et renseignements sur les avantages sociaux","Messages concernant le congédiement"]}
}
TOPIC_GUIDES["housing"]["repairs_or_maintenance"] = {
    "en-CA": {"title":"Your landlord has not repaired your home","steps":[{"title":"Tell your landlord about the problem","summary":"Describe the repair needed in writing where possible. Keep a copy and note when you first reported the problem.","sourceId":"housing-repairs"},{"title":"Keep evidence of the condition","summary":"Take dated photos or videos if safe. Keep messages, inspection reports, receipts and notes about how the problem affects the home.","sourceId":"housing-repairs"},{"title":"Consider asking for an inspection or applying to the Board","summary":"Ontario tenant maintenance rules require landlords to keep rental units in a good state of repair and fit for habitation. Depending on the problem, a municipal property-standards service or the Landlord and Tenant Board may be relevant. The correct process depends on the facts; do not withhold rent without getting advice.","sourceId":"housing-repairs"}],"documents":["Messages to the landlord about repairs","Dated photos or videos","Inspection reports or work orders","Receipts and notes about the impact"]},
    "fr-CA": {"title":"Votre propriétaire n’a pas fait les réparations","steps":[{"title":"Informez votre propriétaire du problème","summary":"Décrivez les réparations nécessaires, de préférence par écrit. Gardez une copie et notez la date du premier signalement.","sourceId":"housing-repairs"},{"title":"Conservez des preuves de l’état du logement","summary":"Prenez des photos ou vidéos datées si vous pouvez le faire sans risque. Gardez les messages, rapports d’inspection, reçus et notes sur les effets du problème.","sourceId":"housing-repairs"},{"title":"Envisagez une inspection ou une demande à la Commission","summary":"Les règles ontariennes sur l’entretien des logements exigent que les propriétaires maintiennent les logements en bon état et habitables. Selon le problème, le service municipal des normes foncières ou la Commission de la location immobilière peut être compétent. La procédure appropriée dépend des faits; ne retenez pas le loyer sans obtenir de conseils.","sourceId":"housing-repairs"}],"documents":["Messages au propriétaire au sujet des réparations","Photos ou vidéos datées","Rapports d’inspection ou bons de travail","Reçus et notes sur les conséquences"]}
}

# Additional localized paths are already nested by locale; earlier catalogue entries
# with a top-level French sibling are normalized here.
# Keep both locale records under the same issue identifier.
for _topic, _issue in (("employment", "unpaid_wages"), ("income-assistance", "benefits_denial_or_cutoff"), ("consumer", "refund_or_product"), ("family", "separation_or_divorce")):
    _french_record = TOPIC_GUIDES[_topic].pop("fr-CA", None)
    if _french_record:
        TOPIC_GUIDES[_topic][_issue]["fr-CA"] = _french_record

# Reuse the general separation pathway only for the closely related parenting/support issue group.
TOPIC_GUIDES["family"]["child_or_spousal_support"] = {
    locale: {**guide, "title": ("Parenting, support or property issues after separation" if locale == "en-CA" else "Questions parentales, pensions alimentaires ou biens après une séparation")}
    for locale, guide in TOPIC_GUIDES["family"]["separation_or_divorce"].items()
}



# Expanded issue-specific pathways, using existing deterministic issue routing.
TOPIC_GUIDES["housing"]["rent_or_payment"] = {
    "en-CA": {"title": "You owe rent or received an N4 notice", "steps": [
        {"title": "Check the notice and the amount claimed", "summary": "If you received an N4, check the rent amount, the dates and how the notice was delivered. Keep the notice and compare the amount with your receipts and payment records.", "sourceId": "housing-rent-arrears"},
        {"title": "Understand the payment deadline", "summary": "The termination date and payment deadline appear on the notice. Rules for N4 notices changed on September 21, 2026, so check the current Landlord and Tenant Board guidance before relying on an older explanation. Later steps may still be available, but do not assume the notice or deadline is invalid.", "sourceId": "housing-rent-arrears"},
        {"title": "Keep records and get help promptly", "summary": "Keep receipts, bank records and messages. If you cannot pay in full, ask about a written payment agreement and get advice before signing. A landlord cannot change the locks or remove your belongings without following the legal process.", "sourceId": "housing-rent-arrears"}
    ], "documents": ["N4 notice and envelope or delivery details", "Rent ledger, receipts and bank statements", "Lease or written rental agreement", "Messages about payments or a proposed payment plan"]},
    "fr-CA": {"title": "Vous devez un loyer ou avez reçu un avis N4", "steps": [
        {"title": "Vérifiez l’avis et le montant réclamé", "summary": "Si vous avez reçu un avis N4, vérifiez le montant du loyer, les dates et le mode de remise. Gardez l’avis et comparez le montant avec vos reçus et preuves de paiement.", "sourceId": "housing-rent-arrears"},
        {"title": "Comprenez le délai de paiement", "summary": "La date de fin de location et le délai de paiement figurent sur l’avis. Les règles concernant les avis N4 ont changé le 21 septembre 2026; consultez les directives actuelles de la Commission avant de vous fier à une ancienne explication. D’autres étapes peuvent rester possibles; ne présumez pas que l’avis ou le délai est invalide.", "sourceId": "housing-rent-arrears"},
        {"title": "Conservez les preuves et demandez de l’aide rapidement", "summary": "Gardez les reçus, relevés bancaires et messages. Si vous ne pouvez pas payer la totalité, renseignez-vous sur une entente écrite et demandez conseil avant de signer. Le propriétaire ne peut pas changer les serrures ou retirer vos biens sans suivre la procédure légale.", "sourceId": "housing-rent-arrears"}
    ], "documents": ["Avis N4 et enveloppe ou détails de remise", "Relevé de loyer, reçus et relevés bancaires", "Bail ou entente de location écrite", "Messages sur les paiements ou une entente proposée"]}
}

TOPIC_GUIDES["employment"]["workplace_harassment"] = {
    "en-CA": {"title": "You are being harassed at work", "steps": [
        {"title": "Record what happened", "summary": "Write down dates, times, locations, what was said or done, who was present and any steps you took. Keep relevant messages and documents somewhere you can access safely.", "sourceId": "employment-harassment"},
        {"title": "Find a safe reporting route", "summary": "Ontario employers generally must have a workplace harassment policy and program. Check how to report a concern. If the employer or supervisor is involved, the program must provide a way to report to someone else.", "sourceId": "employment-harassment"},
        {"title": "Consider other rights and support", "summary": "Workplace harassment, discrimination and reprisal can involve different legal routes. The Human Rights Code or Occupational Health and Safety Act may apply depending on what happened. Get advice before deciding which process fits.", "sourceId": "employment-harassment"}
    ], "documents": ["Dated notes about each incident", "Emails, messages or other relevant records", "Workplace harassment policy and reporting procedure", "Records of reports made and responses received"]},
    "fr-CA": {"title": "Vous subissez du harcèlement au travail", "steps": [
        {"title": "Notez ce qui s’est passé", "summary": "Notez les dates, heures, lieux, paroles ou gestes, personnes présentes et démarches entreprises. Conservez les messages et documents pertinents dans un endroit sûr.", "sourceId": "employment-harassment"},
        {"title": "Trouvez une façon sécuritaire de signaler le problème", "summary": "En général, les employeurs de l’Ontario doivent avoir une politique et un programme sur le harcèlement au travail. Vérifiez la procédure de signalement. Si l’employeur ou le superviseur est impliqué, le programme doit permettre de signaler le problème à une autre personne.", "sourceId": "employment-harassment"},
        {"title": "Examinez les autres droits et ressources", "summary": "Le harcèlement, la discrimination et les représailles peuvent relever de recours différents. Le Code des droits de la personne ou la Loi sur la santé et la sécurité au travail peut s’appliquer selon les faits. Demandez conseil avant de choisir une procédure.", "sourceId": "employment-harassment"}
    ], "documents": ["Notes datées sur chaque incident", "Courriels, messages et autres preuves pertinentes", "Politique et procédure de signalement du lieu de travail", "Preuves des signalements et des réponses reçues"]}
}

TOPIC_GUIDES["family"]["family_safety"] = {
    "en-CA": {"title": "You have a safety concern involving a partner or family member", "steps": [
        {"title": "Get immediate help if anyone is in danger", "summary": "If you or someone else is in immediate danger, call 911. If it is safe to do so, contact a shelter or trusted support person. ShelterSafe and 211 Ontario can help locate support.", "sourceId": "family-safety"},
        {"title": "Make a safety plan with support", "summary": "A safety plan can cover safe places, trusted contacts, important documents, children, pets, transport and safer ways to communicate. Use a device and account that the other person cannot access if possible.", "sourceId": "family-safety"},
        {"title": "Get legal support before making major changes", "summary": "Family violence can affect parenting, housing, support and court processes. Family Court Support Workers and community legal clinics can explain options and help with safety planning. Do not use mediation if it would put you at risk.", "sourceId": "family-safety"}
    ], "documents": ["Copies of existing court orders or agreements, if safe to keep", "Important identity and child-related documents, if safe to gather", "Contact details for trusted people and support services", "Relevant messages or incident records only if safe to retain"]},
    "fr-CA": {"title": "Vous avez une préoccupation de sécurité liée à un partenaire ou à un membre de la famille", "steps": [
        {"title": "Obtenez de l’aide immédiate en cas de danger", "summary": "Si vous ou une autre personne êtes en danger immédiat, appelez le 911. Si vous pouvez le faire sans risque, communiquez avec un refuge ou une personne de confiance. ShelterSafe et le 211 Ontario peuvent aider à trouver du soutien.", "sourceId": "family-safety"},
        {"title": "Établissez un plan de sécurité avec du soutien", "summary": "Un plan peut prévoir des endroits sûrs, des personnes de confiance, des documents importants, les enfants, les animaux, le transport et des moyens de communication plus sûrs. Si possible, utilisez un appareil et un compte auxquels l’autre personne n’a pas accès.", "sourceId": "family-safety"},
        {"title": "Obtenez du soutien juridique avant de prendre des décisions importantes", "summary": "La violence familiale peut avoir des conséquences sur les arrangements parentaux, le logement, les pensions alimentaires et les procédures judiciaires. Les intervenants de soutien aux victimes de violence familiale auprès des tribunaux et les cliniques juridiques peuvent expliquer les options et aider à planifier la sécurité. Évitez la médiation si elle vous met en danger.", "sourceId": "family-safety"}
    ], "documents": ["Copies des ordonnances ou ententes existantes, si vous pouvez les conserver sans risque", "Documents d’identité et documents des enfants importants, si vous pouvez les obtenir sans risque", "Coordonnées des personnes de confiance et services de soutien", "Messages ou notes sur les incidents uniquement si vous pouvez les conserver sans risque"]}
}

TOPIC_GUIDES["housing"]["rent_increase"] = {
    "en-CA": {"title": "Your landlord wants to increase your rent", "steps": [
        {"title": "Check the written notice", "summary": "A rent increase usually requires written notice on the proper form and advance notice. Check the proposed effective date, the amount and whether the notice is complete.", "sourceId": "housing-rent-increase"},
        {"title": "Check whether the guideline applies", "summary": "Most Ontario rental units are subject to the annual guideline, but some units are exempt and above-guideline increases have a separate process. Do not assume the guideline applies to every unit.", "sourceId": "housing-rent-increase"},
        {"title": "Keep the notice and get advice if something looks wrong", "summary": "Keep your lease, rent history and notice. If you disagree with the increase or are unsure whether an exemption applies, contact the Landlord and Tenant Board or a community legal clinic before the proposed date.", "sourceId": "housing-rent-increase"}
    ], "documents": ["Written rent increase notice and envelope or delivery details", "Current lease or rental agreement", "Rent payment history and receipts", "Any information about when the unit was first occupied"]},
    "fr-CA": {"title": "Votre propriétaire veut augmenter votre loyer", "steps": [
        {"title": "Vérifiez l’avis écrit", "summary": "Une augmentation de loyer exige généralement un avis écrit sur le formulaire approprié et un préavis. Vérifiez la date proposée, le montant et si l’avis est complet.", "sourceId": "housing-rent-increase"},
        {"title": "Vérifiez si la ligne directrice s’applique", "summary": "La plupart des logements locatifs en Ontario sont assujettis à la ligne directrice annuelle, mais certains logements sont exemptés et les augmentations supérieures à la ligne directrice suivent une procédure distincte. Ne présumez pas que la ligne directrice s’applique à tous les logements.", "sourceId": "housing-rent-increase"},
        {"title": "Conservez l’avis et demandez conseil si quelque chose semble incorrect", "summary": "Conservez le bail, l’historique du loyer et l’avis. Si vous contestez l’augmentation ou ignorez si une exemption s’applique, communiquez avec la Commission ou une clinique juridique communautaire avant la date proposée.", "sourceId": "housing-rent-increase"}
    ], "documents": ["Avis écrit d’augmentation et enveloppe ou détails de remise", "Bail ou entente de location actuelle", "Historique des paiements et reçus", "Renseignements sur la date de première occupation du logement"]}
}

TOPIC_GUIDES["employment"]["workplace_safety"] = {
    "en-CA": {"title": "You are concerned that your work is unsafe", "steps": [
        {"title": "Identify and report the hazard", "summary": "If it is safe to do so, tell your supervisor or employer what the hazard is and why you believe it may endanger someone. Keep a record of the report and the response.", "sourceId": "employment-safety"},
        {"title": "Understand the work-refusal process", "summary": "Ontario law gives workers a right to refuse certain unsafe work, but a specific investigation process and exceptions apply. Tell the employer why you believe the work is unsafe and follow the required process. Do not rely on this summary alone to decide whether a refusal is legally available.", "sourceId": "employment-safety"},
        {"title": "Get help if the hazard is not addressed", "summary": "You can contact the Ministry of Labour Health and Safety Contact Centre. If your employer punishes or threatens you for exercising health and safety rights, ask about reprisal protections and get advice promptly.", "sourceId": "employment-safety"}
    ], "documents": ["Notes describing the hazard, dates and location", "Photos or records, only if safe and permitted", "Copies of reports to the employer and responses", "Names of the health and safety representative or committee, if any"]},
    "fr-CA": {"title": "Vous croyez que votre travail n’est pas sécuritaire", "steps": [
        {"title": "Décrivez et signalez le danger", "summary": "Si vous pouvez le faire sans risque, informez votre superviseur ou employeur du danger et expliquez pourquoi il pourrait mettre quelqu’un en péril. Notez le signalement et la réponse reçue.", "sourceId": "employment-safety"},
        {"title": "Comprenez la procédure de refus de travail", "summary": "La loi de l’Ontario donne aux travailleurs le droit de refuser certains travaux dangereux, mais une procédure d’enquête et des exceptions précises s’appliquent. Expliquez à l’employeur pourquoi vous croyez que le travail est dangereux et suivez la procédure applicable. Ne vous fiez pas uniquement à ce résumé pour décider si un refus est légalement possible.", "sourceId": "employment-safety"},
        {"title": "Obtenez de l’aide si le danger n’est pas réglé", "summary": "Vous pouvez communiquer avec le Centre d’information sur la santé et la sécurité au travail du ministère du Travail. Si votre employeur vous punit ou vous menace parce que vous exercez vos droits en matière de santé et de sécurité, renseignez-vous rapidement sur les protections contre les représailles.", "sourceId": "employment-safety"}
    ], "documents": ["Notes décrivant le danger, les dates et le lieu", "Photos ou documents, uniquement si cela est sécuritaire et permis", "Copies des signalements à l’employeur et des réponses", "Coordonnées du représentant ou du comité de santé et sécurité, s’il y en a un"]}
}

TOPIC_GUIDES["consumer"]["debt_lawsuit"] = {
    "en-CA": {"title": "You received a Small Claims Court claim about a debt", "steps": [
        {"title": "Check the court document and service date", "summary": "Look for a court-stamped Plaintiff’s Claim, the court location, the amount claimed and the date you were served. This pathway is for Ontario Small Claims Court claims; other courts and proceedings have different rules.", "sourceId": "consumer-debt-lawsuit"},
        {"title": "Do not ignore the response deadline", "summary": "A defendant generally has 20 calendar days from the date they were served with a Small Claims Court claim to serve and file a Defence. Missing the deadline can lead to being noted in default and a judgment without your participation.", "sourceId": "consumer-debt-lawsuit"},
        {"title": "Gather records and get advice promptly", "summary": "Collect the contract, account statements, payment records, collection letters and the claim. Check whether the amount and parties are correct. Consider legal help before admitting the debt, agreeing to payment or filing a response.", "sourceId": "consumer-debt-lawsuit"}
    ], "documents": ["Court-stamped Plaintiff’s Claim and proof/date of service", "Original agreement and account statements", "Payment records and correspondence", "Collection notices and any previous dispute letters"]},
    "fr-CA": {"title": "Vous avez reçu une demande de la Cour des petites créances concernant une dette", "steps": [
        {"title": "Vérifiez le document judiciaire et la date de signification", "summary": "Repérez la demande du demandeur estampillée par le tribunal, le lieu du tribunal, le montant réclamé et la date à laquelle vous avez reçu la signification. Ce parcours concerne la Cour des petites créances de l’Ontario; les autres tribunaux et procédures ont des règles différentes.", "sourceId": "consumer-debt-lawsuit"},
        {"title": "Ne négligez pas le délai de réponse", "summary": "En règle générale, le défendeur dispose de 20 jours civils à compter de la signification d’une demande à la Cour des petites créances pour signifier et déposer une défense. Le défaut de respecter le délai peut entraîner une inscription en défaut et un jugement sans votre participation.", "sourceId": "consumer-debt-lawsuit"},
        {"title": "Rassemblez les documents et demandez rapidement conseil", "summary": "Rassemblez le contrat, les relevés de compte, les preuves de paiement, les lettres de recouvrement et la demande. Vérifiez si le montant et les parties sont exacts. Envisagez d’obtenir de l’aide juridique avant de reconnaître la dette, d’accepter un paiement ou de déposer une réponse.", "sourceId": "consumer-debt-lawsuit"}
    ], "documents": ["Demande du demandeur estampillée par le tribunal et preuve/date de signification", "Contrat initial et relevés de compte", "Preuves de paiement et correspondance", "Avis de recouvrement et lettres de contestation antérieures"]}
}

TOPIC_GUIDES["consumer"]["scam_or_identity_theft"] = {
    "en-CA": {"title": "You think you may have been scammed or had your identity stolen", "steps": [
        {"title": "Stop contact and protect affected accounts", "summary": "Stop communicating with the suspected scammer. Do not click links or send more money. Contact your bank or payment provider promptly if money or financial information may be involved, and change passwords for affected accounts.", "sourceId": "consumer-scam"},
        {"title": "Keep records of what happened", "summary": "Save messages, emails, phone numbers, website addresses, screenshots, receipts and transaction records. Keep a dated record of actions you take. Do not share passwords or account numbers in this guide.", "sourceId": "consumer-scam"},
        {"title": "Report the incident", "summary": "Report fraud to your local police and the Canadian Anti-Fraud Centre. If identity information was stolen, contact affected financial institutions and credit bureaus. Call 911 if anyone is in immediate danger.", "sourceId": "consumer-scam"}
    ], "documents": ["Messages, emails, screenshots and website addresses", "Receipts and transaction records", "Dates and contact details used by the suspected scammer", "Records of reports made to financial institutions or police"]},
    "fr-CA": {"title": "Vous pensez avoir été victime d’une arnaque ou d’un vol d’identité", "steps": [
        {"title": "Cessez les communications et protégez les comptes touchés", "summary": "Cessez de communiquer avec la personne soupçonnée. Ne cliquez pas sur les liens et n’envoyez plus d’argent. Communiquez rapidement avec votre banque ou fournisseur de paiement si de l’argent ou des renseignements financiers sont concernés, et changez les mots de passe des comptes touchés.", "sourceId": "consumer-scam"},
        {"title": "Conservez les preuves", "summary": "Conservez les messages, courriels, numéros de téléphone, adresses Web, captures d’écran, reçus et relevés de transactions. Notez les démarches et leurs dates. Ne saisissez pas vos mots de passe ou numéros de compte dans ce guide.", "sourceId": "consumer-scam"},
        {"title": "Signalez l’incident", "summary": "Signalez la fraude à la police locale et au Centre antifraude du Canada. Si des renseignements d’identité ont été volés, communiquez avec les institutions financières et bureaux de crédit concernés. Appelez le 911 si une personne est en danger immédiat.", "sourceId": "consumer-scam"}
    ], "documents": ["Messages, courriels, captures d’écran et adresses Web", "Reçus et relevés de transactions", "Dates et coordonnées utilisées par la personne soupçonnée", "Preuves des signalements aux institutions financières ou à la police"]}
}

GUIDE_SOURCES: dict[str, dict[str, dict[str, tuple[str, str, str]]]] = {
    "housing": {
        "en-CA": {
            "housing-repairs": ("Landlord and Tenant Board — Maintenance and Repairs", "Landlord and Tenant Board", "https://tribunalsontario.ca/documents/ltb/Brochures/Maintenance%20and%20Repairs.html"),
            "housing-rta": ("Residential Tenancies Act, 2006", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/06r17"),
            "housing-rent-arrears": ("Interpretation Guideline 11 — Rent Arrears", "Landlord and Tenant Board", "https://tribunalsontario.ca/documents/ltb/Interpretation%20Guidelines/11%20-%20Rent%20Arrears.html"),
            "housing-rent-increase": ("Renting in Ontario: Your rights", "Government of Ontario", "https://www.ontario.ca/page/renting-ontario-your-rights"),
        },
        "fr-CA": {
            "housing-repairs": ("Commission de la location immobilière — Entretien et réparations", "Commission de la location immobilière", "https://tm2.tribunalsontario.ca/documents/cli/Brochures%20%28fr%29/Maintenance%20and%20Repairs_FR.html"),
            "housing-rta": ("Loi de 2006 sur la location à usage d’habitation", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/06r17"),
            "housing-rent-arrears": ("Ligne directrice 11 — Arriéré de loyer", "Commission de la location immobilière", "https://tm2.tribunalsontario.ca/documents/cli/Interpretation%20Guidelines%20%28fr%29/11%20-%20Arriere%20de%20loyer.html"),
            "housing-rent-increase": ("La location en Ontario : vos droits", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/la-location-en-ontario-vos-droits"),
        },
    },
    "employment": {
        "en-CA": {
            "employment-esa": ("Employment Standards Act, 2000", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/00e41"),
            "employment-claim": ("Filing a claim under the Employment Standards Act", "Government of Ontario", "https://www.ontario.ca/page/employment-standards-claim"),
            "employment-termination": ("Termination of employment — ESA guide", "Government of Ontario", "https://www.ontario.ca/document/your-guide-employment-standards-act-0/termination-employment"),
            "employment-safety": ("Occupational Health and Safety Act", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/90o01"),
            "employment-harassment": ("Code of Practice to Address Workplace Harassment", "Government of Ontario", "https://www.ontario.ca/page/code-practice-address-workplace-harassment"),
        },
        "fr-CA": {
            "employment-esa": ("Loi de 2000 sur les normes d’emploi", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/00e41"),
            "employment-claim": ("Déposer une réclamation — guide de la Loi sur les normes d’emploi", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/document/votre-guide-de-la-loi-sur-les-normes-demploi-0/depot-dune-reclamation"),
            "employment-termination": ("Licenciement et cessation d’emploi — guide de la Loi sur les normes d’emploi", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/document/guide-de-politique-et-dinterpretation-de-la-loi-sur-les-normes-demploi/partie-xv-licenciement-et-cessation-demploi"),
            "employment-safety": ("Loi sur la santé et la sécurité au travail", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/90o01"),
            "employment-harassment": ("Code de pratique sur le harcèlement au travail", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/code-de-pratique-sur-le-harcelement-au-travail"),
        },
    },
    "income-assistance": {
        "en-CA": {
            "benefits-review": ("Internal reviews and appeals for social assistance", "Government of Ontario", "https://www.ontario.ca/page/internal-reviews-and-appeals-social-assistance"),
            "income-apply": ("Social assistance — Ontario Works and ODSP", "Government of Ontario", "https://www.ontario.ca/page/social-assistance"),
        },
        "fr-CA": {
            "benefits-review": ("Révisions internes et appels en matière d’aide sociale", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/revisions-internes-et-appels-en-matiere-daide-sociale"),
            "income-apply": ("Aide sociale — Ontario au travail et POSPH", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/aide-sociale"),
        },
    },
    "consumer": {
        "en-CA": {
            "consumer-complaint": ("Filing a consumer complaint", "Government of Ontario", "https://www.ontario.ca/page/filing-consumer-complaint"),
            "consumer-act": ("Consumer Protection Act, 2002", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/02c30"),
            "consumer-collections": ("Collection and Debt Settlement Services Act", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/90c14"),
            "consumer-scam": ("Report fraud and cybercrime", "Canadian Anti-Fraud Centre", "https://antifraudcentre-centreantifraude.ca/report-signalez-eng.htm"),
            "consumer-debt-lawsuit": ("Being sued in Small Claims Court", "Government of Ontario", "https://www.ontario.ca/page/being-sued-small-claims-court"),
        },
        "fr-CA": {
            "consumer-complaint": ("Déposer une plainte à titre de consommateur", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/deposer-une-plainte-titre-de-consommateur"),
            "consumer-act": ("Loi de 2002 sur la protection du consommateur", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/02c30"),
            "consumer-collections": ("Loi sur les services de recouvrement et de règlement de dette", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/90c14"),
            "consumer-scam": ("Signaler les cas de fraude et de cybercriminalité", "Centre antifraude du Canada", "https://centreantifraude.ca/report-signalez-fra.htm"),
            "consumer-debt-lawsuit": ("Cour des petites créances : être poursuivi en justice", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/page/cour-des-petites-creances-etre-poursuivi-en-justice"),
        },
    },
    "family": {
        "en-CA": {
            "family-guide": ("Guide to procedures in family court", "Government of Ontario", "https://www.ontario.ca/document/guide-procedures-family-court"),
            "family-steps": ("Divorce Act", "Justice Laws Website — Government of Canada", "https://laws-lois.justice.gc.ca/eng/acts/D-3.4/"),
            "family-support": ("Family Law Act", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/90f03"),
            "family-safety": ("Family Law Act — restraining orders", "Ontario e-Laws", "https://www.ontario.ca/laws/statute/90f03"),
        },
        "fr-CA": {
            "family-guide": ("Guide des procédures à la Cour de la famille", "Gouvernement de l’Ontario", "https://www.ontario.ca/fr/document/guide-des-procedures-la-cour-de-la-famille"),
            "family-steps": ("Loi sur le divorce", "Justice Canada — Lois codifiées", "https://laws-lois.justice.gc.ca/fra/lois/D-3.4/"),
            "family-support": ("Loi sur le droit de la famille", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/90f03"),
            "family-safety": ("Loi sur le droit de la famille — ordonnances de ne pas faire", "Lois-en-ligne de l’Ontario", "https://www.ontario.ca/lois/loi/90f03"),
        },
    },
}

ISSUE_SOURCE_IDS: dict[str, dict[str, tuple[str, ...]]] = {
    "housing": {
        "repairs_or_maintenance": ("housing-repairs", "housing-rta"),
        "rent_or_payment": ("housing-rent-arrears", "housing-rta"),
        "rent_increase": ("housing-rent-increase", "housing-rta"),
    },
    "employment": {
        "unpaid_wages": ("employment-esa", "employment-claim"),
        "termination": ("employment-termination", "employment-esa"),
        "workplace_harassment": ("employment-harassment",),
        "workplace_safety": ("employment-safety",),
    },
    "family": {
        "separation_or_divorce": ("family-guide", "family-steps"),
        "child_or_spousal_support": ("family-guide", "family-support", "family-steps"),
        "family_safety": ("family-guide", "family-safety"),
    },
    "income-assistance": {
        "benefits_application": ("income-apply",),
        "benefits_denial_or_cutoff": ("benefits-review",),
    },
    "consumer": {
        "refund_or_product": ("consumer-complaint", "consumer-act"),
        "debt_or_collections": ("consumer-collections",),
        "debt_lawsuit": ("consumer-debt-lawsuit",),
        "scam_or_identity_theft": ("consumer-scam",),
    },
}

EXTRA_SOURCE_IDS = {
    "en-CA": ["en-n12-overview", "en-ltb-n12-instructions", "en-ltb-brochure", "en-ltb-guideline-12"],
    "fr-CA": ["fr-n12-overview", "fr-n12-step-1", "fr-housing-rule-update", "fr-ltb-guideline-12"],
}


@lru_cache(maxsize=1)
def load_sources() -> dict[str, Any]:
    with DATA_FILE.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _public_source(source: dict[str, Any]) -> dict[str, str]:
    return {
        "id": source["id"], "title": source["title"], "publisher": source["publisher"],
        "url": source["url"], "locale": source["locale"], "reviewed": source["reviewed"],
        "summary": source["summary"],
    }


def search_legal_sources(query: str, locale: str) -> dict[str, Any]:
    """Triage a plain-language query, then search only the supported local corpus."""
    triage = classify_legal_issue(query, locale)
    if triage["status"] == "needs_clarification":
        return {**triage, "sources": [], "coverage": ""}

    topic = triage.get("topic")
    issue_type = triage.get("issue_type")
    if triage["status"] != "matched":
        return {**triage, "sources": [], "coverage": ""}

    # The N12 collection is exclusively for landlord/purchaser own-use notices.
    # Other issues use their own official mapping and never fall through to N12.
    if topic == "housing" and issue_type == "n12_landlord_personal_use":
        data = load_sources()
    else:
        source_ids = set(ISSUE_SOURCE_IDS.get(topic or "", {}).get(issue_type or "", ()))
        localized_guide = TOPIC_GUIDES.get(topic or "", {}).get(issue_type or "", {}).get(locale)
        if localized_guide:
            source_ids.update(step["sourceId"] for step in localized_guide["steps"])
        source_map = GUIDE_SOURCES.get(topic or "", {}).get(locale, {})
        if source_ids and source_ids.issubset(source_map):
            sources = [
                {"id": sid, "title": source_map[sid][0], "publisher": source_map[sid][1],
                 "url": source_map[sid][2], "locale": locale, "reviewed": "2026-12-18",
                 "summary": localized_guide["title"] if localized_guide else issue_type or ""}
                for sid in sorted(source_ids)
            ]
            coverage = (
                "Issue-specific guided content links to official legal sources. Source review date: 2026-12-18."
                if localized_guide else
                "Official issue-relevant source links are provided. A full step-by-step pathway is not available for this issue. Source review date: 2026-12-18."
            )
            return {**triage, "status": "matched", "sources": sources, "coverage": coverage}
        return {
            **triage, "status": "no_verified_source", "sources": [],
            "coverage": "No issue-specific source mapping is available. A general official topic resource is shown instead.",
            "topic_resource": triage.get("topic_resource", {}),
        }
    localized = data["locales"].get(locale)
    if not localized:
        return {
            **triage,
            "status": "no_verified_source",
            "sources": [],
            "coverage": "No source collection is configured for this language.",
            "message": "No reviewed source is configured for this language.",
        }

    # The N12 source corpus is a distinct curated collection. A recognized N12
    # query may retrieve it even when colloquial wording shares few exact tokens.
    tokens = [token for token in re.split(r"[^a-z0-9]+", normalize(query)) if len(token) > 2]
    scored: list[tuple[int, dict[str, Any]]] = []
    for source in localized["sources"]:
        haystack = normalize(" ".join([source["title"], source["summary"], *source.get("keywords", [])]))
        score = sum(1 for token in set(tokens) if token in haystack)
        if score:
            scored.append((score, source))
    scored.sort(key=lambda item: (-item[0], item[1]["title"]))

    if scored:
        selected = [source for _, source in scored[:6]]
    else:
        selected = localized["sources"][:6]

    sources = [_public_source(source) for source in selected]
    return {
        **triage,
        "status": "matched" if sources else "no_verified_source",
        "coverage": (
            f"Curated N12 landlord/purchaser own-use sources in {locale}. Index review date: {data['reviewedOn']}."
            if sources else "No exact locale-matched source is available in the current N12 collection."
        ),
        "sources": sources,
    }


def match_guided_pathway(topic: str, issue_type: str, locale: str) -> dict[str, Any]:
    if locale not in LOCALES:
        raise ValueError("Choose English or French.")
    if topic not in TOPICS:
        raise ValueError("Choose a legal topic.")
    if topic in TOPIC_GUIDES and issue_type in TOPIC_GUIDES[topic]:
        localized_guide = TOPIC_GUIDES[topic][issue_type].get(locale)
        if localized_guide:
            source_map = GUIDE_SOURCES[topic][locale]
            ids = {step["sourceId"] for step in localized_guide["steps"]}
            ids.update(ISSUE_SOURCE_IDS.get(topic, {}).get(issue_type, ()))
            sources = [{"id": sid, "title": source_map[sid][0], "publisher": source_map[sid][1], "url": source_map[sid][2], "locale": locale, "reviewed": "2026-12-18", "summary": localized_guide["title"]} for sid in sorted(ids)]
            return {"status":"matched", "locale":locale, "title":localized_guide["title"], "steps":localized_guide["steps"], "required_docs":localized_guide["documents"], "next_steps":[], "after_move_out":"", "sources":sources}
    data = load_sources()
    if topic != "housing" or issue_type not in {"n12_landlord_personal_use", "N12"}:
        return {"status":"no_verified_pathway", "locale":locale, "title":"", "steps":[], "required_docs":[], "next_steps":[], "after_move_out":"", "sources":[]}
    localized = data["locales"][locale]
    pathway = localized["pathway"]
    sources_by_id = {source["id"]: source for source in localized["sources"]}
    selected_ids = [step["sourceId"] for step in pathway["steps"]] + EXTRA_SOURCE_IDS[locale]
    sources = [_public_source(sources_by_id[source_id]) for source_id in selected_ids if source_id in sources_by_id]
    return {
        "status": "matched", "locale": locale, "title": pathway["title"],
        "steps": pathway["steps"], "required_docs": pathway["documents"],
        "next_steps": pathway["nextSteps"], "after_move_out": pathway.get("afterMovingOut", ""), "sources": sources,
    }


def _format_date(value: date, locale: str) -> str:
    months_en = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    months_fr = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
    if locale == "fr-CA":
        return f"{value.day} {months_fr[value.month - 1]} {value.year}"
    return f"{months_en[value.month - 1]} {value.day}, {value.year}"


def calculate_n12_date_check(
    notice_type: str, date_received: date, termination_date: date,
    n12_reason: str, locale: str,
) -> dict[str, Any]:
    if locale not in LOCALES:
        raise ValueError("Choose English or French.")
    if notice_type != "N12":
        return {
            "status": "unsupported", "locale": locale, "minimum_notice_days": 60,
            "preliminary_notice_check": "not_calculated", "termination_alignment": "not_assessed",
            "explanation": (
                "This release contains a verified date rule for N12 landlord-personal-use notices only. No estimate was made."
                if locale == "en-CA" else
                "Cette version ne contient qu’une règle de calcul préliminaire pour les avis N12 visant l’usage personnel du propriétaire. Aucun délai n’a été estimé."
            ),
        }
    if termination_date < date_received:
        raise ValueError("The termination date cannot be earlier than the date the notice was received.")
    if n12_reason not in {"landlord_personal_use", "purchaser_personal_use", "unknown"}:
        raise ValueError("Choose the person named for personal use, or select not sure.")

    days = (termination_date - date_received).days
    l2_date = termination_date + timedelta(days=30)
    is_en = locale == "en-CA"
    if is_en:
        explanation_parts = [
            f"The dates are {days} calendar days apart.",
            "An N12 notice usually needs at least 60 days. The move-out date must also be the last day of your rental period or fixed term. This tool cannot check that from the dates entered.",
            f"Your landlord must file their request to end the tenancy (Form L2) by {_format_date(l2_date, locale)}. This is the landlord’s deadline, not a tenant deadline.",
            "This is a date check only. It does not confirm that the notice is valid, and the date that counts may depend on how the notice was delivered.",
        ]
    else:
        explanation_parts = [
            f"Les dates sont séparées de {days} jours civils.",
            "Un avis N12 doit généralement donner au moins 60 jours. La date de départ doit aussi être le dernier jour de votre période de location ou de votre durée fixe. Cet outil ne peut pas le vérifier avec les dates saisies.",
            "Cette vérification compte les jours seulement. Elle ne confirme pas que l’avis est valide. La date qui compte peut dépendre de la façon dont l’avis vous a été remis.",
        ]

    effective_change = date(2026, 9, 21)
    if date_received >= effective_change and n12_reason == "landlord_personal_use":
        if days >= 120:
            explanation_parts.append(
                "For some landlord move-in notices given on or after September 21, 2026, at least 120 days’ notice may affect whether the landlord must pay compensation or offer another home. The move-out date must also match the end of your rental period. This tool cannot decide whether the exception applies."
                if is_en else
                "Pour certains avis indiquant que le propriétaire veut emménager, remis à partir du 21 septembre 2026, un préavis d’au moins 120 jours peut changer l’obligation de verser une indemnité ou d’offrir un autre logement. La date de départ doit aussi correspondre à la fin de votre période de location. Cet outil ne peut pas décider si l’exception s’applique."
            )
        else:
            explanation_parts.append(
                "For some landlord move-in notices given on or after September 21, 2026, an exception about compensation requires at least 120 days’ notice and the right move-out date. The dates entered are less than 120 days apart, so the 120-day part is not met."
                if is_en else
                "Pour certains avis indiquant que le propriétaire veut emménager, remis à partir du 21 septembre 2026, une exception concernant l’indemnité exige un préavis d’au moins 120 jours et une date de départ appropriée. Les dates saisies sont séparées de moins de 120 jours; la condition des 120 jours n’est donc pas remplie."
            )
    elif date_received >= effective_change and n12_reason == "purchaser_personal_use":
        explanation_parts.append(
            "The 120-day compensation exception described for some landlord move-in notices does not apply when the notice says a buyer plans to move in."
            if is_en else
            "L’exception d’indemnité liée au préavis de 120 jours, décrite pour certains avis indiquant que le propriétaire veut emménager, ne s’applique pas lorsque l’avis indique qu’un acheteur veut emménager."
        )

    explanation = "\n\n".join(explanation_parts)

    source_url = (
        "https://tribunalsontario.ca/documents/ltb/Interpretation%20Guidelines/12%20-%20Eviction%20for%20Personal%20Use.html"
        if is_en else
        "https://tribunalsontario.ca/documents/cli/Interpretation%20Guidelines%20%28fr%29/12%20-%20Expulsion%20pour%20usage%20personnel.html"
    )
    return {
        "status": "calculated", "locale": locale, "days_between_dates": days,
        "minimum_notice_days": 60,
        "preliminary_notice_check": "at_least_60_calendar_days" if days >= 60 else "less_than_60_calendar_days",
        "termination_alignment": "requires_manual_confirmation",
        "landlord_l2_filing_date": l2_date.isoformat() if is_en else "",
        "source_url": source_url, "explanation": explanation, "n12_reason": n12_reason,
        "calculation_note": "Date arithmetic uses calendar dates. It does not assess service method, lease details, exceptions, or the validity of the notice.",
    }
