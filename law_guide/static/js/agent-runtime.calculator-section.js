function parseCalendarDate(isoDate) {
    if (typeof isoDate !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(isoDate)) {
      throw new Error('Enter a valid date.');
    }
    const date = new Date(isoDate + 'T00:00:00.000Z');
    if (Number.isNaN(date.getTime()) || date.toISOString().slice(0, 10) !== isoDate) {
      throw new Error('Enter a valid calendar date.');
    }
    return date;
  }

  function addCalendarDays(isoDate, days) {
    const date = parseCalendarDate(isoDate);
    if (!Number.isInteger(days)) throw new Error('The day interval is invalid.');
    date.setUTCDate(date.getUTCDate() + days);
    return date.toISOString().slice(0, 10);
  }

  function addCalendarMonths(isoDate, months) {
    const date = parseCalendarDate(isoDate);
    if (!Number.isInteger(months)) throw new Error('The month interval is invalid.');
    const originalDay = date.getUTCDate();
    const monthIndex = date.getUTCMonth() + months;
    const targetYear = date.getUTCFullYear() + Math.floor(monthIndex / 12);
    const targetMonth = ((monthIndex % 12) + 12) % 12;
    const lastDay = new Date(Date.UTC(targetYear, targetMonth + 1, 0)).getUTCDate();
    return new Date(Date.UTC(targetYear, targetMonth, Math.min(originalDay, lastDay))).toISOString().slice(0, 10);
  }

  function addCalendarYears(isoDate, years) {
    const date = parseCalendarDate(isoDate);
    if (!Number.isInteger(years)) throw new Error('The year interval is invalid.');
    const targetYear = date.getUTCFullYear() + years;
    const month = date.getUTCMonth();
    const originalDay = date.getUTCDate();
    const lastDay = new Date(Date.UTC(targetYear, month + 1, 0)).getUTCDate();
    return new Date(Date.UTC(targetYear, month, Math.min(originalDay, lastDay))).toISOString().slice(0, 10);
  }

  function calculateDeadline(args, locale) {
    const type = args.deadline_type;
    const start = args.trigger_date;
    let dueDate;
    let explanation;
    let sourceUrl;
    let sourceTitle;

    if (type === 'esa_claim') {
      dueDate = addCalendarYears(start, 2);
      explanation = locale === 'fr-CA'
        ? 'En règle générale, une réclamation fondée sur la Loi sur les normes d’emploi doit être déposée dans les deux ans suivant la contravention alléguée. D’autres recours, exceptions et règles de calcul peuvent s’appliquer.'
        : 'Generally, an Employment Standards Act claim must be filed within two years of the alleged contravention. Other legal routes, exceptions and calculation rules may apply.';
      sourceUrl = 'https://www.ontario.ca/document/your-guide-employment-standards-act-0/filing-claim';
      sourceTitle = locale === 'fr-CA' ? 'Déposer une réclamation — Loi sur les normes d’emploi' : 'Filing an employment standards claim';
    } else if (type === 'benefits_internal_review') {
      dueDate = addCalendarDays(start, 30);
      explanation = locale === 'fr-CA'
        ? 'La demande de révision interne doit généralement être présentée dans les 30 jours suivant la réception ou la réception présumée de la décision. Vérifiez la date exacte dans la lettre; une prolongation peut être possible dans certaines circonstances.'
        : 'An internal review request is generally due within 30 days after receiving, or being deemed to have received, the decision. Check the exact date in the letter; an extension may be possible in some circumstances.';
      sourceUrl = 'https://www.ontario.ca/page/internal-reviews-and-appeals-social-assistance';
      sourceTitle = locale === 'fr-CA' ? 'Révisions internes et appels en matière d’aide sociale' : 'Internal reviews and appeals for social assistance';
    } else if (type === 'benefits_appeal_after_decision') {
      dueDate = addCalendarDays(start, 30);
      explanation = locale === 'fr-CA'
        ? 'Un appel au Tribunal de l’aide sociale doit généralement être présenté dans les 30 jours suivant la réception de la décision de révision interne. Certaines décisions ne sont pas susceptibles d’appel et une prolongation peut être possible.'
        : 'An appeal to the Social Benefits Tribunal is generally due within 30 days after receiving the internal review decision. Some decisions cannot be appealed, and an extension may be possible.';
      sourceUrl = 'https://www.ontario.ca/page/internal-reviews-and-appeals-social-assistance';
      sourceTitle = locale === 'fr-CA' ? 'Révisions internes et appels en matière d’aide sociale' : 'Internal reviews and appeals for social assistance';
    } else if (type === 'benefits_appeal_no_decision') {
      if (!args.second_trigger_date) throw new Error('Enter the date the internal review request was sent.');
      dueDate = addCalendarDays(args.second_trigger_date, 60);
      explanation = locale === 'fr-CA'
        ? 'Si aucune décision de révision interne n’est rendue dans les 30 jours suivant la demande, un appel peut généralement être présenté après l’expiration de ce délai. Cette estimation ajoute 60 jours à la date de la demande; vérifiez si la décision peut faire l’objet d’un appel.'
        : 'If no internal review decision is issued within 30 days after the request, an appeal may generally be filed after that period expires. This estimate adds 60 days to the request date; confirm that the decision is appealable.';
      sourceUrl = 'https://www.ontario.ca/document/ontario-works-policy-directives/102-appeal-process';
      sourceTitle = locale === 'fr-CA' ? 'Processus d’appel — directives d’Ontario au travail' : 'Appeal process — Ontario Works policy directive';
    } else if (type === 'small_claims_defence') {
      dueDate = addCalendarDays(start, 20);
      explanation = locale === 'fr-CA'
        ? 'La défense doit généralement être signifiée aux autres parties et déposée auprès de la Cour des petites créances dans les 20 jours civils suivant la signification de la demande. Vérifiez la date de signification et les règles applicables.'
        : 'A Defence generally must be served on the other parties and filed with the Small Claims Court within 20 calendar days after service of the Claim. Check the service date and the applicable court rules.';
      sourceUrl = 'https://www.ontariocourts.ca/scj/areas-of-law/small-claims-court/how-to-respond-to-a-case/';
      sourceTitle = locale === 'fr-CA' ? 'Comment répondre à une affaire — Cour des petites créances' : 'How to respond to a case — Small Claims Court';
    } else if (type === 'small_claims_defendant_claim_issue') {
      dueDate = addCalendarDays(start, 20);
      explanation = locale === 'fr-CA'
        ? 'Une demande du défendeur doit généralement être délivrée dans les 20 jours civils suivant le dépôt de la défense.'
        : 'A Defendant’s Claim generally must be issued within 20 calendar days after you file your Defence.';
      sourceUrl = 'https://www.ontariocourts.ca/scj/areas-of-law/small-claims-court/how-to-start-a-case/';
      sourceTitle = locale === 'fr-CA' ? 'Comment commencer une affaire — Cour des petites créances' : 'Starting and responding to a case — Small Claims Court';
    } else if (type === 'small_claims_defendant_claim_service') {
      dueDate = addCalendarMonths(start, 6);
      explanation = locale === 'fr-CA'
        ? 'Une fois la demande du défendeur délivrée, elle doit généralement être signifiée à toutes les parties visées dans les six mois.'
        : 'Once a Defendant’s Claim is issued, it generally must be served on all parties against whom it is made within six months.';
      sourceUrl = 'https://www.ontariocourts.ca/scj/areas-of-law/small-claims-court/how-to-start-a-case/';
      sourceTitle = locale === 'fr-CA' ? 'Comment commencer une affaire — Cour des petites créances' : 'Starting and responding to a case — Small Claims Court';
    } else if (type === 't5_bad_faith') {
      const reason = args.t5_reason || 'reasons_1_to_3';
      if (reason === 'reasons_1_to_3') {
        dueDate = addCalendarYears(start, 1);
        explanation = locale === 'fr-CA'
          ? 'Pour les motifs 1 à 3 du formulaire T5, la demande doit généralement être présentée au plus tard un an après la date où vous avez quitté le logement.'
          : 'For Reasons 1 to 3 on Form T5, the application generally must be made no later than one year after the date you moved out of the rental unit.';
      } else if (reason === 'reason_4_repair_return') {
        if (!args.repair_completion_date) throw new Error('Enter the date the repairs or renovations were completed.');
        const twoYearsAfterMoveOut = addCalendarYears(start, 2);
        const sixMonthsAfterRepairs = addCalendarMonths(args.repair_completion_date, 6);
        dueDate = twoYearsAfterMoveOut > sixMonthsAfterRepairs ? twoYearsAfterMoveOut : sixMonthsAfterRepairs;
        explanation = locale === 'fr-CA'
          ? 'Le motif 4 vise le retour après des réparations ou rénovations (avis N13) et suppose que vous avez donné au propriétaire un avis écrit de votre intention de revenir. Si ces conditions sont réunies, la date limite est généralement la plus tardive des deux dates suivantes : deux ans après votre départ ou six mois après la fin des réparations ou rénovations.'
          : 'Form T5 Reason 4 concerns a return after repairs or renovations (an N13 notice) and requires that you gave the landlord written notice of your intention to return. When those conditions apply, the deadline is generally the later of two dates: two years after you moved out, or six months after the repairs or renovations were completed.';
      } else {
        throw new Error('Choose a valid Form T5 reason.');
      }
      sourceUrl = 'https://tribunalsontario.ca/documents/ltb/Tenant%20Applications%20%26%20Instructions/T5_Instructions.html';
      sourceTitle = locale === 'fr-CA' ? 'Instructions du formulaire T5 — Avis de résiliation donné de mauvaise foi' : 'Form T5 instructions — Landlord gave a Notice of Termination in Bad Faith';
    } else if (type === 'hrto_application') {
      dueDate = addCalendarYears(start, 1);
      explanation = locale === 'fr-CA'
        ? 'Une demande au Tribunal des droits de la personne de l’Ontario doit généralement être présentée dans l’année suivant l’incident allégué ou, s’il s’agit d’une série d’incidents, dans l’année suivant le dernier incident de la série. Le Tribunal peut accepter une demande tardive si le retard est de bonne foi et qu’il n’en résulte pas de préjudice important pour une autre personne.'
        : 'An application to the Human Rights Tribunal of Ontario is generally due within one year after the alleged incident, or within one year after the last incident in a series. The Tribunal may accept a late application if the delay was incurred in good faith and no substantial prejudice will result to another person.';
      sourceUrl = 'https://www.ontario.ca/laws/statute/90h19';
      sourceTitle = locale === 'fr-CA' ? 'Code des droits de la personne, article 34' : 'Human Rights Code, section 34';
    } else if (type === 'family_answer') {
      if (!['canada_or_us', 'outside_canada_us'].includes(args.service_location)) {
        throw new Error('Choose where the Family Court application was served.');
      }
      const days = args.service_location === 'outside_canada_us' ? 60 : 30;
      dueDate = addCalendarDays(start, days);
      explanation = locale === 'fr-CA'
        ? 'Pour une réponse ordinaire à une demande en droit de la famille, le délai est généralement de ' + days + ' jours après la signification : 30 jours si la demande a été signifiée au Canada ou aux États-Unis, ou 60 jours si elle a été signifiée à l’extérieur de ces pays. Des exceptions s’appliquent, notamment à certaines demandes d’adoption et aux intimés ajoutés.'
        : 'For a standard Family Law Rules Answer, the deadline is generally ' + days + ' days after service: 30 days if the Application was served in Canada or the United States, or 60 days if it was served outside those countries. Exceptions apply, including some adoption applications and added respondents.';
      sourceUrl = 'https://www.ontario.ca/laws/regulation/990114';
      sourceTitle = locale === 'fr-CA' ? 'Règles en matière de droit de la famille, règle 10' : 'Family Law Rules, Rule 10';
    } else {
      throw new Error('This calculator does not support that deadline type.');
    }

    return {
      deadline_type: type,
      trigger_date: start || args.second_trigger_date,
      estimated_due_date: dueDate,
      date_label: type === 'benefits_appeal_no_decision'
        ? (locale === 'fr-CA' ? 'Date la plus hâtive pour présenter un appel' : 'Earliest possible appeal date')
        : (locale === 'fr-CA' ? 'Date limite estimée' : 'Estimated deadline'),
      explanation,
      source_url: sourceUrl,
      source_title: sourceTitle,
      disclaimer: locale === 'fr-CA'
        ? 'Estimation informative seulement. La signification, la réception présumée, les jours fériés, les règles de prorogation, les exceptions et votre situation peuvent modifier le délai. Vérifiez la règle applicable et demandez rapidement de l’aide juridique.'
        : 'Information estimate only. Service, deemed receipt, holidays, time-extension rules, exceptions and your circumstances may change the deadline. Check the applicable rule and get legal help promptly.'
    };
  }
