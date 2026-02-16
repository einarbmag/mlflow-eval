# Prime Brokerage Trade Matching Scenarios

## Matched

### fully_matched
Both client and executing broker submitted trade details that agree on all fields.
Trade is confirmed and awaiting settlement.

### settled
Trade was matched and has successfully settled. Securities and cash have been exchanged.

## Mismatched

### price_mismatch
Both sides submitted but the execution price differs between client allocation and broker confirmation.

### quantity_mismatch
Both sides submitted but the number of shares/units differs between client and broker.

### settlement_date_mismatch
Both sides submitted but the expected settlement date differs (e.g., client expects T+1, broker submitted T+2).

### commission_mismatch
Both sides submitted but the commission/fee amount differs, often due to rate sheet disagreements.

## Unmatched

### awaiting_broker
Client submitted their allocation but the executing broker has not yet submitted their side. Trade cannot be matched until both sides are received.

### alleged_trade
Executing broker submitted trade details but the client has not yet affirmed or claimed the trade. The trade is "alleged" against the client.

## Other

### cancelled
Trade was cancelled post-execution by mutual agreement. No settlement obligation remains.

### failed_settlement
Trade was matched but settlement failed, typically due to insufficient securities or funding in the delivering party's account.

### pending_amendment
Trade was originally matched but one party has submitted a correction/amendment. Awaiting counterparty acceptance of the amendment.

### dkd
The executing broker has rejected or denied knowledge (DK'd) of the trade that the client submitted. The client must provide execution evidence to resolve.
