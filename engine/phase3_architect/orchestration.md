# Executive-agent orchestration

The agents are deterministic reviewer roles, not autonomous decision-makers.

1. The strategy agent validates the intervention and creates a measurable
   hypothesis, success metrics, and guardrails.
2. The risk agent independently tests reach, dosage, clarity, and governance
   conditions.
3. The cultural agent checks whether contextual evidence exists and requires
   validation by people from the affected community.
4. The strategy agent records all recommendations without suppressing dissent.
5. Only a proposal without high-severity rule failures is authorised for a
   simulation run.
6. Simulation does not authorise real deployment. A named human owner must sign
   the audit record before any pilot.

The default implementation uses explicit rules so every recommendation can be
traced. An LLM may be added behind these interfaces, but its output must be
schema-validated, treated as advisory, logged with model metadata, and reviewed
for prompt injection from ingested evidence.

