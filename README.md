# Negotiation Table

A GenLayer intelligent contract for multi round negotiation between two authenticated parties, where an AI mediator proposes a figure after each exchange and either side can close the deal by accepting a specific offer the other side actually made.

## What changed after review

**The mediator's proposal is now bound by consensus.** Previously validators only had to agree on the `compatible` flag, while the suggested compromise was free prose stored as a core result, so two validators could agree the offers were incompatible and still store materially different proposals. The mediator now returns a numeric figure, the contract clamps it into the range between the two outstanding offers so it cannot wander outside what either side offered, quantises it to a bucket, and the equivalence rule requires `compatible` and `compromise_bucket` to match exactly. The prose note is explicitly non binding.

**Both parties are authenticated.** `create_negotiation` takes party A from `gl.message.sender_address` and party B as a real counterparty address. `submit_offer` and `accept_offer` derive the acting party from the sender and reject anyone who is not a party to that negotiation.

**Acceptance is bound to a specific outstanding counterparty offer.** The old `accept_offer` let the accepting party type in whatever terms they liked and close the deal, which meant a party could "accept" terms nobody had offered. Offers are now stored as individual records, a new offer from a side supersedes that side's previous one, and `accept_offer(negotiation_id, offer_index)` requires the referenced offer to belong to the other party and to still be outstanding. The final amount and terms are copied verbatim from that offer; nothing lets the accepting side invent them.

## Verified on chain

Deployed to GenLayer Studio: [`0x81D483cF35785E35c9aa2848086391CD5E151D7e`](https://explorer-studio.genlayer.com/address/0x81D483cF35785E35c9aa2848086391CD5E151D7e)

A used car negotiation between two genuinely separate addresses.

| Step | Actor | Result |
|---|---|---|
| Opens at 14000 | party A | negotiation active |
| Counters at 11500 | party B | `compatible: false`, compromise **12750** (bucket 255), the exact midpoint |
| Comes down to 12800 | party A | supersedes A's own 14000 offer |
| Tries to accept A's superseded 14000 | party B | rejected: *that offer has been superseded and is no longer open* |
| Tries to accept its own 11500 | party B | rejected: *a party cannot accept its own offer* |
| Accepts A's outstanding 12800 | party B | `DEAL_REACHED`, final amount **12800**, accepted offer index 2 |
| Submits an offer on a fresh negotiation | an unrelated address | rejected: *only a party to this negotiation may act on it* |
| Tries to accept on that negotiation | an unrelated address | rejected the same way |

## API

```python
create_negotiation(counterparty_address, subject, bucket_units, opening_amount, opening_terms)
submit_offer(negotiation_id, amount, terms)
accept_offer(negotiation_id, offer_index)
get_outcome(negotiation_id)      # composition surface
get_negotiation(negotiation_id)
get_offers(negotiation_id)       # every offer, with which are still outstanding
```
