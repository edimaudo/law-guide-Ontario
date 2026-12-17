'use strict';

const root = document.documentElement;
const locale = root.lang === 'fr-CA' ? 'fr-CA' : 'en-CA';
const clinicFinderUrl = document.querySelector('meta[name="clinic-finder-url"]')?.content || '';
const translations = {
  'en-CA': {
    pageTitle: 'Law Guide Ontario | Ontario legal information',
    skip: 'Skip to main content',
    displaySettings: 'Display settings',
    close: 'Close',
    textSizeLabel: 'Text size', small: 'Small', medium: 'Medium', large: 'Large',
    darkMode: 'Use dark colours', lightMode: 'Use light colours', appearanceTitle: 'Appearance',
    heroTitle: 'What happened?',
    searchLabel: 'Describe it in your own words',
    searchPlaceholder: 'My landlord says they want to move in',
    searchButton: 'Find help',
    searchHelper: 'Do not include names, addresses or other personal details. Your search is not saved.',
    resultsTitle: 'Information for your situation',
    back: 'Back', next: 'Next', moreOptions: 'More options',
    otherOptionsTitle: 'Other options', reviewSteps: 'Review the steps',
    sourcesTitle: 'Sources used for this information',
    sourcesIntro: 'Official information used in this guide.',
    readMore: 'Read more',
    
    
    afterMoveOutTitle: 'What if they do not move in?',
    noVerifiedTitle: "We don't have a guide for this issue yet.",
    noVerifiedText: 'We do not yet have a reviewed guide for this issue.',
    clarificationTitle: 'A quick question',
    preparePacket: 'Make a printable summary',
    dateToolTitle: 'Check the dates on your notice',
    dateToolIntro: 'This tool counts calendar days. It cannot tell you whether the notice is valid.',
    dateReceived: 'What date did you get the notice?',
    serviceDateHint: 'How the notice was delivered can affect which date counts.',
    terminationDate: 'What date does it say you must move out?',
    n12Reason: 'Who does the notice say will move in?',
    notSure: "I'm not sure",
    landlordUse: 'The landlord or a family member',
    purchaserUse: 'Someone buying the home',
    checkDate: 'Check the dates',
    noDateResult: 'Enter both dates to check them.',
    checklistTitle: 'Get your papers together',
    saveChecklist: 'Save checked items on this device',
    checklistLocalOnly: 'This list stays in this browser.',
    legalHelpTitle: 'Find free legal help',
    legalHelpDescription: 'Community legal clinics may offer free legal help. Check whether a clinic serves your area.',
    postalPrefix: 'First 3 characters of your postal code',
    clinicPrefixHint: 'Enter only these 3 characters, not your full postal code or street address.',
    findClinic: 'Find clinics',
    clinicNotContacted: 'No clinic search has been made.',
    accessTitle: 'Display settings',
    accessIntro: 'Choose settings that make this page easier to read.',
    highContrast: 'Increase contrast',
    readingTitle: 'Reading preferences',
    increaseSpacing: 'Increase line spacing',
    underlineLinks: 'Always underline links',
    reduceMotion: 'Reduce motion',
    resetSettings: 'Reset', done: 'Done', accessSaved: 'These settings are saved on this device.',
    clinicConsentTitle: 'Review the clinic search',
    clinicConsentIntro: 'Nothing is sent until you approve.',
    destinationLabel: 'Where the search goes', requestLabel: 'What will be sent',
    sharedTitle: 'Information sent', sharedPrefix: 'First 3 characters of your postal code',
    sharedTopic: 'Housing', sharedLanguage: 'Your language',
    notSharedTitle: 'Information not sent', notSharedName: 'Your name or full address',
    notSharedNarrative: 'Your description or documents', notSharedPrivate: 'Other personal details',
    clinicDeclineNote: 'Close this window to cancel.',
    cancel: 'Cancel', approveLookup: 'Continue',
    packetConfirmTitle: 'Make a printable summary',
    packetConfirmIntro: 'The summary is created on this device. It is not sent to a clinic.',
    packetIncludesPathway: 'The information shown on this page',
    packetIncludesChecklist: 'The items you checked',
    packetIncludesSources: 'Links to the sources',
    packetExcludes: 'Your search text and personal details are not included.',
    createPacket: 'Create summary',
    searching: 'Looking for matching information…',
    searchComplete: 'Matching information is shown below.',
    noVerified: "We couldn't find a guide for this issue.",
    clarificationNeeded: 'Please answer one question so we can find the right information.',
    searchRequired: 'Enter a few words about what happened.',
    piiBlocked: 'Your search may include personal details. Remove names, addresses, phone numbers and account numbers before searching.',
    searchError: 'The search could not be completed. Please try again.',
    dateMissing: 'Enter both dates before checking.',
    dateError: 'The date check could not be completed. Check both dates and try again.',
    dateHelp: 'This is a first check only. It does not confirm that the notice is valid.',
    checklistSaved: 'Your checked items have been saved in this browser.',
    clinicPrefixError: 'Enter a valid three-character postal prefix, such as M3J.',
    clinicPreparing: 'Review the information before searching.',
    clinicWorking: 'Looking for clinic information…',
    clinicDone: 'Clinic information found.',
    clinicUnavailable: 'The clinic search is not available right now. Try the official directory below.',
    clinicConsentBlocked: 'The clinic search was not sent because the information could not be checked.',
    packetBlocked: 'The summary could not be created. Please try again.',
    packetReady: 'Your summary is ready.',
    sourceReviewed: 'Reviewed', sourceOpen: 'Read more',
    sourceNoResults: 'No source links matched this search.',
    directoryLink: 'Find a community legal clinic',
    catchmentWarning: 'Call to ask whether the clinic serves your area and is accepting new clients. Your postal prefix does not confirm this.',
    clinicFinderService: 'Community legal clinic directory',
  },
  'fr-CA': {
    pageTitle: 'Law Guide Ontario | Renseignements juridiques en Ontario',
    skip: 'Passer au contenu principal',
    displaySettings: 'Paramètres d’affichage',
    close: 'Fermer',
    textSizeLabel: 'Taille du texte', small: 'Petite', medium: 'Moyenne', large: 'Grande',
    darkMode: 'Utiliser les couleurs foncées', lightMode: 'Utiliser les couleurs claires', appearanceTitle: 'Apparence',
    heroTitle: 'Que s’est-il passé?',
    searchLabel: 'Décrivez la situation avec vos mots',
    searchPlaceholder: 'Mon propriétaire dit vouloir emménager',
    searchButton: 'Trouver de l’aide',
    searchHelper: 'N’inscrivez aucun nom, adresse ni autre renseignement personnel. Votre recherche n’est pas enregistrée.',
    resultsTitle: 'Renseignements pour votre situation',
    back: 'Retour', next: 'Suivant', moreOptions: 'Autres options',
    otherOptionsTitle: 'Autres options', reviewSteps: 'Revoir les étapes',
    sourcesTitle: 'Sources de ces renseignements',
    sourcesIntro: 'Les renseignements officiels utilisés dans ce guide.',
    readMore: 'En savoir plus',
    
    
    afterMoveOutTitle: 'Et si elle n’emménage pas?',
    noVerifiedTitle: 'Nous n’avons pas encore de guide sur ce problème.',
    noVerifiedText: 'Nous n’avons pas encore de guide vérifié pour ce problème.',
    clarificationTitle: 'Une précision',
    preparePacket: 'Créer un résumé à imprimer',
    dateToolTitle: 'Vérifier les dates de votre avis',
    dateToolIntro: 'Cet outil compte les jours civils. Il ne permet pas de savoir si l’avis est valide.',
    dateReceived: 'À quelle date avez-vous reçu l’avis?',
    serviceDateHint: 'La façon dont l’avis a été remis peut changer la date à retenir.',
    terminationDate: 'Quelle date l’avis indique-t-il pour votre déménagement?',
    n12Reason: 'Qui veut emménager selon l’avis?',
    notSure: 'Je ne sais pas',
    landlordUse: 'Le propriétaire ou un membre de sa famille',
    purchaserUse: 'Une personne qui achète le logement',
    checkDate: 'Vérifier les dates',
    noDateResult: 'Entrez les deux dates pour les vérifier.',
    checklistTitle: 'Rassemblez vos documents',
    saveChecklist: 'Enregistrer les éléments cochés sur cet appareil',
    checklistLocalOnly: 'Cette liste reste dans ce navigateur.',
    legalHelpTitle: 'Trouver de l’aide juridique gratuite',
    legalHelpDescription: 'Les cliniques juridiques communautaires peuvent offrir de l’aide gratuite. Vérifiez si une clinique dessert votre secteur.',
    postalPrefix: 'Les 3 premiers caractères de votre code postal',
    clinicPrefixHint: 'Entrez seulement ces 3 caractères, pas votre code postal complet ni votre adresse.',
    findClinic: 'Trouver des cliniques',
    clinicNotContacted: 'Aucune recherche de clinique n’a été effectuée.',
    accessTitle: 'Paramètres d’affichage',
    accessIntro: 'Choisissez les paramètres qui facilitent la lecture.',
    highContrast: 'Augmenter le contraste',
    readingTitle: 'Préférences de lecture',
    increaseSpacing: 'Augmenter l’interligne',
    underlineLinks: 'Toujours souligner les liens',
    reduceMotion: 'Réduire les animations',
    resetSettings: 'Réinitialiser', done: 'Terminé', accessSaved: 'Ces paramètres sont enregistrés sur cet appareil.',
    clinicConsentTitle: 'Vérifier la recherche de clinique',
    clinicConsentIntro: 'Aucun renseignement ne sera transmis sans votre approbation.',
    destinationLabel: 'Où la recherche est envoyée', requestLabel: 'Renseignements transmis',
    sharedTitle: 'Renseignements transmis', sharedPrefix: 'Les 3 premiers caractères du code postal',
    sharedTopic: 'Logement', sharedLanguage: 'Votre langue',
    notSharedTitle: 'Renseignements non transmis', notSharedName: 'Votre nom ou votre adresse complète',
    notSharedNarrative: 'Votre description ou vos documents', notSharedPrivate: 'Autres renseignements personnels',
    clinicDeclineNote: 'Fermez cette fenêtre pour annuler.',
    cancel: 'Annuler', approveLookup: 'Continuer',
    packetConfirmTitle: 'Créer un résumé à imprimer',
    packetConfirmIntro: 'Le résumé est créé sur cet appareil. Il n’est pas transmis à une clinique.',
    packetIncludesPathway: 'Les renseignements affichés sur cette page',
    packetIncludesChecklist: 'Les éléments que vous avez cochés',
    packetIncludesSources: 'Les liens vers les sources',
    packetExcludes: 'Votre texte de recherche et vos renseignements personnels ne sont pas inclus.',
    createPacket: 'Créer le résumé',
    searching: 'Recherche de renseignements correspondants…',
    searchComplete: 'Les renseignements correspondants sont affichés ci-dessous.',
    noVerified: 'Nous n’avons pas trouvé de guide pour ce problème.',
    clarificationNeeded: 'Répondez à une question pour trouver les bons renseignements.',
    searchRequired: 'Entrez quelques mots pour décrire ce qui s’est passé.',
    piiBlocked: 'Votre recherche pourrait contenir des renseignements personnels. Retirez les noms, adresses, numéros de téléphone et numéros de compte avant de continuer.',
    searchError: 'La recherche n’a pas fonctionné. Réessayez.',
    dateMissing: 'Entrez les deux dates avant de continuer.',
    dateError: 'La vérification des dates n’a pas fonctionné. Vérifiez les dates et réessayez.',
    dateHelp: 'Il s’agit seulement d’une première vérification. Elle ne confirme pas que l’avis est valide.',
    checklistSaved: 'Les éléments cochés ont été enregistrés dans ce navigateur.',
    clinicPrefixError: 'Entrez un préfixe postal valide de trois caractères, par exemple M3J.',
    clinicPreparing: 'Vérifiez les renseignements avant la recherche.',
    clinicWorking: 'Recherche de renseignements sur les cliniques…',
    clinicDone: 'Renseignements sur les cliniques trouvés.',
    clinicUnavailable: 'La recherche de clinique n’est pas disponible. Essayez le répertoire officiel ci-dessous.',
    clinicConsentBlocked: 'La recherche n’a pas été transmise, car les renseignements n’ont pas pu être vérifiés.',
    packetBlocked: 'Le résumé n’a pas pu être créé. Réessayez.',
    packetReady: 'Votre résumé est prêt.',
    sourceReviewed: 'Révisé', sourceOpen: 'En savoir plus',
    sourceNoResults: 'Aucun lien ne correspond à cette recherche.',
    directoryLink: 'Trouver une clinique juridique communautaire',
    catchmentWarning: 'Téléphonez pour vérifier si la clinique dessert votre secteur et accepte de nouveaux clients. Votre préfixe postal ne le confirme pas.',
    clinicFinderService: 'Répertoire des cliniques juridiques communautaires',
  }
};

const text = (key) => translations[locale][key] ?? translations['en-CA'][key] ?? key;
const byId = (id) => document.getElementById(id);
let activeTrigger = null;
let lastPathway = null;
let lastSources = [];
let pendingClinicPayload = null;
let referralRecipients = new Map();
let referralReady = false;
let lastClinicResponse = null;
let selectedReferralClinic = null;
let pendingReferralKey = null;
let currentLegalTopic = 'housing';
let currentTopicLabel = '';

function applyLanguage() {
  document.querySelectorAll('[data-i18n]').forEach((element) => {
    element.textContent = text(element.dataset.i18n);
  });
  document.querySelectorAll('[data-i18n-placeholder]').forEach((element) => {
    element.setAttribute('placeholder', text(element.dataset.i18nPlaceholder));
  });
  document.querySelectorAll('[data-i18n-aria]').forEach((element) => {
    element.setAttribute('aria-label', text(element.dataset.i18nAria));
  });
  document.title = text('pageTitle');
  byId('language-switch').textContent = locale === 'en-CA' ? 'Français' : 'English';
  byId('language-switch').setAttribute('aria-label', locale === 'en-CA' ? 'Passer en français' : 'Switch to English');
  const isDark = root.dataset.theme === 'dark';
  byId('theme-toggle').textContent = text(isDark ? 'lightMode' : 'darkMode');
}

function setTheme(theme) {
  root.dataset.theme = theme;
  byId('theme-toggle').setAttribute('aria-pressed', String(theme === 'dark'));
  try { localStorage.setItem('lgo-theme', theme); } catch (_) { /* Preferences are optional. */ }
  applyLanguage();
}

function setScale(scale) {
  root.dataset.scale = scale;
  document.querySelectorAll('[data-scale]').forEach((button) => {
    button.setAttribute('aria-pressed', String(button.dataset.scale === scale));
  });
  try { localStorage.setItem('lgo-scale', scale); } catch (_) { /* Preferences are optional. */ }
}

function setPreference(name, value) {
  root.dataset[name] = value ? 'on' : 'normal';
  try { localStorage.setItem(`lgo-${name}`, value ? 'on' : 'normal'); } catch (_) { /* Preferences are optional. */ }
}

function loadPreferences() {
  try {
    const theme = localStorage.getItem('lgo-theme');
    const scale = localStorage.getItem('lgo-scale');
    if (theme === 'dark' || theme === 'light') root.dataset.theme = theme;
    if (['small', 'medium', 'large'].includes(scale)) root.dataset.scale = scale;
    for (const name of ['contrast', 'spacing', 'underline', 'motion']) {
      const value = localStorage.getItem(`lgo-${name}`);
      if (value === 'on' || value === 'normal') root.dataset[name] = value;
    }
  } catch (_) { /* Preferences are optional. */ }
  setScale(root.dataset.scale);
  byId('high-contrast').checked = root.dataset.contrast === 'on';
  byId('spacing').checked = root.dataset.spacing === 'on';
  byId('underline').checked = root.dataset.underline === 'on';
  byId('motion').checked = root.dataset.motion === 'on';
  setTheme(root.dataset.theme);
}

function showStatus(element, message, isError = false) {
  element.textContent = message;
  element.hidden = false;
  element.classList.toggle('error', isError);
  if (element.id === 'triage-status') element.classList.toggle('visually-hidden', !isError);
}

function openDialog(id, trigger) {
  const dialog = byId(id);
  if (!dialog) return;
  activeTrigger = trigger || document.activeElement;
  if (!dialog.open) dialog.showModal();
}

function closeDialog(dialog) {
  if (dialog?.open) dialog.close();
}

document.querySelectorAll('[data-close-dialog]').forEach((button) => {
  button.addEventListener('click', () => closeDialog(byId(button.dataset.closeDialog)));
});
document.querySelectorAll('dialog').forEach((dialog) => {
  dialog.addEventListener('close', () => {
    if (activeTrigger && typeof activeTrigger.focus === 'function') activeTrigger.focus();
    activeTrigger = null;
  });
  dialog.addEventListener('click', (event) => {
    if (event.target === dialog) closeDialog(dialog);
  });
});

function luhn(value) {
  const digits = value.replace(/\D/g, '');
  if (digits.length !== 9) return false;
  let sum = 0;
  [...digits].forEach((char, index) => {
    let number = Number(char);
    if (index % 2) { number *= 2; if (number > 9) number -= 9; }
    sum += number;
  });
  return sum % 10 === 0;
}

function containsIdentifyingPattern(value) {
  const checks = [
    { re: /\b(?:[1-7]|9)\d{2}[ -]?\d{3}[ -]?\d{3}\b/g, valid: luhn },
    { re: /\b\d{4}[ -]?\d{3}[ -]?\d{3}(?:[ -]?[A-Z]{2})?\b/gi, valid: (v) => v.replace(/\D/g, '').length === 10 },
    { re: /\b(?:\+?1[ .-]?)?\(?[2-9]\d{2}\)?[ .-]?[2-9]\d{2}[ .-]?\d{4}\b/g, valid: () => true },
    { re: /\b[ABCEGHJ-NPRSTVXY]\d[ABCEGHJ-NPRSTV-Z][ -]?\d[ABCEGHJ-NPRSTV-Z]\d\b/gi, valid: () => true },
    { re: /\b\d{1,6}\s+(?:[A-Za-z0-9.'’-]+\s+){0,5}(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Court|Ct\.?|Crescent|Cres\.?|Lane|Ln\.?|Way|Place|Pl\.?|Terrace|Parkway|Pkwy)\b/gi, valid: () => true },
    { re: /\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b/gi, valid: () => true },
  ];
  return checks.some(({ re, valid }) => [...String(value).matchAll(re)].some((match) => valid(match[0])));
}

async function postJson(url, payload) {
  const response = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
    credentials: 'same-origin',
    cache: 'no-store',
    body: JSON.stringify(payload),
  });
  let result;
  try { result = await response.json(); } catch (_) { throw new Error(text('searchError')); }
  if (!response.ok) throw new Error(result.error || result.detail || text('searchError'));
  return result;
}

function selectedTopic() {
  return currentLegalTopic;
}

function appendTextElement(parent, tag, value, className) {
  const element = document.createElement(tag);
  element.textContent = value;
  if (className) element.className = className;
  parent.append(element);
  return element;
}

let currentPathwaySteps = [];
let currentStepIndex = 0;

function renderCurrentStep(moveFocus = false) {
  const stepPanel = byId('guided-step');
  const optionsPanel = byId('other-options');
  const complete = currentStepIndex >= currentPathwaySteps.length;
  stepPanel.hidden = complete;
  optionsPanel.hidden = !complete;

  if (complete) {
    if (moveFocus) byId('other-options-title').focus();
    return;
  }

  const step = currentPathwaySteps[currentStepIndex];
  byId('guided-step-title').textContent = step.title;
  byId('guided-step-summary').textContent = step.summary;
  byId('step-back').hidden = currentStepIndex === 0;
  byId('step-navigation').classList.toggle('has-back', currentStepIndex > 0);
  byId('step-next').textContent = currentStepIndex === currentPathwaySteps.length - 1
    ? text('moreOptions') : text('next');

  const source = (lastPathway.sources || []).find((entry) => entry.id === step.sourceId);
  const sourceLink = byId('guided-step-source');
  sourceLink.hidden = !source;
  if (source) {
    sourceLink.href = source.url;
    sourceLink.textContent = text('readMore');
  } else {
    sourceLink.removeAttribute('href');
    sourceLink.textContent = '';
  }

  if (moveFocus) byId('guided-step-title').focus();
}

function renderPathway(pathway) {
  lastPathway = pathway;
  currentPathwaySteps = pathway.steps || [];
  currentStepIndex = 0;
  byId('no-source-state').hidden = true;
  byId('pathway-content').hidden = false;
  byId('guided-step').hidden = false;
  byId('other-options').hidden = true;
  byId('pathway-title').textContent = pathway.title;
  renderCurrentStep(false);

  const afterMoveOut = byId('after-move-out');
  const afterMoveOutText = byId('after-move-out-text');
  afterMoveOutText.textContent = pathway.after_move_out || '';
  afterMoveOut.hidden = !pathway.after_move_out;
  const list = byId('pathway-documents');
  list.replaceChildren();
  const key = 'lgo-checklist-v1';
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(key) || '{}'); } catch (_) { saved = {}; }
  (pathway.required_docs || []).forEach((item, index) => {
    const li = document.createElement('li');
    const input = document.createElement('input');
    input.type = 'checkbox';
    input.id = `doc-${index + 1}`;
    input.checked = Boolean(saved[`${locale}:${item}`]);
    const label = document.createElement('label');
    label.htmlFor = input.id;
    label.textContent = item;
    li.append(input, label);
    list.append(li);
  });
  restoreChecklistStatus();
}

function restoreChecklistStatus() {
  const key = 'lgo-checklist-v1';
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(key) || '{}'); } catch (_) { saved = {}; }
  const hasSaved = Object.keys(saved).length > 0;
  showStatus(byId('checklist-status'), hasSaved ? text('checklistSaved') : text('checklistLocalOnly'));
}

function hideSearchResultPanels() {
  byId('pathway-content').hidden = true;
  byId('no-source-state').hidden = true;
  byId('clarification-state').hidden = true;
  byId('sources-section').hidden = true;
  byId('other-options').hidden = true;
}

function renderClarification(result) {
  lastPathway = null;
  hideSearchResultPanels();
  if (result.topic) {
    currentLegalTopic = result.topic;
    currentTopicLabel = result.topic_label || '';
  }
  byId('clarification-state').hidden = false;
  byId('clarification-text').textContent = result.clarification || '';
  const options = byId('clarification-options');
  options.replaceChildren();
  for (const option of result.clarification_options || []) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'secondary-button';
    button.textContent = option.label;
    button.addEventListener('click', () => {
      const followUp = (option.append_text || option.label).trim();
      byId('search-input').value = followUp;
      runSearch(followUp);
    });
    options.append(button);
  }
}

function renderNoSource(result) {
  lastPathway = null;
  hideSearchResultPanels();
  byId('no-source-state').hidden = false;
  if (result.topic) {
    currentLegalTopic = result.topic;
    currentTopicLabel = result.topic_label || '';
  }
  byId('no-source-text').textContent = result.message || text('noVerifiedText');
  const link = byId('topic-resource');
  if (result.topic_resource?.url && result.topic_resource?.title) {
    link.href = result.topic_resource.url;
    link.textContent = result.topic_resource.title;
    link.hidden = false;
  } else {
    link.removeAttribute('href');
    link.textContent = '';
    link.hidden = true;
  }
}

function renderSources(sources, coverage) {
  lastSources = sources || [];
  byId('sources-section').hidden = false;
  byId('source-coverage').textContent = text('sourcesIntro');
  const list = byId('source-list');
  list.replaceChildren();
  const unique = [];
  for (const source of lastSources) {
    if (source.url && !unique.some((item) => item.url === source.url)) unique.push(source);
  }
  lastSources = unique;
  if (!unique.length) {
    appendTextElement(list, 'li', text('sourceNoResults'));
    return;
  }
  for (const source of unique) {
    const item = document.createElement('li');
    const link = document.createElement('a');
    link.href = source.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = source.title.replace(/^\s*\d+[.)]\s*/, '');
    item.append(link);
    const metadata = appendTextElement(item, 'small', source.publisher);
    metadata.className = 'source-meta';
    list.append(item);
  }
}

async function runSearch(queryOverride = '') {
  const question = (queryOverride || byId('search-input').value).trim();
  if (!question) {
    showStatus(byId('triage-status'), text('searchRequired'), true);
    byId('search-input').focus();
    return;
  }
  if (containsIdentifyingPattern(question)) {
    showStatus(byId('triage-status'), text('piiBlocked'), true);
    byId('search-input').focus();
    return;
  }

  byId('guided').hidden = false;
  hideSearchResultPanels();
  currentStepIndex = 0;
  byId('guided-step').hidden = true;
  showStatus(byId('triage-status'), text('searching'));

  try {
    const searchResult = await postJson('/api/search', { query: question, locale });
    if (searchResult.status === 'needs_clarification') {
      renderClarification(searchResult);
      showStatus(byId('triage-status'), text('clarificationNeeded'));
      byId('clarification-title').focus();
      return;
    }
    if (searchResult.status !== 'matched') {
      renderNoSource(searchResult);
      showStatus(byId('triage-status'), text('noVerified'));
      byId('no-source-title').focus();
      return;
    }

    currentLegalTopic = searchResult.topic;
    currentTopicLabel = searchResult.topic_label || '';
    const pathway = await postJson('/api/pathway', {
      legal_topic: searchResult.topic,
      issue_type: searchResult.issue_type,
      locale,
    });
    if (pathway.status !== 'matched' || !(searchResult.sources || []).length) {
      renderNoSource(searchResult);
      showStatus(byId('triage-status'), text('noVerified'));
      byId('no-source-title').focus();
      return;
    }
    const sources = [];
    for (const source of [...(pathway.sources || []), ...(searchResult.sources || [])]) {
      if (source.url && !sources.some((entry) => entry.url === source.url)) sources.push(source);
    }
    renderSources(sources, searchResult.coverage || '');
    renderPathway({ ...pathway, sources });
    showStatus(byId('triage-status'), text('searchComplete'));
    byId('pathway-title').focus();
  } catch (error) {
    showStatus(byId('triage-status'), error.message || text('searchError'), true);
  }
}

byId('search-form').addEventListener('submit', (event) => {
  event.preventDefault();
  runSearch();
});

byId('step-next').addEventListener('click', () => {
  currentStepIndex = Math.min(currentStepIndex + 1, currentPathwaySteps.length);
  renderCurrentStep(true);
});

byId('step-back').addEventListener('click', () => {
  currentStepIndex = Math.max(0, currentStepIndex - 1);
  renderCurrentStep(true);
});

byId('review-steps').addEventListener('click', () => {
  currentStepIndex = 0;
  renderCurrentStep(true);
});



byId('date-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const noticeType = byId('notice-type').value;
  const received = byId('received-date').value;
  const termination = byId('termination-date').value;
  if (noticeType !== 'N12' || !received || !termination) {
    showStatus(byId('deadline-result'), text('dateMissing'), true);
    return;
  }
  showStatus(byId('deadline-result'), text('searching'));
  try {
    const result = await postJson('/api/date-check', {
      notice_type: noticeType, date_received: received, termination_date: termination,
      n12_reason: byId('n12-reason').value, locale,
    });
    byId('deadline-result').replaceChildren();
    const paragraphs = (result.explanation || text('dateHelp')).split(/\n\n+/).filter(Boolean);
    for (const paragraph of paragraphs) appendTextElement(byId('deadline-result'), 'p', paragraph);
    if (result.source_url) {
      const link = document.createElement('a');
      link.href = result.source_url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = locale === 'fr-CA' ? 'Lire les directives officielles' : 'Read the official instructions';
      byId('deadline-result').append(link);
    }
  } catch (error) {
    showStatus(byId('deadline-result'), error.message || text('dateError'), true);
  }
});

byId('save-checklist').addEventListener('click', () => {
  const saved = {};
  byId('pathway-documents').querySelectorAll('input[type="checkbox"]').forEach((input) => {
    const label = byId('pathway-documents').querySelector(`label[for="${input.id}"]`);
    if (label && input.checked) saved[`${locale}:${label.textContent}`] = true;
  });
  try {
    localStorage.setItem('lgo-checklist-v1', JSON.stringify(saved));
    showStatus(byId('checklist-status'), text('checklistSaved'));
  } catch (_) {
    showStatus(byId('checklist-status'), text('checklistLocalOnly'), true);
  }
});

function updateClinicSearchMode() {
  const byLocation = byId('clinic-search-mode').value === 'location';
  byId('clinic-postal-wrap').hidden = byLocation;
  byId('clinic-location-wrap').hidden = !byLocation;
}
byId('clinic-search-mode').addEventListener('change', updateClinicSearchMode);
updateClinicSearchMode();
byId('clinic-form').addEventListener('submit', (event) => {
  event.preventDefault();
  const byLocation = byId('clinic-search-mode').value === 'location';
  const value = byLocation ? byId('clinic-location-query').value.trim() : byId('clinic-postal-prefix').value.trim().toUpperCase();
  if (byLocation ? value.length < 2 || value.length > 80 : !/^[A-Z]\d[A-Z]$/.test(value)) {
    showStatus(byId('clinic-status'), byLocation ? (locale === 'fr-CA' ? 'Entrez au moins deux caractères.' : 'Enter at least two characters.') : text('clinicPrefixError'), true);
    return;
  }
  if (!clinicFinderUrl || containsIdentifyingPattern(value)) {
    showStatus(byId('clinic-status'), text('clinicUnavailable'), true);
    return;
  }
  pendingClinicPayload = byLocation
    ? { location_query: value, legal_topic: selectedTopic(), locale }
    : { postal_prefix: value, legal_topic: selectedTopic(), locale };
  byId('clinic-origin').textContent = text('clinicFinderService');
  const locationLabel = byLocation ? (locale === 'fr-CA' ? 'Recherche' : 'Search') : (locale === 'fr-CA' ? 'Préfixe postal' : 'Postal prefix');
  const topicLabel = locale === 'fr-CA' ? 'Sujet' : 'Topic';
  const languageLabel = locale === 'fr-CA' ? 'Langue' : 'Language';
  const languageValue = locale === 'fr-CA' ? 'Français' : 'English';
  const topicValue = currentTopicLabel || text('sharedTopic');
  byId('clinic-shared-topic').textContent = topicValue;
  byId('clinic-request').textContent = `${locationLabel}: ${value}\n${topicLabel}: ${topicValue}\n${languageLabel}: ${languageValue}`;
  showStatus(byId('clinic-status'), text('clinicPreparing'));
  openDialog('clinic-dialog', byId('clinic-form').querySelector('button[type="submit"]'));
});

function renderClinicResponse(data) {
  lastClinicResponse = data;
  const container = byId('clinic-results');
  container.replaceChildren();
  showStatus(byId('clinic-status'), text('clinicDone'));
  appendTextElement(container, 'p', data.notice || '', 'clinic-notice');
  for (const clinic of data.clinics || []) {
    const card = document.createElement('article');
    card.className = 'clinic-result-card';
    appendTextElement(card, 'h3', clinic.name);
    appendTextElement(card, 'p', clinic.address);
    const phone = document.createElement('a');
    phone.href = `tel:${clinic.phone}`;
    phone.textContent = clinic.phone_display;
    card.append(phone);
    const link = document.createElement('a');
    link.href = clinic.url;
    link.target = '_blank';
    link.rel = 'noopener noreferrer';
    link.textContent = text('sourceOpen');
    card.append(link);
    appendTextElement(card, 'p', clinic.services);
    appendTextElement(card, 'small', clinic.languages);
    if (referralReady && referralRecipients.has(clinic.clinic_id)) {
      const referralButton = document.createElement('button');
      referralButton.type = 'button'; referralButton.className = 'secondary-button';
      referralButton.textContent = locale === 'fr-CA' ? 'Demander une orientation' : 'Request referral';
      referralButton.addEventListener('click', () => openReferralDialog(clinic));
      card.append(referralButton);
    } else {
      appendTextElement(card, 'p', locale === 'fr-CA' ? 'La demande d’orientation sécurisée n’est pas configurée pour cette clinique. Communiquez directement avec elle.' : 'Secure referral submission is not configured for this clinic. Contact the clinic directly.', 'field-hint');
    }
    container.append(card);
  }
  const directory = document.createElement('a');
  directory.href = data.directory_url;
  directory.target = '_blank';
  directory.rel = 'noopener noreferrer';
  directory.textContent = text('directoryLink');
  directory.className = 'directory-link';
  container.append(directory);
  appendTextElement(container, 'p', text('catchmentWarning'), 'field-hint');
}

async function loadReferralConfiguration() {
  try {
    const response = await fetch('/api/referrals/status', { credentials: 'same-origin', cache: 'no-store' });
    if (!response.ok) return;
    const data = await response.json();
    referralRecipients = new Map((data.available_recipients || []).map((item) => [item.id, item.name]));
    referralReady = Boolean(data.configured && referralRecipients.size);
    if (lastClinicResponse) renderClinicResponse(lastClinicResponse);
  } catch (_) { referralReady = false; }
}
function openReferralDialog(clinic) {
  if (!referralReady || !referralRecipients.has(clinic.clinic_id)) return;
  selectedReferralClinic = clinic;
  pendingReferralKey = crypto.randomUUID();
  byId('referral-recipient').textContent = `${clinic.name} — ${clinic.address}`;
  byId('referral-full-name').value = byId('intake-full-name').value.trim();
  byId('referral-email').value = byId('intake-email').value.trim();
  byId('referral-phone').value = byId('intake-phone').value.trim();
  byId('referral-summary').value = '';
  byId('referral-consent').checked = false;
  showStatus(byId('referral-status'), '');
  openDialog('referral-dialog', document.activeElement);
}
byId('referral-contact-method').addEventListener('change', () => {
  const emailRequired = byId('referral-contact-method').value === 'email';
  byId('referral-email').required = emailRequired;
  byId('referral-phone').required = !emailRequired;
});
byId('referral-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  if (!selectedReferralClinic || !pendingReferralKey || !byId('referral-consent').checked) {
    showStatus(byId('referral-status'), locale === 'fr-CA' ? 'Choisissez une clinique et donnez votre consentement.' : 'Select a clinic and provide consent.', true);
    return;
  }
  const submit = byId('submit-referral'); submit.disabled = true;
  showStatus(byId('referral-status'), locale === 'fr-CA' ? 'Transmission sécurisée en cours…' : 'Sending securely…');
  try {
    const response = await fetch('/api/referrals', {
      method: 'POST', credentials: 'same-origin', cache: 'no-store',
      headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      body: JSON.stringify({
        recipient_id: selectedReferralClinic.clinic_id, consent: true, consent_version: '2026-12-17-v1',
        idempotency_key: pendingReferralKey, locale, legal_topic: selectedTopic(),
        full_name: byId('referral-full-name').value.trim(), email: byId('referral-email').value.trim(),
        phone: byId('referral-phone').value.trim(), preferred_contact: byId('referral-contact-method').value,
        summary: byId('referral-summary').value.trim(),
      }),
    });
    const result = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(result.error || (locale === 'fr-CA' ? 'La demande n’a pas été confirmée.' : 'The referral was not confirmed.'));
    if (result.status !== 'accepted' || !result.receipt_id) throw new Error(locale === 'fr-CA' ? 'Aucun reçu de confirmation n’a été retourné.' : 'No confirmation receipt was returned.');
    showStatus(byId('referral-status'), locale === 'fr-CA' ? `Demande acceptée. Reçu : ${result.receipt_id}` : `Request accepted. Receipt: ${result.receipt_id}`);
    pendingReferralKey = null;
    submit.disabled = true;
  } catch (error) {
    showStatus(byId('referral-status'), error.message, true);
  } finally { if (pendingReferralKey) submit.disabled = false; }
});
loadReferralConfiguration();
byId('approve-clinic').addEventListener('click', async () => {
  const payload = pendingClinicPayload;
  const validKeys = payload && (Object.keys(payload).sort().join(',') === 'legal_topic,locale,postal_prefix' || Object.keys(payload).sort().join(',') === 'legal_topic,locale,location_query');
  if (!validKeys) {
    showStatus(byId('clinic-status'), text('clinicConsentBlocked'), true);
    closeDialog(byId('clinic-dialog'));
    return;
  }
  closeDialog(byId('clinic-dialog'));
  showStatus(byId('clinic-status'), text('clinicWorking'));
  try {
    const endpoint = Object.prototype.hasOwnProperty.call(payload, 'location_query') ? '/api/search' : '/api/lookup';
    const response = await fetch(`${clinicFinderUrl.replace(/\/$/, '')}${endpoint}`, {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
      credentials: 'omit', cache: 'no-store', body: JSON.stringify(payload),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || text('clinicUnavailable'));
    renderClinicResponse(result);
  } catch (_) {
    showStatus(byId('clinic-status'), text('clinicUnavailable'), true);
    byId('clinic-results').replaceChildren();
  }
  pendingClinicPayload = null;
});

byId('open-packet').addEventListener('click', () => openDialog('packet-dialog', byId('open-packet')));

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, (character) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[character]);
}

function readPrivateIntake() {
  return {
    legal_topic: byId('intake-topic').value,
    process_stage: byId('intake-stage').value,
    urgency: byId('intake-urgency').value,
    stage_date: byId('intake-stage-date').value,
    issue_detail: ({ housing: byId('intake-housing-type').value, employment: byId('intake-employment-type').value, family: byId('intake-family-type').value, 'income-assistance': byId('intake-benefits-type').value, consumer: byId('intake-consumer-type').value })[byId('intake-topic').value],
    full_name: byId('intake-full-name').value.trim(),
    email: byId('intake-email').value.trim(),
    phone: byId('intake-phone').value.trim(),
    street_address: byId('intake-address').value.trim(),
    postal_code: byId('intake-postal').value.trim(),
    monthly_income: byId('intake-income').value.trim(),
    immigration_status: byId('intake-immigration').value.trim(),
    issue_date: byId('intake-issue-date').value,
    opposing_party: byId('intake-opposing-party').value.trim(),
    private_notes: byId('intake-private-notes').value.trim(),
  };
}

function getCheckedDocuments() {
  return [...byId('pathway-documents').querySelectorAll('input:checked')].map((input) => {
    return byId('pathway-documents').querySelector(`label[for="${input.id}"]`)?.textContent || '';
  }).filter(Boolean);
}

function renderPrintablePacket(payload, printWindow, includePrivate = false) {
  if (!printWindow || printWindow.closed) throw new Error(locale === 'fr-CA' ? 'La fenêtre d’impression a été bloquée ou fermée.' : 'The print window was blocked or closed.');
  const privateData = includePrivate ? readPrivateIntake() : {};
  const privateRows = Object.entries(privateData).filter(([, value]) => Boolean(value)).map(([key, value]) => {
    const labels = {
      full_name: locale === 'fr-CA' ? 'Nom complet' : 'Full name',
      email: locale === 'fr-CA' ? 'Courriel' : 'Email',
      phone: locale === 'fr-CA' ? 'Téléphone' : 'Phone',
      street_address: locale === 'fr-CA' ? 'Adresse' : 'Street address',
      postal_code: locale === 'fr-CA' ? 'Code postal' : 'Postal code',
      monthly_income: locale === 'fr-CA' ? 'Revenu mensuel' : 'Monthly income',
      immigration_status: locale === 'fr-CA' ? 'Statut d’immigration' : 'Immigration status',
      issue_date: locale === 'fr-CA' ? 'Date importante' : 'Important date',
      opposing_party: locale === 'fr-CA' ? 'Autre partie' : 'Other party',
      private_notes: locale === 'fr-CA' ? 'Notes privées' : 'Private notes',
    };
    return `<tr><th>${escapeHtml(labels[key] || key)}</th><td>${escapeHtml(value).replace(/\n/g, '<br>')}</td></tr>`;
  }).join('');
  const sourceRows = (lastSources || []).filter((source) => {
    try { return new URL(source.url).protocol === 'https:'; } catch (_) { return false; }
  }).map((source) => `<li><a href="${escapeHtml(source.url)}">${escapeHtml(source.title || source.url)}</a> — ${escapeHtml(source.publisher || '')}</li>`).join('');
  const checklistRows = (payload.checklist || getCheckedDocuments()).map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  const nextSteps = (payload.next_steps || []).map((item) => `<li>${escapeHtml(item)}</li>`).join('');
  const title = escapeHtml(payload.pathway_title || lastPathway?.title || (locale === 'fr-CA' ? 'Résumé juridique' : 'Legal information summary'));
  const summary = escapeHtml(payload.summary || (locale === 'fr-CA' ? 'Résumé informatif préparé à partir du guide affiché.' : 'An information summary prepared from the guide shown on this page.')).replace(/\n/g, '<br>');
  const privateSection = privateRows ? `<h2>${locale === 'fr-CA' ? 'Renseignements privés fournis' : 'Private details provided'}</h2><p>${locale === 'fr-CA' ? 'Ces renseignements ont été ajoutés à votre demande. Conservez le document en lieu sûr.' : 'These details were included at your request. Keep this document secure.'}</p><table>${privateRows}</table>` : '';
  const html = `<!doctype html><html lang="${locale}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><style>body{font:16px/1.55 system-ui,sans-serif;max-width:850px;margin:2rem auto;padding:0 1rem;color:#172b3a}h1,h2{line-height:1.25}h2{margin-top:1.8rem}p,li{max-width:75ch}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.55rem;border-bottom:1px solid #bbb}th{width:30%}a{color:#064c75}header{border-bottom:2px solid #08679f;padding-bottom:1rem}.notice{margin-top:2rem;padding-top:.75rem;border-top:1px solid #bbb;color:#475b69;font-size:.9rem}.print-action{margin:1rem 0;padding:.6rem 1rem;font:inherit}@media print{body{margin:0 auto}.print-action{display:none}a{color:inherit;text-decoration:none}}</style></head><body><header><h1>${title}</h1><p>${locale === 'fr-CA' ? 'Law Guide Ontario — renseignements juridiques généraux' : 'Law Guide Ontario — general legal information'}</p><p>${new Date().toLocaleDateString(locale)}</p></header><section><h2>${locale === 'fr-CA' ? 'Résumé' : 'Summary'}</h2><p>${summary}</p></section>${checklistRows ? `<section><h2>${locale === 'fr-CA' ? 'Documents à rassembler' : 'Documents to gather'}</h2><ul>${checklistRows}</ul></section>` : ''}${nextSteps ? `<section><h2>${locale === 'fr-CA' ? 'Prochaines étapes' : 'Next steps'}</h2><ul>${nextSteps}</ul></section>` : ''}${privateSection}${sourceRows ? `<section><h2>${locale === 'fr-CA' ? 'Sources' : 'Sources'}</h2><ul>${sourceRows}</ul></section>` : ''}<p class="notice">${locale === 'fr-CA' ? 'Ce document présente des renseignements généraux et ne constitue pas un avis juridique. Vérifiez les règles, délais et ressources à jour auprès des sources officielles ou d’un professionnel du droit.' : 'This document provides general information, not legal advice. Confirm current rules, deadlines and resources with official sources or a legal professional.'}</p><p class="notice">${locale === 'fr-CA' ? 'La boîte de dialogue d’impression s’ouvrira. Choisissez Enregistrer au format PDF.' : 'The print dialog will open. Choose Save as PDF.'}</p></body></html>`;
  printWindow.addEventListener('load', () => printWindow.print(), { once: true });
  printWindow.document.open();
  printWindow.document.write(html);
  printWindow.document.close();
  try { printWindow.opener = null; } catch (_) { /* Best-effort opener isolation. */ }
  return { prepared: true, request_id: payload.request_id || null, private_details_included: includePrivate };
}

let pendingPrintWindow = null;
byId('create-packet').addEventListener('click', async () => {
  if (!lastPathway) return;
  const payload = {
    legal_topic: currentLegalTopic,
    locale,
    pathway_title: lastPathway.title,
    summary: locale === 'fr-CA'
      ? `Renseignements généraux pour le parcours : ${lastPathway.title}.`
      : `General information for the pathway: ${lastPathway.title}.`,
    checklist: getCheckedDocuments(),
    next_steps: currentPathwaySteps.map((step) => step.title).filter(Boolean),
    sources: lastSources.map(({ title, publisher, url }) => ({ title, publisher, url })),
  };
  if (byId('packet-include-private').checked) {
    const printWindow = window.open('', '_blank');
    if (!printWindow) {
      showStatus(byId('packet-status'), locale === 'fr-CA' ? 'Autorisez les fenêtres contextuelles pour créer le document.' : 'Allow pop-ups to create the printable document.', true);
      return;
    }
    try {
      renderPrintablePacket(payload, printWindow, true);
      showStatus(byId('packet-status'), text('packetReady'));
      closeDialog(byId('packet-dialog'));
    } catch (error) {
      printWindow.close();
      showStatus(byId('packet-status'), error.message || text('packetBlocked'), true);
    }
    return;
  }
  const button = byId('create-packet');
  button.disabled = true;
  try {
    const response = await fetch('/api/packet.pdf', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'Accept': 'application/pdf, application/json' },
      credentials: 'same-origin', cache: 'no-store', body: JSON.stringify(payload),
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({}));
      throw new Error(error.error || text('packetBlocked'));
    }
    const blob = await response.blob();
    if (blob.type !== 'application/pdf') throw new Error(text('packetBlocked'));
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement('a');
    anchor.href = url;
    anchor.download = `law-guide-ontario-${locale === 'fr-CA' ? 'fr' : 'en'}-packet.pdf`;
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    showStatus(byId('packet-status'), text('packetReady'));
    closeDialog(byId('packet-dialog'));
  } catch (error) {
    showStatus(byId('packet-status'), error.message || text('packetBlocked'), true);
  } finally { button.disabled = false; }
});

byId('access-open').addEventListener('click', () => openDialog('access-dialog', byId('access-open')));
byId('close-access').addEventListener('click', () => closeDialog(byId('access-dialog')));
byId('theme-toggle').addEventListener('click', () => setTheme(root.dataset.theme === 'dark' ? 'light' : 'dark'));
document.querySelectorAll('.text-size-control [data-scale]').forEach((button) => button.addEventListener('click', () => setScale(button.dataset.scale)));
byId('high-contrast').addEventListener('change', (event) => setPreference('contrast', event.target.checked));
byId('spacing').addEventListener('change', (event) => setPreference('spacing', event.target.checked));
byId('underline').addEventListener('change', (event) => setPreference('underline', event.target.checked));
byId('motion').addEventListener('change', (event) => setPreference('motion', event.target.checked));
byId('reset-access').addEventListener('click', () => {
  try { ['lgo-scale', 'lgo-theme', 'lgo-contrast', 'lgo-spacing', 'lgo-underline', 'lgo-motion'].forEach((key) => localStorage.removeItem(key)); } catch (_) { /* Ignore unavailable storage. */ }
  root.dataset.contrast = 'normal'; root.dataset.spacing = 'normal'; root.dataset.underline = 'normal'; root.dataset.motion = 'normal';
  setScale('medium'); setTheme('light');
  byId('high-contrast').checked = false; byId('spacing').checked = false; byId('underline').checked = false; byId('motion').checked = false;
});
byId('language-switch').addEventListener('click', () => {
  const next = locale === 'en-CA' ? 'fr-CA' : 'en-CA';
  window.location.assign(`/?lang=${next}`);
});

let agentRuntime = null;
let assistantStream = null;
function appendAssistantDelta(delta) {
  if (!assistantStream) {
    assistantStream = document.createElement('p');
    assistantStream.className = 'assistant-response-text';
    byId('assistant-answer').append(assistantStream);
  }
  assistantStream.textContent += delta;
}

function renderAgentInspector(snapshot) {
  if (!snapshot) return;
  byId('inspector-network').textContent = snapshot.network || (locale === 'fr-CA' ? 'Indisponible' : 'Unavailable');
  byId('inspector-router').textContent = snapshot.router
    ? `${snapshot.router.provider} — ${snapshot.router.model}`
    : (locale === 'fr-CA' ? 'Non configuré' : 'Not configured');
  byId('inspector-origins').textContent = (snapshot.approvals || []).join(', ') || (locale === 'fr-CA' ? 'Aucune' : 'None');
  const list = byId('inspector-log');
  list.replaceChildren();
  const entries = (snapshot.log || []).slice(-20).reverse();
  if (!entries.length) appendTextElement(list, 'li', locale === 'fr-CA' ? 'Aucune activité.' : 'No activity yet.');
  for (const entry of entries) {
    const details = Object.entries(entry).filter(([key]) => !['at', 'kind'].includes(key)).map(([key, value]) => `${key}: ${typeof value === 'object' ? JSON.stringify(value) : value}`).join(' · ');
    appendTextElement(list, 'li', `${new Date(entry.at).toLocaleTimeString(locale)} — ${entry.kind}${details ? ` · ${details}` : ''}`);
  }
}

function askForPeerConsent({ origin, purpose }) {
  return new Promise((resolve) => {
    let completed = false;
    const dialog = byId('peer-consent-dialog');
    const finish = (approved) => {
      if (completed) return;
      completed = true;
      if (dialog.open) dialog.close();
      resolve(approved);
    };
    byId('peer-consent-origin').textContent = `${locale === 'fr-CA' ? 'Origine du site' : 'Site origin'}: ${origin}`;
    byId('peer-consent-purpose').textContent = `${locale === 'fr-CA' ? 'Motif' : 'Purpose'}: ${purpose}`;
    byId('peer-consent-approve').onclick = () => finish(true);
    byId('peer-consent-deny').onclick = () => finish(false);
    dialog.addEventListener('close', () => finish(false), { once: true });
    openDialog('peer-consent-dialog', byId('assistant-submit'));
    byId('peer-consent-approve').focus();
  });
}

function askForActionConfirmation({ requestId, name, effect, origin, arguments: actionArguments }) {
  if (window.AgentRuntime?.containsPII && window.AgentRuntime.containsPII(JSON.stringify(actionArguments))) {
    return Promise.resolve(false);
  }
  return new Promise((resolve) => {
    let completed = false;
    const dialog = byId('action-confirm-dialog');
    const finish = (approved) => {
      if (completed) return;
      completed = true;
      if (!approved && pendingPrintWindow && !pendingPrintWindow.closed) pendingPrintWindow.close();
      if (dialog.open) dialog.close();
      resolve(approved);
    };
    const humanName = ({ update_intake_checklist: locale === 'fr-CA' ? 'Mettre à jour le plan d’action' : 'Update the action plan', prepare_printable_packet: locale === 'fr-CA' ? 'Créer un document à imprimer' : 'Prepare a printable document' })[name] || name;
    byId('action-confirm-description').textContent = `${humanName} · ${effect} · ${origin} · ${locale === 'fr-CA' ? 'Reçu' : 'Receipt'}: ${requestId}`;
    byId('action-confirm-arguments').textContent = JSON.stringify(actionArguments, null, 2);
    byId('action-confirm-approve').onclick = () => {
      if (name === 'prepare_printable_packet') {
        pendingPrintWindow = window.open('', '_blank');
        if (!pendingPrintWindow) {
          showStatus(byId('assistant-status'), locale === 'fr-CA' ? 'La fenêtre d’impression a été bloquée. Autorisez les fenêtres contextuelles et réessayez.' : 'The print window was blocked. Allow pop-ups and try again.', true);
          finish(false);
          return;
        }
      }
      finish(true);
    };
    byId('action-confirm-deny').onclick = () => finish(false);
    dialog.addEventListener('close', () => finish(false), { once: true });
    openDialog('action-confirm-dialog', byId('assistant-submit'));
    byId('action-confirm-approve').focus();
  });
}

function updateLocalActionPlan(args, requestId) {
  const list = byId('action-plan-list');
  list.replaceChildren();
  appendTextElement(list, 'li', `${locale === 'fr-CA' ? 'Plan' : 'Plan'}: ${args.pathway_title}`);
  for (const item of args.required_docs || []) appendTextElement(list, 'li', `${locale === 'fr-CA' ? 'Document' : 'Document'}: ${item}`);
  for (const item of args.next_steps || []) appendTextElement(list, 'li', `${locale === 'fr-CA' ? 'Étape suivante' : 'Next step'}: ${item}`);
  showStatus(byId('private-intake-status'), `${locale === 'fr-CA' ? 'Plan mis à jour dans cette page. Reçu' : 'Action plan updated in this page. Receipt'}: ${requestId}`);
  byId('action-workspace').open = true;
}

const PRIVATE_INTAKE_FIELDS = ['intake-topic', 'intake-stage', 'intake-urgency', 'intake-stage-date', 'intake-housing-type', 'intake-employment-type', 'intake-family-type', 'intake-benefits-type', 'intake-consumer-type', 'intake-full-name', 'intake-email', 'intake-phone', 'intake-address', 'intake-postal', 'intake-income', 'intake-immigration', 'intake-issue-date', 'intake-opposing-party', 'intake-private-notes'];
function updateIntakeTopicFields() {
  const selected = byId('intake-topic').value;
  const groups = { housing: 'intake-housing-fields', employment: 'intake-employment-fields', family: 'intake-family-fields', 'income-assistance': 'intake-benefits-fields', consumer: 'intake-consumer-fields' };
  for (const [topic, id] of Object.entries(groups)) byId(id).hidden = topic !== selected;
}
byId('intake-topic').addEventListener('change', updateIntakeTopicFields);
updateIntakeTopicFields();
byId('clear-private-intake').addEventListener('click', () => {
  byId('private-intake-form').reset();
  agentRuntime?.clearPrivateContext?.();
  showStatus(byId('private-intake-status'), locale === 'fr-CA' ? 'Les renseignements privés ont été effacés de cet onglet.' : 'Private details have been cleared from this tab.');
});


const CASE_VAULT_KEY = 'lgo.case-vault.encrypted.v1';
const CASE_VAULT_ITERATIONS = 310000;
let caseVaultCryptoKey = null;
let caseVaultSalt = null;
let caseVaultData = null;
const vaultEncoder = new TextEncoder();
const vaultDecoder = new TextDecoder();
function bytesToBase64(bytes) { const data = new Uint8Array(bytes); let binary = ''; for (let i = 0; i < data.length; i += 0x8000) binary += String.fromCharCode(...data.subarray(i, i + 0x8000)); return btoa(binary); }
function base64ToBytes(value) { return Uint8Array.from(atob(value), (char) => char.charCodeAt(0)); }
async function deriveCaseVaultKey(passphrase, salt) {
  const material = await crypto.subtle.importKey('raw', vaultEncoder.encode(passphrase), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: CASE_VAULT_ITERATIONS, hash: 'SHA-256' }, material, { name: 'AES-GCM', length: 256 }, false, ['encrypt', 'decrypt']);
}
async function encryptCaseVault(data, key, salt) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ciphertext = await crypto.subtle.encrypt({ name: 'AES-GCM', iv }, key, vaultEncoder.encode(JSON.stringify(data)));
  return { version: 1, algorithm: 'AES-GCM', kdf: 'PBKDF2-SHA-256', iterations: CASE_VAULT_ITERATIONS, salt: bytesToBase64(salt), iv: bytesToBase64(iv), ciphertext: bytesToBase64(ciphertext) };
}
async function decryptCaseVault(envelope, passphrase) {
  if (!envelope || envelope.version !== 1 || envelope.algorithm !== 'AES-GCM' || envelope.kdf !== 'PBKDF2-SHA-256' || envelope.iterations !== CASE_VAULT_ITERATIONS) throw new Error('This encrypted backup format is not supported.');
  const key = await deriveCaseVaultKey(passphrase, base64ToBytes(envelope.salt));
  const plaintext = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: base64ToBytes(envelope.iv) }, key, base64ToBytes(envelope.ciphertext));
  const data = JSON.parse(vaultDecoder.decode(plaintext));
  if (!data || data.version !== 1 || !Array.isArray(data.cases)) throw new Error('The encrypted case file is invalid.');
  return { key, salt: base64ToBytes(envelope.salt), data };
}
function renderSavedCases() {
  const select = byId('saved-case-list');
  select.replaceChildren();
  const cases = caseVaultData?.cases || [];
  const createOption = document.createElement('option'); createOption.value = ''; createOption.textContent = locale === 'fr-CA' ? 'Nouveau dossier' : 'New case'; select.append(createOption);
  for (const record of cases.slice().sort((a, b) => b.updated_at.localeCompare(a.updated_at))) {
    const option = document.createElement('option'); option.value = record.id;
    option.textContent = `${record.name} — ${new Date(record.updated_at).toLocaleDateString(locale)}`;
    select.append(option);
  }
  if (!cases.length) { const option = document.createElement('option'); option.value = ''; option.textContent = locale === 'fr-CA' ? 'Aucun dossier enregistré' : 'No saved cases'; select.append(option); }
}
async function persistEncryptedCaseVault() {
  const envelope = await encryptCaseVault(caseVaultData, caseVaultCryptoKey, caseVaultSalt);
  localStorage.setItem(CASE_VAULT_KEY, JSON.stringify(envelope));
}
byId('unlock-case-vault').addEventListener('click', async () => {
  const passphrase = byId('case-vault-passphrase').value;
  if (!globalThis.crypto?.subtle) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Le stockage chiffré exige un contexte sécurisé HTTPS.' : 'Encrypted storage requires a secure HTTPS context.', true); return; }
  if (passphrase.length < 12) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Utilisez une phrase secrète d’au moins 12 caractères.' : 'Use a passphrase of at least 12 characters.', true); return; }
  try {
    const stored = localStorage.getItem(CASE_VAULT_KEY);
    if (stored) {
      const unlocked = await decryptCaseVault(JSON.parse(stored), passphrase);
      caseVaultCryptoKey = unlocked.key; caseVaultSalt = unlocked.salt; caseVaultData = unlocked.data;
    } else {
      caseVaultData = { version: 1, cases: [] };
      caseVaultSalt = crypto.getRandomValues(new Uint8Array(16));
      caseVaultCryptoKey = await deriveCaseVaultKey(passphrase, caseVaultSalt);
      await persistEncryptedCaseVault();
    }
    byId('case-vault-passphrase').value = '';
    byId('case-vault-controls').hidden = false;
    renderSavedCases();
    showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Coffre déverrouillé. Les dossiers sont chiffrés dans ce navigateur.' : 'Vault unlocked. Cases are encrypted in this browser.');
  } catch (_) {
    caseVaultCryptoKey = null; caseVaultSalt = null; caseVaultData = null;
    showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Impossible de déverrouiller. Vérifiez la phrase secrète ou la sauvegarde.' : 'Could not unlock the vault. Check the passphrase or backup file.', true);
  }
});
byId('lock-case-vault').addEventListener('click', () => {
  caseVaultCryptoKey = null; caseVaultSalt = null; caseVaultData = null; byId('case-vault-controls').hidden = true; byId('case-vault-passphrase').value = '';
  showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Coffre verrouillé.' : 'Vault locked.');
});
byId('save-case-record').addEventListener('click', async () => {
  if (!caseVaultData || !caseVaultCryptoKey) return;
  const name = byId('case-record-name').value.trim();
  if (name.length < 2) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Donnez un nom au dossier.' : 'Enter a case name.', true); return; }
  const id = byId('saved-case-list').value || crypto.randomUUID();
  const values = Object.fromEntries(PRIVATE_INTAKE_FIELDS.map((field) => [field, byId(field).value]));
  const record = { id, name: name.slice(0, 100), updated_at: new Date().toISOString(), values };
  const index = caseVaultData.cases.findIndex((item) => item.id === id);
  if (index >= 0) caseVaultData.cases[index] = record; else caseVaultData.cases.push(record);
  try { await persistEncryptedCaseVault(); renderSavedCases(); byId('saved-case-list').value = id; showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Dossier chiffré enregistré.' : 'Encrypted case saved.'); }
  catch (_) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Échec de l’enregistrement chiffré.' : 'Encrypted save failed.', true); }
});
byId('load-case-record').addEventListener('click', () => {
  const record = caseVaultData?.cases.find((item) => item.id === byId('saved-case-list').value);
  if (!record) return;
  for (const field of PRIVATE_INTAKE_FIELDS) if (typeof record.values[field] === 'string') byId(field).value = record.values[field];
  byId('case-record-name').value = record.name; updateIntakeTopicFields();
  showStatus(byId('private-intake-status'), locale === 'fr-CA' ? 'Dossier repris dans cet onglet.' : 'Case restored into this tab.');
});
byId('delete-case-record').addEventListener('click', async () => {
  if (!caseVaultData || !caseVaultCryptoKey) return;
  const id = byId('saved-case-list').value;
  caseVaultData.cases = caseVaultData.cases.filter((item) => item.id !== id);
  try { await persistEncryptedCaseVault(); renderSavedCases(); showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Dossier supprimé.' : 'Case deleted.'); }
  catch (_) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Échec de la suppression.' : 'Delete failed.', true); }
});
byId('export-case-vault').addEventListener('click', () => {
  const envelope = localStorage.getItem(CASE_VAULT_KEY);
  if (!envelope) return;
  const url = URL.createObjectURL(new Blob([envelope], { type: 'application/json' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = 'law-guide-ontario-encrypted-cases.json'; document.body.append(anchor); anchor.click(); anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
});
byId('import-case-vault').addEventListener('change', async (event) => {
  const file = event.target.files?.[0]; if (!file) return;
  if (file.size > 5 * 1024 * 1024) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'La sauvegarde dépasse 5 Mo.' : 'The backup exceeds 5 MB.', true); event.target.value = ''; return; }
  try {
    const envelope = JSON.parse(await file.text());
    const passphrase = byId('case-vault-passphrase').value;
    const unlocked = await decryptCaseVault(envelope, passphrase);
    localStorage.setItem(CASE_VAULT_KEY, JSON.stringify(envelope));
    caseVaultCryptoKey = unlocked.key; caseVaultSalt = unlocked.salt; caseVaultData = unlocked.data; byId('case-vault-passphrase').value = ''; byId('case-vault-controls').hidden = false; renderSavedCases();
    showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'Sauvegarde chiffrée importée et déverrouillée.' : 'Encrypted backup imported and unlocked.');
  } catch (_) { showStatus(byId('case-vault-status'), locale === 'fr-CA' ? 'La sauvegarde n’a pas pu être importée.' : 'The backup could not be imported.', true); }
  event.target.value = '';
});

function updateDeadlineFields() {
  const type = byId('deadline-type').value;
  byId('deadline-trigger-wrap').hidden = type === 'n12_notice_date_check';
  byId('deadline-n12-fields').hidden = type !== 'n12_notice_date_check';
  byId('deadline-second-date-wrap').hidden = type !== 'benefits_appeal_no_decision';
  byId('deadline-trigger-label').textContent = type === 'small_claims_defence'
    ? (locale === 'fr-CA' ? 'Date à laquelle vous avez reçu la signification' : 'Date you were served with the claim')
    : (locale === 'fr-CA' ? 'Date de réception ou de l’événement' : 'Date received or event date');
}
byId('deadline-type').addEventListener('change', updateDeadlineFields);
updateDeadlineFields();
byId('calculate-deadline').addEventListener('click', async () => {
  const type = byId('deadline-type').value;
  const status = byId('deadline-workspace-result');
  try {
    let result;
    if (type === 'n12_notice_date_check') {
      const dateReceived = byId('deadline-n12-received').value;
      const terminationDate = byId('deadline-n12-termination').value;
      if (!dateReceived || !terminationDate) throw new Error(locale === 'fr-CA' ? 'Entrez les deux dates.' : 'Enter both dates.');
      result = await postJson('/api/date-check', { notice_type: 'N12', date_received: dateReceived, termination_date: terminationDate, n12_reason: byId('deadline-n12-reason').value, locale });
    } else {
      const triggerDate = byId('deadline-trigger-date').value;
      if (!triggerDate) throw new Error(locale === 'fr-CA' ? 'Entrez la date de départ.' : 'Enter the starting date.');
      const input = { deadline_type: type, trigger_date: triggerDate, locale };
      if (type === 'benefits_appeal_no_decision') {
        input.second_trigger_date = byId('deadline-second-date').value;
        if (!input.second_trigger_date) throw new Error(locale === 'fr-CA' ? 'Entrez la date de la demande de révision.' : 'Enter the internal-review request date.');
      }
      result = window.AgentRuntime.calculateDeadline(input, locale);
    }
    status.replaceChildren();
    appendTextElement(status, 'p', result.explanation || result.message || '');
    if (result.estimated_due_date) appendTextElement(status, 'p', `${locale === 'fr-CA' ? 'Date estimée' : 'Estimated date'}: ${result.estimated_due_date}`);
    if (result.source_url) {
      const link = document.createElement('a'); link.href = result.source_url; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.textContent = locale === 'fr-CA' ? 'Lire la source officielle' : 'Read the official source'; status.append(link);
    }
    appendTextElement(status, 'p', result.disclaimer || (locale === 'fr-CA' ? 'Vérifiez le délai dans la lettre et auprès d’une ressource juridique.' : 'Confirm the deadline in the notice or decision and with a legal resource.'), 'field-hint');
  } catch (error) {
    showStatus(status, error.message || (locale === 'fr-CA' ? 'Le calcul n’a pas pu être effectué.' : 'The date estimate could not be calculated.'), true);
  }
});

function configureProviderForm() {
  const provider = byId('inference-provider').value;
  const preset = window.AgentRuntime.providers[provider];
  if (preset) {
    byId('inference-endpoint').value = preset.baseUrl;
    byId('inference-model').value = preset.model;
    byId('inference-key').required = preset.keyRequired;
  }
}
byId('inference-provider').addEventListener('change', configureProviderForm);
byId('assistant-open').addEventListener('click', () => {
  const profile = agentRuntime?.currentProfile();
  if (profile) {
    byId('inference-provider').value = profile.provider;
    byId('inference-endpoint').value = profile.baseUrl;
    byId('inference-model').value = profile.model;
    byId('inference-key').value = '';
    byId('inference-key').required = false;
  } else configureProviderForm();
  openDialog('assistant-dialog', byId('assistant-open'));
});
byId('inference-form').addEventListener('submit', (event) => {
  event.preventDefault();
  try {
    const saved = agentRuntime.saveProfile({
      provider: byId('inference-provider').value,
      baseUrl: byId('inference-endpoint').value,
      model: byId('inference-model').value,
      apiKey: byId('inference-key').value,
    });
    byId('inference-key').value = '';
    byId('inference-key').required = false;
    showStatus(byId('inference-status'), `${locale === 'fr-CA' ? 'Routeur enregistré' : 'Router saved'}: ${saved.provider} — ${saved.model}`);
    renderAgentInspector(agentRuntime.snapshot());
  } catch (error) { showStatus(byId('inference-status'), error.message, true); }
});
byId('clear-inference').addEventListener('click', () => {
  agentRuntime.deleteProfile();
  byId('inference-key').value = '';
  byId('inference-endpoint').value = '';
  byId('inference-model').value = '';
  showStatus(byId('inference-status'), locale === 'fr-CA' ? 'Le profil de modèle et la clé ont été supprimés de ce navigateur.' : 'The model profile and key were deleted from this browser.');
  renderAgentInspector(agentRuntime.snapshot());
});
function renderMcpConnections() {
  const list = byId('mcp-connection-list');
  list.replaceChildren();
  const connections = agentRuntime.listMcpCredentials();
  if (!connections.length) {
    const item = document.createElement('li');
    item.textContent = locale === 'fr-CA' ? 'Aucun justificatif enregistré.' : 'No saved credentials.';
    list.append(item);
    return;
  }
  for (const connection of connections) {
    const item = document.createElement('li');
    const detail = document.createElement('span');
    detail.textContent = `${connection.serverUrl} (${connection.type})`;
    const remove = document.createElement('button');
    remove.type = 'button'; remove.className = 'text-button';
    remove.textContent = locale === 'fr-CA' ? 'Supprimer' : 'Remove';
    remove.addEventListener('click', () => {
      agentRuntime.removeMcpCredential(connection.serverUrl);
      renderMcpConnections();
      showStatus(byId('mcp-auth-status'), locale === 'fr-CA' ? 'Connexion supprimée.' : 'Connection removed.');
    });
    item.append(detail, remove); list.append(item);
  }
}
function renderPeerLinkSettings() {
  const link = agentRuntime.currentPeerLink('ontario_justice', 'clinic_directory');
  byId('peer-link-url').value = link || '';
}
byId('save-peer-link').addEventListener('click', () => {
  try {
    const saved = agentRuntime.setPeerLinkOverride('ontario_justice', 'clinic_directory', byId('peer-link-url').value);
    showStatus(byId('peer-link-status'), locale === 'fr-CA' ? `Lien enregistré : ${saved.target}. Le consentement sera demandé avant tout contact.` : `Peer link saved: ${saved.target}. Consent will be requested before any contact.`);
  } catch (error) { showStatus(byId('peer-link-status'), error.message, true); }
});
byId('reset-peer-link').addEventListener('click', () => {
  try {
    const reset = agentRuntime.setPeerLinkOverride('ontario_justice', 'clinic_directory', '');
    renderPeerLinkSettings();
    showStatus(byId('peer-link-status'), locale === 'fr-CA' ? 'Lien publié rétabli.' : 'Published peer link restored.');
  } catch (error) { showStatus(byId('peer-link-status'), error.message, true); }
});
byId('save-mcp-token').addEventListener('click', () => {
  try {
    agentRuntime.setMcpBearer(byId('mcp-server-url').value, byId('mcp-bearer-token').value);
    byId('mcp-bearer-token').value = '';
    showStatus(byId('mcp-auth-status'), locale === 'fr-CA' ? 'Le jeton est enregistré pour cette URL de serveur.' : 'The token is saved for this exact server URL.');
    renderMcpConnections();
  } catch (error) { showStatus(byId('mcp-auth-status'), error.message, true); }
});
byId('remove-mcp-token').addEventListener('click', () => {
  try {
    agentRuntime.removeMcpCredential(byId('mcp-server-url').value);
    byId('mcp-bearer-token').value = '';
    showStatus(byId('mcp-auth-status'), locale === 'fr-CA' ? 'Le justificatif MCP a été supprimé.' : 'The MCP credential was removed.');
    renderMcpConnections();
  } catch (error) { showStatus(byId('mcp-auth-status'), error.message, true); }
});
byId('connect-mcp-oauth').addEventListener('click', async () => {
  try {
    await agentRuntime.startMcpOAuth({
      serverUrl: byId('mcp-server-url').value,
      authorizationUrl: byId('mcp-auth-url').value,
      tokenUrl: byId('mcp-token-url').value,
      clientId: byId('mcp-client-id').value,
      scopes: byId('mcp-scopes').value,
    });
    renderMcpConnections();
  } catch (error) { showStatus(byId('mcp-auth-status'), error.message, true); }
});
byId('clear-peer-approvals').addEventListener('click', () => {
  agentRuntime.clearApprovals();
  renderAgentInspector(agentRuntime.snapshot());
});

byId('assistant-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const question = byId('assistant-question').value.trim();
  if (!question) return;
  agentRuntime.setPrivateContext(readPrivateIntake());
  byId('assistant-submit').disabled = true;
  byId('assistant-answer').replaceChildren();
  assistantStream = null;
  showStatus(byId('assistant-status'), locale === 'fr-CA' ? 'Recherche de renseignements…' : 'Working on your question…');
  try {
    const answer = await agentRuntime.chat(question, locale);
    if (!assistantStream) appendAssistantDelta(answer);
    showStatus(byId('assistant-status'), locale === 'fr-CA' ? 'Réponse terminée. Vérifiez les sources officielles.' : 'Answer complete. Check the official sources.');
  } catch (error) {
    showStatus(byId('assistant-status'), error.message || (locale === 'fr-CA' ? 'La question n’a pas pu être traitée.' : 'The question could not be completed.'), true);
  } finally {
    byId('assistant-submit').disabled = false;
    renderAgentInspector(agentRuntime.snapshot());
  }
});

agentRuntime = window.AgentRuntime.createRuntime({ ...(window.LawGuideAgentRuntimeConfig || {}), ui: {
  onStart: () => { assistantStream = null; byId('assistant-answer').replaceChildren(); },
  onDelta: appendAssistantDelta,
  onStatus: (message, isError) => showStatus(byId('assistant-status'), message, Boolean(isError)),
  onReady: (snapshot) => {
    renderAgentInspector(snapshot);
    renderMcpConnections();
    renderPeerLinkSettings();
  },
  onLog: (entry, snapshot) => renderAgentInspector(snapshot),
  confirmPeerContact: askForPeerConsent,
  confirmAction: askForActionConfirmation,
  updateIntakePlan: updateLocalActionPlan,
  printLegalPacket: (args, requestId) => {
    const printWindow = pendingPrintWindow;
    pendingPrintWindow = null;
    const payload = { ...args, request_id: requestId, checklist: getCheckedDocuments(), sources: lastSources };
    return renderPrintablePacket(payload, printWindow, byId('packet-include-private').checked);
  },
}});
agentRuntime.initialize().then(() => { renderAgentInspector(agentRuntime.snapshot()); renderMcpConnections(); renderPeerLinkSettings(); });

loadPreferences();
applyLanguage();
