# Localnet

Image pulled 24/12/2026. Container `local_chain` was started on this Mac.

```bash
docker start local_chain   # if it is stopped
# first time:
# docker run -d --name local_chain -p 9944:9944 -p 9945:9945 \
#   ghcr.io/raofoundation/subtensor-localnet:testnet

export SSL_CERT_FILE=/etc/ssl/cert.pem
btcli query is-fast-blocks --network local
btcli query subnet-registration-cost --network local
```

Measured 24/12: local lock cost 1,000 TAO; testnet lock cost 1.0 TAO.

Wallet creation is an owner step. This repo never stores a mnemonic.

26/12 localnet: subnet 2 registered and started; UIDs 0/1/2 = owner/validator/miner. Testnet faucet used: `https://taoswap.org/testnet-faucet` (2 TAO per claim). Testnet `register-subnet` waits for `NetworkRateLimit` 720 blocks after the last network registration. 26/12 04:14Z: last testnet registration block 8,742,843 (netuid 789); next open block 8,743,563.

If `btcli` asks `wallet-hotkey [default]:`, press Enter. Password comes after that.

Stop gate: 10/01/2027 without test TAO → do not submit a Track 1 entry without NetUID.

Stop the chain: `docker stop local_chain`.
