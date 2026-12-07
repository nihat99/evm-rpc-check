# EVM RPC Check

A read-only Python CLI for checking an EVM endpoint against an expected chain ID
and block-zero hash. It can also check that a specific deployment address has
bytecode. It uses the Python 3.9+ standard library and requires no wallet or
third-party packages.

## Check GenLayer Bradbury Phase 3

```sh
python rpc_check.py --rpc https://rpc.testnet-chain.genlayer.com --chain-id 4221 --genesis 0x17d89764d4f4f963158fc4c5e8f2cb670c2837740b35f37081c12860c3df97e4 --contract 0x0192C6C9482251790965B7136352B26234d81d79
```

The expected values come from the [GenLayer network documentation](https://docs.genlayer.com/developers/networks).
Clarke and Bradbury Phase 3 share a chain ID and genesis. Use the documented
AddressManager address for the deployment you intend to use. The optional
`eth_getCode` check confirms that code exists at that address. Protocol
version, contract contents, and `gen_*` availability require separate checks.

For another EVM chain, supply the chain ID and genesis hash from its operator's
documentation. Omit `--contract` to check only the chain. The CLI prints JSON to
stdout when all checks pass and exits with status 1 and a diagnostic on stderr
when an endpoint check fails. Invalid CLI arguments exit with status 2.

## Check sync status

Add `--require-synced` for an endpoint expected to be caught up. The CLI calls
[eth_syncing](https://ethereum.org/en/developers/docs/apis/json-rpc/#eth_syncing)
and includes `"syncing": false` in the JSON output when the endpoint reports
that it is not syncing. An active sync, invalid response, or unsupported method
fails the check with exit status 1. This checks the endpoint's own report.
It does not measure the age of its latest block.

## Tests

```sh
python -m unittest -v
```

The tests use local response fixtures and make no network calls.
