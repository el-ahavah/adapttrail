# AdaptTrail farmer pilot readiness checklist

## Purpose

Use this checklist to decide whether AdaptTrail is ready for a small, supervised farmer usability and comprehension pilot. The proposed first round is approximately 5–8 adult farmers. This is a formative usability study, not an agronomic trial, a representative survey, or evidence of climate or livelihood impact.

**A checked box must be supported by evidence.** Do not mark an item complete because a document exists or because a change was committed. Record the evidence, date and person who checked it in the private readiness record. Do not put participant information or private operational details in this public repository.

## 1. Product and deployment readiness

- [ ] The intended pilot environment and deployed URL have been identified.
- [ ] The deployed version corresponds to the code that has been reviewed.
- [ ] The application starts and the health/status endpoint behaves as expected.
- [ ] Sign-up, sign-in, sign-out and password-related flows intended for the pilot have been checked.
- [ ] A participant can create and access a private project without seeing another user's information.
- [ ] Core pilot tasks work: Discover/source labels, private project creation, guidance review, observation/history and sharing preview.
- [ ] The sharing preview accurately explains what would become public; no participant is asked to publish during the pilot.
- [ ] Weather town search and manual refresh have been checked if the optional weather task will be used.
- [ ] Errors, empty states, slow responses and unavailable external weather service are understandable.
- [ ] No unresolved critical or high-severity defect could expose private data, mislead a participant about safety, or prevent the core session.
- [ ] A rollback or stop-use plan exists if the deployed application becomes unstable.

**Evidence to record privately:** deployment identifier/commit, URL, date checked, tester, test-account approach, defects found and their disposition. Never include passwords, tokens or secrets.

## 2. Automated and manual verification

- [ ] Relevant automated Python tests have been run and results reviewed.
- [ ] Relevant JavaScript tests have been run and results reviewed.
- [ ] Any failing tests have been investigated; unresolved failures are documented with a clear risk assessment.
- [ ] No failure affecting pilot-critical flows, privacy, authentication, data isolation or safety interpretation is being ignored.
- [ ] Manual end-to-end checks have been completed using a non-sensitive test account.
- [ ] Browser console/server logs have been reviewed for pilot-blocking errors.
- [ ] A second person has reviewed the critical user journey where feasible.

A green test badge alone is not sufficient: manual checks of the actual deployed application are also required. Conversely, do not claim the product passed verification while known failures remain unexplained.

## 3. Privacy, security and data handling

- [ ] The organiser understands what AdaptTrail stores, what is private, and what may become public.
- [ ] Account/project access controls have been checked with separate test accounts.
- [ ] The pilot uses a test environment or supervised test accounts where feasible.
- [ ] Participants will not be asked to enter passwords, exact home/farm addresses, precise farm coordinates, financial details, health information, land ownership details, crop yields or other sensitive records.
- [ ] A clear process exists if a participant accidentally enters personal or sensitive information.
- [ ] The study feedback storage location has been selected and access is restricted to named authorised people.
- [ ] Contact/scheduling details are kept separately from coded study notes.
- [ ] The information sheet states who can access the data, where it is stored, how long it is retained and when it will be deleted.
- [ ] A deletion process and responsible person have been identified.
- [ ] Completed consent forms, contact lists, recordings and participant-level notes will not be committed to this public repository.
- [ ] Separate permission will be obtained before any audio/video recording, photography, quotation or public story.

If data access, retention or deletion arrangements are not settled, do not collect screening or participant data.

## 4. Participant documents and consent

- [ ] The [pilot protocol](PILOT.md) has been reviewed and reflects the actual planned session.
- [ ] The [participant information sheet](PILOT_PARTICIPANT_INFORMATION.md) has every placeholder completed.
- [ ] The [consent form](PILOT_CONSENT_FORM.md) has been reviewed and is appropriate for the actual process.
- [ ] The [facilitator script](PILOT_FACILITATOR_SCRIPT.md) is ready to use.
- [ ] The [feedback and evaluation template](PILOT_FEEDBACK_EVALUATION_TEMPLATE.md) is ready in an approved private location.
- [ ] The [recruitment and screening guide](PILOT_RECRUITMENT_SCREENING.md) has been reviewed.
- [ ] The explanation and documents are available in the language participants understand; translations have been checked by a competent speaker.
- [ ] The organiser and facilitator contact details are real and monitored.
- [ ] The voluntary nature of participation, right to skip tasks, right to stop, risks, privacy and data handling are explained clearly.
- [ ] Participation consent is separate from optional permission to record, photograph, quote or publish.
- [ ] The process does not imply that participation affects access to services, support or benefits.

Do not proceed with a person who does not understand the explanation or does not freely agree. This protocol is for adults aged 18 or older; do not include minors under it.

## 5. Community, venue and facilitation

- [ ] The pilot community and session location have been selected with appropriate local input.
- [ ] Any required venue or organisation permission has been obtained.
- [ ] The local contact's role is clear and does not involve pressuring people to participate.
- [ ] A qualified local agricultural adviser or extension worker is identified for practical farming questions and review of the study explanation.
- [ ] The facilitator understands that AdaptTrail is a planning and record-keeping tool with preliminary, rule-based guidance—not an agricultural expert or official warning service.
- [ ] The facilitator can explain that weather forecasts are estimates, not site measurements or official alerts.
- [ ] The facilitator knows not to improvise agronomic advice or encourage real-world actions based solely on a test prompt.
- [ ] A private, accessible space and a suitable device arrangement are available.
- [ ] A plan exists for language support, breaks and participants who need assistance using a device.
- [ ] A pause/stop procedure is understood by everyone assisting with the session.

## 6. Recruitment and participant selection

- [ ] Recruitment will begin only after the readiness decision is approved.
- [ ] Invitations use neutral wording and make clear that participation is voluntary.
- [ ] No government, university, NGO, funder, community or UN endorsement is implied without actual permission.
- [ ] The proposed group of 5–8 adults is treated as a practical learning cohort, not a representative sample.
- [ ] People with limited digital skills or connectivity are not automatically excluded.
- [ ] Screening asks only the minimum questions needed for adult eligibility, farming involvement and session accessibility.
- [ ] Contact details, if needed for scheduling, are stored separately with restricted access and a deletion date.
- [ ] No one is promised improved yields, grants, services or other benefits for participating.
- [ ] Declining or withdrawing has no penalty, and people who decline are not repeatedly approached.

## 7. Session and feedback readiness

- [ ] The session is planned for approximately 30–45 minutes, with flexibility for the participant.
- [ ] Tasks use fictional or non-sensitive examples.
- [ ] The facilitator will let participants try tasks before offering help.
- [ ] Task outcomes will distinguish independent completion, completion with help, not completed and skipped.
- [ ] Notes use participant codes and avoid names, phone numbers, exact locations, account usernames and private project text.
- [ ] Questions are neutral and do not steer participants toward positive feedback.
- [ ] The facilitator knows the pause conditions for misunderstanding of safety, privacy, public sharing or guidance limitations.
- [ ] Participants will be told that they can skip a task or stop at any time.
- [ ] Feedback will be summarised with actual counts and denominators; no results or quotations will be invented.
- [ ] Findings will be reported as usability observations, not evidence of agronomic effectiveness, yield improvement or climate impact.

## 8. Go / no-go decision

The organiser should complete this section only after reviewing the evidence for the checklist above.

### GO — limited supervised usability pilot

Proceed only when all critical product, privacy, consent, safeguarding, venue and facilitation items are complete; no unresolved critical/high-risk issue affects the planned tasks; and the organiser has documented the decision.

A GO decision authorises only the defined, supervised usability sessions under the approved protocol. It does not authorise public launch, agronomic trials, publication of participant stories or collection of additional sensitive data.

### NO-GO — pause and resolve

Do not recruit or run sessions if any of the following applies:

- unresolved authentication, privacy, data-isolation or security concern;
- core pilot tasks are broken or deployment stability is uncertain;
- participant information or consent documents contain unresolved placeholders;
- data storage, access, retention or deletion arrangements are not defined;
- required language support, venue permission or facilitator safeguards are unavailable;
- the facilitator cannot explain product and weather limitations accurately; or
- participants could reasonably mistake the tool for guaranteed agronomic advice or an official warning.

Record the issue, owner, corrective action and evidence needed to reconsider readiness. Re-run relevant checks after changes.

## 9. Private readiness decision record

Copy this section into a restricted internal document. Do not publish sensitive operational details or participant information.

- Readiness review date:
- Application version / commit:
- Pilot environment:
- Reviewer(s):
- Automated test evidence and unresolved failures:
- Manual test evidence:
- Privacy/security review evidence:
- Participant document review:
- Community/venue/language arrangements:
- Outstanding risks and owners:
- Decision: GO / NO-GO
- Scope authorised:
- Conditions or expiry/review date:
- Approver:

## Current status

This checklist is a planning aid, not evidence that AdaptTrail is ready. Items must be checked against the actual application and real arrangements. No farmer recruitment, consent, pilot session or pilot outcome is implied by this document.
