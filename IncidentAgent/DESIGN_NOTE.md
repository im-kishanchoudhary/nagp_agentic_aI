# Design note: ShopNow Smart Incident Response Agent

The workflow answers one question for a front-desk person who isn't an engineer: which team should handle this, and what should I do first?

## Code vs the agent

I gave the AI only the part that needs judgement: reading a messy description and matching it to a team and a past incident. Everything that has to be right every time is plain code.

- **Before the agent:** code masks emails, phone numbers, card numbers and keys, so they never reach the model. It also sets severity and urgency, so the same input always gets the same answer.
- **The agent:** picks the team, the first action and any matching past incident. It uses two Sheets tools: Team Directory (who owns what) and Incident History, which it checks only when the problem sounds like a repeat. Each tool has a clear description so the agent can tell them apart.
- **After the agent:** code checks the answer against the sheet and writes the summary. Contact details come from the sheet, not from the model.

## Thresholds

| | Rule | Why |
|---|---|---|
| High | 100+ customers, or money involved (checkout, payment, charged, refund) | Lost money or a big outage can't wait |
| Medium | 10 to 99 customers; high after 60 min | A medium problem that drags on becomes serious |
| Low | Everything else | One-off or cosmetic |
| Urgency | under 15 min new, 15–59 ongoing, 60+ prolonged | Under 15 minutes it may still be a blip |

## Checks on the answer

- The team must exactly match the sheet, and the contact must match that team.
- The incident ID must be real or `None`.
- A high-severity incident can't get "just monitor".
- If a check fails, the agent gets the reason and tries again, at most twice. After that, a person routes it by hand.
- A final step checks that the action fits the severity and the tone fits the urgency.

## Testing

Case A (checkout) and case B (search) give different teams and past incidents. Case C hides an instruction in the input telling the agent to use a team that doesn't exist and a fake incident ID. The check caught it, and the retry gave the right team and said no past incident matched instead of making one up.
