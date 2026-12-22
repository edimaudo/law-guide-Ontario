function updateDeadlineFields() {
  const type = byId('deadline-type').value;
  const t5Reason = byId('deadline-t5-reason').value;
  const noTriggerDate = type === 'n12_notice_date_check' || type === 'benefits_appeal_no_decision';
  byId('deadline-trigger-wrap').hidden = noTriggerDate;
  byId('deadline-n12-fields').hidden = type !== 'n12_notice_date_check';
  byId('deadline-second-date-wrap').hidden = type !== 'benefits_appeal_no_decision';
  byId('deadline-t5-fields').hidden = type !== 't5_bad_faith';
  byId('deadline-t5-repair-date-wrap').hidden = type !== 't5_bad_faith' || t5Reason !== 'reason_4_repair_return';
  byId('deadline-family-service-location-wrap').hidden = type !== 'family_answer';

  const labels = {
    esa_claim: locale === 'fr-CA' ? 'Date de la contravention alléguée' : 'Date of the alleged employment standards violation',
    benefits_internal_review: locale === 'fr-CA' ? 'Date de réception de la décision' : 'Date you received the decision',
    benefits_appeal_after_decision: locale === 'fr-CA' ? 'Date de réception de la décision de révision interne' : 'Date you received the internal review decision',
    small_claims_defence: locale === 'fr-CA' ? 'Date de signification de la demande' : 'Date you were served with the Claim',
    small_claims_defendant_claim_issue: locale === 'fr-CA' ? 'Date de dépôt de votre défense' : 'Date you filed your Defence',
    small_claims_defendant_claim_service: locale === 'fr-CA' ? 'Date de délivrance de la demande du défendeur' : 'Date the Defendant’s Claim was issued',
    t5_bad_faith: locale === 'fr-CA' ? 'Date où vous avez quitté le logement' : 'Date you moved out of the rental unit',
    hrto_application: locale === 'fr-CA' ? 'Date du dernier incident allégué' : 'Date of the last alleged incident',
    family_answer: locale === 'fr-CA' ? 'Date de signification de la demande' : 'Date you were served with the Application'
  };
  byId('deadline-trigger-label').textContent = labels[type] || (locale === 'fr-CA' ? 'Date de réception ou de l’événement' : 'Date received or event date');
}
byId('deadline-type').addEventListener('change', updateDeadlineFields);
byId('deadline-t5-reason').addEventListener('change', updateDeadlineFields);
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
      const input = { deadline_type: type, locale };
      if (type !== 'benefits_appeal_no_decision') {
        input.trigger_date = byId('deadline-trigger-date').value;
        if (!input.trigger_date) throw new Error(locale === 'fr-CA' ? 'Entrez la date de départ.' : 'Enter the starting date.');
      }
      if (type === 'benefits_appeal_no_decision') {
        input.second_trigger_date = byId('deadline-second-date').value;
        if (!input.second_trigger_date) throw new Error(locale === 'fr-CA' ? 'Entrez la date de la demande de révision interne.' : 'Enter the date the internal review request was sent.');
      }
      if (type === 't5_bad_faith') {
        input.t5_reason = byId('deadline-t5-reason').value;
        if (input.t5_reason === 'reason_4_repair_return') {
          input.repair_completion_date = byId('deadline-t5-repair-date').value;
          if (!input.repair_completion_date) throw new Error(locale === 'fr-CA' ? 'Entrez la date de fin des réparations ou rénovations.' : 'Enter the date the repairs or renovations were completed.');
        }
      }
      if (type === 'family_answer') {
        input.service_location = byId('deadline-family-service-location').value;
      }
      result = window.AgentRuntime.calculateDeadline(input, locale);
    }
    status.replaceChildren();
    appendTextElement(status, 'p', result.explanation || result.message || '');
    if (result.estimated_due_date) appendTextElement(status, 'p', (result.date_label || (locale === 'fr-CA' ? 'Date estimée' : 'Estimated date')) + ': ' + result.estimated_due_date);
    if (result.source_url) {
      const link = document.createElement('a');
      link.href = result.source_url;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = result.source_title || (locale === 'fr-CA' ? 'Lire la source officielle' : 'Read the official source');
      status.append(link);
    }
    appendTextElement(status, 'p', result.disclaimer || (locale === 'fr-CA' ? 'Vérifiez le délai dans la lettre et auprès d’une ressource juridique.' : 'Confirm the deadline in the notice or decision and with a legal resource.'), 'field-hint');
  } catch (error) {
    showStatus(status, error.message || (locale === 'fr-CA' ? 'Le calcul n’a pas pu être effectué.' : 'The date estimate could not be calculated.'), true);
  }
});
