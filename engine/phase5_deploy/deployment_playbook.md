# Controlled deployment playbook

SNAP simulation outputs are hypotheses, not deployment authority.

## Required gates

1. Confirm that every input is synthetic, public, licensed, or collected with
   valid consent for the stated purpose.
2. Review model quality, IPF convergence, subgroup suppression, and uncertainty.
3. Reject individual-level psychographic targeting. Use only aggregate cohorts
   that meet the configured minimum size.
4. Obtain legal, privacy, safeguarding, accessibility, cultural, and domain
   review from named owners.
5. Pre-register the pilot objective, duration, population, metrics, stopping
   rules, complaints channel, and rollback owner.
6. Run the smallest representative pilot. Keep a control or baseline where
   ethical and appropriate.
7. Stop if saturation exceeds the threshold, subgroup outcome gaps exceed the
   limit, complaints indicate harm, or input data drifts materially.
8. Publish a plain-language explanation of the intervention and how people can
   opt out or request correction.

## Platform integration

`persona_builder.py` intentionally creates portable JSON only. Platform APIs
must be implemented per deployment and must enforce cohort-size checks,
role-based access, rate limits, purpose limitation, approval status, and audit
logging. Do not upload raw agents or individual profiles to advertising tools.

