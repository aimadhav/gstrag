# Pinecone latency investigation

## Conclusion

The reproduced multi-second outliers were dominated by connection establishment and TLS, rather than the provider-reported request time. A second socket-level probe confirmed an IPv4 connection attempt timing out at five seconds and falling through to a second resolved address. This is a concrete transport-layer explanation for reproduced outliers. The investigation does not identify which network operator, firewall, router or provider edge is responsible, and does not retroactively prove the exact cause of the old 6.7-second request whose network phases were not captured.

It is inappropriate to treat six-to-ten seconds as the expected time to search this small corpus. Warm reused connections in the fresh diagnostic had a median end-to-end duration of 293 ms. This is still remote network access; it is not equivalent to a local NumPy dot product. Pinecone does not publish a universal query-time guarantee in the reviewed guidance.

## Experiments

The current active application continues using `hybrid_local`. No index writes, model calls, embedding changes, region migration or production request changes were made for this investigation.

1. A randomized HTTP/1.1 probe issued 24 read-only queries. Two existing saved query embeddings were used across all three namespaces, top-K 40, fixed active corpus/model filters, metadata on/off and fresh/persistent clients. Fixed shuffle seed 2026 reduced the run-order confound in earlier probes. No application retry or backoff was enabled. All 24 returned HTTP 200.
2. A separate six-query fresh-connection probe instrumented DNS resolution and each socket connect attempt. All six eventually returned HTTP 200. One required a five-second failed connect followed by a successful second address. Public server addresses are retained locally and omitted from this report.
3. Historical Requests-client experiments were reviewed alongside these new HTTPX diagnostics. Different client implementations, run times and provider/cache state mean their absolute timings must not be pooled into a production percentile.

The index reports AWS serverless, region `us-east-1`, on-demand read capacity, 1024 dimensions and cosine metric. No HTTP proxy environment variable was present in this diagnostic process. That does not rule out a VPN, transparent proxy or other network infrastructure.

## Fresh versus reused connections

| Observed connection state | Samples | Median HTTP elapsed | Minimum | Maximum |
|---|---:|---:|---:|---:|
| Fresh client mode | 12 | 1535 ms | 1240 ms | 9852 ms |
| Persistent client mode, including its first connection | 12 | 296 ms | 258 ms | 2797 ms |
| Confirmed reused connection, no TCP/TLS establishment event | 11 | 293 ms | 258 ms | 1000 ms |

The first request on the persistent client opened a connection. It is separated from the confirmed reused group. All request bodies were about 22 KB and used identical query vectors across matched cases. Query result ID digests matched across the four modes in all six namespace/query groups. This is a small diagnostic sample, not an SLA or a complete search-quality benchmark.

## Concrete slow request

A successful ICAI query took **9852 ms**:

| Measured phase | Time |
|---|---:|
| DNS lookup, nested within TCP connect | 11 ms |
| TCP connection phase, including DNS/address attempts | 5265 ms |
| TLS negotiation | 3053 ms |
| Send headers and request body | 1 ms |
| Wait for response headers | 1305 ms |
| Download response body | 225 ms |
| Decode JSON, measured after HTTP | 0.335 ms |
| Provider `x-pinecone-request-latency-ms` | 365 ms |
| Provider `x-envoy-upstream-service-time` | 129 ms |

DNS is nested in TCP and must not be added again. Response-header waiting includes network and server work. Provider headers have their own measurement boundaries and overlap client waiting; do not add them to the client phases or equate them to pure vector-compute time. A provider duration cannot be subtracted mechanically from total time and called pure network latency.

Two other fresh queries had TCP phases around 5250–5258 ms, with end-to-end durations of 6494 and 9503 ms. These had HTTP 200 and no application retry/backoff. Thus slow successful requests do not require application-level retry to occur.

## Socket-level mechanism

One separate fresh query took 11123 ms end to end. The observed DNS response supplied three IPv4 addresses. The first socket connect timed out after **5007.859 ms**. The next resolved address connected in **388.464 ms**, and the request ultimately succeeded. Pinecone reported **261 ms** request latency for that response.

The initially timed-out address had successfully connected in **317.350 ms** in the preceding case. This rules out claiming it was permanently unreachable. It supports intermittent address/path connection failure. No IPv6 attempts were observed, so an IPv6 explanation is not supported by this capture.

The configured five-second connect timeout is not a reliable total connection-phase bound if the underlying socket routine tries multiple resolved addresses. HTTP success at the end can hide an earlier failed address attempt. This experiment identifies the transport failure stage; packet-level retransmission, route and server-edge diagnostics would be needed to identify the responsible component.

## Server and payload observations

For confirmed reused connections, provider request-latency headers ranged from 9 to 588 ms with median 17 ms. Client HTTP elapsed ranged from 258 to 1000 ms. The residual includes transit, waiting and client/protocol work with partially overlapping measurement boundaries. Some server-reported variability exists, but it does not account for the five-second socket attempt or three-second TLS negotiation in the illustrated outlier.

Metadata increased median response size from **4329 bytes** to **19680.5 bytes**. Confirmed reused-connection medians were **282 ms** with metadata disabled and **323 ms** with metadata enabled. Samples are small and provider variation is uncontrolled, so this is not a clean causal estimate of metadata overhead. JSON decoding was generally sub-millisecond, and median body download was under one millisecond on confirmed reused connections, with occasional larger observations. Neither JSON decoding nor normal payload size explains the reproduced five-second TCP stall.

## Application amplification

The retained Pinecone implementation already holds a `requests.Session` and connects to the index once per service instance. It is not opening a fresh session deliberately for every production query. The first data-plane request still requires a connection, which differs from the control-plane host used for describe. A persistent Session does not guarantee an existing live connection after closure, expiry or a remote disconnect.

`PineconeStore.search` queries namespaces sequentially. Plus makes two namespace calls, Pro makes three. Even a 300 ms warm call becomes roughly 600–900 ms if the namespace requests wait sequentially. Slow connection setup on the first call can dominate the entire stage. The adapter also retries eligible transport/408/5xx failures up to three times with 0.5 and 1-second backoffs. That can further lengthen failed requests. The illustrated new successful outliers did not use those application retries.

Historical probes showed the same fresh/reused contrast. One saved 36-request Requests probe had fresh median 1572 ms and persistent median 694 ms, including one retry on a fresh request. A later probe had fresh median 2515 ms and persistent median 513 ms without retries. Those runs always executed fresh cases first, so the new randomized diagnostic is stronger evidence for the connection effect.

## Recommendations

- Keep the current exact local vector path for the current small active snapshot. It removes remote transport from query-time vector search.
- If serving queries from Pinecone again, retain persistent clients, cache the validated data-plane host, and deploy the backend in the same region as the index where practical.
- Parallelize authorized namespace queries with a bounded pool if needed. This reduces serial amplification but does not fix a slow individual connection.
- Monitor both client elapsed and provider-reported request timing. Preserve request IDs for support diagnostics. Do not pin or blacklist rotating service IPs based on a single timeout.
- Treat larger timeouts as a resilience choice, not a latency fix. Do not disable TLS verification or weaken namespace/metadata checks.
- Obtain a same-region control measurement or provider-side metrics before claiming a specific router, ISP, firewall or Pinecone infrastructure defect. On-demand cold object-store reads are documented as possible, but were not established as the cause of these transport stalls.

## Reproduction and evidence

Run `python newbharatgst/diagnose_pinecone.py` and `python newbharatgst/pinecone_address_probe.py` explicitly with authorized metadata-only Pinecone access. These perform read-only billed queries and should not run automatically on every chat.

Raw local evidence is in `tmp/pinecone_transport_diagnostic.json`, `tmp/pinecone_address_probe.json`, and the associated summary/error logs. No credentials or source text are printed. The scripts stop on HTTP 429; the first probe also stops after three consecutive failures.

Pinecone's [latency guidance](https://docs.pinecone.io/guides/optimize/decrease-latency) recommends reusing connections, caching the index host and regional colocation. Its [architecture documentation](https://docs.pinecone.io/guides/get-started/architecture) explains uncached on-demand reads. [Data freshness examples](https://docs.pinecone.io/guides/data/check-data-freshness) show the request-latency headers used here. These documents do not establish a universal normal latency for every workload.
