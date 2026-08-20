# monad-x402-index

The discovery index for x402 on Monad, because nothing else publishes one.

**Live:** https://prooflines.org/monad/x402-discovery/resources (rebuilt hourly)
**Full records:** https://prooflines.org/monad/x402-discovery/resources-full

## Why this exists

An agent that wants to spend money on Monad has nowhere to look it up. Measured 2026-08-20:

| Registry | Monad? | Evidence |
|---|---|---|
| CDP Bazaar (~15,000 resources) | **no** | its own validator answers `Network "eip155:143" is not supported` and `Asset ... is not USDC` for a Monad-native endpoint |
| goplausible facilitator | **no** | `/supported` lists Base, Base-Sepolia, Solana, Algorand |
| molandak (Monad's own facilitator) | rails yes, index no | `/supported` serves `eip155:143` and `eip155:10143`, but `extensions: []` and `/discovery/resources` is 404 |

So sellers who live on Monad are invisible by construction, and the Monad-accepting
resources that *are* catalogued got there through Base or Solana.

## What is in it

CDP-compatible shape (`x402Version`, `items[]`, `pagination`), so anything that already
speaks bazaar reads it with no new code. Each item carries a `prooflines` block naming
where it came from:

- **`monad-native`** — sellers that live on Monad and cannot be listed in the bazaar at
  all. Probed live on every rebuild. Where we have actually paid, the transaction hash
  is in the entry.
- **`cdp-bazaar`** — mirrored because those sellers accept Monad as one rail among
  several. Their metadata is CDP's, `verified` is `null`, and the entry says so.

`knownButNotPayable` lists things deployed on Monad that an outside agent cannot
actually pay, with the reason, so the index does not read as a complete market.

**"PAID" means we sent the money and received the resource.** Nothing else earns the label.

## Notes for anyone building the same thing

- x402 v2 delivers the offer in the **`PAYMENT-REQUIRED` response header**, not the body.
  A v1 body makes an endpoint invisible to indexers no matter what it serves.
- Probe with the method the seller actually uses. A GET against a POST-only endpoint
  returns 404, and publishing that as "not live" is a false statement about someone
  else's working service. This code takes the method from the seller's own metadata.
- The default view keeps only Monad rails and drops input schemas. With everything in,
  the document is 3.5 MB, of which `accepts` alone is 1.8 MB, because multichain sellers
  carry a dozen rails each. Trimmed entries name what was dropped and link the full file.

## Running it

```bash
X402_INDEX_OUT=./resources python3 index.py
```

Standard library only. Writes `<out>` and `<out>-full`, replaced atomically.

## Related

- [monad-x402-map](https://github.com/ColinkaMir/monad-x402-map) — the human-readable map with the evidence trail
- [monad-x402-gate](https://github.com/ColinkaMir/monad-x402-gate) — become a seller yourself, ~200 lines, no facilitator required
- [ProofLines](https://prooflines.org/monad/) — Monad network intelligence

PRs welcome, with the same evidence standard.

## License

MIT
