# Postfiatd Offer lifecycle evidence pack

Pinned postfiatd commit
`0085a1ff885d6a446369cf73a4430f75af22be55`. All citations
are file:line in that pinned tree, verified by reading the
local checkout. Labels: [FAKTA] = directly in cited source;
[ESTIMASI] = modelled number, never a measurement;
[ANALISIS] = interpretation. Harness cases are named in
INDEX.md; the harness is a synthetic offline model and does
not execute postfiatd code or observe a ledger.

Path shorthand: transactors `src/xrpld/app/tx/detail/`,
protocol `include/xrpl/protocol/`, ledger view
`src/libxrpl/ledger/`. `CreateOffer.cpp` (961 lines) and
`CancelOffer.cpp` (83 lines) below are the transactor-detail
files unless a path is given.

## A1. Transactors and flags

[FAKTA] `CreateOffer` (alias `OfferCreate`) declares
`makeTxConsequences`, `checkExtraFeatures`, `getFlagsMask`,
`preflight`, `preclaim`, `doApply`, plus private `applyGuts`,
`checkAcceptAsset`, `flowCross`, and `applyHybrid`
(CreateOffer.h:32-98). `CancelOffer` (alias `OfferCancel`)
declares only `preflight`, `preclaim`, `doApply`
(CancelOffer.h:131-150).

[FAKTA] OfferCreate flags: `tfPassive` 0x00010000,
`tfImmediateOrCancel` 0x00020000, `tfFillOrKill` 0x00040000,
`tfSell` 0x00080000, `tfHybrid` 0x00100000; `tfOfferCreateMask`
admits exactly those plus universal flags (TxFlags.h:98-104).

[FAKTA] Feature gates: a `sfDomainID` field without
`featurePermissionedDEX` fails `checkExtraFeatures`
(CreateOffer.cpp:46-54), and without that feature `tfHybrid`
is added to the disallowed-flags mask (CreateOffer.cpp:56-66).
With the feature enabled the plain mask applies.

[FAKTA] `makeTxConsequences` caps maximum XRP spend at
`sfTakerGets` when it is native, else zero
(CreateOffer.cpp:35-44): the creator can only spend the XRP
it offers to give up.

## A2. OfferCreate preflight (malformed checks, in order)

[FAKTA] Branch order in `CreateOffer::preflight`
(CreateOffer.cpp:68-146): `tfHybrid` without `sfDomainID`
-> `temINVALID_FLAG` (76-77); both IoC and FoK ->
`temINVALID_FLAG` (79-86); `sfExpiration` present and zero
-> `temBAD_EXPIRATION` (88-94); `sfOfferSequence` present
and zero -> `temBAD_SEQUENCE` (96-101); either amount not
legal-net -> `temBAD_AMOUNT` (103-107); both amounts native
(XRP for XRP) -> `temBAD_OFFER` (109-113); either amount
<= 0 -> `temBAD_OFFER` (114-118); same currency and issuer
on both sides -> `temREDUNDANT` (120-130); non-native use
of the XRP currency code -> `temBAD_CURRENCY` (131-136);
native/issuer mismatch -> `temBAD_ISSUER` (138-143).
Otherwise `tesSUCCESS` (145).

[ANALISIS] Preflight is purely syntactic: no account,
balance, freeze, or book state is consulted, so a
preflight-clean offer can still fail every later stage.

## A3. OfferCreate preclaim (state checks, in order)

[FAKTA] Branch order in `CreateOffer::preclaim`
(CreateOffer.cpp:148-231): creator account missing ->
`terNO_ACCOUNT` (163-165); either issue globally frozen ->
`tecFROZEN` (171-176); `accountFunds` for `sfTakerGets`
(zero if frozen) <= 0 -> `tecUNFUNDED_OFFER` (178-184),
i.e. offers must be at least partially funded at creation;
cancel sequence not strictly before the account sequence
-> `temBAD_SEQUENCE` (188-193); already expired ->
`tecEXPIRED` when `featureDepositPreauth` is enabled, else
`tesSUCCESS` (195-206); non-native `sfTakerPays` must pass
`checkAcceptAsset` (208-219); a domain offer whose creator
is not in the domain -> `tecNO_PERMISSION` (221-228).

[FAKTA] `checkAcceptAsset` (CreateOffer.cpp:233-318):
missing issuer account -> `terNO_ACCOUNT` on retry,
`tecNO_ISSUER` final (246-255); own issuance always
acceptable under `featureDepositPreauth` (260-262) and
unconditionally later (294-297); issuer requiring auth
needs a trust line (`terNO_LINE`/`tecNO_LINE`, 264-272)
that is authorized on the creator's side
(`terNO_AUTH`/`tecNO_AUTH`, 277-288); no trust line and no
auth requirement -> `tesSUCCESS` (299-305); a deep-frozen
line either side -> `tecFROZEN` (309-315).

## A4. Crossing (flowCross)

[FAKTA] `flowCross` re-checks funding at crossing time:
start balance <= 0 -> `tecUNFUNDED_OFFER` unchanged amounts
(CreateOffer.cpp:335-342), because fees/reserve can drain
an account that passed preclaim. A gateway transfer rate
on the input issue inflates `sendMax` (344-361); the
quality threshold is computed after that rate (363-365)
and incremented by one tick for `tfPassive`, so a passive
offer only crosses strictly better quality (367-370).
`sendMax` is capped at the start balance (372-374).

[FAKTA] Two non-XRP issues add an XRP-intermediate path
(380-387). `tfSell` sets `OfferCrossing::sell` and raises
the deliver cap to max native, or half max value for IOU
(389-406). The payment engine `flow()` is called with
partial payment allowed exactly when `tfFillOrKill` is
absent (408-425). Stale offers found during crossing are
deleted from both sandboxes (427-432). An exception in
crossing maps to `tecINTERNAL` (517-521).

[FAKTA] Remainder after a successful cross
(CreateOffer.cpp:435-520): if crossing exhausted the
creator's funds the remainder is cleared, nothing is
placed (440-448). Sell offers scale the remaining input by
what was actually sold, ignoring the gateway-rate portion,
clamped at zero, and recompute output at the original
quality, rounding down under `fixReducedOffersV1` instead
of up (451-497). Buy offers scale by remaining output and
recompute input at the original quality (498-518). The
placed remainder therefore preserves the original offer
quality in both modes.

## A5. Placement (applyGuts)

[FAKTA] `applyGuts` first processes an attached cancel
sequence: the offer at (account, sequence) is deleted if
found; not finding it is not an error (CreateOffer.cpp:
613-627). An already-expired offer then short-circuits:
`tecEXPIRED` under `featureDepositPreauth`, else
`tesSUCCESS`, with the cancel still applied (629-642).

[FAKTA] Tick size: the smaller issuer tick size of the two
issues rounds the offer rate; sell rounds taker-pays, buy
rounds taker-gets, and rounding either side to zero
returns success placing nothing (649-691). Crossing runs
in payment sandboxes applied back to both views
(708-718); a non-success cross result returns immediately
(737-741); a negative remainder is `tefINTERNAL`
(753-761); a zero remainder means fully crossed, success
with nothing placed (763-767).

[FAKTA] Fill-or-kill: any unfilled remainder aborts
placement, returning `tecKILLED` under `fix1578`, else
`tesSUCCESS`, and `doApply` applies only the cancel
sandbox (fees plus stale-offer removals), discarding the
cross (CreateOffer.cpp:793-801, 941-959).
Immediate-or-cancel: the remainder is never placed;
`tecKILLED` only when nothing crossed and
`featureImmediateOfferKilled` is enabled, else
`tesSUCCESS` with the cross kept (803-815).

[FAKTA] Reserve: placement requires the prior balance to
cover `accountReserve(ownerCount + 1)`; if it does not and
nothing crossed -> `tecINSUF_RESERVE_OFFER`, but if
something crossed the transaction succeeds with the
remainder unplaced (817-840). The offer key is
(account, offer sequence from sequence/ticket, 600-602,
843); it is inserted into the owner directory
(`tecDIR_FULL` on failure, 845-856), owner count is
incremented by 1 (858-859), appended to the quality book
directory at the original rate (`tecDIR_FULL` on failure,
865-903), and the SLE is built with account, sequence,
book directory, both amounts, owner/book nodes, optional
expiration, `lsfPassive`/`lsfSell` flags, and optional
domain ID before insertion (905-931). A new book is
registered with the order-book DB (933-934).

[FAKTA] Hybrid domain offers additionally set `lsfHybrid`,
are appended to the open book directory, and record that
directory/node in `sfAdditionalBooks`; failure is
`tecDIR_FULL`, a missing domain ID is `tecINTERNAL`
(CreateOffer.cpp:533-579, called at 922-929).

## A6. OfferCancel and offerDelete

[FAKTA] `CancelOffer::preflight` rejects a zero/missing
`sfOfferSequence` with `temBAD_SEQUENCE`
(CancelOffer.cpp:28-38). `preclaim` requires the account
to exist (`terNO_ACCOUNT`) and its sequence to be strictly
greater than the offer sequence, else `temBAD_SEQUENCE`
(CancelOffer.cpp:42-60) — so only a past sequence of the
signing account itself can be named; the offer key is
always (signing account, sequence), never another
account's offer.

[FAKTA] `doApply` deletes the offer if it exists and
returns `offerDelete`'s result; if it does not exist
(already consumed, expired-removed, or never placed) it
returns `tesSUCCESS` — cancel is idempotent
(CancelOffer.cpp:64-81). A missing account root at apply
is `tefINTERNAL` (69-71).

[FAKTA] `offerDelete` (View.cpp:1925-1980): null entry ->
`tesSUCCESS`; removes the offer from the owner directory
and the book directory, plus every additional book
directory for hybrid offers; any directory-removal failure
-> `tefBAD_LEDGER`; then owner count is decremented by 1
and the entry erased, returning `tesSUCCESS`. Deleting an
offer therefore releases exactly the one owner-count unit
placement added (CreateOffer.cpp:859 vs View.cpp:1975).

## A7. Result-code summary

[FAKTA] tec values cited: `tecUNFUNDED_OFFER` = 103,
`tecINSUF_RESERVE_OFFER` = 123, `tecEXPIRED` = 148,
`tecKILLED` = 150 (TER.h:284,289,314,316). Malformed
(tem) codes come only from preflight/preclaim sequence
checks; retryable (ter) codes only from missing
account/line/auth under `tapRETRY`; placement failures
are tec claims (fee paid, offer unplaced) except
`tefINTERNAL`/`tefBAD_LEDGER` internal errors.

[ESTIMASI] The harness models 45 branch cases at unit
rate; its digest is a model fingerprint, not a ledger
measurement. No fill prices, book depths, or reserve
amounts in drops are estimated anywhere in this pack.

## What this does not prove

- The harness is a synthetic branch model: it does not
  execute postfiatd, the payment engine `flow()`, quality
  arithmetic, or directory code, and observes no ledger.
- Crossing internals (book walking order, AMM interaction,
  transfer-rate rounding, reduced-offer rounding) are
  documented from call sites, not modelled numerically;
  after-cross scaling is modelled at unit rate only.
- Whether the cited amendments (PermissionedDEX,
  DepositPreauth, fix1578, ImmediateOfferKilled,
  fixReducedOffersV1) are enabled on any live network is
  not established here; both branches are documented.
- Expiration semantics of `hasExpired` itself (ledger
  close-time comparison) are cited at call sites only.
- No claim is made about offer behavior under tickets
  beyond the sequence source note (CreateOffer.cpp:600-602).
