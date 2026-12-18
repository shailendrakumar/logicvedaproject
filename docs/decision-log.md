# HarvestIQ decision log

## Client decisions · 18 December 2026

Source: LogicVeda Team 6, welcome thread, 2:34 am clarification and 2:35 am follow-up. These decisions refine BRD v1.0 §11 and close the six questions in §15.

| ID | Confirmed rule | Implementation consequence |
|---|---|---|
| D01 | All purchases use Lasalgaon on the purchase day | A uses maximum, B modal and C minimum regardless of collection centre. |
| D02 | Pimpalgaon applies only to sales there | Map Pimpalgaon and Pimpalgaon Baswant to the verified market ID. Use sale-day modal for ordinary sales at either covered market. Keep Vashi, Chandwad and unknown venues unmatched pending guidance. |
| D03 | Direct exports use Lasalgaon maximum | Apply on sale date regardless of grade. |
| D04 | Deola Gonya weigh 45 kg | Identify Deola by the purchase point in MARKET. Other sacks default to 50 kg subject to explicit remarks. Hold Gonya with unknown origin for verification. |
| D05 | Blank shed on April–June Rabi purchases means unassigned storage | Preserve the unassigned flag and allocate proportionally in a separate view. The exact proportions remain open. |
| D06–07 | Match missing member codes by mobile only when available | Use only a unique code match in the private input stage. List absent or conflicting matches by row key. Never infer identity from names. |
| D08 | Use simple English | Keep dashboard and report labels in English. |

## Matters requiring confirmation

| Decision needed | Proposal and effect | Evidence to request |
|---|---|---|
| Scope | Keep the one-month demonstration boundary until the client confirms the twelve-file reconciliation and one-month join. | Written response to the difference between BRD §13 and design §12.2. |
| Allocation | Use each shed's share of assigned Rabi receipt qtl in that month. For a zero denominator keep stock unassigned. Mark estimates and reconcile the sum. | Storage register and client agreement on weights. |
| Storage economics | Verify 4% monthly compounding, ₹35 per opening qtl per month, partial months, opening balances and lot matching before reporting returns. | Storage notebook and accountant's opening stock. |
| Coverage | Keep missing centres, ambiguous varieties and unmatched venues visible. No automatic prior-day substitution. | Confirm market IDs, public variety and grade selection, and centre mapping. |
| Reporting | Confirm all-purchase payment denominator, reporting cutoff and period margin interpretation. | Accountant's hand count and board review. |

## Approval history

18 December 2026, 6:24 pm — Team contact submitted Technical Design v1.0. The CEO authorised the first slice only. Team acknowledgement followed at 6:27 pm in “Your design document for approval”. Further work remains paused. Record the date, evidence, impact and approval for each later change here.
