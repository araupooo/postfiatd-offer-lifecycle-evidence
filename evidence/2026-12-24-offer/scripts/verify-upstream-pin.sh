#!/usr/bin/env bash
# Fetch postfiatd at the pinned commit, verify HEAD, and grep anchor
# symbols as spot checks. The greps are anchors only: they do not
# verify every line cited in REPORT.md.
set -euo pipefail
PIN=0085a1ff885d6a446369cf73a4430f75af22be55
WORK="$(mktemp -d)"
git init -q "$WORK"
cd "$WORK"
git remote add origin https://github.com/postfiatorg/postfiatd.git
git fetch -q --depth 1 origin "$PIN"
git checkout -q FETCH_HEAD
HEAD_SHA="$(git rev-parse HEAD)"
echo "$HEAD_SHA"
test "$HEAD_SHA" = "$PIN"
echo "PIN VERIFIED: HEAD == $PIN"
grep -n "CreateOffer::preflight" src/xrpld/app/tx/detail/CreateOffer.cpp
grep -n "CreateOffer::preclaim" src/xrpld/app/tx/detail/CreateOffer.cpp
grep -n "CreateOffer::flowCross" src/xrpld/app/tx/detail/CreateOffer.cpp
grep -n "CreateOffer::applyGuts" src/xrpld/app/tx/detail/CreateOffer.cpp
grep -n "CancelOffer::doApply" src/xrpld/app/tx/detail/CancelOffer.cpp
grep -n "tfOfferCreateMask" include/xrpl/protocol/TxFlags.h
grep -n "tecUNFUNDED_OFFER = 103" include/xrpl/protocol/TER.h
grep -n "tecKILLED = 150" include/xrpl/protocol/TER.h
grep -n "offerDelete(ApplyView" src/libxrpl/ledger/View.cpp
echo "UPSTREAM PIN CHECK PASS"
