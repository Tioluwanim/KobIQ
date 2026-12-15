# Bill Payments

Bill payment purchases are not enabled in the current backend.

The Novac documentation describes airtime, data and electricity catalogue/purchase concepts, but the implementation requires additional verification of:

- base host and authentication for bill operations
- exact catalogue endpoints and response schemas
- data-plan fields and identifiers
- airtime and data purchase endpoints
- electricity meter validation and token handling
- purchase verification and webhook support
- provider balance and settlement behaviour
- refund/recovery availability

The backend must keep two separate records: customer collection and provider fulfilment. KobIQ must not mark fulfilment complete on provider initiation.

Until merchant permissions and operational prefunding are confirmed, no bill order, purchase or pricing endpoint should accept real transactions.
