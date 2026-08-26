#!/usr/bin/env python3
"""Build the Monad x402 discovery index.

Why this exists: nothing publishes one. The CDP bazaar carries 15k resources but
refuses Monad-native sellers outright (`Network "eip155:143" is not supported`,
`asset ... is not USDC`), goplausible's facilitator does not serve Monad at all,
and Monad's own molandak facilitator does serve `eip155:143`/`eip155:10143` but
reports `extensions: []` and 404s on `/discovery/resources`. So an agent that
wants to spend money on Monad has nowhere to look. This is that place.

Two kinds of entry, always labelled, never blended:

  origin=cdp-bazaar  mirrored from the CDP registry because those sellers accept
                     Monad as one rail among several. Their metadata is CDP's, we
                     do not re-probe them, and `verified` is null.
  origin=monad-native  sellers that live on Monad and therefore cannot be in the
                     CDP registry at all. These we probe on every run and, where
                     we have actually paid, carry the transaction hash.

Output is CDP-shaped (`x402Version`, `items[]`, `pagination`) so an agent already
speaking bazaar can read it with no new code, plus a `prooflines` block per item
carrying the evidence. Read-only; writes one static JSON file.
"""

import json, os, ssl, sys, time, urllib.error, urllib.request

OUT = os.getenv("X402_INDEX_OUT", "/var/www/proofline-public/monad/x402-discovery/resources")
BAZAAR = "https://api.cdp.coinbase.com/platform/v2/x402/discovery/resources"
MONAD_NETWORKS = {"eip155:143", "eip155:10143", "monad-mainnet", "monad-testnet"}
UA = {"User-Agent": "prooflines-x402-index (+https://prooflines.org/monad/)"}

# Monad-native sellers. Kept here rather than scraped so that every entry is one a
# human decided belongs on the map, matching monad-x402-map's evidence standard.
NATIVE = [
    # ProofLines' own resources are NOT listed here: they are read from the gate
    # catalogues below, with their payment evidence in PROOFLINES_PAID, so the
    # list and the gate cannot disagree about what we sell.
    {"resource": "https://glim.sh/api/v1/twitter/search",
     "operator": "glim.sh",
     # POST-only. Probing it with GET returns 404, and publishing that as "not live"
     # would be a false statement about someone else's service, so the method is
     # explicit here and the probe honours it.
     "method": "POST",
     "paid": {"network": "eip155:143",
              "tx": "0x32b261b1d700c73d6a511758b436e4f876e2b5b20a298d16755ae3a670d37a2f",
              "note": "USDC over the molandak facilitator, EIP-3009, paid 2026-08-09"}},
]

# Deployed on Monad and part of the picture, but an outside agent cannot pay them.
# Listed so the index does not read as "these four things exist"; excluded from items.
NOT_PAYABLE = [
    {"name": "PayGate", "resource": "https://paygatex402.vercel.app/",
     "reason": "paying requires creating a proxy through their wallet-connect UI first",
     "contract": "0x8197f76762F5b2cfeCbdfc1B90FBBAC3FC29b17C"},
    {"name": "AxilProtocol", "resource": None,
     "reason": "execute() demands an EIP-712 signature from the protocol-configured signer; "
               "no public surface issues signed intents, so outside buyers cannot pay",
     "contract": "0xB3A59e559B470Ce9Edc1Ccf70B912F8A021a4552"},
]


def get_json(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
        return json.load(r)


def bazaar_monad_entries():
    """Every CDP resource that accepts a Monad rail. Paginated; total is ~15k overall."""
    out, off = [], 0
    while True:
        try:
            page = get_json(f"{BAZAAR}?limit=200&offset={off}")
        except Exception as e:
            print(f"bazaar page at offset {off} failed: {e}", file=sys.stderr)
            break
        items = page.get("items") or []
        if not items:
            break
        for it in items:
            nets = {str(a.get("network")) for a in it.get("accepts", [])}
            if nets & MONAD_NETWORKS:
                out.append(it)
        off += len(items)
        if off >= (page.get("pagination", {}).get("total") or 0):
            break
    return out


PROOFLINES_GATES = ["https://prooflines.org/monad/x402",
                    "https://prooflines.org/monad/x402-mainnet"]

# Payments actually made against each of our own resources, so our entries carry
# the same evidence we demand of everyone else's. Every hash below is a real
# transaction that bought the resource it sits under (2026-08-26 verification
# run); the two USDC ones settled through the molandak facilitator.
PROOFLINES_PAID = {
    "https://prooflines.org/monad/x402/network-concentration-report": {
        "network": "eip155:10143", "tx": "0x0214dc5dfadb8df1ac11349a97a93504212e76215da4d128951aee4c5208f95c",
        "note": "0.01 native tMON, self-verified, testnet, 2026-08-26"},
    "https://prooflines.org/monad/x402/concentration-hhi": {
        "network": "eip155:10143", "tx": "0xb33e30059b3d2b4e684741d59390fd9084cf0a2d37fd78ec1e0b1e124e5e2cd8",
        "note": "0.003 native tMON, self-verified, testnet, 2026-08-26"},
    "https://prooflines.org/monad/x402/bft-thresholds": {
        "network": "eip155:10143", "tx": "0x4af172ff67414c1068eeaf7c226261f25e5fa11a3d32bdbc2b8b2c348f0905b0",
        "note": "0.003 native tMON, self-verified, testnet, 2026-08-26"},
    "https://prooflines.org/monad/x402/latency-bands": {
        "network": "eip155:10143", "tx": "0x09a2393f746cd0edc099aff4b5e4040faf7c0fe26f4b9a92a2c88b88b373dee5",
        "note": "0.003 native tMON, self-verified, testnet, 2026-08-26"},
    "https://prooflines.org/monad/x402/top-providers": {
        "network": "eip155:10143", "tx": "0x3dc92fbc4296b60591928d664740c4f3b454eeb9cfa6a074798cf49e777d4c7e",
        "note": "0.003 native tMON, self-verified, testnet, 2026-08-26"},
    "https://prooflines.org/monad/x402-mainnet/network-concentration-report": {
        "network": "eip155:143", "tx": "0xff977b067d3af12c33a5bdbb8d4c07c7555cb46d99ca3df1aa783a800bb8d82c",
        "note": "0.01 native MON, self-verified, real mainnet payment 2026-08-26 "
                "(first one 2026-08-09: 0x0d2792ef5af187c943eeaa828e1b5d3d681ea924c2a64da1a8c850fa0c52cc68)"},
    "https://prooflines.org/monad/x402-mainnet/concentration-hhi": {
        "network": "eip155:143", "tx": "0x2dd1b6a2a3f609960c3c81874b61297e371bbfe699bbb270ed41d787753fe021",
        "note": "0.003 native MON, self-verified, real mainnet payment 2026-08-26"},
    "https://prooflines.org/monad/x402-mainnet/bft-thresholds": {
        "network": "eip155:143", "tx": "0xcb8357dcc502b291dc1ef244f815a61be1b1fe44f28208d58815b147e1e356dd",
        "note": "0.003 native MON 2026-08-26; also paid over the USDC rail "
                "(3000 units, molandak facilitator, settle "
                "0x0a82f714bbc65b4c237cf4d5feb5ac8eceb84755bb0f5fdf99d2384bf7ea0658)"},
    "https://prooflines.org/monad/x402-mainnet/latency-bands": {
        "network": "eip155:143", "tx": "0xca89511b4c4ef6c047ef55f5326d7fee74fb5badb7e7538d8e64a2c642f306c1",
        "note": "0.003 native MON 2026-08-26; also paid over the USDC rail "
                "(3000 units, molandak facilitator, settle "
                "0x8b221b8bc6e99aa05365fa7a54c6e06dc893ad2b563d1a302c8241d923f17396)"},
    "https://prooflines.org/monad/x402-mainnet/top-providers": {
        "network": "eip155:143", "tx": "0x0939f3df6c54e2ddcdaa16e630522659625589e9ba3ac96a729cd50feae7f48f",
        "note": "0.003 native MON, self-verified, real mainnet payment 2026-08-26"},
}


def prooflines_native():
    """Our own resources, read from the gates' free catalogues instead of being
    listed by hand.

    The gate now sells one resource per question, so a hand-kept list here would
    drift the first time one is added or repriced. The two report URLs stay in
    NATIVE above because they carry payment evidence a catalogue cannot know
    about; this fills in the rest. A catalogue that is unreachable is reported
    and skipped: the index still publishes, one run short of our own entries,
    rather than failing whole."""
    known = {s["resource"] for s in NATIVE}
    out = []
    for gate in PROOFLINES_GATES:
        try:
            cat = get_json(gate + "/")
        except Exception as e:
            print(f"prooflines catalogue {gate} unavailable: {e}", file=sys.stderr)
            continue
        for r in cat.get("resources") or []:
            url = r.get("url")
            if not url or url in known:
                continue
            entry = {"resource": url, "operator": "ProofLines"}
            if url in PROOFLINES_PAID:
                entry["paid"] = PROOFLINES_PAID[url]
            out.append(entry)
    return out


def probe(url, method="GET"):
    """Fetch the 402 offer. Returns (status, payment_required_dict_or_None, error)."""
    data, headers = None, dict(UA)
    if method == "POST":
        data, headers["Content-Type"] = b"{}", "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.status, None, "no 402: endpoint answered %s" % r.status
    except urllib.error.HTTPError as e:
        if e.code != 402:
            return e.code, None, f"expected 402, got {e.code}"
        body = None
        try:
            body = json.loads(e.read().decode())
        except Exception:
            pass
        # v2 puts the object in the header; fall back to the body for v1 sellers.
        import base64
        hdr = e.headers.get("PAYMENT-REQUIRED") or e.headers.get("X-PAYMENT-REQUIRED")
        if hdr:
            try:
                return 402, json.loads(base64.b64decode(hdr)), None
            except Exception:
                pass
        return 402, body, None if body else "402 without a parseable offer"
    except Exception as e:
        return None, None, str(e)


def build():
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    items = []

    for seller in NATIVE + prooflines_native():
        status, offer, err = probe(seller["resource"], seller.get("method", "GET"))
        accepts = (offer or {}).get("accepts", [])
        monad_accepts = [a for a in accepts if str(a.get("network")) in MONAD_NETWORKS]
        entry = {
            "resource": seller["resource"],
            "accepts": monad_accepts or accepts,
            "description": ((offer or {}).get("resource") or {}).get("description")
                           or (monad_accepts[0].get("description") if monad_accepts else None),
            "extensions": (offer or {}).get("extensions"),
            "prooflines": {
                "origin": "monad-native",
                "operator": seller["operator"],
                "lastProbed": now,
                "httpStatus": status,
                "live": status == 402 and bool(accepts),
                "probeError": err,
                # PAID means we sent money to this exact resource and it delivered.
                # LIVE means only that its offer answers — a weaker claim, and it
                # has to look weaker, or the index's evidence standard is theatre.
                "verified": ({"label": "PAID", **seller["paid"]} if seller.get("paid") else
                             {"label": "LIVE",
                              "note": "402 offer probed on this run; no ProofLines payment "
                                      "against this specific resource yet"}),
            },
        }
        items.append(entry)

    for it in bazaar_monad_entries():
        nets = sorted({str(a.get("network")) for a in it.get("accepts", [])})
        it = dict(it)
        it["prooflines"] = {
            "origin": "cdp-bazaar",
            "lastSeenInBazaar": now,
            "monadRails": [n for n in nets if n in MONAD_NETWORKS],
            "otherRails": [n for n in nets if n not in MONAD_NETWORKS],
            "verified": None,
            "note": "mirrored from the CDP registry, not probed or paid by ProofLines",
        }
        items.append(it)

    doc = {
        "x402Version": 2,
        "generatedAt": now,
        "source": "ProofLines Monad x402 discovery index",
        "sourceUrl": "https://prooflines.org/monad/x402-discovery/resources",
        "about": ("Every x402 resource payable on Monad, in one place. CDP's bazaar refuses "
                  "Monad-native sellers (eip155:143 is not a supported network there and the "
                  "asset must be USDC), and Monad's own facilitator publishes no index, so "
                  "Monad-native endpoints are invisible to agents. This index carries both: "
                  "resources mirrored from the bazaar because they accept Monad as one rail "
                  "among several, and Monad-native sellers that cannot be listed there at all. "
                  "Every entry states its origin; 'PAID' means ProofLines sent the money and "
                  "received the resource, with the transaction hash."),
        "maintainer": {"name": "ProofLines", "url": "https://prooflines.org/monad/",
                       "map": "https://github.com/ColinkaMir/monad-x402-map",
                       "contributions": "PRs welcome with the same evidence standard"},
        "counts": {
            "total": len(items),
            "monadNative": sum(1 for i in items if i["prooflines"]["origin"] == "monad-native"),
            "mirroredFromBazaar": sum(1 for i in items if i["prooflines"]["origin"] == "cdp-bazaar"),
            "paidByProoflines": sum(1 for i in items if (i["prooflines"].get("verified") or {}).get("label") == "PAID"),
            # Stated outright rather than left to be counted: the maintainer of an
            # index is also a seller in it, and a reader is entitled to see how
            # much of the map is the mapmaker's own territory.
            "operatedByProoflines": sum(1 for i in items if i["prooflines"].get("operator") == "ProofLines"),
        },
        "knownButNotPayable": NOT_PAYABLE,
        "pagination": {"limit": len(items), "offset": 0, "total": len(items)},
        "items": items,
    }
    return doc


def write(path, doc):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(doc, f, indent=1, sort_keys=False)
    os.replace(tmp, path)   # atomic: a reader never sees a half-written index
    return os.path.getsize(path)


def compact(doc):
    """Monad-focused view: mirrored entries keep only their Monad rails and lose schemas.

    Measured on the first full build (3494 KB): `accepts` alone is 1856 KB and
    `extensions` 981 KB, because multichain sellers carry a dozen rails each with a
    fat `extra` block. For an index whose entire point is Monad, the other twelve
    rails and the input schemas are weight an agent did not ask for. Both stay in
    the `-full` document, and every trimmed entry says what was dropped.
    """
    out = json.loads(json.dumps(doc))
    for it in out["items"]:
        if it["prooflines"]["origin"] != "cdp-bazaar":
            continue
        rails = it["prooflines"].get("otherRails") or []
        it["accepts"] = [a for a in it.get("accepts", [])
                         if str(a.get("network")) in MONAD_NETWORKS]
        it.pop("extensions", None)
        it["prooflines"]["trimmed"] = {
            "schemaOmitted": True,
            "railsOmitted": rails,
            "seeFull": out["sourceUrl"] + "-full",
        }
    out["fullIndexUrl"] = out["sourceUrl"] + "-full"
    out["note"] = ("Compact view: mirrored entries show only their Monad rails and omit input "
                   "schemas. The complete records are at fullIndexUrl.")
    return out


def summary(doc):
    """A small document the human page can load.

    The index itself is ~2 MB, which is fine for an agent streaming JSON and
    hostile to a browser. This carries the counts, every Monad-native seller in
    full, and the mirrored side as a per-operator tally rather than 1079 rows."""
    native, tally = [], {}
    for i in doc["items"]:
        p = i["prooflines"]
        if p["origin"] == "monad-native":
            rails = [{"scheme": a.get("scheme"), "network": str(a.get("network")),
                      "amount": a.get("amount") or a.get("maxAmountRequired"),
                      "asset": a.get("asset")} for a in i.get("accepts", [])]
            native.append({"resource": i["resource"], "operator": p.get("operator"),
                           "live": p.get("live"), "httpStatus": p.get("httpStatus"),
                           "verified": p.get("verified"), "rails": rails,
                           "description": (i.get("description") or "")[:400]})
        else:
            host = i["resource"].split("//")[-1].split("/")[0] if i.get("resource") else "?"
            tally[host] = tally.get(host, 0) + 1
    top = sorted(tally.items(), key=lambda kv: -kv[1])[:20]
    return {"generatedAt": doc["generatedAt"], "about": doc["about"],
            "counts": doc["counts"], "maintainer": doc["maintainer"],
            "knownButNotPayable": doc["knownButNotPayable"],
            "native": native,
            "mirroredHosts": [{"host": h, "resources": n} for h, n in top],
            "mirroredHostsTotal": len(tally)}


def main():
    doc = build()
    full_size = write(OUT + "-full", doc)
    size = write(OUT, compact(doc))
    sum_size = write(os.path.join(os.path.dirname(OUT), "summary.json"), summary(doc))
    c = doc["counts"]
    print(f"{OUT}: {c['total']} items "
          f"({c['monadNative']} monad-native, {c['mirroredFromBazaar']} mirrored, "
          f"{c['paidByProoflines']} paid) | {size//1024} KB compact, {full_size//1024} KB full, "
          f"{sum_size//1024} KB summary")


if __name__ == "__main__":
    main()
