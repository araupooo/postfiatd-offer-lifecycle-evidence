# Claim index — Offer lifecycle

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`.
CreateOffer.cpp/CancelOffer.cpp are transactor-detail files
unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| Flag values and mask (A1) | TxFlags.h:98-104; flags_mask_hybrid_gated_by_permissioned_dex | mask | verified |
| Domain needs PermissionedDEX (A1) | CreateOffer.cpp:46-66; extra_features_domain_needs_permissioned_dex | false/true | verified |
| Hybrid without domain (A2) | CreateOffer.cpp:76-77; preflight_hybrid_without_domain_invalid_flag | temINVALID_FLAG | verified |
| IoC+FoK both set (A2) | CreateOffer.cpp:79-86; preflight_ioc_and_fok_invalid_flag | temINVALID_FLAG | verified |
| Zero expiration (A2) | CreateOffer.cpp:88-94; preflight_zero_expiration_bad_expiration | temBAD_EXPIRATION | verified |
| Zero cancel sequence (A2) | CreateOffer.cpp:96-101; preflight_zero_cancel_sequence_bad_sequence | temBAD_SEQUENCE | verified |
| Illegal-net amount (A2) | CreateOffer.cpp:103-107; preflight_illegal_net_bad_amount | temBAD_AMOUNT | verified |
| XRP for XRP (A2) | CreateOffer.cpp:109-113; preflight_xrp_for_xrp_bad_offer | temBAD_OFFER | verified |
| Non-positive amount (A2) | CreateOffer.cpp:114-118; preflight_nonpositive_amount_bad_offer | temBAD_OFFER | verified |
| Same issue both sides (A2) | CreateOffer.cpp:120-130; preflight_same_issue_redundant | temREDUNDANT | verified |
| Bad currency code (A2) | CreateOffer.cpp:131-136; preflight_bad_currency_code | temBAD_CURRENCY | verified |
| Bad issuer (A2) | CreateOffer.cpp:138-143; preflight_bad_issuer | temBAD_ISSUER | verified |
| Valid preflight (A2) | CreateOffer.cpp:145; preflight_valid_offer_success | tesSUCCESS | verified |
| Preclaim no account (A3) | CreateOffer.cpp:163-165; preclaim_no_account | terNO_ACCOUNT | verified |
| Preclaim global freeze (A3) | CreateOffer.cpp:171-176; preclaim_global_frozen | tecFROZEN | verified |
| Preclaim unfunded (A3) | CreateOffer.cpp:178-184; preclaim_unfunded_offer | tecUNFUNDED_OFFER | verified |
| Cancel seq not before account (A3) | CreateOffer.cpp:188-193; preclaim_cancel_sequence_not_before_account | temBAD_SEQUENCE | verified |
| Expired, DepositPreauth gate (A3) | CreateOffer.cpp:195-206; preclaim_expired_deposit_preauth_gate | tecEXPIRED/tesSUCCESS | verified |
| Accept-asset propagates (A3) | CreateOffer.cpp:208-219; preclaim_accept_asset_propagates | tecNO_LINE | verified |
| Domain non-member (A3) | CreateOffer.cpp:221-228; preclaim_domain_not_member_no_permission | tecNO_PERMISSION | verified |
| Missing issuer retry/final (A3) | CreateOffer.cpp:246-255; accept_missing_issuer_retry_vs_final | terNO_ACCOUNT/tecNO_ISSUER | verified |
| RequireAuth no line (A3) | CreateOffer.cpp:264-272; accept_require_auth_no_line | terNO_LINE/tecNO_LINE | verified |
| RequireAuth unauthorized (A3) | CreateOffer.cpp:277-288; accept_require_auth_unauthorized | tecNO_AUTH | verified |
| Own issuance always (A3) | CreateOffer.cpp:260-262,294-297; accept_self_issuance_always | tesSUCCESS | verified |
| No line, no auth (A3) | CreateOffer.cpp:299-305; accept_no_line_no_auth_success | tesSUCCESS | verified |
| Deep-frozen line (A3) | CreateOffer.cpp:309-315; accept_deep_frozen_line | tecFROZEN | verified |
| Max XRP spend consequence (A1) | CreateOffer.cpp:35-44; consequences_max_xrp_spend | amount/0 | verified |
| Passive threshold +1 tick (A4) | CreateOffer.cpp:367-370; cross_passive_threshold_incremented | threshold+1 | verified |
| FoK disallows partial (A4) | CreateOffer.cpp:408-425; cross_fok_disallows_partial | partial=false | verified |
| Unfunded at crossing (A4) | CreateOffer.cpp:335-342,440-448; cross_unfunded_at_crossing | tecUNFUNDED_OFFER | verified |
| Partial buy remainder (A4) | CreateOffer.cpp:498-518; cross_partial_buy_scales_remainder | scaled | verified |
| Partial sell remainder (A4) | CreateOffer.cpp:451-497; cross_partial_sell_scales_remainder | scaled | verified |
| Fully crossed places nothing (A5) | CreateOffer.cpp:763-767; apply_fully_crossed_places_nothing | tesSUCCESS | verified |
| FoK unfilled killed (A5) | CreateOffer.cpp:793-801; apply_fok_unfilled_killed_fix1578 | tecKILLED | verified |
| IoC no cross killed (A5) | CreateOffer.cpp:803-815; apply_ioc_no_cross_killed | tecKILLED | verified |
| IoC partial cross (A5) | CreateOffer.cpp:803-815; apply_ioc_partial_cross_success_unplaced | tesSUCCESS | verified |
| Insufficient reserve uncrossed (A5) | CreateOffer.cpp:817-840; apply_insufficient_reserve_uncrossed | tecINSUF_RESERVE_OFFER | verified |
| Insufficient reserve crossed (A5) | CreateOffer.cpp:817-840; apply_insufficient_reserve_crossed_allowed | tesSUCCESS | verified |
| Directory full (A5) | CreateOffer.cpp:845-856,892-903; apply_dir_full | tecDIR_FULL | verified |
| Placement success + owner count (A5) | CreateOffer.cpp:858-859,905-938; apply_places_offer_success | tesSUCCESS | verified |
| Expired short-circuit (A5) | CreateOffer.cpp:629-642; apply_expired_short_circuits | tecEXPIRED | verified |
| Cancel preflight sequence (A6) | CancelOffer.cpp:28-38; cancel_preflight_missing_sequence | temBAD_SEQUENCE | verified |
| Cancel preclaim (A6) | CancelOffer.cpp:42-60; cancel_preclaim_sequence_and_account | terNO_ACCOUNT/temBAD_SEQUENCE | verified |
| Cancel missing idempotent (A6) | CancelOffer.cpp:64-81; cancel_missing_offer_idempotent_success | tesSUCCESS | verified |
| offerDelete owner count (A6) | View.cpp:1925-1980; offer_delete_owner_count_and_bad_ledger | tesSUCCESS/-1 | verified |
| Tick-size rounding (A5) | CreateOffer.cpp:649-691 | documented | documented-only |
| Hybrid open-book placement (A5) | CreateOffer.cpp:533-579,922-929 | documented | documented-only |
| Attached cancel in create (A5) | CreateOffer.cpp:613-627 | documented | documented-only |
| tec numeric values (A7) | TER.h:284,289,314,316 | 103/123/148/150 | documented-only |
