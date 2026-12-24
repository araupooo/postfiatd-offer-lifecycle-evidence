#!/usr/bin/env python3
"""Synthetic offline model of OfferCreate/OfferCancel branches at pinned
postfiatd 0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute
postfiatd and does not observe a ledger."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# TxFlags.h:98-104
TF = {"passive": 0x00010000, "ioc": 0x00020000, "fok": 0x00040000,
      "sell": 0x00080000, "hybrid": 0x00100000}
# TER.h:284,289,314,316 (tec values cited in REPORT)
TER = {"tecUNFUNDED_OFFER": 103, "tecINSUF_RESERVE_OFFER": 123,
       "tecEXPIRED": 148, "tecKILLED": 150}

def flags_mask(permissioned_dex):
    # CreateOffer.cpp:56-66: hybrid disallowed without PermissionedDEX.
    allowed = TF["passive"] | TF["ioc"] | TF["fok"] | TF["sell"]
    if permissioned_dex:
        allowed |= TF["hybrid"]
    return allowed

def check_extra_features(domain_present, permissioned_dex):
    # CreateOffer.cpp:46-54
    return not (domain_present and not permissioned_dex)

def preflight(flags=0, domain=False, expiration=None, cancel_seq=None,
              pays=100, gets=50, pays_native=False, gets_native=True,
              pays_cur="USD", gets_cur="XRP", pays_iss="gw", gets_iss=None,
              legal=True):
    # CreateOffer.cpp:68-146, branch order preserved.
    if flags & TF["hybrid"] and not domain:
        return "temINVALID_FLAG"
    if flags & TF["ioc"] and flags & TF["fok"]:
        return "temINVALID_FLAG"
    if expiration is not None and expiration == 0:
        return "temBAD_EXPIRATION"
    if cancel_seq is not None and cancel_seq == 0:
        return "temBAD_SEQUENCE"
    if not legal:
        return "temBAD_AMOUNT"
    if pays_native and gets_native:
        return "temBAD_OFFER"
    if pays <= 0 or gets <= 0:
        return "temBAD_OFFER"
    if pays_cur == gets_cur and pays_iss == gets_iss:
        return "temREDUNDANT"
    if pays_cur == "XRP" and not pays_native or gets_cur == "XRP" and not gets_native:
        # badCurrency() non-native XRP code, CreateOffer.cpp:131-136
        return "temBAD_CURRENCY"
    if pays_native != (pays_iss is None) or gets_native != (gets_iss is None):
        return "temBAD_ISSUER"
    return "tesSUCCESS"

def check_accept(issuer_exists=True, retry=False, require_auth=False,
                 line=True, authorized=True, deep_frozen=False,
                 self_issue=False, deposit_preauth=True):
    # CreateOffer.cpp:233-318
    if not issuer_exists:
        return "terNO_ACCOUNT" if retry else "tecNO_ISSUER"
    if deposit_preauth and self_issue:
        return "tesSUCCESS"
    if require_auth:
        if not line:
            return "terNO_LINE" if retry else "tecNO_LINE"
        if not authorized:
            return "terNO_AUTH" if retry else "tecNO_AUTH"
    if self_issue:
        return "tesSUCCESS"
    if not line:
        return "tesSUCCESS"
    if deep_frozen:
        return "tecFROZEN"
    return "tesSUCCESS"

def preclaim(account=True, frozen=False, funded=10, cancel_seq=None,
             account_seq=5, expired=False, deposit_preauth=True,
             pays_native=True, accept="tesSUCCESS", domain=False,
             in_domain=True):
    # CreateOffer.cpp:148-231, branch order preserved.
    if not account:
        return "terNO_ACCOUNT"
    if frozen:
        return "tecFROZEN"
    if funded <= 0:
        return "tecUNFUNDED_OFFER"
    if cancel_seq is not None and account_seq <= cancel_seq:
        return "temBAD_SEQUENCE"
    if expired:
        return "tecEXPIRED" if deposit_preauth else "tesSUCCESS"
    if not pays_native and accept != "tesSUCCESS":
        return accept
    if domain and not in_domain:
        return "tecNO_PERMISSION"
    return "tesSUCCESS"

def max_xrp_spend(gets_native, gets):
    # CreateOffer.cpp:35-44
    return gets if gets_native else 0

def cross_threshold(flags, base=1000):
    # CreateOffer.cpp:364-371: passive increments threshold by one tick.
    return base + 1 if flags & TF["passive"] else base

def cross_partial_allowed(flags):
    # CreateOffer.cpp:417-430: flow partial = !tfFillOrKill
    return not (flags & TF["fok"])

def after_cross(sell, taker_in, taker_out, actual_in, actual_out,
                balance_after=10):
    # CreateOffer.cpp:435-520 simplified at unit rate (quality preserved).
    if balance_after <= 0:
        return (0, 0)
    if sell:
        rem_in = max(taker_in - actual_in, 0)
        return (rem_in, rem_in * taker_out // taker_in)
    rem_out = max(taker_out - actual_out, 0)
    return (rem_out * taker_in // taker_out, rem_out)

def apply_outcome(flags=0, crossed=False, place_in=50, place_out=100,
                  expired=False, deposit_preauth=True, fix1578=True,
                  immediate_killed=True, prior_balance=100, reserve=20,
                  owner_dir=True, book_dir=True):
    # CreateOffer.cpp:631-938 placement branch order (post-crossing).
    if expired:
        return ("tecEXPIRED" if deposit_preauth else "tesSUCCESS", False)
    if place_in == 0 or place_out == 0:
        return ("tesSUCCESS", False)  # fully crossed, nothing placed
    if flags & TF["fok"]:
        return ("tecKILLED" if fix1578 else "tesSUCCESS", False)
    if flags & TF["ioc"]:
        if not crossed and immediate_killed:
            return ("tecKILLED", False)
        return ("tesSUCCESS", False)
    if prior_balance < reserve:
        if not crossed:
            return ("tecINSUF_RESERVE_OFFER", False)
        return ("tesSUCCESS", False)  # crossed: allowed, remainder unplaced
    if not owner_dir or not book_dir:
        return ("tecDIR_FULL", False)
    return ("tesSUCCESS", True)

def cancel_preflight(offer_seq):
    # CancelOffer.cpp:28-38
    return "tesSUCCESS" if offer_seq else "temBAD_SEQUENCE"

def cancel_preclaim(account=True, account_seq=5, offer_seq=3):
    # CancelOffer.cpp:42-60
    if not account:
        return "terNO_ACCOUNT"
    if account_seq <= offer_seq:
        return "temBAD_SEQUENCE"
    return "tesSUCCESS"

def cancel_apply(offer_exists, delete_result="tesSUCCESS"):
    # CancelOffer.cpp:64-81: missing offer is tesSUCCESS (idempotent).
    return delete_result if offer_exists else "tesSUCCESS"

def offer_delete(owner_dir_ok=True, book_dir_ok=True, additional_ok=True):
    # View.cpp:1925-1980
    if not owner_dir_ok or not book_dir_ok or not additional_ok:
        return ("tefBAD_LEDGER", 0)
    return ("tesSUCCESS", -1)  # owner count decremented, entry erased

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

@case("flags_mask_hybrid_gated_by_permissioned_dex")
def _(): return not flags_mask(False) & TF["hybrid"] and flags_mask(True) & TF["hybrid"]
@case("extra_features_domain_needs_permissioned_dex")
def _(): return not check_extra_features(True, False) and check_extra_features(True, True) and check_extra_features(False, False)
@case("preflight_hybrid_without_domain_invalid_flag")
def _(): return preflight(flags=TF["hybrid"]) == "temINVALID_FLAG"
@case("preflight_ioc_and_fok_invalid_flag")
def _(): return preflight(flags=TF["ioc"] | TF["fok"]) == "temINVALID_FLAG"
@case("preflight_zero_expiration_bad_expiration")
def _(): return preflight(expiration=0) == "temBAD_EXPIRATION"
@case("preflight_zero_cancel_sequence_bad_sequence")
def _(): return preflight(cancel_seq=0) == "temBAD_SEQUENCE"
@case("preflight_illegal_net_bad_amount")
def _(): return preflight(legal=False) == "temBAD_AMOUNT"
@case("preflight_xrp_for_xrp_bad_offer")
def _(): return preflight(pays_native=True, gets_native=True, pays_cur="XRP", pays_iss=None) == "temBAD_OFFER"
@case("preflight_nonpositive_amount_bad_offer")
def _(): return preflight(pays=0) == "temBAD_OFFER" and preflight(gets=-1) == "temBAD_OFFER"
@case("preflight_same_issue_redundant")
def _(): return preflight(gets_native=False, gets_cur="USD", gets_iss="gw") == "temREDUNDANT"
@case("preflight_bad_currency_code")
def _(): return preflight(pays_cur="XRP", pays_native=False) == "temBAD_CURRENCY"
@case("preflight_bad_issuer")
def _(): return preflight(pays_native=True, pays_cur="USD", pays_iss="gw", gets_native=False, gets_cur="EUR", gets_iss="gw2") == "temBAD_ISSUER"
@case("preflight_valid_offer_success")
def _(): return preflight(flags=TF["passive"] | TF["sell"], expiration=999, cancel_seq=2) == "tesSUCCESS"
@case("preclaim_no_account")
def _(): return preclaim(account=False) == "terNO_ACCOUNT"
@case("preclaim_global_frozen")
def _(): return preclaim(frozen=True) == "tecFROZEN"
@case("preclaim_unfunded_offer")
def _(): return preclaim(funded=0) == "tecUNFUNDED_OFFER" and preclaim(funded=1) == "tesSUCCESS"
@case("preclaim_cancel_sequence_not_before_account")
def _(): return preclaim(cancel_seq=5, account_seq=5) == "temBAD_SEQUENCE" and preclaim(cancel_seq=4, account_seq=5) == "tesSUCCESS"
@case("preclaim_expired_deposit_preauth_gate")
def _(): return preclaim(expired=True) == "tecEXPIRED" and preclaim(expired=True, deposit_preauth=False) == "tesSUCCESS"
@case("preclaim_accept_asset_propagates")
def _(): return preclaim(pays_native=False, accept="tecNO_LINE") == "tecNO_LINE"
@case("preclaim_domain_not_member_no_permission")
def _(): return preclaim(domain=True, in_domain=False) == "tecNO_PERMISSION"
@case("accept_missing_issuer_retry_vs_final")
def _(): return check_accept(issuer_exists=False, retry=True) == "terNO_ACCOUNT" and check_accept(issuer_exists=False) == "tecNO_ISSUER"
@case("accept_require_auth_no_line")
def _(): return check_accept(require_auth=True, line=False, retry=True) == "terNO_LINE" and check_accept(require_auth=True, line=False) == "tecNO_LINE"
@case("accept_require_auth_unauthorized")
def _(): return check_accept(require_auth=True, authorized=False) == "tecNO_AUTH"
@case("accept_self_issuance_always")
def _(): return check_accept(self_issue=True, require_auth=True, line=False) == "tesSUCCESS"
@case("accept_no_line_no_auth_success")
def _(): return check_accept(line=False) == "tesSUCCESS"
@case("accept_deep_frozen_line")
def _(): return check_accept(deep_frozen=True) == "tecFROZEN"
@case("consequences_max_xrp_spend")
def _(): return max_xrp_spend(True, 50) == 50 and max_xrp_spend(False, 50) == 0
@case("cross_passive_threshold_incremented")
def _(): return cross_threshold(TF["passive"]) == 1001 and cross_threshold(0) == 1000
@case("cross_fok_disallows_partial")
def _(): return not cross_partial_allowed(TF["fok"]) and cross_partial_allowed(TF["ioc"])
@case("cross_unfunded_at_crossing")
def _(): return after_cross(False, 50, 100, 0, 0, balance_after=0) == (0, 0)
@case("cross_partial_buy_scales_remainder")
def _(): return after_cross(False, 50, 100, 10, 40) == (30, 60)
@case("cross_partial_sell_scales_remainder")
def _(): return after_cross(True, 50, 100, 20, 999) == (30, 60)
@case("apply_fully_crossed_places_nothing")
def _(): return apply_outcome(place_in=0) == ("tesSUCCESS", False)
@case("apply_fok_unfilled_killed_fix1578")
def _(): return apply_outcome(flags=TF["fok"]) == ("tecKILLED", False) and apply_outcome(flags=TF["fok"], fix1578=False) == ("tesSUCCESS", False)
@case("apply_ioc_no_cross_killed")
def _(): return apply_outcome(flags=TF["ioc"], crossed=False) == ("tecKILLED", False)
@case("apply_ioc_partial_cross_success_unplaced")
def _(): return apply_outcome(flags=TF["ioc"], crossed=True) == ("tesSUCCESS", False)
@case("apply_insufficient_reserve_uncrossed")
def _(): return apply_outcome(prior_balance=10, reserve=20) == ("tecINSUF_RESERVE_OFFER", False)
@case("apply_insufficient_reserve_crossed_allowed")
def _(): return apply_outcome(prior_balance=10, reserve=20, crossed=True) == ("tesSUCCESS", False)
@case("apply_dir_full")
def _(): return apply_outcome(owner_dir=False)[0] == "tecDIR_FULL" and apply_outcome(book_dir=False)[0] == "tecDIR_FULL"
@case("apply_places_offer_success")
def _(): return apply_outcome() == ("tesSUCCESS", True)
@case("apply_expired_short_circuits")
def _(): return apply_outcome(expired=True) == ("tecEXPIRED", False)
@case("cancel_preflight_missing_sequence")
def _(): return cancel_preflight(0) == "temBAD_SEQUENCE" and cancel_preflight(3) == "tesSUCCESS"
@case("cancel_preclaim_sequence_and_account")
def _(): return cancel_preclaim(account=False) == "terNO_ACCOUNT" and cancel_preclaim(account_seq=3, offer_seq=3) == "temBAD_SEQUENCE" and cancel_preclaim() == "tesSUCCESS"
@case("cancel_missing_offer_idempotent_success")
def _(): return cancel_apply(False) == "tesSUCCESS" and cancel_apply(True) == "tesSUCCESS"
@case("offer_delete_owner_count_and_bad_ledger")
def _(): return offer_delete() == ("tesSUCCESS", -1) and offer_delete(book_dir_ok=False)[0] == "tefBAD_LEDGER"

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
