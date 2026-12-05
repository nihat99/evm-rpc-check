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
version and `gen_*` availability require separate checks.

For another EVM chain, supply the chain ID and genesis hash from its operator's
documentation. Omit `--contract` to check only the chain. The CLI prints JSON to
stdout when all checks pass and exits with status 1 and a diagnostic on stderr
when an endpoint check fails. Invalid CLI arguments exit with status 2.

## Check the deployed bytecode

Add `--contract-code-sha256 0x<64-hex-digits>` alongside `--contract` to check
the SHA-256 digest of the deployed bytecode returned by `eth_getCode` at
`latest`. Obtain the expected digest from trusted runtime bytecode. If
`runtime_hex` contains that bytecode as a hex string, compute its digest in
Python as follows.

```python
import hashlib

digest = "0x" + hashlib.sha256(bytes.fromhex(runtime_hex.removeprefix("0x"))).hexdigest()
```

On a match the JSON report includes `contract_code_sha256`. On a mismatch the
CLI exits with status 1. For a proxy address, this checks the proxy bytecode
itself. The check compares the bytes supplied by the RPC endpoint.

## Tests

```sh
python -m unittest -v
```

The tests use local response fixtures and make no network calls.
